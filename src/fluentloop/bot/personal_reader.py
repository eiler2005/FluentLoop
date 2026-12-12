"""Read approved personal lesson cards in a private chat, without starting practice."""

from sqlalchemy.orm import Session

from fluentloop import talk_lesson
from fluentloop.bot.handlers import (
    BotReply,
    InlineButton,
    _is_adaptive_plan,
    _lesson_preview,
)
from fluentloop.db.models import LearningItem, User
from fluentloop.lesson_plans import lesson_items, lesson_plan_by_id
from fluentloop.outcomes import latest_baseline
from fluentloop.vocab_loop import english_definition
from fluentloop.word_cards import stored_russian, usable_example

_PAGE = 3
_TYPES = {"word", "expression", "chunk", "grammar_rule"}
_BACK = InlineButton("К урокам", "talk:lessons")


def _unavailable() -> BotReply:
    return BotReply(
        "Эта страница недоступна. Выбери урок заново в /talk lessons.",
        buttons=[[_BACK]],
    )


def _card(item: LearningItem, number: int) -> str:
    """Bound even long, user-authored fields on three-card Telegram pages."""
    label = "Грамматика · " if item.type == "grammar_rule" else ""
    lines = [f"{number}. {label}{_lesson_preview(item.text, 390)}"]
    if ru := stored_russian(item):
        lines.append(_lesson_preview(ru, 140))
    if en := english_definition(item):
        lines.append(_lesson_preview(en, 150))
    if example := usable_example(item):
        lines.append("Пример · " + _lesson_preview(example, 230))
    return "\n".join(lines)


def display(session: Session, user: User, plan_id: int, page: int = 0) -> BotReply:
    """Recheck ownership and visibility on each tap. Never embed cards in the prompt."""
    if (
        type(plan_id) is not int
        or not 0 < plan_id < 2**63
        or type(page) is not int
        or page < 0
    ):
        return _unavailable()
    plan = lesson_plan_by_id(session, user, plan_id)
    if plan is None or plan.status != "active":
        return _unavailable()

    items = lesson_items(session, plan)
    if _is_adaptive_plan(session, plan, items):
        return _unavailable()
    baseline = latest_baseline(session, user)
    held = set(baseline.held_out_item_ids or []) if baseline else set()
    cards = [
        item
        for item in items
        if item.user_id == user.id
        and not item.is_template
        and item.type in _TYPES
        and item.id not in held
        and item.text.strip()
    ]
    first = page * _PAGE
    if first >= len(cards):
        return _unavailable()

    buttons = []
    if talk_lesson.matches(session, user, plan):
        if page:
            return _unavailable()
        text = (
            "AI habits · Перед звонком прочитай текст, разбери выражения "
            "и попробуй ответить на вопросы без подсказок."
        )
        buttons.append(
            [InlineButton("Читать AI habits", f"talk:book:{talk_lesson.LESSON_KEY}")]
        )
    else:
        pages = (len(cards) + _PAGE - 1) // _PAGE
        visible = cards[first : first + _PAGE]
        lines = [f"{_lesson_preview(plan.title, 100)} · {page + 1}/{pages}"]
        lines.extend(_card(item, i) for i, item in enumerate(visible, first + 1))
        lines.extend(
            [
                "Репетиция · выбери выражение или правило. Закрой пример и "
                "придумай свой ответ.\nWhen would you use this at work?\n"
                "I’d use it when … For example, I could say, “…”",
                "Для Dot скопируй только запрос ниже. Вставь вместо скобок "
                "2–3 выражения или одно правило без имён и личных данных. "
                "Урок автоматически не отправляется.",
                "English time. Help me practise [your phrases or rule] in a short "
                "workplace role-play. Ask one question at a time and let me try "
                "before giving an example. Wait for my call.",
            ]
        )
        text = "\n\n".join(lines)
        nav = [
            InlineButton(label, f"talk:read:{plan_id}:{number}")
            for number, label in ((page - 1, "Назад"), (page + 1, "Дальше"))
            if 0 <= number < pages
        ]
        if nav:
            buttons.append(nav)

    if len(cards) == len(items):
        buttons.append([InlineButton("Начать письменно", f"lesson:start:{plan.id}")])
    buttons.append([_BACK])
    return BotReply(text, buttons=buttons)
