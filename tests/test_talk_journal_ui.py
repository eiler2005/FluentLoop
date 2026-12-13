"""Private conversation history and like-for-like progress in Telegram."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from test_talk_telegram import _FORUM, _UID, _bot, _buttons, _Event, _tap

from fluentloop import talk_memory, talk_service
from fluentloop.bot import talk
from fluentloop.users import ensure_user

NOW = datetime(2026, 12, 12, 21, 20, tzinfo=UTC)


@pytest.fixture
def learner(db_session, settings, monkeypatch):
    monkeypatch.setattr(talk, "utc_now", lambda: NOW)
    monkeypatch.setattr(talk_service, "utc_now", lambda: NOW)
    user = ensure_user(db_session, _UID, settings)
    user.timezone = "Europe/Moscow"
    return user


def _lesson(
    session,
    user,
    topic,
    *,
    days=0,
    challenge=None,
    outcome="unaided",
    draft=False,
    **fields,
):
    plan = json.loads(talk_service.teacher_text().splitlines()[-1])["programme"]
    plan["last_session"].update(
        scenario="discussion", skill="compare", grammar="linkers", outcome=outcome
    )
    if challenge:
        plan["last_session"]["challenge"] = challenge
    payload = {
        "topic": topic,
        "success": "Compared two proposals.",
        "programme": plan,
        **fields,
    }
    report = talk_service.import_report(
        session,
        user,
        json.dumps(payload, ensure_ascii=False),
        now=NOW - timedelta(days=days),
    )
    if not draft:
        talk_service.accept_report(
            session, user, report.id, talk_memory.revision(session, user)
        )
    return report


async def test_journal_command_is_private_and_memory_still_works(
    db_session, settings, monkeypatch
):
    bot = await _bot(db_session, settings, monkeypatch)
    public = _Event("/talk journal", chat_id=_FORUM)
    await bot.on_command(public)
    assert "личном" in public.answers[-1] and not bot.sent
    await bot.on_command(_Event("/talk journal"))
    assert "Пока нет разговоров" in bot.sent[-1].raw_text
    await bot.on_command(_Event("/talk memory"))
    assert bot.sent[-1].raw_text == bot.sent[-2].raw_text


def test_journal_shows_recorded_task_draft_legacy_and_owner_only(
    db_session, settings, learner
):
    peer = ensure_user(db_session, 2, settings)
    _lesson(db_session, peer, "Other learner")
    _lesson(db_session, learner, "Older discussion", days=2, outcome="assisted")
    _lesson(db_session, learner, "Rehearsal", days=1, challenge="support", draft=True)
    current = _lesson(
        db_session,
        learner,
        "Supply and demand",
        challenge="stretch",
        outcome="assisted",
        next_goal="Explain the trade-off without a cue.",
    )
    menu = talk.handle_talk(db_session, learner)
    assert any(b.text == "Журнал уроков" for row in menu.buttons for b in row)
    journal = _tap(db_session, learner, menu, "memory")
    assert journal.text == talk.handle_talk(db_session, learner, "journal").text
    assert "Other learner" not in journal.text
    assert "13.12.2026 · Supply and demand" in journal.text
    assert "Свободная дискуссия · сравнить варианты · Linkers" in journal.text
    assert "Сложность · сложнее (+1) · с подсказкой" in journal.text
    assert "Дальше · Explain the trade-off without a cue." in journal.text
    assert "Черновик · 12.12.2026 · Rehearsal" in journal.text
    assert "Сложность · проще · самостоятельно" in journal.text
    assert "Сложность · — · с подсказкой" in journal.text
    assert (
        "Сложность · сложнее (+1)"
        in _tap(db_session, learner, journal, f"report:{current.id}").text
    )
    assert (
        "Supply and demand"
        not in _tap(db_session, peer, journal, f"report:{current.id}").text
    )


def test_journal_reviews_compare_matching_days_and_recompute_after_dispute(
    db_session, learner
):
    _lesson(
        db_session, learner, "Earlier", days=9, challenge="core", outcome="assisted"
    )
    _lesson(db_session, learner, "Harder", days=2, challenge="stretch")
    _lesson(
        db_session,
        learner,
        "Today",
        challenge="core",
        corrections=[{"turn": "a", "heard": "discuss about", "better": "discuss"}],
        next_goal="Compare two public services.",
    )
    _lesson(db_session, learner, "Draft", days=1, challenge="core", draft=True)
    menu = talk.handle_talk(db_session, learner, "journal")
    week = _tap(db_session, learner, menu, "review:7")
    assert "хотя бы два дня" in week.text and "На своём уровне · 1" in week.text
    assert "Сложнее (+1) · 1" in week.text
    month = _tap(db_session, learner, menu, "review:30")
    assert "Сравнить варианты · Linkers · на своём уровне" in month.text
    assert "Дней с таким заданием · 2" in month.text
    assert "04.12.2026 · с подсказкой" in month.text
    assert "13.12.2026 · самостоятельно" in month.text
    assert _tap(db_session, learner, month, "memory").text == menu.text
    report = talk.handle_talk(db_session, learner, "report")
    _tap(db_session, learner, report, "dispute:")
    updated = talk.handle_talk(db_session, learner, "journal")
    assert "Исключено из сравнения" in updated.text
    assert "Compare two public services." not in updated.text
    assert "хотя бы два дня" in _tap(db_session, learner, updated, "review:30").text


def test_journal_pages_bound_unicode_previews_and_keep_original_reports(
    db_session, learner
):
    long_text = "🌿" * 159
    for day in range(6):
        _lesson(
            db_session,
            learner,
            f"{day}{long_text}",
            days=day,
            challenge="stretch",
            success=long_text,
            next_goal=long_text,
        )
    page = talk.handle_talk(db_session, learner, "journal")
    assert len(page.text.encode("utf-16-le")) <= 4096 * 2
    assert len([b for b in _buttons(page) if b.startswith("talk:report:")]) == 5
    older = _tap(db_session, learner, page, "memory:1")
    assert "5🌿" in older.text and "5🌿" not in page.text
    assert _tap(db_session, learner, older, "memory:0").text == page.text
    assert f"5{long_text}" in _tap(db_session, learner, older, "report:").text
