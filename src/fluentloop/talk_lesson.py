"""The reviewed source pack is independent of every learner's Dot journal."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from fluentloop.adaptive_learning import is_adaptive_item
from fluentloop.db.models import LearningItem, LessonPlan, SourceMaterial, User
from fluentloop.exercises import Exercise
from fluentloop.learning import create_learning_item
from fluentloop.lesson_plans import (
    create_lesson_plan_from_source,
    lesson_items,
    lesson_steps,
)
from fluentloop.materials import store_material
from fluentloop.talk_memory import atomic

_PACK = json.loads(
    (Path(__file__).parent / "seeds/talk_lesson_ai_habits.json").read_text("utf-8")
)
LESSON_KEY = _PACK["key"]
LESSON_TAG = f"talk-lesson:{LESSON_KEY}"


def preview_text() -> str:
    """Show the whole approval scope without creating a source or a session."""
    source = _PACK["source"]
    lines = [
        "AI habits · Как делегировать проверку перед релизом",
        f"Фрагмент {source['range']} · {source['url']}",
        "",
        "Посмотри отрывок. Как проверить работу агента? Перескажи мысль "
        "автора по-английски и предложи свой пример проверки.",
        "",
        "На собеседовании расскажи в двух предложениях, что делала команда, "
        "когда возникла проблема, и какое решение ты принял первым.",
        f"Грамматика · {_PACK['grammar']['text']}",
        "",
        "Фразы для интервью · выделено логическое ударение",
    ]
    for chunk in _PACK["chunks"]:
        stress = chunk["stress"]
        phrase = chunk["text"].replace(stress, stress.upper())
        lines.append(f"• {phrase} — {chunk['ru']}")
    lines.extend(
        [
            "",
            "Запрос для Dot можно скопировать без сохранения. Если добавишь урок "
            "в Telegram, получишь личный план на 15 минут, пять выражений и одно "
            "правило для повторения. Совпадающие карточки сохранят свой прогресс. "
            "Добавление урока не создаёт отчёт о звонке.",
        ]
    )
    return "\n".join(lines)


def dot_prompt() -> str:
    """A self-contained brief for the learner to send to their own Dot."""
    source = _PACK["source"]
    return (
        "English time. Plan a 10-minute IT manager interview. If authorised, "
        "get my FluentLoop context. Use my goals, grammar, vocabulary and next step. "
        "Wait for my call.\n"
        f"Source {source['url']} ({source['range']}). "
        f"Paraphrase: {source['summary']} "
        "Use the note if the clip is unavailable. Never imply you watched it.\n"
        "English only on the call. Revisit up to three phrases in new contexts. "
        "Ask one question at a time and wait. "
        f"Ask: {_PACK['comprehension']} Elicit a short retelling. "
        f"Then interview me: {_PACK['interview']} "
        "Listen for Past Continuous for the background and Past Simple for the "
        f"event and my decision. Follow up: {_PACK['follow_up']} "
        "Give no model before my attempt. Offer at most one correction per turn. "
        f"Possible chunks: {', '.join(c['text'] for c in _PACK['chunks'])}.\n"
        "On “Let's wrap up”, close in 20 seconds. Write a bilingual recap in chat "
        "with stress, actual help, one goal and a revised plan. If permitted, "
        "save only the practice report and verify its receipt. Never send source "
        "text or count preparation as practice."
    )


def _safe_item(item: LearningItem, user: User) -> bool:
    return (
        item.user_id == user.id
        and not item.is_template
        and item.status == "active"
        and not is_adaptive_item(item)
    )


def approve_lesson(session: Session, user: User) -> LessonPlan:
    """Create the personal lesson only after explicit approval of the preview."""
    with atomic(session):
        existing = session.scalar(
            select(LessonPlan)
            .join(SourceMaterial, SourceMaterial.id == LessonPlan.source_material_id)
            .where(
                LessonPlan.user_id == user.id,
                LessonPlan.is_template.is_(False),
                SourceMaterial.user_id == user.id,
                SourceMaterial.summary == LESSON_TAG,
                SourceMaterial.is_template.is_(False),
            )
        )
        if existing:
            if existing.status != "active":
                raise ValueError("Этот урок уже есть в истории. Открой /lessons.")
            return existing

        source = _PACK["source"]
        material = store_material(
            session,
            user,
            f"# {_PACK['title']}\n{source['url']} · {source['range']}\n"
            f"{source['summary']}\n{_PACK['comprehension']}",
            type_="lesson_notes",
        )
        material.summary = LESSON_TAG
        items = []
        grammar = _PACK["grammar"]
        for entry in [*_PACK["chunks"], grammar]:
            item = create_learning_item(
                session,
                user,
                type_="grammar_rule" if entry is grammar else "chunk",
                text=entry["text"],
                meaning=entry["ru"],
                explanation=entry["en"],
                examples=[entry["example"]],
                tags=["interview", "release", LESSON_TAG],
                source_material_id=material.id,
            )
            # Existing items are returned unchanged by create_learning_item.
            if _safe_item(item, user):
                items.append(item)
        if not items:
            raise ValueError("Карточки этого урока недоступны. Проверь /lessons.")
        plan = create_lesson_plan_from_source(session, user, material, items=items)
        plan.title = _PACK["title"]
        plan.topic = _PACK["topic"]
        plan.goal = _PACK["goal"]
        plan.language_focus_json = [grammar["text"]]
        plan.tags_json = [LESSON_TAG, "interview", "release"]
        instructions = {
            "warmup": "Watch the clip or read the short paraphrase below.",
            "input": "Use your own words.",
            "controlled_practice": "Practise the language of release decisions.",
            "grammar_or_mistake_focus": grammar["text"],
            "free_production": "Answer as the manager in a job interview.",
            "recap": "Switch from the interviewer to the customer.",
        }
        for step in lesson_steps(session, plan):
            step.instruction = instructions[step.step_type]
        return plan


def matches(session: Session, user: User, plan: LessonPlan) -> bool:
    if (
        plan.user_id != user.id
        or plan.is_template
        or LESSON_TAG not in (plan.tags_json or [])
        or not plan.source_material_id
    ):
        return False
    source = session.get(SourceMaterial, plan.source_material_id)
    return bool(
        source
        and source.user_id == user.id
        and not source.is_template
        and source.summary == LESSON_TAG
    )


def exercises(session: Session, user: User, plan: LessonPlan) -> list[Exercise]:
    """Original prompts in the 16 standard slots, with at most one review per item."""
    targets = {
        (item.type, item.text): item.id
        for item in lesson_items(session, plan)
        if _safe_item(item, user)
    }
    activities = _PACK["practice"]
    grammar = _PACK["grammar"]
    source = _PACK["source"]

    def task(name: str, kind: str, prompt: str = "") -> Exercise:
        entry = activities[name]
        ids = []
        key = ("grammar_rule", grammar["text"])
        if name == "background" and key in targets:
            ids.append(targets[key])
        return Exercise(
            kind,
            prompt or entry["prompt"],
            entry["answer"],
            entry["hint"],
            grammar["en"]
            if name in {"background", "event", "decision"}
            else entry["hint"],
            ids,
        )

    drills = []
    for chunk in _PACK["chunks"]:
        key = ("chunk", chunk["text"])
        drills.append(
            Exercise(
                "translate",
                f"Give the English expression for «{chunk['ru']}».",
                chunk["text"],
                chunk["en"],
                chunk["example"],
                [targets[key]] if key in targets else [],
            )
        )
    return [
        Exercise(
            "follow_up",
            f"{source['range']} · {source['url']}\n{source['summary']}\n"
            f"{_PACK['comprehension']}",
            "A specific result tells us whether the task passed.",
            "Think about what you could observe.",
            "A pass or fail condition makes delegated work easier to check.",
            [],
        ),
        task("retell", "noticing"),
        task("apply", "follow_up"),
        *drills,
        task("revise", "chunk_builder"),
        task("decide", "sentence_transform"),
        task("background", "grammar_rewrite"),
        task("event", "grammar_rewrite"),
        task("decision", "grammar_rewrite"),
        task("answer", "mini_writing", _PACK["interview"]),
        task("customer", "follow_up", _PACK["follow_up"]),
        task("transfer", "active_recall"),
    ]
