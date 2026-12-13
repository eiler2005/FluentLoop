"""Small projections for Dot. Never export attempts, private lesson text or notes."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timedelta

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from fluentloop import lexical_learning, roadmap_study, talk_memory, talk_preparation
from fluentloop.db.models import (
    GrammarConcept,
    LearningItem,
    LessonPlan,
    MistakePattern,
    TalkObservation,
    TalkReport,
    User,
)
from fluentloop.grammar import SEED_CONCEPTS
from fluentloop.learning import general_practice_item_filter
from fluentloop.outcomes import latest_baseline
from fluentloop.talk_programme import Programme, SessionResult, latest_programme
from fluentloop.talk_schema import RULES, short_text, utc
from fluentloop.vocab_loop import local_date
from fluentloop.workplace_roadmap import get_plan, load_curriculum

_TOPIC_WORDS = (
    "travel",
    "education",
    "culture",
    "books",
    "music",
    "history",
    "news",
    "technology",
    "business",
    "meetings",
    "negotiations",
    "leadership",
    "delivery",
    "incidents",
    "feedback",
    "architecture",
    "teamwork",
    "software",
)


def _topics(session: Session, user: User, requested: str) -> list[str]:
    # Only use curated labels. A lesson title can contain confidential names.
    topics = [requested] if requested else []
    if roadmap_study.enabled(user):
        plan = get_plan(user)
        titles = {m["id"]: m["title_ru"] for m in load_curriculum()["modules"]}
        blocked = set(plan["paused"])
        for question in roadmap_study._quarantined(user):
            parts = question.split(":")
            if len(parts) == 4:
                blocked.add(parts[2])
        for key in [plan["focus"], *plan["order"]]:
            if key and key not in blocked and titles[key] not in topics:
                topics.append(titles[key])
                break
    recent = session.scalars(
        select(LessonPlan.topic)
        .where(
            LessonPlan.user_id == user.id,
            LessonPlan.status == "active",
            LessonPlan.is_template.is_(False),
        )
        .order_by(LessonPlan.id.desc())
        .limit(5)
    )
    for hint in [*recent, *(user.focus_areas or [])]:
        words = set(re.findall(r"[a-z]+", str(hint).lower()))
        topics.extend(word for word in _TOPIC_WORDS if word in words)
    return list(dict.fromkeys([*topics, "everyday life", "client update"]))[:2]


def _grammar_focus(session: Session, user: User) -> list[dict]:
    # Existing high-confidence practice patterns can contribute a public title
    # only. Do not copy their wrong examples or descriptions into the plugin.
    concepts = {name for name, *_ in SEED_CONCEPTS}
    names = session.scalars(
        select(GrammarConcept.title)
        .join(
            MistakePattern,
            MistakePattern.linked_grammar_concept_id == GrammarConcept.id,
        )
        .where(
            MistakePattern.user_id == user.id,
            MistakePattern.linked_learning_item_id.is_(None),
            MistakePattern.status == "active",
            MistakePattern.confidence == "high",
            GrammarConcept.title.in_(concepts),
        )
        .order_by(MistakePattern.event_count.desc(), MistakePattern.id)
    )
    return [{"target": t, "basis": "practice"} for t in dict.fromkeys(names)][:2]


def _words(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def _excluded_phrases(session: Session, user: User) -> set[str]:
    baseline = latest_baseline(session, user)
    held = baseline.held_out_item_ids if baseline else []
    blocked = {
        text.casefold()
        for text in session.scalars(
            select(LearningItem.text).where(
                LearningItem.user_id == user.id,
                (LearningItem.id.in_(held))
                | (~general_practice_item_filter())
                | (LearningItem.status.in_(("archived", "suspended"))),
            )
        )
    }
    quarantined = lexical_learning._quarantined(user)
    if quarantined:
        blocked.update(
            row["headword"].casefold()
            for row in lexical_learning.load_lexicon()["entries"]
            if row["id"] in quarantined
        )
    return {_words(text) for text in blocked}


def _warmup(
    session: Session, user: User, now: datetime
) -> tuple[list[dict], str | None]:
    today = local_date(user, now=now)
    eligible = select(TalkReport).where(
        TalkReport.user_id == user.id,
        TalkReport.status == "recorded",
        TalkReport.context_ok.is_(True),
        TalkReport.ended_at <= now,
    )
    previous = session.scalar(
        eligible.where(TalkReport.local_day < today)
        .order_by(TalkReport.ended_at.desc(), TalkReport.id.desc())
        .limit(1)
    )
    blocked = _excluded_phrases(session, user)
    practised: dict[str, datetime] = {}
    for row in session.scalars(eligible.where(TalkReport.local_day == today)):
        ended = utc(row.ended_at)
        for chunk in row.payload.get("chunks", []):
            key = _words(chunk["text"])
            practised[key] = max(ended, practised.get(key, ended))
    phrases: dict[str, dict] = {}
    requested = session.scalar(
        eligible.where(TalkReport.payload["requested"].as_string().is_not(None))
        .order_by(
            TalkReport.payload["requested_at"].as_string().desc(), TalkReport.id.desc()
        )
        .limit(1)
    )
    observations = list(
        session.scalars(
            select(TalkObservation)
            .where(
                TalkObservation.user_id == user.id,
                TalkObservation.report_id.in_(
                    [r.id for r in (previous, requested) if r]
                ),
            )
            .order_by(TalkObservation.id)
        )
    )
    blocked.update(_words(obs.heard) for obs in observations)

    def safe(text: str) -> bool:
        words = _words(text)
        return bool(words) and not any(
            f" {part} " in f" {words} " for part in blocked if part
        )

    if requested and (
        previous is None
        or datetime.fromisoformat(requested.payload["requested_at"])
        >= utc(previous.ended_at)
    ):
        text = requested.payload["requested"]
        key = _words(text)
        last_use = practised.get(key)
        if safe(text) and (
            last_use is None
            or datetime.fromisoformat(requested.payload["requested_at"]) >= last_use
        ):
            for chunk in requested.payload.get("chunks", []):
                if chunk["text"] == text:
                    phrases[key] = {"text": text, "help": chunk.get("help", "unknown")}
                    break
    if previous is None:
        return list(phrases.values()), None
    payload = previous.payload
    goal = payload.get("next_goal")
    if goal and not safe(goal):
        goal = None
    priority = {p.casefold() for p in payload.get("revisit", [])}
    candidates = list(payload.get("chunks", []))
    recorded = {_words(chunk["text"]): chunk for chunk in candidates}
    # A verified isolated correction is useful even without a recurring focus.
    # Prefer the original chunk's help label if the learner also used it.
    for obs in observations:
        if obs.report_id == previous.id and obs.status == "verified":
            example = {"text": obs.better, "help": "model"}
            candidates.insert(0, recorded.get(_words(obs.better), example))
    for c in sorted(candidates, key=lambda x: x["text"].casefold() not in priority):
        phrase = _words(c["text"])
        if phrase not in practised and safe(c["text"]):
            phrases.setdefault(
                phrase, {"text": c["text"], "help": c.get("help", "unknown")}
            )
    return list(phrases.values())[:3], goal


def context(
    session: Session, user: User, now: datetime, minutes: int, topic: str
) -> dict:
    if type(minutes) is not int or not 5 <= minutes <= 15 or len(topic) > 160:
        raise ValueError("Invalid lesson preferences")
    chunks, goal = _warmup(session, user, now)
    focus = talk_memory.due_focus(session, user, now)
    if len(focus) < 2:
        focus.extend(_grammar_focus(session, user)[: 2 - len(focus)])
    programme = latest_programme(session, user, now)
    level_goal = (
        user.level if re.fullmatch(r"[ABC12+/-]{2,12}", user.level) else "B2+/C1-"
    )
    if programme and programme["target_level"] != "unknown":
        level_goal = programme["target_level"]
    chosen = talk_preparation.selected(session, user, now)
    return {
        **(
            {"prepared_lesson": talk_preparation.public_brief(chosen)} if chosen else {}
        ),
        "minutes": minutes,
        "level_goal": level_goal,
        "local_day": local_date(user, now=now).isoformat(),
        "programme": programme,
        "next_goal": goal,
        "last_chunks": chunks,
        "focus": focus,
        "topics": _topics(session, user, short_text(topic.strip()) if topic else ""),
    }


def _outcome(check: dict) -> str:
    if check["result"] != "used":
        return check["result"]
    help_kind = check.get("help", "unknown")
    return {"none": "unaided", "supplied": "assisted"}.get(help_kind, "unknown")


def _reported_result(row: TalkReport) -> SessionResult | None:
    """Only surface controlled values from a valid programme snapshot."""
    plan = row.payload.get("programme")
    if plan is None:
        return None
    try:
        return Programme.model_validate(plan).last_session
    except ValidationError:
        return None


def _comparisons(outcomes: dict[tuple[str, str, str], dict[str, str]]) -> list[dict]:
    comparisons = []
    for (skill, grammar, challenge), by_day in outcomes.items():
        if len(by_day) < 2:
            continue
        latest, previous = sorted(by_day, reverse=True)[:2]
        comparisons.append(
            {
                "skill": skill,
                "grammar": grammar,
                "challenge": challenge,
                "days": len(by_day),
                "previous": {"day": previous, "outcome": by_day[previous]},
                "latest": {"day": latest, "outcome": by_day[latest]},
            }
        )
    comparisons.sort(key=lambda pair: pair["latest"]["day"], reverse=True)
    return comparisons[:3]


def review(session: Session, user: User, now: datetime, days: int) -> dict:
    if type(days) is not int or days not in (7, 30):
        raise ValueError("Допустимы 7 или 30 дней.")
    end = local_date(user, now=now)
    start = end - timedelta(days=days - 1)
    reports = session.scalars(
        select(TalkReport)
        .where(
            TalkReport.user_id == user.id,
            TalkReport.status == "recorded",
            TalkReport.local_day.between(start, end),
            TalkReport.ended_at <= now,
        )
        .order_by(TalkReport.ended_at.desc(), TalkReport.id.desc())
    )
    counts = dict.fromkeys(
        (
            "unaided",
            "assisted",
            "alternative",
            "needs_help",
            "echo",
            "skipped",
            "unknown",
        ),
        0,
    )
    sources: Counter[str] = Counter()
    examples: list[dict] = []
    challenges = dict.fromkeys(("support", "core", "stretch", "unknown"), 0)
    outcomes: dict[tuple[str, str, str], dict[str, str]] = {}
    for row in reports:
        sources[row.source] += 1
        if not row.context_ok:
            continue
        task = _reported_result(row)
        if task is None or task.challenge is None:
            challenges["unknown"] += 1
        else:
            challenges[task.challenge] += 1
            if task.outcome not in ("unknown", "skipped"):
                key = (task.skill, task.grammar, task.challenge)
                by_day = outcomes.setdefault(key, {})
                # Newest first, so an earlier attempt cannot replace the last.
                by_day.setdefault(row.local_day.isoformat(), task.outcome)
        for check in row.payload.get("checks", []):
            result = _outcome(check)
            counts[result] += 1
            if len(examples) < 5 and check["key"] in RULES:
                examples.append(
                    {
                        "day": row.local_day.isoformat(),
                        "target": RULES[check["key"]],
                        "result": result,
                        "source": row.source,
                        "help": check["help"],
                    }
                )
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "reports": sources.total(),
        "sources": dict(sources),
        "external_only": True,
        "checks": counts,
        "attempted": sum(counts.values()) - counts["unknown"] - counts["skipped"],
        "examples": examples,
        "progress": {"challenges": challenges, "comparisons": _comparisons(outcomes)},
    }
