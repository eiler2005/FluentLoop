"""Find a personal lesson, go to Dot privately, or resume its frozen writing run."""

from copy import deepcopy
from datetime import timedelta

import pytest
from sqlalchemy import select
from test_talk_telegram import _FORUM, _bot, _Event

from fluentloop import talk_lesson
from fluentloop.bot import app, handlers
from fluentloop.db.models import (
    LessonPlan,
    LessonPlanItem,
    PracticeAttempt,
    PracticeSession,
    User,
)
from fluentloop.learning import create_learning_item
from fluentloop.learning_prefs import set_learning_mode
from fluentloop.practice import get_in_progress_session, record_attempt
from fluentloop.users import ensure_user
from fluentloop.vocab_loop import local_date


@pytest.fixture
def learner(db_session, settings):
    return ensure_user(db_session, 123456789, settings)


def _actions(reply):
    assert len(reply.text.encode("utf-16-le")) <= 2 * 4096
    actions = {b.data: b.text for row in reply.buttons or [] for b in row}
    assert all(1 <= len(data.encode()) <= 64 for data in actions)
    return actions


@pytest.mark.parametrize("mode", ["simple", "advanced"])
def test_more_and_empty_catalog_offer_dot_without_starting_practice(
    db_session, learner, mode
):
    set_learning_mode(db_session, learner, mode)
    more = handlers.handle_simple_more_menu(db_session, learner)
    empty = handlers.handle_lessons(db_session, learner)
    assert _actions(more)["lessons:list"] == "Мои уроки"
    assert "No active lessons" in empty.text
    for reply in (more, empty):
        assert _actions(reply)["talk:lessons"] == "Уроки с Dot"
        assert not reply.lesson_started
    assert not db_session.scalar(select(PracticeSession))


def test_pages_include_all_personal_plans_and_search_stays_out_of_callbacks(
    db_session, learner
):
    s = db_session
    peer = User(telegram_user_id=2)
    s.add(peer)
    s.flush()
    plans = [
        LessonPlan(
            user_id=learner.id,
            title=f"Risk & <{i}> " + "&" * 230,
            topic="😀" * 250,
            goal="<goal>" * 200,
            language_focus_json=["&" * 400] * 8,
        )
        for i in range(23)
    ]
    s.add_all(plans)
    s.add_all(
        [
            LessonPlan(user_id=peer.id, title="PRIVATE"),
            LessonPlan(user_id=learner.id, title="TEMPLATE", is_template=True),
            LessonPlan(user_id=learner.id, title="ARCHIVED", status="archived"),
        ]
    )
    s.flush()
    before = deepcopy(learner.preferences_json)
    page = handlers.handle_lessons(s, learner)
    seen = set()
    for number in range(1, 5):
        buttons = _actions(page)
        assert "Risk &amp; &lt;" in page.text
        assert "talk:lessons" in buttons
        ids = {
            int(b.split(":")[-1]) for b in buttons if b.startswith("lesson:details:")
        }
        assert ids and not ids & seen
        assert all(f"lesson:start:{i}" in buttons for i in ids)
        seen |= ids
        if number > 1:
            assert f"lesson:page:{number - 1}" in buttons
        if number == 4:
            assert "lesson:page:5" not in buttons
            break
        assert f"lesson:page:{number + 1}" in buttons
        page = handlers.handle_lesson_callback(s, learner, "page", str(number + 1))
    assert seen == {plan.id for plan in plans}
    filtered = handlers.handle_lessons(s, learner, "--page 2 risk &")
    assert "/lessons --page 1 risk &amp;" in filtered.text
    assert "/lessons --page 3 risk &amp;" in filtered.text
    assert all("risk" not in b for b in _actions(filtered))
    missing = handlers.handle_lessons(s, learner, "PRIVATE")
    assert "No active lessons" in missing.text and "talk:lessons" in _actions(missing)
    _actions(handlers.handle_lesson(s, learner, str(plans[0].id)))
    assert learner.preferences_json == before
    assert not s.scalar(select(PracticeSession))


def test_malformed_page_and_id_never_start_a_lesson(db_session, learner):
    s = db_session
    for value in ("0", "-1", "9" * 50, "x", "4"):
        page = handlers.handle_lessons(s, learner, "--page " + value)
        assert "talk:lessons" in _actions(page)
        assert not handlers.handle_lesson_callback(
            s, learner, "page", value
        ).lesson_started
    for value in ("0", "-1", "9" * 50, "x"):
        assert not handlers.handle_lesson(s, learner, f"start {value}").lesson_started
        assert not handlers.handle_lesson_callback(
            s, learner, "start", value
        ).lesson_started
    assert not s.scalar(select(PracticeSession))


def test_details_offer_dot_for_active_personal_nonadaptive_plans_only(
    db_session, learner
):
    s = db_session
    peer = User(telegram_user_id=2)
    s.add(peer)
    s.flush()
    plan = LessonPlan(user_id=learner.id, title="Negotiation")
    hidden = "UNSEEN_TRANSFER_ANSWER"
    adaptive = LessonPlan(
        user_id=learner.id,
        title=hidden,
        topic=hidden,
        goal=hidden,
        language_focus_json=[hidden],
        format="adaptive_questions",
    )
    others = [
        adaptive,
        LessonPlan(user_id=learner.id, title="Draft", status="draft"),
        LessonPlan(user_id=learner.id, title="Bad link"),
        LessonPlan(user_id=learner.id, title=hidden, status="archived"),
        LessonPlan(user_id=learner.id, title=hidden, is_template=True),
        LessonPlan(user_id=peer.id, title=hidden),
        LessonPlan(user_id=learner.id, title="Empty"),
    ]
    s.add_all([plan, *others])
    s.flush()
    phrase = create_learning_item(s, learner, type_="chunk", text="name a deadline")
    s.add(LessonPlanItem(lesson_plan_id=plan.id, learning_item_id=phrase.id))
    for target, owner in ((adaptive, learner), (others[2], peer)):
        item = create_learning_item(s, owner, type_="chunk", text=hidden)
        s.add(LessonPlanItem(lesson_plan_id=target.id, learning_item_id=item.id))
    s.flush()
    assert hidden not in handlers.handle_lessons(s, learner).text
    for target in [plan, *others]:
        key = str(target.id)
        for reply in (
            handlers.handle_lesson(s, learner, key),
            handlers.handle_lesson_callback(s, learner, "details", key),
        ):
            assert hidden not in reply.text
            assert not reply.lesson_started
            if target == plan:
                assert _actions(reply)[f"talk:read:{key}"] == "К звонку с Dot"
            else:
                assert not any(b.startswith("talk:read:") for b in _actions(reply))
    for target in (adaptive, others[2], others[-2]):
        start = handlers.handle_lesson_callback(s, learner, "start", str(target.id))
        assert not start.lesson_started and hidden not in start.text
    assert not s.scalar(select(PracticeSession))


@pytest.mark.asyncio
async def test_dot_reading_callbacks_require_a_private_chat(
    db_session, settings, monkeypatch
):
    bot = await _bot(db_session, settings, monkeypatch)
    for data in (b"talk:lessons", b"talk:read:1"):
        callback = _Event(data=data, chat_id=_FORUM)
        await bot.on_callback(callback)
        assert "личном" in callback.answers[-1]
        assert not callback.edits and not bot.sent


@pytest.mark.asyncio
async def test_only_a_successful_lesson_start_releases_simple_writing(
    db_session, settings, monkeypatch, learner
):
    set_learning_mode(db_session, learner, "simple")
    key = talk_lesson.approve_lesson(db_session, learner).id
    bot = await _bot(db_session, settings, monkeypatch)
    cancellations = []
    cancel = app._cancel_simple_answering

    def observe(session, user):
        run = get_in_progress_session(session, user)
        cancellations.append(run.id if run else None)
        cancel(session, user)

    monkeypatch.setattr(app, "_cancel_simple_answering", observe)
    for command in (
        "/lessons",
        f"/lesson {key}",
        "/lesson start 0",
        "/lesson topic bad-id",
    ):
        await bot.on_command(_Event(command))
    for action in (
        "lessons:list",
        "lesson:page:2",
        f"lesson:details:{key}",
        "lesson:start:0",
    ):
        await bot.on_callback(_Event(data=action.encode()))
    assert not cancellations

    await bot.on_command(_Event(f"/lesson start {key}"))
    await bot.on_callback(_Event(data=f"lesson:start:{key}".encode()))
    run = db_session.scalars(select(PracticeSession)).one()
    assert cancellations == [run.id, run.id]


def test_same_lesson_command_and_button_resume_after_restart_without_recomposition(
    db_session, learner
):
    s = db_session
    plan = talk_lesson.approve_lesson(s, learner)
    key = str(plan.id)
    first = handlers.handle_lesson(s, learner, "start " + key)
    assert first.lesson_started and "Step 1/" in first.text
    run = get_in_progress_session(s, learner)
    original = deepcopy(run.exercises)
    attempt = record_attempt(s, run, 0, original[0], "pass", {"status": "skipped"})
    plan.title = "Updated after the writing session started"
    s.commit()
    s.expire_all()
    for reply in (
        handlers.handle_lesson_callback(s, learner, "start", key),
        handlers.handle_lesson(s, learner, "start " + key),
    ):
        assert reply.lesson_started and "Step 2/" in reply.text
        assert reply.buttons
    assert s.scalars(select(PracticeSession)).one() == run
    assert run.status == "in_progress" and run.exercises == original
    assert s.scalars(select(PracticeAttempt)).one() == attempt


@pytest.mark.parametrize(
    "prior", ["different", "empty", "completed", "yesterday", "other_mode"]
)
def test_start_replaces_only_a_different_or_unusable_run(db_session, learner, prior):
    s = db_session
    plan = talk_lesson.approve_lesson(s, learner)
    day = local_date(learner)
    previous = PracticeSession(
        user_id=learner.id,
        target_date_local=day - timedelta(days=1) if prior == "yesterday" else day,
        status="completed" if prior == "completed" else "in_progress",
        exercises=[]
        if prior == "empty"
        else [
            {
                "mode": "mixed" if prior == "other_mode" else "lesson",
                "lesson_plan_id": plan.id + 1 if prior == "different" else plan.id,
            }
        ],
    )
    s.add(previous)
    s.flush()
    reply = handlers.handle_lesson_callback(s, learner, "start", str(plan.id))
    assert reply.lesson_started and "Step 1/" in reply.text
    current = get_in_progress_session(s, learner)
    assert current != previous and current.exercises[0]["lesson_plan_id"] == plan.id
    assert previous.status == {
        "completed": "completed",
        "yesterday": "in_progress",
    }.get(prior, "superseded")
