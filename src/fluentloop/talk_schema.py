"""Bounded external observations. No text here can grant assessed progress."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from fluentloop.talk_programme import Programme

MAX_BYTES = 12 * 1024
# Reviewed meanings, not labels freely supplied by a model.
RULES = {
    "costs.increase": "describe a cost increase",
    "prices.increase": "describe a price increase",
    "discuss.object": "discuss a topic without an extra preposition",
    "depend.on": "explain what a decision depends on",
    "first.conditional": "describe a likely consequence with if",
    "look.forward": "express anticipation with look forward to",
    "suggest.ing": "suggest an action using the -ing form",
    "article.economy": "talk about the economy",
    "article.singular": "use an article with a singular countable noun",
    "focus.on": "describe focusing on one thing at a time",
    "past.interruption": "contrast a finished activity with one in progress",
    "reach.target": "describe reaching a target",
    "rollout.stages": "explain a phased rollout",
    "agree.with": "agree with a person or point of view",
    "responsible.for": "explain who is responsible for a task",
    "deadline.meet": "describe meeting a deadline",
    "feedback.uncountable": "ask for feedback",
    "advice.uncountable": "offer advice",
    "explain.to": "explain something to someone",
    "past.specific": "describe a completed event at a specific past time",
    "since.for": "describe the duration of a continuing situation",
    "push.back.on": "challenge a proposal politely",
    "follow.up": "promise a follow-up",
}


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def short_text(value: str) -> str:
    """Reject controls, links, identifiers and obvious credential-shaped fields."""
    if not value.isprintable() or re.search(
        r"(?i)(?:^/|[a-z][a-z0-9+.-]*://|www\.|\b(?:t\.me|telegram\.me)/|"
        r"[\w.+-]+@[\w.-]+|\d{8,}|"
        r"(?:sk-|xoxb-)\S{10,}|(?:password|token|api[_-]?key)\s*[:=])",
        value,
    ):
        raise ValueError("Provide short, anonymised lesson fragments only")
    return value


Fragment = Annotated[
    str,
    StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=160),
    AfterValidator(short_text),
]
Key = Annotated[
    str, StringConstraints(strict=True, pattern=r"^[a-z][a-z0-9._-]{0,47}$")
]
Help = Literal["none", "supplied", "model", "unknown"]
Result = Literal["used", "alternative", "needs_help", "echo", "skipped", "unknown"]


class _Fields(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Chunk(_Fields):
    text: Fragment
    ru: Fragment | None = None
    stress: Fragment | None = None
    speaker: Literal["learner", "tutor", "unknown"] = "unknown"
    help: Help = "unknown"
    result: Literal["used", "shown", "echo", "unknown"] = "unknown"

    @model_validator(mode="after")
    def consistent(self) -> Self:
        # Tutors sometimes emphasise a whole expression or a verb phrase.
        if self.stress:
            target = self.stress.casefold().replace("’", "'")
            phrase = self.text.casefold().replace("’", "'")
            if not re.fullmatch(
                r"[\w]+(?:['-]\w+)*(?: [\w]+(?:['-]\w+)*){0,3}", target
            ) or not re.search(
                r"(?<![\w'-])" + re.escape(target) + r"(?![\w'-])", phrase
            ):
                raise ValueError("Stress must identify one to four words in the chunk")
        if self.result == "used" and (
            self.speaker != "learner" or self.help == "model"
        ):
            raise ValueError("A model example is not learner use")
        return self


class Correction(_Fields):
    turn: Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,24}$")]
    key: Key = Field(default="other", description="Reviewed rule key, else other")
    kind: Literal[
        "collocation", "grammar", "word_choice", "preposition", "register", "other"
    ] = "other"
    heard: Fragment
    better: Fragment
    certainty: Literal["reported", "unclear", "style"] = "reported"

    @model_validator(mode="after")
    def distinct(self) -> Self:
        if self.heard.casefold() == self.better.casefold():
            raise ValueError("No change")
        if self.key not in RULES and self.key != "other":
            raise ValueError("Unrecognised rule key")
        return self


class Check(_Fields):
    key: Key
    result: Result
    help: Help = "unknown"

    @model_validator(mode="after")
    def eligible(self) -> Self:
        if self.key not in RULES:
            raise ValueError("Only check a reviewed target")
        if self.help == "model" and self.result in ("used", "alternative"):
            raise ValueError("Mark repetition as echo")
        return self


class Shadowing(_Fields):
    repeats: int = Field(ge=0, le=50, strict=True)
    audio_observation: Fragment | None = None


class Report(_Fields):
    """External recap. Use one ref from get_practice_context for all retries."""

    session_ref: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,128}$")]
    source: Literal["dot", "live", "gemini", "manual"] = "dot"
    ended_at: AwareDatetime
    topic: Fragment
    success: Fragment | None = None
    next_goal: Fragment | None = None
    chunks: list[Chunk] = Field(default_factory=list, max_length=7)
    corrections: list[Correction] = Field(default_factory=list, max_length=3)
    checks: list[Check] = Field(default_factory=list, max_length=3)
    shadowing: Shadowing | None = None
    revisit: list[Fragment] = Field(default_factory=list, max_length=3)
    programme: Programme | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        phrases = {c.text.casefold() for c in self.chunks}
        if len(phrases) != len(self.chunks):
            raise ValueError("Duplicate chunk")
        if len({c.turn for c in self.corrections}) != len(self.corrections):
            raise ValueError("At most one correction per turn")
        if len({c.key for c in self.checks}) != len(self.checks):
            raise ValueError("Duplicate target")
        requested = {v.casefold() for v in self.revisit}
        if not requested <= phrases or len(requested) != len(self.revisit):
            raise ValueError("Only distinct chunks from this conversation")
        if not any(
            (
                self.chunks,
                self.corrections,
                self.checks,
                self.success,
                self.next_goal,
                self.shadowing,
            )
        ):
            raise ValueError("Missing practice details")
        # Preserve the byte limit for reports issued before programmes existed.
        exclude = {"programme"} if self.programme is None else set()
        if len(self.model_dump_json(exclude=exclude).encode()) > MAX_BYTES:
            raise ValueError("Report too large")
        return self
