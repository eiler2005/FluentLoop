"""Private conversation comparisons use distinct local days and matched tasks."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from test_talk_programme import _context, _report, _write

from fluentloop import talk_memory, talk_service
from fluentloop.db.models import TalkObservation, TalkReport, User
from fluentloop.talk_programme import set_programme

NOW = datetime(2026, 12, 12, 21, 15, tzinfo=UTC)  # 00:15 on 13 December in Moscow.


@pytest.fixture
def learner(db_session):
    user = User(telegram_user_id=123456789, timezone="Europe/Moscow")
    db_session.add(user)
    db_session.flush()
    return user


def _record(session, user, when, **task):
    data = _report(session, user, when)
    data["programme"]["last_session"].update({"challenge": "core", **task})
    _write(session, user, data, when)


def _progress(session, user, days=7):
    return talk_service.get_practice_review(session, user, days, now=NOW)["progress"]


def test_last_real_attempt_per_local_day_and_inclusive_window(db_session, learner):
    s = db_session
    _record(s, learner, NOW - timedelta(days=30))
    _record(s, learner, NOW - timedelta(days=29))
    _record(s, learner, NOW - timedelta(days=7))
    _record(s, learner, NOW - timedelta(days=6, minutes=15))
    _record(s, learner, NOW - timedelta(minutes=16), outcome="needs_help")
    _record(s, learner, NOW - timedelta(minutes=5), outcome="unaided")
    _record(s, learner, NOW - timedelta(minutes=10), outcome="echo")
    _record(s, learner, NOW - timedelta(minutes=1), outcome="skipped")
    _record(s, learner, NOW, outcome="unknown")
    _record(s, learner, NOW + timedelta(minutes=1), outcome="assisted")
    week = _progress(s, learner)
    assert week["challenges"] == {"core": 6, "support": 0, "stretch": 0, "unknown": 0}
    assert week["comparisons"] == [
        {
            "skill": "tell_story",
            "grammar": "past_simple",
            "challenge": "core",
            "days": 3,
            "previous": {"day": "2026-12-12", "outcome": "needs_help"},
            "latest": {"day": "2026-12-13", "outcome": "unaided"},
        }
    ]
    assert _progress(s, learner, 30)["comparisons"][0]["days"] == 5


def test_comparisons_require_matching_demand_skill_and_grammar(db_session, learner):
    s = db_session
    tasks = [
        {"challenge": "support"},
        {"challenge": "stretch"},
        {"grammar": "past_continuous"},
        {"skill": "compare"},
    ]
    for i, task in enumerate(tasks):
        _record(s, learner, NOW - timedelta(days=5, minutes=i), **task)
    assert not _progress(s, learner)["comparisons"]
    for i, task in enumerate(tasks):
        when = NOW - timedelta(days=i)
        _record(s, learner, when, scenario="discussion", outcome="unaided", **task)
    progress = _progress(s, learner)
    assert progress["challenges"] == {
        "support": 2,
        "core": 4,
        "stretch": 2,
        "unknown": 0,
    }
    pairs = progress["comparisons"]
    assert [(p["challenge"], p["grammar"], p["days"]) for p in pairs] == [
        ("support", "past_simple", 2),
        ("stretch", "past_simple", 2),
        ("core", "past_continuous", 2),
    ]


def test_missing_or_invalid_evidence_never_supplies_a_comparison(db_session, learner):
    s = db_session
    assert _progress(s, learner)["challenges"]["unknown"] == 0
    legacy = _report(s, learner, NOW)
    legacy["programme"]["last_session"].pop("challenge", None)
    _write(s, learner, legacy, NOW)
    plain = _report(s, learner, NOW)
    del plain["programme"]
    _write(s, learner, plain, NOW)
    before = NOW - timedelta(days=1)
    _record(s, learner, before)
    row = s.scalar(select(TalkReport).where(TalkReport.ended_at == before))
    plan = row.payload["programme"]
    bad = {**plan["last_session"], "skill": "PRIVATE TEXT"}
    row.payload = {**row.payload, "programme": {**plan, "last_session": bad}}
    s.flush()
    progress = _progress(s, learner)
    assert progress["challenges"]["unknown"] == 3
    assert not progress["comparisons"]
    assert "PRIVATE TEXT" not in json.dumps(progress)


def test_review_only_history_survives_reset_and_tracks_disputes(db_session, learner):
    s = db_session
    other = User(telegram_user_id=1)
    s.add(other)
    s.flush()
    _record(s, other, NOW, challenge="stretch")
    _record(s, learner, NOW - timedelta(days=1))
    today = _report(s, learner, NOW)
    today["programme"]["last_session"].update(challenge="core", outcome="unaided")
    today["corrections"] = [
        {"turn": "a", "heard": "discuss about it", "better": "discuss it"}
    ]
    _write(s, learner, today, NOW, auto=False)
    assert _progress(s, learner)["challenges"] == {
        "support": 0,
        "core": 1,
        "stretch": 0,
        "unknown": 0,
    }
    obs = s.scalars(select(TalkObservation)).one()
    talk_service.accept_report(s, learner, obs.report_id, 2)
    set_programme(s, learner, None, now=NOW)
    context = _context(s, learner, NOW)
    assert context["programme"] is None and "progress" not in context
    review = talk_service.get_practice_review(s, learner, now=NOW)
    assert review["external_only"] and review["attempted"] == 0
    assert len(review["progress"]["comparisons"]) == 1
    assert "discuss" not in json.dumps(review)
    talk_memory.change_observation(s, learner, obs.id, "dispute", 4)
    assert _progress(s, learner)["challenges"]["core"] == 1
    assert not _progress(s, learner)["comparisons"]
    first = s.scalar(select(TalkReport).where(TalkReport.ended_at < NOW))
    talk_memory.forget_report(s, learner, first.id, 5)
    assert sum(_progress(s, learner)["challenges"].values()) == 0
