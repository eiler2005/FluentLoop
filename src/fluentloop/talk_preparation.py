"""One explicitly selected public reading card for the current Dot grant."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fluentloop import talk_auth, talk_memory
from fluentloop.db.models import TalkReport, User, utc_now
from fluentloop.talk_schema import utc

_SEEDS = Path(__file__).parent / "seeds"
RELEASE = json.loads((_SEEDS / "talk_lesson_ai_habits.json").read_text("utf-8"))
CARDS = {
    RELEASE["key"]: RELEASE,
    **{
        p["key"]: p
        for p in json.loads((_SEEDS / "talk_readers.json").read_text("utf-8"))
    },
}
_PREF = "talk_preparation"
_TTL = timedelta(hours=24)


def public_brief(key: str) -> dict:
    """Only these editorial fields may cross the bridge. No learner notes."""
    card = CARDS[key]
    if card is RELEASE:
        grammar = card["grammar"]["text"]
        idea = card["source"]["summary"]
        question = f"{card['reading']['discovery']} {card['interview']}"
    else:
        grammar = card["grammar"]
        idea = card["text"].split("\n\n")[0]
        question = f"{card['situation']} {card['rounds'][1]['question']}"
    return {
        "key": key,
        "title": card["title"],
        "idea": idea,
        "grammar": grammar,
        "phrases": [chunk["text"] for chunk in card["chunks"]],
        "question": question,
    }


def connected(session: Session, user: User) -> str | None:
    if talk_auth.enabled():
        row = talk_auth.get_connection(session, user)
        if row and row.subject and row.mode in {"read", "review", "auto"}:
            return talk_auth.guard(row)
    return None


def choose(
    session: Session,
    user: User,
    key: str | None,
    *,
    now: datetime | None = None,
    expected_grant: str | None = None,
    clearing: str | None = None,
) -> None:
    """An explicit private button. Preserve the journal revision and other prefs."""
    with talk_memory.atomic(session):
        session.refresh(user, ["preferences_json"])
        if expected_grant is not None and expected_grant != connected(session, user):
            raise ValueError("Подключение изменилось. Открой /talk lessons заново.")
        prefs = dict(user.preferences_json)
        if key is None:
            if clearing and clearing != selected(session, user, now or utc_now()):
                raise ValueError("Выбран другой урок. Открой /talk lessons заново.")
            prefs.pop(_PREF, None)
        else:
            guard = connected(session, user)
            if key not in CARDS or not guard:
                raise ValueError("Открой /talk lessons и проверь подключение Dot.")
            last_id = session.scalar(
                select(func.max(TalkReport.id)).where(TalkReport.user_id == user.id)
            )
            prefs[_PREF] = {
                "key": key,
                "grant": guard,
                "selected": utc(now or utc_now()).isoformat(),
                "after": last_id or 0,
            }
        user.preferences_json = prefs


def selected(session: Session, user: User, now: datetime) -> str | None:
    """A read never consumes a selection. An accepted or pending delivery does."""
    entry = (user.preferences_json or {}).get(_PREF)
    if not isinstance(entry, dict):
        return None
    key, after = entry.get("key"), entry.get("after")
    if (
        not isinstance(key, str)
        or key not in CARDS
        or type(after) is not int
        or after < 0
    ):
        return None
    try:
        start = datetime.fromisoformat(entry["selected"])
        if not start.tzinfo or not start <= utc(now) < start + _TTL:
            return None
    except (TypeError, ValueError, KeyError, OverflowError):
        return None
    guard = connected(session, user)
    if not guard or guard != entry.get("grant"):
        return None
    arrived = session.scalar(
        select(TalkReport.id)
        .where(
            TalkReport.user_id == user.id,
            TalkReport.id > after,
            TalkReport.connection != "",
        )
        .limit(1)
    )
    return key if arrived is None else None
