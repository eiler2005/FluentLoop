"""Only the owner's approved private language is readable before a Dot call."""

import pytest
from sqlalchemy import select

from fluentloop import talk_lesson
from fluentloop.bot.handlers import handle_lesson
from fluentloop.bot.personal_reader import display
from fluentloop.db.models import (
    EvaluationRun,
    LearningItem,
    LessonPlan,
    LessonPlanItem,
    PracticeSession,
    TalkReport,
    User,
)
from fluentloop.learning import create_learning_item
from fluentloop.outcomes import BASELINE_KIND


@pytest.fixture
def owner(db_session):
    user = User(telegram_user_id=123456789)
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def plan(db_session, owner):
    plan = LessonPlan(
        user_id=owner.id, title="Private project", goal="hidden notes", status="active"
    )
    db_session.add(plan)
    db_session.flush()
    return plan


def _link(s, user, plan, text, kind="chunk", **fields):
    item = create_learning_item(s, user, type_=kind, text=text, **fields)
    s.add(
        LessonPlanItem(
            lesson_plan_id=plan.id, learning_item_id=item.id, priority=item.id
        )
    )
    s.flush()
    return item


def _buttons(reply):
    assert reply.parse_mode is None
    return [b.data for row in reply.buttons for b in row]


def test_owned_cards_and_prompt_are_separate_and_read_only(db_session, owner, plan):
    s = db_session
    _link(
        s,
        owner,
        plan,
        "ask for feedback",
        meaning="Request comments on your work.",
        metadata={"russian": "попросить отзыв"},
        examples=[
            "Use 'ask for feedback' in a realistic tech workplace sentence.",
            "I always ask for feedback after a demo.",
        ],
    )
    _link(
        s,
        owner,
        plan,
        "Indirect questions",
        "grammar_rule",
        meaning="Косвенные вопросы",
        explanation="Use statement word order.",
    )
    _link(s, owner, plan, "agenda", "word")
    s.commit()
    assert not s.dirty
    page = display(s, owner, plan.id)
    assert "ask for feedback" in page.text and "попросить отзыв" in page.text
    assert "I always ask for feedback after a demo." in page.text
    assert "realistic tech workplace" not in page.text
    assert "Request comments on your work." in page.text
    assert "Косвенные вопросы" in page.text and "Use statement word order." in page.text
    assert "agenda" in page.text and page.text.count("Пример ·") == 1
    assert "hidden notes" not in page.text
    prompt = page.text.split("English time.")[1]
    assert "Private project" not in prompt and "feedback" not in prompt
    assert "2–3" in page.text and "I’d use it when" in page.text
    assert f"lesson:start:{plan.id}" in _buttons(page)
    assert "talk:lessons" in _buttons(page)
    assert all("feedback" not in data for data in _buttons(page))
    assert not s.dirty and not s.new and not s.deleted
    assert not s.scalar(select(TalkReport)) and not s.scalar(select(PracticeSession))
    assert all(
        item.review_state.review_count == 0 for item in s.scalars(select(LearningItem))
    )


def test_rechecks_ownership_and_excludes_reserved_and_unapproved_text(
    db_session, owner, plan
):
    s = db_session
    peer = User(telegram_user_id=2)
    s.add(peer)
    s.flush()
    _link(s, owner, plan, "share an update", "expression")
    _link(s, peer, plan, "private peer card")
    _link(s, owner, plan, "private template").is_template = True
    _link(s, owner, plan, "private mistake", "mistake_pattern")
    _link(s, owner, plan, "private archive").status = "archived"
    held = _link(s, owner, plan, "private assessment")
    s.add(
        EvaluationRun(user_id=owner.id, kind=BASELINE_KIND, held_out_item_ids=[held.id])
    )
    s.flush()
    page = display(s, owner, plan.id)
    assert "share an update" in page.text
    assert "private" not in page.text
    assert "private assessment" not in handle_lesson(s, owner, str(plan.id)).text
    assert f"lesson:start:{plan.id}" not in _buttons(page)
    other = display(s, peer, plan.id)
    assert "Private project" not in other.text and "share an update" not in other.text
    assert _buttons(other) == ["talk:lessons"]


@pytest.mark.parametrize(
    "reason",
    ["inactive", "template", "adaptive_tag", "adaptive_format", "adaptive_item"],
)
def test_locked_lesson_hides_even_the_title(db_session, owner, plan, reason):
    item = _link(db_session, owner, plan, "reserved vocabulary")
    if reason == "inactive":
        plan.status = "draft"
    elif reason == "template":
        plan.is_template = True
    elif reason == "adaptive_tag":
        plan.tags_json = ["adaptive_curriculum:v1"]
    elif reason == "adaptive_format":
        plan.format = "adaptive_questions"
    else:
        item.metadata_json = {
            "simple_question_variants": [{"adaptive": {"held": True}}]
        }
    page = display(db_session, owner, plan.id)
    assert "reserved" not in page.text and "Private project" not in page.text
    assert _buttons(page) == ["talk:lessons"]


def test_pagination_utf16_limit_and_stale_callbacks(db_session, owner, plan):
    for i in range(4):
        _link(
            db_session,
            owner,
            plan,
            f"card {i} " + "🌿" * 460,
            meaning="опыт " * 120,
            explanation="a" * 2000,
            examples=["🌿" * 1000],
        )
    page = display(db_session, owner, plan.id)
    assert len(page.text.encode("utf-16-le")) <= 4096 * 2
    assert "card 2" in page.text and "card 3" not in page.text
    assert f"talk:read:{plan.id}:1" in _buttons(page)
    next_page = display(db_session, owner, plan.id, 1)
    assert "card 3" in next_page.text and "card 2" not in next_page.text
    assert f"talk:read:{plan.id}:0" in _buttons(next_page)
    for key, index in ((plan.id, -1), (plan.id, 2), (-1, 0), (999, 0), (2**80, 0)):
        assert _buttons(display(db_session, owner, key, index)) == ["talk:lessons"]
    plan.status = "archived"
    assert _buttons(display(db_session, owner, plan.id, 1)) == ["talk:lessons"]


def test_reviewed_pack_opens_its_dedicated_reader(db_session, owner):
    plan = talk_lesson.approve_lesson(db_session, owner)
    page = display(db_session, owner, plan.id)
    assert "talk:book:ai-habits-v1" in _buttons(page)
    assert f"lesson:start:{plan.id}" in _buttons(page)
    assert "English time." not in page.text
    assert not db_session.scalar(select(PracticeSession))
