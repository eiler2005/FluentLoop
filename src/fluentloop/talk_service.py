"""Private conversation handoff shared by the Telegram UI and MCP tools.

The transport resolves authentication, admission and scopes. A signed reference
is a single-use receipt key, never a credential for reading learner data.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import struct
from datetime import UTC, datetime, timedelta
from importlib.resources import files

from sqlalchemy import select
from sqlalchemy.orm import Session

from fluentloop import talk_memory
from fluentloop.db.models import (
    TalkObservation,
    TalkPattern,
    TalkReport,
    User,
    utc_now,
)
from fluentloop.talk_context import context, review
from fluentloop.talk_import import parse_import
from fluentloop.talk_schema import MAX_BYTES, Report, utc
from fluentloop.vocab_loop import local_date

REPORT_AFTER_ID = "talk_report_after_id"
_TTL = timedelta(hours=24)
_INVALID = "Занятие недоступно. Запросите новый контекст."
_DUPLICATE = "Такой итог уже передавался. Проверьте /talk memory."


def teacher_text() -> str:
    return (
        files("fluentloop")
        .joinpath("prompts", "talk_teacher.txt")
        .read_text(encoding="utf-8")
        .strip()
    )


def _sign(body: bytes, user: User, binding: str) -> str:
    if not binding:
        raise ValueError(_INVALID)
    signature = hmac.digest(
        binding.encode(), f"talk:{user.id}:".encode() + body, "sha256"
    )
    return base64.urlsafe_b64encode(body + signature).decode()


def _reference(user: User, binding: str, now: datetime, version: int) -> str:
    # 28 bytes of input and 32 signature bytes produce 80 URL-safe characters.
    return _sign(
        struct.pack(">QQ", int(now.timestamp()), version) + secrets.token_bytes(12),
        user,
        binding,
    )


def _read_reference(
    ref: str, user: User, binding: str, now: datetime
) -> tuple[datetime, int]:
    if not re.fullmatch(r"[a-zA-Z0-9_-]{80}", ref):
        raise ValueError(_INVALID)
    body = base64.urlsafe_b64decode(ref)[:28]
    if not hmac.compare_digest(_sign(body, user, binding), ref):
        raise ValueError(_INVALID)
    stamp, version = struct.unpack(">QQ", body[:16])
    issued = datetime.fromtimestamp(stamp, UTC)
    if not issued <= now < issued + _TTL:
        raise ValueError(_INVALID)
    return issued, version


def _lesson_brief(data: dict) -> dict:
    """Derive a teaching cue strictly from the already permitted projection."""
    plan = data["programme"]
    last = plan.get("last_session") if plan else None
    target = plan["next_sessions"][0] if plan else None
    cue = "Start at the learner's level. Let them try before offering help."
    if last and target and all(last[k] == target[k] for k in ("skill", "grammar")):
        if last["outcome"] == "unaided":
            cue = "Change the situation. Add one demand (+1) after independent use."
        elif last["outcome"] in ("assisted", "echo", "needs_help"):
            cue = "Keep the same demand. Try a new situation without the earlier hint."
    return {
        "opening": (
            "Elicit the warm-up phrases one at a time without saying them first."
            if data["last_chunks"]
            else "Open with a concrete idea in the requested topic or role."
        ),
        "target": target,
        "challenge": cue,
        "feedback": (
            "Respond to meaning first. Practise 2–3 phrases and one grammar contrast "
            "in natural pauses. Revisit without a cue. Continue until asked to finish."
        ),
    }


def get_practice_context(
    session: Session,
    user: User,
    connection: str,
    minutes: int = 10,
    topic: str = "",
    *,
    now: datetime | None = None,
) -> dict:
    current = utc(now or utc_now())
    version = talk_memory.revision(session, user)
    data = context(session, user, current, minutes, topic)
    return {
        "lesson_brief": _lesson_brief(data),
        "session_ref": _reference(user, connection, current, version),
        "expires_at": (current.replace(microsecond=0) + _TTL).isoformat(),
        "memory_version": version,
        **data,
    }


def _report_data(report: Report, omit: str) -> dict:
    # Keep the pre-programme digest and payload shape, including legacy nulls.
    data = report.model_dump(mode="json", exclude={"session_ref", omit, "programme"})
    if report.programme is not None:
        data["programme"] = report.programme.model_dump(mode="json", exclude_none=True)
    return data


def _digest(report: Report, manual: bool = False) -> str:
    data = _report_data(report, "source")
    data["ended_at"] = utc(report.ended_at).isoformat()
    if manual:
        data.pop("ended_at")
    content = json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(content).hexdigest()


def _lookup(session: Session, user: User, ref: str) -> TalkReport | None:
    return session.scalar(
        select(TalkReport)
        .where(TalkReport.user_id == user.id, TalkReport.session_ref == ref)
        .execution_options(populate_existing=True)
    )


def _receipt(row: TalkReport) -> dict:
    if row.status not in {"pending", "recorded"}:
        raise ValueError(_INVALID)
    return {"status": row.status, "receipt": row.receipt, "reports": 1}


def get_practice_receipt(
    session: Session,
    user: User,
    connection: str,
    session_ref: str,
    *,
    now: datetime | None = None,
) -> dict:
    _read_reference(session_ref, user, connection, utc(now or utc_now()))
    row = _lookup(session, user, session_ref)
    if row is None:
        return {"status": "missing"}
    if row.connection != hashlib.sha256(connection.encode()).hexdigest():
        raise ValueError(_INVALID)
    return _receipt(row)


def _ignored(session: Session, user: User, keys: set[str]) -> bool:
    return (
        bool(keys)
        and session.scalar(
            select(TalkPattern.id)
            .where(
                TalkPattern.user_id == user.id,
                TalkPattern.status == "archived",
                TalkPattern.key.in_(keys),
            )
            .limit(1)
        )
        is not None
    )


def _insert(
    session: Session,
    user: User,
    report: Report,
    binding: str,
    recorded: bool,
) -> TalkReport:
    keys = {c.key for c in report.corrections} | {check.key for check in report.checks}
    row = TalkReport(
        user_id=user.id,
        session_ref=report.session_ref,
        digest=_digest(report),
        receipt=secrets.token_urlsafe(16),
        connection=hashlib.sha256(binding.encode()).hexdigest() if binding else "",
        source=report.source,
        ended_at=utc(report.ended_at),
        local_day=local_date(user, now=report.ended_at),
        status="recorded" if recorded else "pending",
        payload=_report_data(report, "corrections"),
        context_ok=not _ignored(session, user, keys),
    )
    session.add(row)
    session.flush()
    for correction in report.corrections:
        session.add(
            TalkObservation(
                report_id=row.id, user_id=user.id, **correction.model_dump()
            )
        )
    session.flush()
    return row


def record_practice_session(
    session: Session,
    user: User,
    connection: str,
    report: dict,
    *,
    auto_log: bool,
    now: datetime | None = None,
    immediate: bool = False,
) -> dict:
    current = utc(now or utc_now())
    if immediate and "ended_at" not in report:
        # The MCP write transaction holds BEGIN IMMEDIATE. Use the same timestamp
        # on replay, then revalidate the reference, entire digest and owner below.
        ref = report.get("session_ref", "")
        _read_reference(ref, user, connection, current)
        previous = _lookup(session, user, ref)
        end = utc(previous.ended_at) if previous is not None else current
        report = {**report, "ended_at": end.isoformat()}
    try:
        if len(json.dumps(report, ensure_ascii=False).encode()) > MAX_BYTES:
            raise ValueError
        data = Report.model_validate(report)
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise ValueError("Invalid conversation report") from None
    issued, expected = _read_reference(data.session_ref, user, connection, current)
    if data.source == "manual" or not issued <= data.ended_at <= current:
        raise ValueError("Invalid report source or time")
    with talk_memory.atomic(session):
        row = _lookup(session, user, data.session_ref)
        if row is not None:
            if row.connection != hashlib.sha256(connection.encode()).hexdigest():
                raise ValueError(_INVALID)
            if row.source != data.source or row.digest != _digest(data):
                raise ValueError("Conflicting report for this session")
        else:
            if session.scalar(
                select(TalkReport.id).where(
                    TalkReport.user_id == user.id, TalkReport.digest == _digest(data)
                )
            ):
                raise ValueError(_DUPLICATE)
            talk_memory.bump(session, user, expected)
            row = _insert(session, user, data, connection, auto_log)
        return {
            **_receipt(row),
            "reported_corrections": len(data.corrections),
            "confirmed_events": 0,
            "active_items_added": 0,
        }


def _same_recap(
    session: Session, user: User, previous: TalkReport, report: Report
) -> bool:
    """A plain-text copy loses timestamps, source turns, hints and check metadata."""

    def normalise(text: str | None) -> str:
        return " ".join(re.findall(r"\w+", (text or "").casefold()))

    before = previous.payload
    if normalise(before.get("topic")) != normalise(report.topic):
        return False
    phrases = {normalise(c.text) for c in report.chunks}
    if phrases != {normalise(c["text"]) for c in before.get("chunks", [])}:
        return False
    if normalise(before.get("next_goal")) != normalise(report.next_goal):
        return False
    corrections = {
        (normalise(c.heard), normalise(c.better)) for c in report.corrections
    }
    if not phrases and not corrections:
        return False
    return corrections == {
        (normalise(heard), normalise(better))
        for heard, better in session.execute(
            select(TalkObservation.heard, TalkObservation.better).where(
                TalkObservation.user_id == user.id,
                TalkObservation.report_id == previous.id,
            )
        )
    }


def import_report(
    session: Session, user: User, text: str, *, now: datetime | None = None
) -> TalkReport:
    current = utc(now or utc_now())
    data = parse_import(text, current)
    if not current - timedelta(days=30) <= data.ended_at <= current:
        raise ValueError("Проверьте дату. Импорт доступен за последние 30 дней.")
    day = local_date(user, now=data.ended_at)
    data.session_ref = f"manual_{day}_{_digest(data, manual=True)}"
    with talk_memory.atomic(session):
        previous = session.scalar(
            select(TalkReport.id)
            .where(
                TalkReport.user_id == user.id,
                (TalkReport.session_ref == data.session_ref)
                | (TalkReport.digest == _digest(data)),
            )
            .limit(1)
        )
        same_day = select(TalkReport).where(
            TalkReport.user_id == user.id,
            TalkReport.local_day == day,
            TalkReport.status.in_(("pending", "recorded")),
        )
        if previous is not None or any(
            _same_recap(session, user, row, data) for row in session.scalars(same_day)
        ):
            raise ValueError(_DUPLICATE)
        talk_memory.bump(session, user, talk_memory.revision(session, user))
        return _insert(session, user, data, "", False)


def _owned_report(
    session: Session, user: User, report_id: int, state: str
) -> TalkReport:
    row = session.scalar(
        select(TalkReport)
        .where(
            TalkReport.user_id == user.id,
            TalkReport.id == report_id,
            TalkReport.status == state,
        )
        .execution_options(populate_existing=True)
    )
    if row is None:
        raise ValueError(_INVALID)
    return row


def accept_report(session: Session, user: User, report_id: int, expected: int) -> None:
    with talk_memory.atomic(session):
        talk_memory.bump(session, user, expected)
        row = _owned_report(session, user, report_id, "pending")
        row.status = "recorded"
        # Accepting a report never confirms a correction.
        if _ignored(session, user, {c["key"] for c in row.payload.get("checks", [])}):
            row.context_ok = False


def revisit_chunk(
    session: Session,
    user: User,
    report_id: int,
    index: int,
    expected: int,
    *,
    now: datetime | None = None,
) -> None:
    with talk_memory.atomic(session):
        talk_memory.bump(session, user, expected)
        row = _owned_report(session, user, report_id, "recorded")
        chunks = row.payload.get("chunks", [])
        if not row.context_ok or not 0 <= index < len(chunks):
            raise ValueError(_INVALID)
        phrase = chunks[index]["text"]
        row.payload = {
            **row.payload,
            "requested": phrase,
            "requested_at": utc(now or utc_now()).isoformat(),
        }


def brief_text(session: Session, user: User, *, now: datetime | None = None) -> str:
    data = context(session, user, utc(now or utc_now()), 10, "")
    brief = _lesson_brief(data)
    lines = [f"English time · first {data['minutes']} min · goal {data['level_goal']}"]
    if target := brief["target"]:
        task = " · ".join(target[k] for k in ("scenario", "skill", "grammar"))
        lines.append("Suggested task · " + task.replace("_", " "))
    lines.extend([brief["opening"], brief["challenge"], brief["feedback"]])
    if prepared := data.get("prepared_lesson"):
        lines.append(f"Prepared lesson: {prepared['title']} · {prepared['grammar']}")
        lines.append(prepared["idea"])
        lines.append("Try a new situation with: " + ", ".join(prepared["phrases"]))
    if data["last_chunks"]:
        lines.append("Warm-up: " + " / ".join(c["text"] for c in data["last_chunks"]))
    if data["next_goal"]:
        lines.append("Next goal: " + data["next_goal"])
    if data["focus"]:
        lines.append("Focus options: " + " / ".join(f["target"] for f in data["focus"]))
    lines.append("Topics: " + " / ".join(data["topics"]))
    lines.append(
        "Follow my chosen topic. Use English. Clarify grammar in Russian only "
        "on request, then resume in English. On Finish, give one recap with what "
        "to practise next. If authorised, submit it and check the receipt. "
        "Otherwise give me one block for /talk import."
    )
    return "\n".join(lines)


def get_practice_review(
    session: Session, user: User, days: int = 7, *, now: datetime | None = None
) -> dict:
    return review(session, user, utc(now or utc_now()), days)


def review_text(session: Session, user: User, days: int = 7) -> str:
    return format_review(get_practice_review(session, user, days), days)


def format_review(data: dict, days: int) -> str:
    counts = data["checks"]
    return (
        f"Разговорная практика · {days} дней\n"
        f"Внешних отчётов: {data['reports']}. Проверок: {data['attempted']}.\n"
        f"Без подсказки: {counts['unaided']}. С помощью: {counts['assisted']}.\n"
        f"Другой верный вариант: {counts['alternative']}. "
        f"Повтор за учителем: {counts['echo']}.\n"
        f"Нужна помощь: {counts['needs_help']}. Пропусков: {counts['skipped']}. "
        f"Нет данных: {counts['unknown']}.\n"
        "Внешние наблюдения не меняют оценки в «Учиться»."
    )
