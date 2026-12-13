"""Synthetic speaking programme carried by the private practice report."""

from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from fluentloop import talk_memory, talk_service
from fluentloop.catalog_export import build_public_catalog
from fluentloop.db.models import (
    LearningItem,
    PracticeAttempt,
    TalkObservation,
    TalkReport,
    User,
)
from fluentloop.talk_import import parse_import
from fluentloop.talk_programme import Programme, set_programme
from fluentloop.workplace_roadmap import default_plan, get_plan, save_plan

_NOW = datetime(2026, 12, 12, 8, tzinfo=UTC)
_LATER = _NOW + timedelta(hours=1)
_BINDING = "test-connection"
_TASK = {"scenario": "interview", "skill": "tell_story", "grammar": "past_simple"}
_PLAN = {
    "role": "engineer",
    "goals": ["it", "interviews", "meetings"],
    "starting_level": "B1/B2",
    "level_source": "provided",
    "grammar_level": "B1+",
    "vocabulary_level": "B2",
    "target_level": "B2+",
    "last_session": {**_TASK, "outcome": "assisted"},
    "next_sessions": [
        {"scenario": "incident", "skill": "tell_story", "grammar": "past_continuous"},
        {"scenario": "standup", "skill": "summarise", "grammar": "present_perfect"},
        {"scenario": "technical_design", "skill": "compare", "grammar": "modals"},
    ],
}
_START = {k: v for k, v in _PLAN.items() if k != "last_session"}


@pytest.fixture
def learner(db_session):
    user = User(telegram_user_id=123456789)
    db_session.add(user)
    db_session.flush()
    return user


def _context(session, user, now=_NOW):
    return talk_service.get_practice_context(session, user, _BINDING, now=now)


def _report(session, user, now=_NOW):
    return {
        "session_ref": _context(session, user, now)["session_ref"],
        "ended_at": now.isoformat(),
        "topic": "a team decision",
        "success": "Explained one trade-off with a hint.",
        "programme": deepcopy(_PLAN),
    }


def _write(session, user, data, now=_NOW, auto=True):
    return talk_service.record_practice_session(
        session, user, _BINDING, data, now=now, auto_log=auto
    )


@pytest.mark.parametrize(
    ("outcome", "cue"), [("unaided", "+1"), ("assisted", "without the earlier hint")]
)
def test_brief_uses_only_the_eligible_next_task(db_session, learner, outcome, cue):
    data = _report(db_session, learner)
    plan = data["programme"]
    plan["last_session"].update(challenge="core", outcome=outcome)
    plan["next_sessions"][0] = _TASK
    _write(db_session, learner, data)
    brief = _context(db_session, learner, _LATER)["lesson_brief"]
    assert brief["target"] == _TASK and cue in brief["challenge"]
    assert data["topic"] not in str(brief) and data["success"] not in str(brief)
    assert cue in talk_service.brief_text(db_session, learner, now=_LATER)
    set_programme(db_session, learner, None, now=_LATER)
    cleared = _context(db_session, learner, _LATER)["lesson_brief"]
    assert cleared["target"] is None and cue not in cleared["challenge"]


def test_private_starting_plan_before_practice(db_session, learner):
    s = db_session
    other = User(telegram_user_id=1)
    s.add(other)
    study = save_plan(s, learner, default_plan())
    old_level = learner.level
    catalog = build_public_catalog(s)
    before = talk_service.get_practice_review(s, learner, now=_NOW)
    stale = _report(s, learner)
    set_programme(s, learner, _START, now=_NOW, expected=0)
    ctx = _context(s, learner)
    assert ctx["programme"] == _START and ctx["level_goal"] == _START["target_level"]
    assert ctx["memory_version"] == 1
    assert "after_report_id" not in json.dumps(ctx)
    assert _context(s, other)["programme"] is None
    assert _context(s, learner, _NOW - timedelta(seconds=1))["programme"] is None
    with pytest.raises(ValueError):
        _write(s, learner, stale)
    assert s.scalar(select(TalkReport)) is None
    assert s.scalar(select(TalkObservation)) is None
    assert talk_service.get_practice_review(s, learner, now=_NOW) == before
    assert learner.level == old_level and get_plan(learner) == study
    assert build_public_catalog(s) == catalog
    with pytest.raises(ValueError):
        set_programme(s, learner, None, now=_LATER, expected=0)
    assert _context(s, learner, _LATER)["programme"] == _START
    assert talk_memory.revision(s, learner) == 1


def test_start_and_reset_leave_receipts_and_prior_drafts_intact(db_session, learner):
    s = db_session
    old = _report(s, learner)
    old_receipt = _write(s, learner, old)
    pending = {**_report(s, learner), "topic": "a second decision"}
    pending_receipt = _write(s, learner, pending, auto=False)
    rows = s.scalars(select(TalkReport).order_by(TalkReport.id)).all()
    before = deepcopy([(r.payload, r.digest, r.status, r.receipt) for r in rows])
    start = Programme.model_validate({**_START, "goals": ["leadership"]})
    set_programme(s, learner, start, now=_NOW)
    assert [(r.payload, r.digest, r.status, r.receipt) for r in rows] == before
    assert _write(s, learner, old) == old_receipt
    assert _write(s, learner, pending) == pending_receipt
    talk_service.accept_report(s, learner, rows[1].id, 3)
    assert _context(s, learner)["programme"]["goals"] == ["leadership"]
    fresh = {**_report(s, learner, _LATER), "topic": "new practice"}
    receipt = _write(s, learner, fresh, _LATER)
    assert _context(s, learner, _LATER)["programme"] == _PLAN
    reset_at = _LATER + timedelta(minutes=5)
    set_programme(s, learner, None, now=reset_at, expected=5)
    assert _context(s, learner, reset_at)["programme"] is None
    assert set(learner.preferences_json["talk_programme"]) == {
        "set_at",
        "after_report_id",
    }
    assert _write(s, learner, fresh, reset_at) == receipt
    backdated = {**old, "topic": "delayed import"}
    imported = talk_service.import_report(
        s, learner, json.dumps(backdated), now=reset_at
    )
    talk_service.accept_report(s, learner, imported.id, 7)
    assert _context(s, learner, reset_at)["programme"] is None
    _write(s, learner, _report(s, learner, reset_at), reset_at)
    assert _context(s, learner, reset_at)["programme"] == _PLAN


@pytest.mark.parametrize("plan", [_PLAN, {**_START, "personal": "private text"}])
def test_invalid_start_is_atomic(db_session, learner, plan):
    with pytest.raises(ValueError):
        set_programme(db_session, learner, plan, now=_NOW)
    assert talk_memory.revision(db_session, learner) == 0
    assert "talk_programme" not in learner.preferences_json
    assert _context(db_session, learner)["programme"] is None


def test_programme_is_private_optional_and_never_graded(db_session, learner):
    s = db_session
    other = User(telegram_user_id=1)
    s.add(other)
    save_plan(s, learner, default_plan())
    s.flush()
    old_level, old_settings = learner.level, deepcopy(learner.preferences_json)
    assert _context(s, learner)["programme"] is None
    data = _report(s, learner)
    first = _write(s, learner, data, auto=False)
    assert first["status"] == "pending"
    assert _context(s, learner)["programme"] is None
    row = s.scalars(select(TalkReport)).one()
    assert row.payload["programme"] == _PLAN
    talk_service.accept_report(s, learner, row.id, 1)
    assert _context(s, learner)["programme"] == _PLAN
    assert _context(s, learner)["level_goal"] == _PLAN["target_level"]
    assert _context(s, other)["programme"] is None
    assert _context(s, learner, _NOW - timedelta(seconds=1))["programme"] is None
    assert _write(s, learner, data)["receipt"] == first["receipt"]
    data["programme"]["last_session"]["outcome"] = "unaided"
    with pytest.raises(ValueError, match="Conflicting"):
        _write(s, learner, data)
    assert _context(s, learner)["programme"]["last_session"]["outcome"] == "assisted"
    assert talk_service.get_practice_review(s, learner, now=_LATER)["attempted"] == 0
    s.refresh(learner)
    assert (learner.level, learner.preferences_json) == (old_level, old_settings)
    assert s.scalar(select(PracticeAttempt)) is None
    assert s.scalar(select(LearningItem)) is None


def test_replace_then_dispute_and_forget_programme(db_session, learner):
    s = db_session
    manual = json.dumps(
        {"topic": "teamwork", "next_goal": "Retell", "programme": _PLAN}
    )
    first = talk_service.import_report(s, learner, manual, now=_NOW)
    talk_service.accept_report(s, learner, first.id, 1)
    plain = talk_service.import_report(
        s, learner, "Topic: City\nChunks: go up", now=_LATER
    )
    talk_service.accept_report(s, learner, plain.id, 3)
    assert "programme" not in plain.payload
    assert _context(s, learner, _LATER)["programme"] == _PLAN

    update = _report(s, learner, _LATER)
    update["programme"]["goals"] = ["negotiations"]
    update["corrections"] = [
        {"turn": "a", "heard": "discuss about it", "better": "discuss it"}
    ]
    _write(s, learner, update, _LATER, auto=False)
    assert _context(s, learner, _LATER)["programme"] == _PLAN
    obs = s.scalars(select(TalkObservation)).one()
    talk_service.accept_report(s, learner, obs.report_id, 5)
    assert _context(s, learner, _LATER)["programme"] == update["programme"]
    talk_memory.change_observation(s, learner, obs.id, "dispute", 6)
    assert _context(s, learner, _LATER)["programme"] == _PLAN
    talk_memory.forget_report(s, learner, first.id, 7)
    assert first.payload == {}
    assert _context(s, learner, _LATER)["programme"] is None


def test_no_placement_and_no_inferred_levels(db_session, learner):
    data = _report(db_session, learner)
    plan = data["programme"]
    for key in ("last_session", "grammar_level", "vocabulary_level"):
        del plan[key]
    plan.update(
        role="unknown",
        starting_level="unknown",
        level_source="unknown",
        target_level="unknown",
    )
    _write(db_session, learner, data)
    assert _context(db_session, learner)["programme"] == plan
    assert _context(db_session, learner)["level_goal"] == learner.level
    plan.update(grammar_level="A2", level_source="provided")
    assert Programme.model_validate(plan).starting_level == "unknown"


@pytest.mark.parametrize(
    "changes",
    [
        {"role": "private name"},
        {"company": "private name"},
        {"goals": []},
        {"goals": ["general", "general"]},
        {"goals": ["it", "leadership", "meetings", "interviews"]},
        {"goals": ["arbitrary instruction"]},
        {"level_source": "unknown"},
        {"level_source": "assessed"},
        {"grammar_level": "unbounded"},
        {"vocabulary_level": 5},
        {"next_sessions": [_TASK] * 2},
        {"next_sessions": [_TASK] * 4},
        {"next_sessions": [_TASK, _TASK, {**_TASK, "text": "private note"}]},
        {"next_sessions": [_TASK, _TASK, {**_TASK, "grammar": "anything"}]},
        {"last_session": {**_TASK, "outcome": "mastered"}},
        {"last_session": {**_TASK, "outcome": "echo", "challenge": "advanced"}},
    ],
)
def test_reject_unsafe_programme_before_writing(db_session, learner, changes):
    data = _report(db_session, learner)
    data["programme"].update(changes)
    with pytest.raises(ValueError, match="Invalid conversation report"):
        _write(db_session, learner, data)
    with pytest.raises(ValueError, match="Проверьте итог"):
        parse_import(json.dumps(data), _NOW)
    assert talk_memory.revision(db_session, learner) == 0
    assert db_session.scalar(select(TalkReport)) is None


def test_programme_needs_practice_and_is_revalidated_on_read(db_session, learner):
    data = _report(db_session, learner)
    del data["success"]
    with pytest.raises(ValueError, match="Invalid conversation report"):
        _write(db_session, learner, data)
    data["next_goal"] = "Try another example."
    _write(db_session, learner, data)
    row = db_session.scalars(select(TalkReport)).one()
    row.payload = {**row.payload, "programme": {**_PLAN, "private": "do not share"}}
    db_session.flush()
    assert _context(db_session, learner)["programme"] is None


def test_legacy_replay_preserves_original_digest_and_manual_reference(
    db_session, learner
):
    data = _report(db_session, learner)
    del data["programme"]
    original = {
        "ended_at": data["ended_at"],
        "topic": data["topic"],
        "success": data["success"],
        "next_goal": None,
        "chunks": [],
        "corrections": [],
        "checks": [],
        "shadowing": None,
        "revisit": [],
    }

    def digest():
        return hashlib.sha256(json.dumps(original, sort_keys=True).encode()).hexdigest()

    first = _write(db_session, learner, data)
    row = db_session.scalars(select(TalkReport)).one()
    assert row.digest == digest() and "programme" not in row.payload
    assert _write(db_session, learner, {**data, "programme": None}) == first
    original.pop("ended_at")
    original["topic"] = "an old manual recap"
    manual = talk_service.import_report(
        db_session, learner, json.dumps(original), now=_NOW
    )
    assert manual.session_ref == f"manual_{manual.local_day}_{digest()}"
