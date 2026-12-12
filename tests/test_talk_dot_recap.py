"""Offline imports from a tutor's written recap, with or without Markdown."""

from datetime import UTC, datetime

import pytest

from fluentloop.talk_import import parse_import

_RECEIVED = datetime(2026, 6, 2, 8, 15, tzinfo=UTC)
_RECAP = """Итог занятия.

**1 июня · English Tutor**
**Тема:** прогулка по саду.
**Что получилось.** После подсказок ты нашёл удачный оборот.
Подробности: это не отдельный результат проверки.

**6 фраз для повторения** (жирным выделено логическое ударение):
- Let's meet **at the gate**. — Встретимся у ворот.
• The **roses** are in bloom. — Розы цветут.
* The path is **muddy**. — Дорожка грязная.
4. Can we take a **shortcut**? — Можем срезать путь?
5) I’ll **bring** a map. — Я принесу карту.
Watch your step. — Смотри под ноги.

**Было → естественнее**
• “roses is blooming” → “roses are blooming”
- «it depends of the rain» → «it depends on the rain»
- "discuss about the route" -> "discuss the route"

**Главное из грамматики:** Согласуй число.
**Микроцель на следующий урок:** Предложи путь: укажи два ориентира.
Во FluentLoop отчёт не загружен.
"""


@pytest.mark.parametrize("markdown", [True, False])
def test_import_formatted_tutor_recap_without_guessing_evidence(markdown):
    recap = _RECAP if markdown else _RECAP.replace("**", "")
    report = parse_import(recap, _RECEIVED)
    assert report.source == "manual" and report.ended_at == _RECEIVED
    assert report.topic == "прогулка по саду."
    assert report.next_goal == "Предложи путь: укажи два ориентира."
    assert len(report.chunks) == 6 and all(c.ru for c in report.chunks)
    assert report.chunks[0].text == "Let's meet at the gate."
    assert report.chunks[0].stress == ("at the gate" if markdown else None)
    assert report.chunks[-1].stress is None
    assert all(c.help == c.speaker == c.result == "unknown" for c in report.chunks)
    assert not report.success and not report.checks and not report.revisit
    assert [c.key for c in report.corrections] == [
        "other",
        "depend.on",
        "discuss.object",
    ]
    assert report.corrections[0].heard == "roses is blooming"
    assert report.corrections[1].better == "it depends on the rain"
    assert all(c.certainty == "reported" for c in report.corrections)
    saved = report.model_dump_json()
    assert all(
        fragment not in saved
        for fragment in ("Подробности", "грамматики", "FluentLoop")
    )


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("6 фраз", "5 фраз"),
        ("прогулка по саду.", "https://example.invalid/"),
        ("Watch your step.", "Заметка: посторонний текст"),
        ("**Было → естественнее**", "Комментарий: здесь нет правок"),
        ("roses are blooming", "roses are blooming → another"),
        ("Предложи путь: укажи два ориентира.", ""),
        ("Во FluentLoop отчёт не загружен.", "Тема: второй урок"),
    ],
)
def test_incomplete_or_ambiguous_dot_recap_is_rejected(before, after):
    with pytest.raises(ValueError, match="Проверьте итог"):
        parse_import(_RECAP.replace(before, after), _RECEIVED)
