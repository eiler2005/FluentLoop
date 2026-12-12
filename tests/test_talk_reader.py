"""A learner can read, rehearse and hand off without starting a text session."""

import pytest
from sqlalchemy import select
from test_talk_telegram import _buttons, _find, _tap

from fluentloop import talk_lesson, talk_preparation
from fluentloop.bot import talk
from fluentloop.db.models import (
    LearningItem,
    LessonPlan,
    PracticeSession,
    TalkConnection,
    TalkReport,
    User,
    utc_now,
)


@pytest.fixture
def learner(db_session, monkeypatch):
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "1")
    user = User(telegram_user_id=123456789)
    db_session.add(user)
    db_session.flush()
    return user


def _link(db, user):
    connection = TalkConnection(user_id=user.id, subject="unit-learner", mode="auto")
    db.add(connection)
    db.flush()
    return connection


@pytest.mark.parametrize("key", talk_preparation.CARDS)
def test_read_through_and_try_before_revealing(db_session, learner, key):
    db = db_session
    menu = talk.handle_talk(db, learner)
    index = _tap(db, learner, menu, "lessons")
    assert index.text == talk.handle_talk(db, learner, "lessons").text
    assert "lessons:list" in _buttons(index)
    card = talk_preparation.CARDS[key]
    assert card["title"] in index.text
    book = _tap(db, learner, index, "book:" + key)
    assert card["title"] in book.text
    assert not any(b.startswith("talk:choose") for b in _buttons(book))
    language = _tap(db, learner, book, "language")
    brief = talk_preparation.public_brief(key)
    assert brief["grammar"] in language.text
    for chunk in card["chunks"]:
        assert chunk["ru"] in language.text and chunk["example"] in language.text
    models = _tap(db, learner, language, "models")
    prompt = _tap(db, learner, book, "copy")
    assert "English time" in prompt.text and "Wait for my call" in prompt.text
    assert all(phrase in prompt.text for phrase in brief["phrases"])
    for reply in (language, book, models, prompt):
        assert len(reply.text) < 4000 and reply.edit_message and not reply.force_reply
        _buttons(reply)
    turns = talk_lesson.rounds() if key == talk_lesson.LESSON_KEY else card["rounds"]
    previous = book
    for i, turn in enumerate(turns):
        q = _tap(db, learner, previous, f"try:{key}:{i}")
        assert turn["question"] in q.text and turn["answer"] not in q.text
        assert turn["hint"] not in q.text
        hint = _tap(db, learner, q, "hint")
        assert turn["hint"] in hint.text and turn["answer"] not in hint.text
        previous = _tap(db, learner, hint, "answer")
        assert turn["answer"] in previous.text and turn["why"] in previous.text
        assert turn["answer"] in models.text
        assert _tap(db, learner, previous, "try").text == q.text
    assert _tap(db, learner, previous, "book").text == book.text
    for model in (LessonPlan, LearningItem, PracticeSession, TalkReport):
        assert db.scalar(select(model.id)) is None


def test_select_replace_cancel_and_guard_against_old_buttons(db_session, learner):
    db = db_session
    connection = _link(db, learner)
    book = talk.handle_talk(db, learner, "read")
    choose = _find(book, "choose")
    assert "talk_preparation" not in learner.preferences_json
    assert "Wait for my call" not in talk.handle_talk(db, learner, choose[5:]).text
    chosen = _tap(db, learner, book, "choose")
    assert "English time. Use my prepared lesson" in chosen.text
    assert "24" in chosen.text and "/talk report" in chosen.text
    assert "A release decision" in talk.handle_talk(db, learner, "brief").text
    active = _tap(db, learner, chosen, "book")
    assert _tap(db, learner, active, "chosen").text == chosen.text
    index = _tap(db, learner, chosen, "lessons")
    assert "выбран для Dot" in index.text
    other = _tap(db, learner, index, "book:pilot-v1")
    next_selection = _tap(db, learner, other, "choose")
    _tap(db, learner, chosen, "unpick")
    assert talk_preparation.selected(db, learner, utc_now()) == "pilot-v1"
    cleared = _tap(db, learner, next_selection, "unpick")
    assert "выбран для Dot" not in cleared.text
    assert talk_preparation.selected(db, learner, utc_now()) is None
    connection.binding = "different-grant"
    db.flush()
    assert "изменились" in talk.handle_callback(db, learner, choose).text
    assert talk_preparation.selected(db, learner, utc_now()) is None


def test_private_plan_opens_from_callback_and_command(db_session, learner):
    plan = talk_lesson.approve_lesson(db_session, learner)
    card = talk.handle_callback(db_session, learner, f"talk:read:{plan.id}")
    assert card.text == talk.handle_talk(db_session, learner, f"read {plan.id}").text
    assert "talk:book:ai-habits-v1" in _buttons(card)
    assert talk_lesson.read_text() == _tap(db_session, learner, card, "book").text


@pytest.mark.parametrize(
    "data",
    [
        "try:brief-v1:-1",
        "answer:pilot-v1:3",
        "hint:nope:0",
        "copy:unknown",
        "book:private",
        "choose:ai-habits-v1:invalid",
        "read:1:-1",
        "unpick:brief-v1:x",
    ],
)
def test_bad_callbacks_are_inert(db_session, learner, data):
    _link(db_session, learner)
    reply = talk.handle_callback(db_session, learner, "talk:" + data)
    assert reply.edit_message and not reply.force_reply
    assert talk_preparation.selected(db_session, learner, utc_now()) is None
    assert db_session.scalar(select(LessonPlan.id)) is None
