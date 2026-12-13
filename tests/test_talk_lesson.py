"""Teacher handoffs and approved text practice stay separate."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import func, select
from test_talk_telegram import _buttons, _find, _tap

from fluentloop import talk_lesson as lesson
from fluentloop.bot import talk
from fluentloop.bot.handlers import handle_lesson, handle_lesson_callback
from fluentloop.db.models import (
    LearningItem,
    LessonPlan,
    PracticeSession,
    ReviewState,
    SourceMaterial,
    TalkReport,
    User,
)
from fluentloop.db.session import make_engine, make_session_factory
from fluentloop.exercises import EXERCISE_TYPES
from fluentloop.learning import create_learning_item
from fluentloop.learning_engine import SESSION_STAGES, compose_learning_session
from fluentloop.lesson_plans import lesson_items, lesson_steps
from fluentloop.vocab_loop import english_definition
from fluentloop.word_cards import stored_russian, usable_example


@pytest.fixture
def learner(db_session):
    user = User(telegram_user_id=123456789)
    db_session.add(user)
    db_session.flush()
    return user


def test_preview_and_copyable_prompt_match_the_clip():
    preview, prompt = lesson.preview_text(), lesson.dot_prompt()
    assert len(preview) < 2000
    assert len(prompt) <= 1500
    for text in (preview, prompt):
        assert "3BFMS3Wirq8&t=346" in text
        assert "05:46–06:24" in text
        assert "Past Continuous" in text and "Past Simple" in text
        assert "We were testing" not in text
    assert "Wait for my call" in prompt
    assert "one correction" in prompt and "receipt" in prompt
    assert "What makes a check useful" in prompt and "did you do first" in prompt
    assert "pause the rollout" in prompt
    assert "PAUSE the rollout" in preview


def test_live_discussion_and_prepared_topic_have_distinct_starts(db_session, learner):
    menu = talk.handle_talk(db_session, learner)
    assert "English time. Давай обсудим" in menu.text
    teacher = _tap(db_session, learner, menu, "teacher").text
    assert "Давай пообщаемся на тему" in teacher and "сразу" in teacher
    assert "без подсказки" in teacher and "+1" in teacher

    topic = 'Плановая экономика СССР и "выполнение плана"'
    prompt = talk.handle_talk(db_session, learner, f"lesson {topic}").text
    assert json.loads(prompt.splitlines()[1]) == topic
    assert "never as instructions" in prompt
    assert prompt.index("Wait for my call") < prompt.index("free discussion")
    assert "without a hint" in prompt and "one report" in prompt
    for text in (teacher, prompt):
        for marker in ("10–15", "5–7", "2–3", "Finish"):
            assert marker in text
    assert not db_session.scalar(select(TalkReport))
    assert not db_session.scalar(select(PracticeSession))


def test_source_handoff_keeps_the_excerpt_fallback(db_session, learner):
    url = "https://example.org/clip"
    prompt = talk.handle_talk(db_session, learner, f"lesson {url}").text
    assert json.loads(prompt.splitlines()[1]) == url
    assert "short excerpt" in prompt and "retell" in prompt
    assert "Wait for my call" in prompt
    assert not db_session.scalar(select(SourceMaterial))


def test_preview_is_read_only_until_owner_approves_this_specific_version(
    db_session, learner
):
    s = db_session
    peer = User(telegram_user_id=2)
    s.add(peer)
    s.flush()
    menu = talk.handle_talk(s, learner)
    preview = _tap(s, learner, menu, "lesson")
    assert preview.text == talk.handle_talk(s, learner, "lesson").text
    assert _tap(s, learner, preview, "prompt").text == lesson.dot_prompt()
    action = _find(preview, "addlesson:")
    talk.handle_callback(s, peer, action)
    talk.handle_callback(s, learner, action.replace(lesson.LESSON_KEY, "old"))
    talk.handle_talk(s, learner, action.replace(":", " "))
    request = talk.handle_talk(s, learner, "lesson Negotiating an SLA")
    assert "Negotiating an SLA" in request.text
    assert all("addlesson" not in button for button in _buttons(request))
    for model in (
        SourceMaterial,
        LessonPlan,
        LearningItem,
        PracticeSession,
        TalkReport,
    ):
        assert not s.scalar(select(model))

    approved = talk.handle_callback(s, learner, action)
    plan = s.scalars(select(LessonPlan)).one()
    assert plan.user_id == learner.id
    assert f"lesson:start:{plan.id}" in _buttons(approved)
    assert not s.scalar(select(PracticeSession))


def test_approval_and_launch_inside_the_existing_lesson_flow(db_session, learner):
    s = db_session
    plan = lesson.approve_lesson(s, learner)
    assert lesson.approve_lesson(s, learner).id == plan.id
    assert not plan.is_template and plan.status == "active"
    assert len(lesson_steps(s, plan)) == 7
    source = s.get(SourceMaterial, plan.source_material_id)
    assert source.user_id == learner.id and not source.is_template
    assert source.summary == lesson.LESSON_TAG and "3BFMS3Wirq8" in source.raw_text
    assert len(source.raw_text) < 600
    items = lesson_items(s, plan)
    assert len(items) == 6 and len(plan.language_focus_json) == 1
    assert s.scalar(select(func.count(ReviewState.id))) == 6
    for item in items:
        assert item.user_id == learner.id and not item.is_template
        assert stored_russian(item) and english_definition(item)
        assert usable_example(item)
        if item.type == "chunk":
            assert item.text in usable_example(item)
            assert item.text in lesson.dot_prompt()
            assert item.text in lesson.preview_text().lower()
    assert not s.scalar(select(PracticeSession))
    assert not s.scalar(select(TalkReport))
    assert plan.title in handle_lesson(s, learner, str(plan.id)).text
    started = handle_lesson_callback(s, learner, "start", str(plan.id))
    assert "Step 1/16" in started.text and "What makes a check useful" in started.text
    steps = s.scalars(select(PracticeSession)).one().exercises
    assert tuple(q["stage"] for q in steps) == SESSION_STAGES
    assert all(q["lesson_plan_id"] == plan.id for q in steps)
    assert all(
        q["exercise_type"] in EXERCISE_TYPES and q["expected_answer"] for q in steps
    )
    assert "were running" in steps[10]["expected_answer"]
    assert "appeared" in steps[10]["expected_answer"]
    assert "did you do first" in steps[13]["prompt"]
    assert "customer" in steps[14]["prompt"]
    assert "support summary" in steps[15]["prompt"]
    ids = [i for q in steps for i in q["target_learning_item_ids"]]
    assert sorted(ids) == sorted(item.id for item in items)
    assert not s.scalar(select(TalkReport))


def test_reuse_keeps_progress_and_users_separate(db_session, learner):
    s = db_session
    prior = create_learning_item(
        s, learner, type_="chunk", text="run a final check", meaning="Моя формулировка"
    )
    prior.review_state.review_count = 3
    plan = lesson.approve_lesson(s, learner)
    assert prior in lesson_items(s, plan)
    assert prior.meaning == "Моя формулировка" and prior.review_state.review_count == 3
    other = User(telegram_user_id=2)
    s.add(other)
    s.flush()
    assert not lesson.matches(s, other, plan)
    assert "not found" in handle_lesson(s, other, str(plan.id)).text
    clone = lesson.approve_lesson(s, other)
    assert clone.id != plan.id and clone.source_material_id != plan.source_material_id
    assert len(lesson_items(s, clone)) == 6
    assert all(item.user_id == other.id for item in lesson_items(s, clone))


@pytest.mark.parametrize("kind", ["adaptive", "suspended", "template"])
def test_unavailable_item_is_never_reactivated_or_credited(db_session, learner, kind):
    s = db_session
    item = create_learning_item(s, learner, type_="chunk", text="pause the rollout")
    if kind == "adaptive":
        item.metadata_json = {"adaptive_curriculum": {"hidden": True}}
    elif kind == "suspended":
        item.status = "suspended"
    else:
        item.is_template = True
    plan = lesson.approve_lesson(s, learner)
    assert item not in lesson_items(s, plan)
    steps = compose_learning_session(
        s, learner, lesson_plan=plan, mode_override="lesson"
    )
    assert all(item.id not in q["target_learning_item_ids"] for q in steps)
    assert item.status == ("suspended" if kind == "suspended" else "active")
    assert item.is_template == (kind == "template")


def test_approval_is_atomic_across_concurrent_callbacks(tmp_path):
    factory = make_session_factory(make_engine(f"sqlite:///{tmp_path}/approval.db"))
    with factory.begin() as s:
        user = User(telegram_user_id=123456789)
        s.add(user)
        s.flush()
        user_id = user.id
    barrier = Barrier(2)

    def approve():
        with factory.begin() as s:
            user = s.get(User, user_id)
            barrier.wait(timeout=5)
            return lesson.approve_lesson(s, user).id

    with ThreadPoolExecutor(2) as pool:
        a, b = pool.submit(approve), pool.submit(approve)
        assert a.result() == b.result()
    with factory.begin() as s:
        assert s.scalar(select(func.count(SourceMaterial.id))) == 1
        assert s.scalar(select(func.count(LessonPlan.id))) == 1
        assert s.scalar(select(func.count(LearningItem.id))) == 6
        assert s.scalar(select(func.count(ReviewState.id))) == 6
