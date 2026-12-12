"""One-use OAuth subject pairing. Only the learner's DM can activate a grant."""

from __future__ import annotations

import hashlib
import os
import secrets
from datetime import UTC, timedelta

from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from fluentloop.db.models import TalkConnection, User, utc_now

SCOPES = ("context:read", "report:write", "review:read")
_STALE = "Запрос устарел. Откройте /talk connect заново."


def enabled() -> bool:
    return os.getenv("FLUENTLOOP_TALK_MCP_ENABLED", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def guard(row: TalkConnection) -> str:
    """Bind the Telegram callback to one pairing attempt without exposing its key."""
    return _digest(row.binding)[:16]


def get_connection(session: Session, user: User) -> TalkConnection | None:
    return session.scalar(
        select(TalkConnection)
        .where(TalkConnection.user_id == user.id)
        .execution_options(populate_existing=True)
    )


def pairing_pending(row: TalkConnection | None) -> bool:
    return bool(
        row
        and row.mode == "off"
        and row.pending_subject
        and row.expires_at
        and row.expires_at.replace(tzinfo=UTC) > utc_now()
    )


def begin_pairing(session: Session, user: User) -> str:
    if not enabled():
        raise ValueError("Подключение Dot выключено.")
    code = secrets.token_urlsafe(12)
    values = {
        "challenge_hash": _digest(code),
        "binding": secrets.token_hex(32),
        "expires_at": utc_now() + timedelta(minutes=10),
        "pending_subject": None,
        "pending_scopes": None,
    }
    # Replacing an unclaimed or pending code also expires its old DM buttons.
    result = session.connection().execute(
        insert(TalkConnection)
        .values(user_id=user.id, **values)
        .on_conflict_do_update(
            index_elements=["user_id"],
            set_=values,
            where=TalkConnection.mode == "off",
        )
    )
    if result.rowcount != 1:
        raise ValueError(
            "Сначала отключите прежнее подключение через /talk disconnect."
        )
    return code


def claim_pairing(
    session: Session,
    code: str,
    subject: str,
    scopes: list[str],
    allowed_user_id: int | None,
) -> str:
    """Stage a claim in a serialized MCP transaction. No personal data is read."""
    if not enabled() or not subject or "context:read" not in scopes:
        raise ValueError(_STALE)
    now = utc_now()
    # Expired reservations must not block a future attempt by this subject.
    session.execute(
        update(TalkConnection)
        .where(
            TalkConnection.pending_subject == subject,
            TalkConnection.expires_at <= now,
        )
        .values(pending_subject=None, pending_scopes=None)
        .execution_options(synchronize_session=False)
    )
    if session.scalar(
        select(TalkConnection.id).where(
            (TalkConnection.subject == subject)
            | (TalkConnection.pending_subject == subject)
        )
    ):
        raise ValueError(_STALE)
    claim = update(TalkConnection).where(
        TalkConnection.challenge_hash == _digest(code),
        TalkConnection.mode == "off",
        TalkConnection.pending_subject.is_(None),
        TalkConnection.expires_at > now,
    )
    if allowed_user_id is not None:
        claim = claim.where(
            TalkConnection.user_id.in_(
                select(User.id).where(User.telegram_user_id == allowed_user_id)
            )
        )
    result = session.connection().execute(
        claim.values(
            challenge_hash=None,
            pending_subject=subject,
            pending_scopes=" ".join(scope for scope in SCOPES if scope in scopes),
            binding=secrets.token_hex(32),
        )
    )
    if result.rowcount != 1:
        raise ValueError(_STALE)
    return subject[:12]


def _rotate(
    session: Session,
    user: User,
    binding: str,
    mode: str,
    review: bool,
) -> TalkConnection:
    row = get_connection(session, user)
    if row is None or guard(row) != binding:
        raise ValueError(_STALE)
    stmt = update(TalkConnection).where(
        TalkConnection.user_id == user.id,
        TalkConnection.binding == row.binding,
    )
    if mode != "off":
        if not enabled() or not pairing_pending(row):
            raise ValueError(_STALE)
        scopes = (row.pending_scopes or "").split()
        if (
            "context:read" not in scopes
            or (mode != "read" and "report:write" not in scopes)
            or (review and "review:read" not in scopes)
        ):
            raise ValueError("Для выбранного режима не хватает разрешений.")
        stmt = stmt.where(TalkConnection.expires_at > utc_now())
    result = session.connection().execute(
        stmt.values(
            mode=mode,
            review=review,
            subject=row.pending_subject if mode != "off" else None,
            pending_subject=None,
            pending_scopes=None,
            challenge_hash=None,
            expires_at=None,
            binding=secrets.token_hex(32),
        )
    )
    if result.rowcount != 1:
        raise ValueError(_STALE)
    session.refresh(row)
    return row


def confirm_pairing(
    session: Session,
    user: User,
    binding: str,
    mode: str,
    review: bool = False,
) -> TalkConnection:
    if mode not in {"read", "review", "auto"}:
        raise ValueError(_STALE)
    return _rotate(session, user, binding, mode, review)


def disconnect(session: Session, user: User, binding: str) -> None:
    # Revocation must continue to work after disabling the service.
    _rotate(session, user, binding, "off", False)
