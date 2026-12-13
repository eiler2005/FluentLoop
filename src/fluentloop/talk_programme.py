"""Private speaking plans supplied by the tutor. No graded Study evidence."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from fluentloop.db.models import TalkReport, User, utc_now

_NAMESPACE = "talk_programme"

Level = Literal["unknown", "A1", "A2", "B1", "B1+", "B1/B2", "B2", "B2+", "C1", "C2"]
Goal = Literal["general", "it", "interviews", "negotiations", "leadership", "meetings"]


class _Closed(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        hide_input_in_errors=True,
        revalidate_instances="always",
    )


class SessionPlan(_Closed):
    scenario: Literal[
        "everyday",
        "discussion",
        "interview",
        "negotiation",
        "standup",
        "one_on_one",
        "incident",
        "project_update",
        "technical_design",
        "feedback",
    ]
    skill: Literal[
        "introduce",
        "explain",
        "clarify",
        "tell_story",
        "compare",
        "persuade",
        "disagree",
        "delegate",
        "summarise",
    ]
    grammar: Literal[
        "questions",
        "past_simple",
        "past_continuous",
        "present_perfect",
        "articles",
        "prepositions",
        "modals",
        "conditionals",
        "passive",
        "reported_speech",
        "future_forms",
        "linkers",
    ]


class SessionResult(SessionPlan):
    """External observation for planning only. Mark repetition as echo."""

    outcome: Literal["unaided", "assisted", "needs_help", "echo", "skipped", "unknown"]
    challenge: Literal["support", "core", "stretch"] | None = Field(
        default=None,
        description="Demand of the task tried, separate from help. Omit if unknown.",
    )


class Programme(_Closed):
    """Use only the learner's supplied levels. Skip placement and inferred scores."""

    role: Literal[
        "unknown",
        "it_manager",
        "product_manager",
        "project_manager",
        "engineer",
        "manager",
        "other",
    ]
    goals: list[Goal] = Field(min_length=1, max_length=3)
    starting_level: Level
    level_source: Literal["provided", "unknown"]
    grammar_level: Level | None = None
    vocabulary_level: Level | None = None
    target_level: Level
    next_sessions: list[SessionPlan] = Field(min_length=3, max_length=3)
    last_session: SessionResult | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if len(set(self.goals)) != len(self.goals):
            raise ValueError("Choose distinct goals")
        levels = (self.starting_level, self.grammar_level, self.vocabulary_level)
        provided = any(level not in (None, "unknown") for level in levels)
        if provided != (self.level_source == "provided"):
            raise ValueError("Level source must match the supplied levels")
        return self


class _Selection(_Closed):
    """Keep the reset boundary even after the learner clears the plan."""

    set_at: AwareDatetime = Field(strict=False)
    after_report_id: int = Field(ge=0)
    programme: Programme | None = None

    @model_validator(mode="after")
    def no_outcome(self) -> Self:
        if self.programme and self.programme.last_session is not None:
            raise ValueError("A starting programme cannot report a lesson outcome")
        return self


def set_programme(
    session: Session,
    user: User,
    programme_or_none: Programme | dict | None,
    *,
    now: datetime | None = None,
    expected: int | None = None,
) -> None:
    """Set an explicit starting plan or clear it without editing the journal."""
    # The report schema imports Programme, so defer the memory dependencies.
    from fluentloop import talk_memory
    from fluentloop.talk_schema import utc

    with talk_memory.atomic(session):
        if expected is None:
            expected = talk_memory.revision(session, user)
        talk_memory.bump(session, user, expected)
        last_id = session.scalar(
            select(func.max(TalkReport.id)).where(TalkReport.user_id == user.id)
        )
        selection = _Selection(
            programme=programme_or_none,
            set_at=utc(now or utc_now()),
            after_report_id=last_id or 0,
        )
        session.refresh(user, ["preferences_json"])
        user.preferences_json = {
            **user.preferences_json,
            _NAMESPACE: selection.model_dump(mode="json", exclude_none=True),
        }


def latest_programme(session: Session, user: User, now: datetime) -> dict | None:
    """A plain recap leaves the previous eligible plan in place, even today."""
    snapshot = TalkReport.payload["programme"]
    query = select(snapshot).where(
        TalkReport.user_id == user.id,
        TalkReport.status == "recorded",
        TalkReport.context_ok.is_(True),
        TalkReport.ended_at <= now,
        snapshot.as_string().is_not(None),
    )
    saved = session.scalar(
        select(User.preferences_json[_NAMESPACE]).where(User.id == user.id)
    )
    plan = None
    try:
        if saved is not None:
            selection = _Selection.model_validate(saved)
            if selection.set_at > now:
                return None
            query = query.where(
                TalkReport.id > selection.after_report_id,
                TalkReport.ended_at >= selection.set_at,
            )
            plan = selection.programme
        raw = session.scalar(
            query.order_by(TalkReport.ended_at.desc(), TalkReport.id.desc()).limit(1)
        )
        if raw is not None:
            plan = Programme.model_validate(raw)
        return plan.model_dump(mode="json", exclude_none=True) if plan else None
    except ValidationError:
        # A corrupt or unrecognised snapshot cannot inject text into the brief.
        return None
