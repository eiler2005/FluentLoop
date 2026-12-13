"""The Telegram guides lead to the private reader without starting a lesson."""

import pytest
from sqlalchemy import select
from test_talk_telegram import _FORUM, _UID, _bot, _buttons, _Event, _tap

from fluentloop.bot import app, handlers, messages, talk
from fluentloop.db.models import PracticeSession, TalkReport
from fluentloop.learning_prefs import set_learning_mode
from fluentloop.users import ensure_user
from fluentloop.vocab_prefs import mark_onboarded


def _check_path(text):
    assert len(text.encode("utf-16-le")) <= 2 * messages.MAX_TELEGRAM_MESSAGE_CHARS
    for marker in (
        "/task",
        "/talk lessons",
        "Читать",
        "Фразы и грамматика",
        "Примеры ответов",
        "Репетиция",
        "Выбрать для Dot",
        "English time. Use my prepared lesson from FluentLoop. Wait for my call.",
        "Finish",
        "Let's wrap up",
        "/talk report",
        "Текст для Dot",
        "/talk import",
        "/lessons",
    ):
        assert marker in text


def _check_public(text, buttons):
    assert "личном чате" in text and "/task" in text
    assert "English time" not in text and "/talk report" not in text
    assert not any(action.startswith("talk:") for action in buttons)


@pytest.mark.parametrize("mode", ["simple", "advanced"])
def test_welcome_and_guide_give_the_real_call_path_in_both_modes(
    db_session, settings, mode
):
    learner = ensure_user(db_session, _UID, settings)
    set_learning_mode(db_session, learner, mode)
    first = handlers.handle_start(db_session, settings, _UID, chat_id=_UID)
    _check_path(first.text)
    if mode == "advanced":
        assert "Pick a few topics" in first.text
        assert "onb:done:topics" in _buttons(first)
    mark_onboarded(db_session, learner)
    welcome = handlers.handle_start(db_session, settings, _UID, chat_id=_UID)
    assert welcome.persistent_keyboard
    assert welcome.simple_keyboard == (mode == "simple")
    _check_path(welcome.text)

    guide = handlers.handle_help(learner)
    _check_path(guide.text)
    assert "/task" in handlers.command_catalog()
    assert {"talk:home", "talk:lessons", "lessons:list", "talk:report"} <= set(
        _buttons(guide)
    )
    home = _tap(db_session, learner, guide, "home")
    assert home.text == talk.handle_talk(db_session, learner).text
    _check_path(home.text)
    catalogue = _tap(db_session, learner, guide, "lessons")
    assert catalogue.text == _tap(db_session, learner, home, "lessons").text
    assert (
        _tap(db_session, learner, guide, "report").text
        == talk.handle_talk(db_session, learner, "report").text
    )
    assert db_session.scalar(select(PracticeSession)) is None
    assert db_session.scalar(select(TalkReport)) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["simple", "advanced"])
async def test_real_help_and_howto_do_not_send_the_private_guide_to_the_forum(
    db_session, settings, monkeypatch, mode
):
    learner = ensure_user(db_session, _UID, settings)
    set_learning_mode(db_session, learner, mode)
    mark_onboarded(db_session, learner)
    bot = await _bot(db_session, settings, monkeypatch)
    pinned = []

    async def record_pin(settings, client, fallback_chat_id, reply):
        pinned.append(reply)

    monkeypatch.setattr(app, "pin_reply", record_pin)
    welcome = handlers.handle_start(db_session, settings, _UID, chat_id=_FORUM)
    _check_public(welcome.text, _buttons(welcome))
    for command in ("/help", "/howto"):
        await bot.on_command(_Event(command))
        dm = bot.sent[-1]
        assert dm.chat_id == _UID
        _check_path(dm.raw_text)
        assert not pinned
        assert b"talk:lessons" in {b.data for row in dm.buttons for b in row}
    assert bot.sent[-1].raw_text == bot.sent[-2].raw_text

    for command in ("/help", "/howto"):
        await bot.on_command(_Event(command, chat_id=_FORUM))
        public = bot.sent[-1]
        assert public.chat_id == _FORUM
        _check_public(
            public.raw_text,
            [b.data.decode() for row in public.buttons or [] for b in row],
        )
        _check_public(pinned[-1].text, _buttons(pinned[-1]))
    assert len(pinned) == 2
