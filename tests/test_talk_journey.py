"""EPIC-31. A fictional kayaking lesson imported before the tutor connects."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from fluentloop import talk_memory, talk_service
from fluentloop.bot import talk
from fluentloop.db.models import (
    LearningItem,
    MistakeEvent,
    MistakePattern,
    PracticeAttempt,
    TalkObservation,
    TalkPattern,
    TalkReport,
    User,
    VocabDelivery,
)
from fluentloop.db.session import make_engine, make_session_factory

# Two calls on different Moscow calendar days, still the same UTC date.
_DAY_ONE = datetime(2026, 3, 10, 20, 45, tzinfo=UTC)
_DAY_TWO = _DAY_ONE + timedelta(minutes=45)
_BINDING = "synthetic-pairing"
_GOAL = "Explain how weather affects a choice without being given the verb."
_TARGET = "It depends on the wind."
_EXAMPLES = (
    ("The lake is calm.", "Озеро спокойное.", "calm"),
    ("We rented a kayak.", "Мы взяли каяк напрокат.", "rented"),
    ("Stay close to the shore.", "Держись ближе к берегу.", "shore"),
    ("Can we swap seats?", "Поменяемся местами?", "swap"),
    ("Let's take a break.", "Давай передохнём.", "break"),
    (_TARGET, "Это зависит от ветра.", "wind"),
)


def _lesson():
    chunks = [
        {"text": text, "ru": gloss, "stress": stress}
        for text, gloss, stress in _EXAMPLES
    ]
    chunks[-1].update(speaker="learner", help="supplied", result="used")
    return {
        "source": "dot",
        "ended_at": _DAY_ONE.isoformat(),
        "topic": "Kayaking",
        "success": "Described the conditions on the lake.",
        "chunks": chunks,
        "corrections": [
            {
                "turn": "a",
                "kind": "register",
                "certainty": "style",
                "heard": "Shall we rest?",
                "better": "Let's take a break.",
            },
            {
                "turn": "b",
                "kind": "grammar",
                "heard": "We rent a kayak yesterday.",
                "better": "We rented a kayak yesterday.",
                "key": "past.specific",
            },
            {
                "turn": "c",
                "kind": "preposition",
                "heard": "It depends of the wind.",
                "better": _TARGET,
                "key": "depend.on",
            },
        ],
        "revisit": [_TARGET],
        "next_goal": _GOAL,
    }


def _tap(session, learner, message, action):
    (button,) = [
        button
        for row in message.buttons
        for button in row
        if button.data.split(":")[:2] == ["talk", action]
    ]
    return talk.handle_callback(session, learner, button.data)


def _brief(session, learner):
    return talk_service.get_practice_context(session, learner, _BINDING, now=_DAY_TWO)


@pytest.fixture
def first_lesson(tmp_path, monkeypatch):
    """Import the six chunks and approve the report, leaving all examples unverified."""
    url = f"sqlite:///{tmp_path}/journey.sqlite"
    monkeypatch.setattr(talk_service, "utc_now", lambda: _DAY_ONE)
    engine = make_engine(url)
    with make_session_factory(engine).begin() as session:
        learner = User(telegram_user_id=123456789, timezone="Europe/Moscow")
        session.add(learner)
        session.flush()
        assert talk.handle_talk(session, learner, "import").force_reply
        talk.bind_prompt(session, learner, 42)
        draft = talk.handle_reply(session, learner, json.dumps(_lesson()), 42)
        assert _brief(session, learner)["last_chunks"] == []
        preview = _tap(session, learner, draft, "accept")
        assert "стиль" in preview.text
        assert [
            b.text
            for row in preview.buttons
            for b in row
            if b.data.startswith("talk:verify:")
        ] == ["Подтвердить 2", "Подтвердить 3"]
    engine.dispose()
    monkeypatch.setattr(talk_service, "utc_now", lambda: _DAY_TWO)
    # Reconnect from a new engine with no retained Telegram or tutor state.
    with make_session_factory(make_engine(url, create=False)).begin() as session:
        learner = session.scalars(select(User)).one()
        yield session, learner, preview


def test_manual_recap_to_connected_assisted_follow_up(first_lesson):
    session, learner, preview = first_lesson
    row = session.scalars(select(TalkReport)).one()
    assert (row.source, row.status) == ("manual", "recorded")
    assert [(c["text"], c["ru"], c["stress"]) for c in row.payload["chunks"]] == list(
        _EXAMPLES
    )
    observations = list(session.scalars(select(TalkObservation)))
    assert len(observations) == 3 and all(o.status == "reported" for o in observations)

    context = _brief(session, learner)
    assert context["local_day"] == "2026-03-11" and context["next_goal"] == _GOAL
    assert context["focus"] == [] and len(context["last_chunks"]) == 3
    assert context["last_chunks"][0] == {"text": _TARGET, "help": "supplied"}
    assert all(o.heard not in json.dumps(context) for o in observations)

    # Prepare a deletion before the tutor writes, then try the stale button.
    confirm = _tap(session, learner, preview, "forget")
    report = {
        "source": "dot",
        "ended_at": _DAY_TWO.isoformat(),
        "session_ref": context["session_ref"],
        "topic": "Kite festival",
        "chunks": [_lesson()["chunks"][-1]],
        "checks": [{"key": "depend.on", "help": "supplied", "result": "used"}],
    }
    receipt = talk_service.record_practice_session(
        session, learner, _BINDING, report, auto_log=True
    )
    assert receipt["status"] == "recorded"
    assert receipt == talk_service.record_practice_session(
        session, learner, _BINDING, report, auto_log=True
    )
    with pytest.raises(ValueError, match="уже передавался"):
        talk_service.import_report(
            session, learner, "Тема: Kite festival\nФразы: " + _TARGET
        )
    _tap(session, learner, confirm, "erase")
    assert row.status == "recorded"
    summary = talk_service.get_practice_review(session, learner)
    assert summary["sources"] == {"manual": 1, "dot": 1}
    assert summary["attempted"] == summary["checks"]["assisted"] == 1
    assert summary["checks"]["unaided"] == 0
    assert _TARGET not in [c["text"] for c in _brief(session, learner)["last_chunks"]]
    for model in (
        TalkPattern,
        LearningItem,
        PracticeAttempt,
        VocabDelivery,
        MistakeEvent,
        MistakePattern,
    ):
        assert session.scalar(select(model)) is None


def test_verified_correction_keeps_recorded_help_on_matching_chunk(first_lesson):
    session, learner, preview = first_lesson
    verify = next(
        button
        for row in preview.buttons
        for button in row
        if button.text == "Подтвердить 3"
    )
    talk.handle_callback(session, learner, verify.data)
    target = session.scalars(
        select(TalkObservation).where(TalkObservation.key == "depend.on")
    ).one()
    assert target.status == "verified"
    warmup = _brief(session, learner)["last_chunks"]
    assert warmup[0] == {"text": _TARGET, "help": "supplied"}
    assert sum(chunk["text"] == _TARGET for chunk in warmup) == 1


def test_erasure_blocks_copied_lesson_and_prepared_call(first_lesson):
    session, learner, preview = first_lesson
    old_ref = _brief(session, learner)["session_ref"]
    confirm = _tap(session, learner, preview, "forget")
    _tap(session, learner, confirm, "erase")
    version = talk_memory.revision(session, learner)
    with pytest.raises(ValueError, match="уже передавался"):
        talk_service.import_report(session, learner, json.dumps(_lesson()))
    with pytest.raises(ValueError):
        talk_service.record_practice_session(
            session,
            learner,
            _BINDING,
            {
                "session_ref": old_ref,
                "source": "dot",
                "ended_at": _DAY_TWO.isoformat(),
                "topic": "Kite festival",
                "next_goal": _GOAL,
            },
            auto_log=True,
        )
    assert talk_memory.revision(session, learner) == version
    assert session.scalars(select(TalkReport)).one().payload == {}
    assert session.scalar(select(TalkObservation)) is None
    context = _brief(session, learner)
    assert context["last_chunks"] == [] and context["next_goal"] is None
    assert talk_service.get_practice_review(session, learner)["reports"] == 0
