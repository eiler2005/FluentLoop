"""The reviewed source pack is independent of every learner's Dot journal."""

from __future__ import annotations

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
from fluentloop.talk_preparation import RELEASE as _PACK

LESSON_KEY = _PACK["key"]
LESSON_TAG = f"talk-lesson:{LESSON_KEY}"


def _phrase(chunk: dict[str, str]) -> str:
    stress = chunk["stress"]
    return chunk["text"].replace(stress, stress.upper()) + " — " + chunk["ru"]


def read_text() -> str:
    """Keep the interview open so the learner can decide before seeing a model."""
    source, reading = _PACK["source"], _PACK["reading"]
    return (
        f"{_PACK['title']} · 2 минуты\n"
        f"Фрагмент {source['range']} · {source['url']}\n\n"
        f"Идея из видео · адаптированный текст\n{reading['idea']}\n\n"
        "Твоя роль · руководитель команды в вымышленной ситуации\n"
        f"{reading['setup']} {reading['discovery']} {reading['stakes']}\n\n"
        "Закрой текст и ответь вслух\n"
        f"1. {_PACK['comprehension']}\n"
        f"2. {reading['decision']}\n\n"
        "В звонке представь, что это уже произошло. Расскажи, что команда "
        "делала в тот момент (Past Continuous), что случилось и какое решение "
        "ты принял (Past Simple). Попробуй уложиться в два предложения."
    )


def vocabulary_text() -> str:
    """Stress marks are models for practice, not pronunciation judgements."""
    lines = ["Фразы для интервью · выдели голосом слова, написанные заглавными"]
    for i, chunk in enumerate(_PACK["chunks"], 1):
        lines.append(f"{i}. {_phrase(chunk)}\n{chunk['example']}")
    grammar = _PACK["grammar"]
    lines.extend(
        [
            f"{grammar['text']}\n{grammar['example']}",
            "We were testing — проверка уже шла. The page froze — в этот "
            "момент страница зависла. Сравни с We tested the new build — "
            "здесь ты сообщаешь о проверке как о завершённом действии.",
            "Теперь замени страницу входа на экран оплаты. Как бы ты "
            "рассказал о проблеме коллеге?",
        ]
    )
    return "\n\n".join(lines)


def rounds() -> list[dict[str, str]]:
    """Three optional rehearsal turns, also used to render the worked examples."""
    practice = _PACK["practice"]
    return [
        {
            "question": "How would you explain the speaker’s idea to a teammate?",
            "hint": "Дай коллеге один совет. Начни с глагола в повелительной "
            "форме и свяжи проверку результата с самостоятельной работой.",
            "answer": practice["retell"]["answer"],
            "why": "On its own — самостоятельно. В одном предложении есть и "
            "действие, и момент, когда агент сможет работать без тебя.",
        },
        {
            "question": _PACK["interview"],
            "hint": "Ответь в двух предложениях. Покажи фон через was/were + "
            "глагол с -ing. Для события и первого решения используй Past Simple.",
            "answer": practice["answer"]["answer"],
            "why": "Were testing задаёт фон, failed называет событие, I paused "
            "показывает твоё решение.",
        },
        {
            "question": _PACK["follow_up"],
            "hint": "Сначала объясни причину решения и его пользу для клиента. "
            "Затем через I’ll пообещай следующий шаг и назови срок.",
            "answer": practice["customer"]["answer"],
            "why": "By noon — не позднее полудня. Клиент знает, когда ждать "
            "новостей, даже если срок исправления пока неизвестен.",
        },
    ]


def examples_text() -> str:
    """Optional models from the pack, distinct from evidence of actual practice."""
    titles = (
        "Идея для коллеги",
        "Собеседование",
        "Разговор с заказчиком",
        "Проверка работы ИИ",
        "Ответственность за релиз",
    )
    lines = [
        "Пять примеров · сначала попробуй сам\n"
        "Это образцы для тренировки. Просмотр не засчитывается как практика."
    ]
    examples = rounds() + _PACK["extra_examples"]
    for i, (title, turn) in enumerate(zip(titles, examples, strict=True), 1):
        lines.append(
            f"{i}. {title}\n{turn['question']}\n“{turn['answer']}”\n{turn['why']}"
        )
    lines.append("Отложи примеры. Теперь расскажи о кнопке оплаты своими словами.")
    return "\n\n".join(lines)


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
    lines.extend(f"• {_phrase(chunk)}" for chunk in _PACK["chunks"])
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
        "get my FluentLoop context and adapt to my goals and levels. "
        "Wait for my call.\n"
        f"Telegram reading based on {source['url']} ({source['range']}). "
        f"Use this paraphrase without claiming you watched it: {source['summary']} "
        f"Fictional checkout case: {_PACK['reading']['discovery']}\n"
        "Speak English only. Revisit up to three prior phrases in new contexts. "
        "Ask one question at a time and wait. Ask me to retell the idea from "
        f"memory first. {_PACK['comprehension']} "
        f"Interview me about the case: {_PACK['interview']} "
        "Listen for Past Continuous (background) and Past Simple (event, decision). "
        f"{_PACK['follow_up']} "
        "No model before my attempt. At most one correction per turn. "
        f"Options: {', '.join(c['text'] for c in _PACK['chunks'])}.\n"
        "On “Let's wrap up”, close in 20 seconds. Write a bilingual recap in chat "
        "with stress, help, one goal and a revised plan. If authorised, save only "
        "actual practice and verify its receipt. Exclude source text, reading and "
        "unpractised models."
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
