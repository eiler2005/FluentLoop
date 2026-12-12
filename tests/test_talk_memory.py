"""EPIC-31. Conversation evidence is isolated from assessed practice."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fluentloop import talk_memory as memory
from fluentloop.db.models import (
    Base,
    MistakeEvent,
    MistakePattern,
    TalkConnection,
    TalkObservation,
    TalkPattern,
    TalkProfile,
    TalkReport,
    User,
)
from fluentloop.db.session import make_engine, make_session_factory
from fluentloop.vocab_loop import local_date

NOW = datetime(2026, 12, 12, 20, 45, tzinfo=UTC)  # 23:45 in Moscow
KEY = "costs.increase"
DAY = timedelta(days=1)


@pytest.fixture
def learner(db_session: Session) -> User:
    return _new_user(db_session, 123456789)


def _new_user(session, telegram_id):
    user = User(telegram_user_id=telegram_id)
    session.add(user)
    session.flush()
    return user


def _report(session, user, ended=NOW, **payload):
    reference = str(session.scalar(select(func.count(TalkReport.id))))
    report = TalkReport(
        user_id=user.id,
        session_ref=reference,
        digest=f"digest-{reference}",
        receipt=f"receipt-{reference}",
        source="dot",
        ended_at=ended,
        local_day=local_date(user, now=ended),
        status="recorded",
        payload=payload,
    )
    session.add(report)
    session.flush()
    return report


def _obs(session, user, ended=NOW, *, report=None, **changes):
    report = report or _report(session, user, ended, topic="Practice")
    fields = dict(
        user_id=user.id,
        report_id=report.id,
        turn="t1",
        key=KEY,
        kind="collocation",
        heard="costs grow up",
        better="costs go up",
        certainty="reported",
    )
    row = TalkObservation(**(fields | changes))
    session.add(row)
    session.flush()
    return row


def _candidate(session, user, key=KEY):
    rows = [_obs(session, user, NOW - DAY * i, key=key) for i in range(3)]
    memory.verify_group(
        session, user, [o.id for o in rows], memory.revision(session, user), now=NOW
    )
    pattern = session.scalar(select(TalkPattern).where(TalkPattern.key == key))
    assert pattern and pattern.event_count == 3 and pattern.confidence == "low"
    return pattern, rows


def _focus(session, user, key=KEY):
    pattern, rows = _candidate(session, user, key)
    memory.change_pattern(
        session, user, pattern.id, "focus", memory.revision(session, user)
    )
    return rows


def _check(session, user, days, topic, result="used", help_kind="none"):
    return _report(
        session,
        user,
        NOW + days * DAY,
        topic=topic,
        checks=[dict(key=KEY, result=result, help=help_kind)],
    )


def test_only_verified_distinct_reports_and_rules_count(db_session, learner):
    s = db_session
    other = _new_user(s, 42)
    first = _report(s, learner)
    rows = [
        _obs(s, learner, report=first),
        _obs(s, learner, report=first, turn="t2"),
        _obs(s, learner, NOW - DAY),
        _obs(s, learner, NOW - 14 * DAY - timedelta(seconds=1)),
        _obs(s, learner, key="prices.increase"),
        _obs(s, learner, kind="grammar"),
        *[_obs(s, learner, key="other") for _ in range(3)],
    ]
    for row in rows:
        memory.change_observation(
            s, learner, row.id, "verify", memory.revision(s, learner), now=NOW
        )
    memory.change_observation(s, other, _obs(s, other).id, "verify", 0, now=NOW)
    assert not s.scalar(select(TalkPattern))
    third = _obs(s, learner, NOW - 14 * DAY)
    memory.change_observation(s, learner, third.id, "verify", len(rows), now=NOW)
    pattern = s.scalar(select(TalkPattern))
    assert pattern.confidence == "low" and pattern.event_count == 3
    assert memory.due_focus(s, learner, NOW + DAY) == []
    with pytest.raises(ValueError):
        memory.change_pattern(s, other, pattern.id, "focus", 1)
    assert memory.revision(s, other) == 1
    assert not s.scalar(select(MistakeEvent))
    assert not s.scalar(select(MistakePattern))


def test_review_checks_owner_status_revision_and_editor(db_session, learner):
    s = db_session
    other = _new_user(s, 42)
    row = _obs(s, learner)
    style = _obs(s, learner, certainty="style")
    unclear = _obs(s, learner, certainty="unclear")
    pending = _report(s, learner)
    pending.status = "pending"
    unaccepted = _obs(s, learner, report=pending)
    for oid in (style.id, unclear.id, unaccepted.id, _obs(s, other).id):
        with pytest.raises(ValueError):
            memory.verify_group(s, learner, [row.id, oid], 0, now=NOW)
        assert row.status == "reported" and memory.revision(s, learner) == 0
    with pytest.raises(ValueError):
        memory.change_observation(s, learner, unclear.id, "edit", 0, heard="/ignore")
    memory.change_observation(
        s, learner, unclear.id, "edit", 0, heard="costs will grow up"
    )
    assert unclear.certainty == "reported" and memory.can_verify(unclear)
    assert not s.get(TalkReport, unclear.report_id).context_ok
    with pytest.raises(ValueError):
        memory.change_observation(s, learner, unclear.id, "verify", 0, now=NOW)
    memory.change_observation(s, learner, unclear.id, "verify", 1, now=NOW)
    assert unclear.status == "verified" and memory.revision(s, learner) == 2


def test_retraction_rebuilds_exact_basis_and_erasure_leaves_no_example(
    db_session, learner
):
    s = db_session
    rows = _focus(s, learner)
    fourth = _obs(s, learner)
    memory.change_observation(s, learner, fourth.id, "verify", 2, now=NOW)
    pattern = s.scalar(select(TalkPattern))
    assert pattern.event_count == 4 and pattern.confidence == "high"
    memory.change_observation(s, learner, fourth.id, "dispute", 3, now=NOW)
    assert fourth.status == "disputed" and rows[0].status == "verified"
    assert pattern.event_count == 3 and fourth.report_id not in pattern.basis
    assert not s.get(TalkReport, fourth.report_id).context_ok
    report = s.get(TalkReport, rows[0].report_id)
    digest = report.digest
    memory.forget_report(s, learner, report.id, 4, now=NOW)
    assert report.status == "forgotten" and not report.context_ok
    assert report.payload == {} and report.digest == digest
    assert s.get(TalkObservation, rows[0].id) is None
    assert not s.scalar(select(TalkPattern))
    assert memory.due_focus(s, learner, NOW + DAY) == []
    with pytest.raises(ValueError):
        memory.forget_report(s, learner, report.id, 5)
    assert memory.revision(s, learner) == 5


def test_ignore_survives_future_evidence_and_forgetting(db_session, learner):
    s = db_session
    pattern, rows = _candidate(s, learner)
    check = _check(s, learner, 1, "Travel")
    memory.change_pattern(s, learner, pattern.id, "ignore", 1)
    assert pattern.status == "archived" and pattern.basis == []
    assert not check.context_ok and not s.get(TalkReport, rows[0].report_id).context_ok
    memory.forget_report(s, learner, rows[0].report_id, 2, now=NOW)
    memory.change_observation(s, learner, _obs(s, learner).id, "verify", 3, now=NOW)
    other_kind = [_obs(s, learner, kind="grammar") for _ in range(3)]
    memory.verify_group(s, learner, [o.id for o in other_kind], 4, now=NOW)
    assert list(s.scalars(select(TalkPattern))) == [pattern]
    with pytest.raises(ValueError):
        memory.change_pattern(s, learner, pattern.id, "focus", 5)
    assert memory.due_focus(s, learner, NOW + DAY) == []


def test_changed_rule_cannot_restore_previous_focus(db_session, learner):
    s = db_session
    rows = _focus(s, learner)
    memory.change_observation(
        s,
        learner,
        rows[0].id,
        "edit",
        2,
        now=NOW,
        heard="prices grow up",
        better="prices go up",
    )
    assert rows[0].key == "prices.increase" and rows[0].status == "reported"
    memory.change_observation(s, learner, rows[0].id, "verify", 3, now=NOW)
    assert not s.scalar(select(TalkPattern))
    assert not memory.due_focus(s, learner, NOW + DAY)


def test_focus_survives_elapsed_time_but_not_invalidated_basis(db_session, learner):
    s = db_session
    rows = _focus(s, learner)
    future = NOW + 20 * DAY
    later = _obs(s, learner, future)
    memory.change_observation(s, learner, later.id, "verify", 2, now=future)
    assert not memory.due_focus(s, learner, future)
    assert memory.due_focus(s, learner, future + DAY)
    memory.change_observation(
        s, learner, rows[0].id, "edit", 3, now=future, heard="costs might grow up"
    )
    assert not s.scalar(select(TalkPattern))
    # Verifying now does not move the original occurrence into this week's window.
    memory.change_observation(s, learner, rows[0].id, "verify", 4, now=future)
    assert not memory.due_focus(s, learner, future + DAY)
    assert not s.scalar(select(TalkPattern))


def test_focus_cap_stable_ties_and_recomputed_after_erasing_a_check(
    db_session, learner
):
    s = db_session
    for key in [KEY, "discuss.object", "prices.increase"]:
        _focus(s, learner, key)
    early = memory.due_focus(s, learner, NOW + DAY)
    assert [row["key"] for row in early] == [KEY, "discuss.object"]
    check = _check(s, learner, 1, "Hotel")
    assert [r["key"] for r in memory.due_focus(s, learner, NOW + DAY * 2)] == [
        "discuss.object",
        "prices.increase",
    ]
    memory.forget_report(s, learner, check.id, 6, now=NOW + DAY * 2)
    assert memory.due_focus(s, learner, NOW + DAY * 2) == early


def test_focus_respects_local_midnight_and_spaced_fresh_unaided_uses(
    db_session, learner
):
    s = db_session
    _focus(s, learner)
    assert not memory.due_focus(s, learner, NOW)
    targets = memory.due_focus(s, learner, NOW + timedelta(minutes=16))
    assert len(targets) == 1 and targets[0]["key"] == KEY
    assert targets == memory.due_focus(s, learner, NOW + DAY)
    _check(s, learner, 1, "Hotel")
    assert not memory.due_focus(s, learner, NOW + 3 * DAY)
    assert memory.due_focus(s, learner, NOW + 4 * DAY)
    _check(s, learner, 4, "hotel")
    assert not memory.due_focus(s, learner, NOW + 4 * DAY)
    assert memory.due_focus(s, learner, NOW + 5 * DAY)
    _check(s, learner, 5, "Budget")
    assert not memory.due_focus(s, learner, NOW + 11 * DAY)
    assert memory.due_focus(s, learner, NOW + 12 * DAY)
    _check(s, learner, 12, "Home")
    assert not memory.due_focus(s, learner, NOW + 30 * DAY)
    _check(s, learner, 30, "Office", help_kind="supplied")
    assert memory.due_focus(s, learner, NOW + 31 * DAY)
    assert memory.revision(s, learner) == 2


@pytest.mark.parametrize("result", ["alternative", "skipped", "unknown", "echo"])
def test_other_checks_do_not_advance_the_review(db_session, learner, result):
    _focus(db_session, learner)
    _check(db_session, learner, 1, "Hotel", result)
    assert memory.due_focus(db_session, learner, NOW + DAY * 2)


def test_wrong_owner_fk_and_double_verification_cannot_forge_evidence(
    db_session, learner
):
    s = db_session
    other = _new_user(s, 42)
    report = _report(s, learner)
    with pytest.raises(IntegrityError), s.begin_nested():
        _obs(s, other, report=report)
    row = _obs(s, learner, report=report)
    with pytest.raises(ValueError):
        memory.verify_group(s, learner, [row.id, row.id], 0)
    assert memory.revision(s, learner) == 0


def test_concurrent_first_update_and_outer_rollback(tmp_path):
    factory = make_session_factory(make_engine(f"sqlite:///{tmp_path / 'race.sqlite'}"))
    with factory() as s:
        user_id = _new_user(s, 123456789).id
        s.commit()
        user = s.get(User, user_id)
        with memory.atomic(s):
            memory.bump(s, user, 0)
        s.rollback()
        assert memory.revision(s, user) == 0
    barrier = Barrier(2)

    def revise():
        with factory() as session:
            user = session.get(User, user_id)
            seen = memory.revision(session, user)
            barrier.wait(timeout=5)
            try:
                with memory.atomic(session):
                    memory.bump(session, user, seen)
                session.commit()
                return True
            except ValueError:
                return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(revise) for _ in range(2)]
        assert sorted(f.result() for f in futures) == [False, True]
    with factory() as s:
        assert s.scalar(select(TalkProfile.revision)) == 1


def test_talk_migration_matches_fresh_schema_and_preserves_legacy_data(tmp_path):
    root = Path(__file__).resolve().parents[1]
    url = f"sqlite:///{tmp_path / 'migration.sqlite'}"
    engine = make_engine(url)
    with Session(engine) as session:
        _new_user(session, 123456789)
        session.commit()
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    tables = {name for name in Base.metadata.tables if name.startswith("talk_")}
    command.upgrade(config, "head")
    command.downgrade(config, "0004_epic25")
    assert tables.isdisjoint(inspect(engine).get_table_names())
    command.upgrade(config, "head")
    for table in tables:
        expected = Base.metadata.tables[table]
        assert {c["name"] for c in inspect(engine).get_columns(table)} == set(
            expected.columns.keys()
        )
        assert {i["name"] for i in inspect(engine).get_indexes(table)} == {
            i.name for i in expected.indexes
        }
    with Session(engine) as session:
        user = session.scalar(select(User))
        assert user.telegram_user_id == 123456789
        grant = TalkConnection(user_id=user.id)
        session.add(grant)
        _focus(session, user)
        assert len(grant.binding) == 64 and grant.mode == "off"
        session.commit()
    with Session(engine) as session:
        assert memory.due_focus(session, session.scalar(select(User)), NOW + DAY)
    engine.dispose()
