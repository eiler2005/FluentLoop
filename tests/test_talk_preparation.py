"""Backend contract for the optional, single-call public reading brief."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from fluentloop import talk_auth as auth
from fluentloop import talk_memory, talk_preparation, talk_service
from fluentloop.db.models import (
    LearningItem,
    LessonPlan,
    PracticeSession,
    SourceMaterial,
    TalkReport,
    User,
)

NOW = datetime(2026, 12, 12, 20, 45, tzinfo=UTC)
RELEASE = "ai-habits-v1"
PREFS = {"talk_report_after_id": 7, "other": {"note": "Private notebook"}}


@pytest.fixture
def owner(db_session, monkeypatch):
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "true")
    user = User(telegram_user_id=123456789, preferences_json=PREFS.copy())
    db_session.add(user)
    db_session.flush()
    return user


def _pair(s, user, mode="auto"):
    code = auth.begin_pairing(s, user)
    auth.claim_pairing(
        s, code, f"test-learner-{user.id}", list(auth.SCOPES), user.telegram_user_id
    )
    guard = auth.guard(auth.get_connection(s, user))
    return auth.confirm_pairing(s, user, guard, mode)


def _context(s, user, now=NOW):
    row = auth.get_connection(s, user)
    return talk_service.get_practice_context(s, user, row.binding, now=now)


def _report(s, user, ref, now):
    row = auth.get_connection(s, user)
    return talk_service.record_practice_session(
        s,
        user,
        row.binding,
        {
            "session_ref": ref,
            "topic": "Demo interview",
            "source": "dot",
            "ended_at": now.isoformat(),
            "success": "Explained one decision.",
        },
        auto_log=row.mode == "auto",
        now=now,
    )


@pytest.mark.parametrize("key", list(talk_preparation.CARDS))
def test_context_projects_only_the_selected_public_brief(db_session, owner, key):
    s = db_session
    _pair(s, owner, "read")
    source = SourceMaterial(user_id=owner.id, raw_text="Private notes from a meeting")
    s.add(source)
    s.flush()
    s.add(
        LessonPlan(
            user_id=owner.id,
            source_material_id=source.id,
            title="Private project title",
            topic="Private client",
            goal="Private skill",
        )
    )
    s.flush()
    original = _context(s, owner)
    assert "prepared_lesson" not in original

    talk_preparation.choose(s, owner, key, now=NOW)
    s.commit()
    s.expire_all()
    current = _context(s, owner)
    pack = talk_preparation.CARDS[key]
    brief = current["prepared_lesson"]
    assert brief == {
        "key": key,
        "title": pack["title"],
        "idea": pack["source"]["summary"]
        if key == RELEASE
        else pack["text"].split("\n\n")[0],
        "grammar": pack["grammar"]["text"] if key == RELEASE else pack["grammar"],
        "phrases": [chunk["text"] for chunk in pack["chunks"]],
        "question": f"{pack['reading']['discovery']} {pack['interview']}"
        if key == RELEASE
        else f"{pack['situation']} {pack['rounds'][1]['question']}",
    }
    encoded = json.dumps(current, ensure_ascii=False)
    assert "Private" not in encoded and "youtube.com" not in encoded
    for chunk in pack["chunks"]:
        assert chunk["example"] not in encoded and chunk["ru"] not in encoded
    rounds = [*pack.get("rounds", []), *pack.get("extra_examples", [])]
    for turn in [*rounds, *pack.get("practice", {}).values()]:
        assert turn["answer"] not in encoded and turn["hint"] not in encoded
    assert _context(s, owner)["prepared_lesson"] == brief
    assert current["memory_version"] == original["memory_version"]
    entry = owner.preferences_json["talk_preparation"]
    assert set(entry) == {"key", "grant", "selected", "after"}
    assert entry["after"] == 0 and entry["grant"] not in encoded
    assert all(
        not s.scalar(select(model))
        for model in (TalkReport, LearningItem, PracticeSession)
    )


def test_expiry_is_elapsed_time_across_local_midnight(db_session, owner):
    s = db_session
    _pair(s, owner)
    talk_preparation.choose(s, owner, RELEASE, now=NOW)
    end = NOW + timedelta(hours=24)
    tick = timedelta(microseconds=1)
    assert "prepared_lesson" not in _context(s, owner, NOW - tick)
    assert _context(s, owner, NOW)["local_day"] == "2026-12-12"
    final = _context(s, owner, end - tick)
    assert final["local_day"] == "2026-12-13"
    assert final["prepared_lesson"]["key"] == RELEASE
    assert "prepared_lesson" not in _context(s, owner, end)


def test_replace_cancel_and_reselect_keep_open_call_and_other_preferences(
    db_session, owner
):
    s = db_session
    _pair(s, owner)
    ref = _context(s, owner)["session_ref"]
    before = talk_memory.revision(s, owner)
    talk_preparation.choose(s, owner, RELEASE, now=NOW)
    talk_preparation.choose(s, owner, "brief-v1", now=NOW)
    assert _context(s, owner)["prepared_lesson"]["key"] == "brief-v1"
    talk_preparation.choose(s, owner, None, now=NOW)
    assert "prepared_lesson" not in _context(s, owner)
    assert owner.preferences_json == PREFS
    talk_preparation.choose(s, owner, RELEASE, now=NOW)
    assert talk_memory.revision(s, owner) == before
    assert _report(s, owner, ref, NOW + timedelta(minutes=5))["status"] == "recorded"
    assert talk_memory.revision(s, owner) == before + 1


def test_disabled_and_rotated_grants_fail_closed(db_session, owner, monkeypatch):
    s = db_session
    with pytest.raises(ValueError):
        talk_preparation.choose(s, owner, RELEASE, now=NOW)
    row = _pair(s, owner)
    with pytest.raises(ValueError):
        talk_preparation.choose(s, owner, "private-plan", now=NOW)
    assert owner.preferences_json == PREFS
    talk_preparation.choose(s, owner, RELEASE, now=NOW)
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "false")
    assert "prepared_lesson" not in _context(s, owner)
    with pytest.raises(ValueError):
        talk_preparation.choose(s, owner, "brief-v1", now=NOW)
    auth.disconnect(s, owner, auth.guard(row))
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "true")
    assert "prepared_lesson" not in _context(s, owner)
    _pair(s, owner)
    assert "prepared_lesson" not in _context(s, owner)
    talk_preparation.choose(s, owner, "pilot-v1", now=NOW)
    assert _context(s, owner)["prepared_lesson"]["key"] == "pilot-v1"


def test_another_profile_and_manual_import_cannot_consume_the_selection(
    db_session, owner
):
    s = db_session
    peer = User(telegram_user_id=2)
    s.add(peer)
    s.flush()
    _pair(s, owner)
    _pair(s, peer)
    talk_preparation.choose(s, owner, RELEASE, now=NOW)
    assert "prepared_lesson" not in _context(s, peer)
    peer.preferences_json = dict(owner.preferences_json)
    assert "prepared_lesson" not in _context(s, peer)
    _report(s, peer, _context(s, peer)["session_ref"], NOW)
    talk_service.import_report(s, owner, "Тема: Budget\nФразы: stay on budget", now=NOW)
    assert _context(s, owner)["prepared_lesson"]["key"] == RELEASE


@pytest.mark.parametrize(
    ("mode", "status"), [("review", "pending"), ("auto", "recorded")]
)
def test_next_connected_report_consumes_selection_even_if_later_forgotten(
    db_session, owner, mode, status
):
    s = db_session
    _pair(s, owner, mode)
    first = _context(s, owner)["session_ref"]
    receipt = _report(s, owner, first, NOW)
    old_id = s.scalars(select(TalkReport.id)).one()
    talk_preparation.choose(s, owner, RELEASE, now=NOW)
    assert owner.preferences_json["talk_preparation"]["after"] == old_id
    assert _report(s, owner, first, NOW) == receipt
    current = _context(s, owner)
    assert current["prepared_lesson"]["key"] == RELEASE
    later = NOW + timedelta(minutes=10)
    assert _report(s, owner, current["session_ref"], later)["status"] == status
    assert "prepared_lesson" not in _context(s, owner, later)
    report = s.scalars(select(TalkReport).where(TalkReport.id > old_id)).one()
    talk_memory.forget_report(
        s, owner, report.id, talk_memory.revision(s, owner), now=later
    )
    assert report.status == "forgotten"
    assert "prepared_lesson" not in _context(s, owner, later)
