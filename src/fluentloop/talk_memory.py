"""Private, learner-verified conversation evidence (ADR-0018)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import and_, func, select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from fluentloop.db.models import (
    TalkObservation,
    TalkPattern,
    TalkProfile,
    TalkReport,
    User,
)
from fluentloop.talk_import import classify_pair
from fluentloop.talk_schema import RULES, Correction, utc
from fluentloop.vocab_loop import local_date

_STALE = "Данные изменились. Открой /talk memory заново."
_INTERVALS = (1, 3, 7)


@contextmanager
def atomic(session: Session) -> Iterator[None]:
    """Keep the caller's commit boundary even under sqlite3 legacy mode."""
    connection = session.connection()
    driver = connection.connection.driver_connection
    if (
        connection.dialect.name == "sqlite"
        and driver is not None
        and not driver.in_transaction
    ):
        # An outermost SAVEPOINT would commit on RELEASE. Take the writer lock
        # before reading state, including for two simultaneous receipt retries.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
    with session.begin_nested():
        yield


def revision(session: Session, user: User) -> int:
    return (
        session.scalar(
            select(TalkProfile.revision).where(TalkProfile.user_id == user.id)
        )
        or 0
    )


def bump(session: Session, user: User, expected: int) -> int:
    """Compare-and-swap shared by report delivery and Telegram mutations."""
    if expected == 0:
        session.execute(
            insert(TalkProfile)
            .values(user_id=user.id)
            .on_conflict_do_nothing(index_elements=["user_id"])
        )
    result = session.scalar(
        update(TalkProfile)
        .where(TalkProfile.user_id == user.id, TalkProfile.revision == expected)
        .values(revision=expected + 1)
        .returning(TalkProfile.revision)
    )
    if result is None:
        raise ValueError(_STALE)
    return result


def _rebuild(
    session: Session, user: User, key: str, kind: str, now: datetime | None
) -> None:
    """Retain a prior decision while its original qualifying evidence exists."""
    if key not in RULES:
        return
    matches = list(
        session.scalars(
            select(TalkPattern)
            .where(TalkPattern.user_id == user.id, TalkPattern.key == key)
            .execution_options(populate_existing=True)
        )
    )
    if any(row.status == "archived" for row in matches):
        return
    pattern = next((row for row in matches if row.kind == kind), None)
    end = utc(now or datetime.now(UTC))
    # Turn IDs are assertions by an external assistant. At most one occurrence
    # per report can count, even if several turns repeat the same correction.
    eligible = (
        select(TalkReport.id)
        .join(TalkObservation)
        .where(
            TalkReport.user_id == user.id,
            TalkReport.status == "recorded",
            TalkObservation.key == key,
            TalkObservation.kind == kind,
            TalkObservation.status == "verified",
            TalkObservation.certainty == "reported",
            TalkReport.ended_at <= end,
        )
        .distinct()
    )
    current = set(
        session.scalars(eligible.where(TalkReport.ended_at >= end - timedelta(days=14)))
    )
    if len(current) >= 3:
        if pattern is None:
            pattern = TalkPattern(user_id=user.id, key=key, kind=kind)
            session.add(pattern)
        pattern.basis = sorted(current)
        pattern.event_count = len(current)
    elif pattern:
        # Passage of time alone is not a retraction. Keep only the evidence
        # still present from the original 14-day window.
        remaining = set(
            session.scalars(eligible.where(TalkReport.id.in_(pattern.basis)))
        )
        if len(remaining) < 3:
            session.delete(pattern)
        else:
            pattern.basis = sorted(remaining)
            pattern.event_count = len(remaining)


def can_verify(observation: TalkObservation) -> bool:
    return (
        observation.status == "reported"
        and observation.certainty == "reported"
        and observation.heard.strip().casefold()
        != observation.better.strip().casefold()
    )


def _observation(
    session: Session, user: User, observation_id: int
) -> tuple[TalkObservation, TalkReport]:
    row = session.execute(
        select(TalkObservation, TalkReport)
        .join(TalkReport)
        .where(
            TalkObservation.id == observation_id,
            TalkObservation.user_id == user.id,
            TalkReport.status == "recorded",
        )
        .execution_options(populate_existing=True)
    ).one_or_none()
    if row is None:
        raise ValueError(_STALE)
    return row[0], row[1]


def verify_group(
    session: Session,
    user: User,
    observation_ids: list[int],
    expected: int,
    *,
    now: datetime | None = None,
) -> None:
    """Only approve the exact examples shown together in a private review."""
    if not 1 <= len(observation_ids) <= 3:
        raise ValueError(_STALE)
    with atomic(session):
        bump(session, user, expected)
        rows = [_observation(session, user, oid)[0] for oid in observation_ids]
        first = rows[0]
        if (
            not all(map(can_verify, rows))
            or len({o.report_id for o in rows}) != len(rows)
            or len({(o.key, o.kind) for o in rows}) != 1
            or (len(rows) > 1 and first.key not in RULES)
        ):
            raise ValueError(_STALE)
        for observation in rows:
            observation.status = "verified"
        _rebuild(session, user, first.key, first.kind, now)


def change_observation(
    session: Session,
    user: User,
    observation_id: int,
    action: str,
    expected: int,
    *,
    heard: str | None = None,
    better: str | None = None,
    now: datetime | None = None,
) -> None:
    if action == "verify":
        verify_group(session, user, [observation_id], expected, now=now)
        return
    with atomic(session):
        bump(session, user, expected)
        observation, report = _observation(session, user, observation_id)
        old_key, old_kind = observation.key, observation.kind
        if action == "dispute" and observation.status != "disputed":
            observation.status = "disputed"
        elif action == "edit" and observation.status != "disputed":
            edited = Correction(
                turn=observation.turn,
                heard=observation.heard if heard is None else heard,
                better=observation.better if better is None else better,
            )
            if (edited.heard, edited.better) == (observation.heard, observation.better):
                raise ValueError("Исправь фрагмент или вариант замены.")
            observation.heard = edited.heard
            observation.better = edited.better
            observation.key, observation.kind = classify_pair(
                edited.heard, edited.better
            )
            observation.status = "reported"
            if observation.certainty == "unclear":
                observation.certainty = "reported"
        else:
            raise ValueError(_STALE)
        # Free-form summary fields may still paraphrase the retracted example.
        report.context_ok = False
        _rebuild(session, user, old_key, old_kind, now)


def change_pattern(
    session: Session, user: User, pattern_id: int, action: str, expected: int
) -> None:
    with atomic(session):
        bump(session, user, expected)
        pattern = session.scalar(
            select(TalkPattern)
            .where(
                TalkPattern.id == pattern_id,
                TalkPattern.user_id == user.id,
                TalkPattern.status == "active",
            )
            .execution_options(populate_existing=True)
        )
        if pattern is None:
            raise ValueError(_STALE)
        if action == "focus" and pattern.confidence == "low":
            pattern.confidence = "high"
        elif action == "ignore":
            # Checks carry only a rule key. Do not let a change of error type
            # bypass an explicit instruction to stop revisiting that rule.
            session.execute(
                update(TalkPattern)
                .where(TalkPattern.user_id == user.id, TalkPattern.key == pattern.key)
                .values(status="archived", event_count=0, basis=[])
            )
            affected = select(TalkObservation.report_id).where(
                TalkObservation.user_id == user.id, TalkObservation.key == pattern.key
            )
            session.execute(
                update(TalkReport)
                .where(TalkReport.user_id == user.id, TalkReport.id.in_(affected))
                .values(context_ok=False)
                .execution_options(synchronize_session="fetch")
            )
            for report in session.scalars(
                select(TalkReport).where(
                    TalkReport.user_id == user.id, TalkReport.context_ok.is_(True)
                )
            ):
                checks = report.payload.get("checks", [])
                if any(c["key"] == pattern.key for c in checks):
                    report.context_ok = False
        else:
            raise ValueError(_STALE)


def forget_report(
    session: Session,
    user: User,
    report_id: int,
    expected: int,
    *,
    now: datetime | None = None,
) -> None:
    with atomic(session):
        bump(session, user, expected)
        report = session.scalar(
            select(TalkReport)
            .where(
                TalkReport.user_id == user.id,
                TalkReport.id == report_id,
                TalkReport.status != "forgotten",
            )
            .execution_options(populate_existing=True)
        )
        if report is None:
            raise ValueError(_STALE)
        affected = set()
        for row in session.scalars(
            select(TalkObservation).where(
                TalkObservation.user_id == user.id,
                TalkObservation.report_id == report.id,
            )
        ):
            affected.add((row.key, row.kind))
            session.delete(row)
        # Leave only delivery metadata for duplicate prevention.
        report.status = "forgotten"
        report.context_ok = False
        report.payload = {}
        for key, kind in affected:
            _rebuild(session, user, key, kind, now)


def _due_day(
    anchor: date, checks: list[tuple[date, str, str, str]], today: date
) -> date | None:
    seen: set[str] = set()
    due = anchor + timedelta(days=_INTERVALS[0])
    for day, topic, result, help_kind in checks:
        if day <= anchor:
            continue
        if day == today:
            return None
        if result == "needs_help" or (
            result in {"used", "alternative"} and help_kind == "supplied"
        ):
            seen.clear()
            due = day + timedelta(days=_INTERVALS[0])
        elif (
            day >= due
            and result == "used"
            and help_kind == "none"
            and topic
            and topic not in seen
        ):
            seen.add(topic)
            due = (
                day + timedelta(days=_INTERVALS[len(seen)])
                if len(seen) < len(_INTERVALS)
                else date.max
            )
    return due if due <= today else None


def due_focus(session: Session, user: User, now: datetime) -> list[dict]:
    """Recompute from surviving records. Reading context never consumes a review."""
    today = local_date(user, now=utc(now))
    anchors = session.execute(
        select(TalkPattern, func.max(TalkReport.local_day))
        .join(
            TalkObservation,
            and_(
                TalkObservation.user_id == TalkPattern.user_id,
                TalkObservation.key == TalkPattern.key,
                TalkObservation.kind == TalkPattern.kind,
            ),
        )
        .join(TalkReport)
        .where(
            TalkPattern.user_id == user.id,
            TalkPattern.status == "active",
            TalkPattern.confidence == "high",
            TalkObservation.status == "verified",
            TalkReport.status == "recorded",
            TalkReport.ended_at <= utc(now),
        )
        .group_by(TalkPattern.id)
    ).all()
    if not anchors:
        return []
    checks = defaultdict(list)
    for day, payload in session.execute(
        select(TalkReport.local_day, TalkReport.payload)
        .where(
            TalkReport.user_id == user.id,
            TalkReport.status == "recorded",
            TalkReport.context_ok.is_(True),
            TalkReport.ended_at <= utc(now),
            TalkReport.local_day > min(anchor for _, anchor in anchors),
            TalkReport.local_day <= today,
        )
        .order_by(TalkReport.ended_at, TalkReport.id)
    ):
        for check in payload.get("checks", []):
            checks[check["key"]].append(
                (
                    day,
                    payload.get("topic", "").strip().casefold(),
                    check["result"],
                    check.get("help", "unknown"),
                )
            )
    due = []
    for pattern, anchor in anchors:
        day = _due_day(anchor, checks[pattern.key], today)
        if day and pattern.key in RULES:
            due.append((day, pattern.id, pattern))
    targets: dict[str, dict] = {}
    for _, _, pattern in sorted(due):
        targets.setdefault(
            pattern.key,
            {
                "key": pattern.key,
                "kind": pattern.kind,
                "target": RULES[pattern.key],
                "basis": "confirmed",
            },
        )
        if len(targets) == 2:
            break
    return list(targets.values())
