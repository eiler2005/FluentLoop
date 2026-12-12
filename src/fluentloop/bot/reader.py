"""Private, stateless preparation before a call. No answer capture or grading."""

from __future__ import annotations

from sqlalchemy.orm import Session

from fluentloop import talk_lesson as lesson
from fluentloop import talk_preparation as prep
from fluentloop.bot.handlers import BotReply, InlineButton
from fluentloop.db.models import User, utc_now

_STALE = "Урок или подключение изменились. Открой /talk lessons заново."
_START = "English time. Use my prepared lesson from FluentLoop. Wait for my call."


def _button(text: str, action: str) -> InlineButton:
    return InlineButton(text, "talk:" + action)


def catalogue(session: Session, user: User) -> BotReply:
    active = prep.selected(session, user, utc_now())
    lines = [
        "Уроки с Dot · от текста к разговору",
        "Выбери тему. Прочитай короткий текст, разбери пять фраз и правило. "
        "Сравни свой ответ с примером или сразу переходи к звонку.",
    ]
    rows = []
    for i, (key, card) in enumerate(prep.CARDS.items(), 1):
        title = f"{i}. {card['title']}"
        stamp = card.get("source", card)["range"]
        tag = " · выбран для Dot" if key == active else ""
        lines.append(f"{title}{tag}\n{stamp} · {prep.public_brief(key)['grammar']}")
        rows.append([_button(title, f"book:{key}")])
    rows.extend(
        [
            [InlineButton("Мои уроки", "lessons:list"), _button("Своя тема", "topic")],
            [_button("К разговорной практике", "home")],
        ]
    )
    return BotReply("\n\n".join(lines), buttons=rows)


def _models(card: dict) -> str:
    lines = ["Сравни со своим вариантом. Можно ответить и другими словами."]
    for turn in card["rounds"]:
        lines.append(f"{turn['question']}\n“{turn['answer']}”\n{turn['why']}")
    return "\n\n".join(lines)


def _language(card: dict) -> str:
    lines = ["Пять выражений · выдели голосом слова, написанные заглавными"]
    for i, chunk in enumerate(card["chunks"], 1):
        stress = chunk["stress"]
        phrase = chunk["text"].replace(stress, stress.upper())
        lines.append(f"{i}. {phrase} — {chunk['ru']}\n{chunk['example']}")
    lines.append(f"{card['grammar']}\n{card['rule_ru']}")
    return "\n\n".join(lines)


def _prompt(key: str) -> str:
    if key == lesson.LESSON_KEY:
        return lesson.dot_prompt()
    pack = prep.public_brief(key)
    return (
        "English time. Use my authorised FluentLoop context if available. "
        "Wait for my call. Speak English only. Ask me to retell this idea, "
        f"then role-play a variation on {pack['title']}. {pack['idea']}\n"
        f"Question to adapt: {pack['question']}\n"
        f"Focus on {pack['grammar']}. Options: {', '.join(pack['phrases'])}.\n"
        "Change one detail. Wait for my answer before giving an example. "
        "One correction at most per turn. At wrap-up report only what we "
        "actually practised, if authorised."
    )


def page(session: Session, user: User, key: str, view: str) -> BotReply:
    if key not in prep.CARDS:
        raise ValueError(_STALE)
    card = prep.CARDS[key]
    primary = key == lesson.LESSON_KEY
    if view == "copy":
        return BotReply(_prompt(key), buttons=[[_button("К уроку", f"book:{key}")]])
    if view == "preview" and primary:
        text = (
            lesson.preview_text()
            + "\n\nДля другой темы напиши /talk lesson Переговоры о сроках."
        )
    elif view == "book":
        text = (
            lesson.read_text()
            if primary
            else (
                f"{card['title']} · {card['range']}\n{card['url']}\n\n"
                f"{card['summary_ru']}\n\n{card['text']}\n\n"
                f"Ответь вслух\n{card['rounds'][0]['question']}"
            )
        )
    elif view == "language":
        text = lesson.vocabulary_text() if primary else _language(card)
    elif view == "models":
        text = lesson.examples_text() if primary else _models(card)
    else:
        raise ValueError(_STALE)
    rows = [
        [
            _button("Читать", f"book:{key}"),
            _button("Фразы и грамматика", f"language:{key}"),
        ],
        [
            _button("Примеры ответов", f"models:{key}"),
            _button("Репетиция", f"try:{key}:0"),
        ],
    ]
    handoff = [
        _button("Текст для Dot", "prompt" if view == "preview" else f"copy:{key}")
    ]
    guard = prep.connected(session, user)
    if guard:
        active = prep.selected(session, user, utc_now()) == key
        handoff.insert(
            0,
            _button(
                "Выбран для Dot" if active else "Выбрать для Dot",
                f"chosen:{key}" if active else f"choose:{key}:{guard}",
            ),
        )
    else:
        handoff.append(_button("Связать Dot", "connect"))
    rows.append(handoff)
    if primary:
        # Approval is only available after the preview has described its scope.
        rows.append(
            [
                _button("Добавить в мои уроки", f"addlesson:{key}:{user.id}")
                if view == "preview"
                else _button("Письменный урок · обзор", "lesson")
            ]
        )
    rows.append([_button("Все уроки", "lessons")])
    return BotReply(text, buttons=rows)


def rehearse(key: str, index: int, step: str) -> BotReply:
    if key not in prep.CARDS:
        raise ValueError(_STALE)
    turns = lesson.rounds() if key == lesson.LESSON_KEY else prep.CARDS[key]["rounds"]
    if not 0 <= index < len(turns):
        raise ValueError(_STALE)
    turn = turns[index]
    text = f"Репетиция · {index + 1} из {len(turns)}\n\n{turn['question']}\n\n"
    rows = []
    if step == "answer":
        text += f"Возможный ответ\n“{turn['answer']}”\n\n{turn['why']}"
        rows.append([_button("Попробовать ещё раз", f"try:{key}:{index}")])
    else:
        text += "Ответь вслух или в заметках. Бот не ждёт сообщения."
        row = []
        if step == "hint":
            text += "\n\n" + turn["hint"]
        else:
            row.append(_button("Подсказка", f"hint:{key}:{index}"))
        row.append(_button("Показать ответ", f"answer:{key}:{index}"))
        rows.append(row)
    if index + 1 < len(turns):
        rows.append([_button("Следующий вопрос", f"try:{key}:{index + 1}")])
    else:
        text += "\n\nВернись к уроку, чтобы выбрать его для звонка."
    rows.append([_button("К уроку", f"book:{key}"), _button("Все уроки", "lessons")])
    return BotReply(text, buttons=rows)


def handoff(
    session: Session, user: User, key: str, action: str, guard: str | None = None
) -> BotReply:
    if key not in prep.CARDS:
        raise ValueError(_STALE)
    binding = prep.connected(session, user)
    if not binding or (action != "chosen" and guard != binding):
        raise ValueError(_STALE)
    if action == "choose":
        prep.choose(session, user, key, expected_grant=guard)
    elif prep.selected(session, user, utc_now()) != key:
        raise ValueError(_STALE)
    elif action == "unpick":
        prep.choose(session, user, None, expected_grant=guard, clearing=key)
        return catalogue(session, user)
    return BotReply(
        f"Выбрано для Dot · {prep.CARDS[key]['title']}\n\n"
        "Перед звонком отправь в чат Dot\n\n"
        + _START
        + "\n\nДождись названия темы и позвони. "
        "Если Dot не видит урок, скопируй «Текст для Dot»."
        "\n\nПри следующем запросе Dot получит тему, идею, фразы, грамматику и вопрос. "
        "Выбор действует 24 часа или до первого отчёта от Dot. "
        "В конце скажи «Let's wrap up». Итог в /talk report.",
        buttons=[
            [
                _button("Текст для Dot", f"copy:{key}"),
                _button("Снять выбор", f"unpick:{key}:{binding}"),
            ],
            [_button("К уроку", f"book:{key}"), _button("Все уроки", "lessons")],
        ],
    )
