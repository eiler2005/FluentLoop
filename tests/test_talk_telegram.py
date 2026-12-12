"""EPIC-31. Real services, in-memory SQLite, Telegram transport offline."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from fluentloop import talk_auth as auth
from fluentloop import talk_memory as memory
from fluentloop.bot import app, talk
from fluentloop.bot.handlers import command_catalog
from fluentloop.bot.state import StateStore
from fluentloop.db.models import (
    LearningItem,
    PracticeSession,
    TalkObservation,
    TalkPattern,
    TalkReport,
    utc_now,
)
from fluentloop.learning_prefs import set_learning_mode
from fluentloop.talk_programme import set_programme
from fluentloop.talk_service import teacher_text
from fluentloop.telegram_bot_api import BOT_COMMANDS
from fluentloop.users import ensure_user
from fluentloop.vocab_loop import local_date

_UID = 123456789
_FORUM = -1001234567890
_REPORT = (
    "Тема: Бюджет\nФразы: flag a RISK — обозначить риск | go up\n"
    "С подсказкой: go up\nБыло: costs grow up → costs go up\n"
    "Цель: Explain a cost increase."
)


@pytest.fixture()
def learner(db_session, settings):
    return ensure_user(db_session, _UID, settings)


def _buttons(reply):
    data = [b.data for row in reply.buttons or [] for b in row]
    assert all(len(value.encode()) <= 64 for value in data)
    assert reply.parse_mode is None
    return data


def _find(reply, prefix):
    return next(v for v in _buttons(reply) if v.startswith("talk:" + prefix))


def _tap(session, learner, reply, prefix):
    return talk.handle_callback(session, learner, _find(reply, prefix))


def _import(session, learner, text=_REPORT):
    assert talk.handle_talk(session, learner, "import").force_reply
    talk.bind_prompt(session, learner, 42)
    return talk.handle_reply(session, learner, text, 42)


def test_talk_menu_and_aliases(db_session, learner, monkeypatch):
    assert "talk" in dict(BOT_COMMANDS)
    assert "/talk" in command_catalog()
    menu = talk.handle_talk(db_session, learner)
    assert "English time" in _tap(db_session, learner, menu, "brief").text
    teacher = _tap(db_session, learner, menu, "teacher")
    assert teacher.text == talk.handle_talk(db_session, learner, "teacher").text
    assert 400 < len(teacher.text) < 4096
    assert teacher.parse_mode is None
    review = _tap(db_session, learner, menu, "review")
    assert "7 дней" in review.text
    assert "30 дней" in _tap(db_session, learner, review, "review:30").text
    monkeypatch.delenv("FLUENTLOOP_TALK_MCP_ENABLED", raising=False)
    assert "/talk import" in _tap(db_session, learner, menu, "connect").text


@pytest.mark.parametrize("mode", ["simple", "advanced"])
def test_programme_preview_active_plan_and_private_history(
    db_session, learner, settings, mode
):
    set_learning_mode(db_session, learner, mode)
    peer = ensure_user(db_session, 2, settings)
    menu = talk.handle_talk(db_session, learner)
    brief = _tap(db_session, learner, menu, "brief")
    assert "talk:plan" in _buttons(menu) and "talk:plan" in _buttons(brief)
    empty = _tap(db_session, learner, menu, "plan")
    assert "программы пока нет" in empty.text
    assert "talk:clearplan" not in _buttons(empty)
    example = teacher_text().splitlines()[-1]
    assert talk.looks_like_recap(example)
    assert talk.looks_like_recap('{"programme": {}}')
    draft = _import(db_session, learner, example)
    preview = _tap(db_session, learner, draft, "plan:")
    assert "Черновик" in preview.text and "ИТ-менеджер" in preview.text
    assert "talk:clearplan" not in _buttons(preview)
    assert talk.handle_talk(db_session, learner, "plan").text == empty.text
    assert "ИТ-менеджер" not in _tap(db_session, peer, draft, "plan:").text
    accepted = _tap(
        db_session, learner, _tap(db_session, learner, preview, "report:"), "accept:"
    )
    active = _tap(db_session, learner, brief, "plan")
    assert active.text == talk.handle_talk(db_session, learner, "plan").text
    for label in (
        "ИТ-менеджер",
        "собеседования, переговоры",
        "Исходный уровень · B1/B2",
        "Грамматика · B1+",
        "Словарный запас · B2",
        "Целевой уровень · B2+",
        "Past Simple · с подсказкой",
        "1. Собеседование · рассказать о случае · Past Simple",
        "2. Переговоры · убедить собеседника · Conditionals",
        "3. Встреча один на один · делегировать задачу · Modals",
    ):
        assert label in active.text
    assert talk.handle_talk(db_session, peer, "plan").text == empty.text
    _tap(db_session, learner, _tap(db_session, learner, accepted, "forget:"), "erase:")
    assert talk.handle_talk(db_session, learner, "plan").text == empty.text
    assert "ИТ-менеджер" not in _tap(db_session, learner, accepted, "plan:").text
    assert db_session.scalar(select(LearningItem)) is None
    assert db_session.scalar(select(PracticeSession)) is None


def test_starter_plan_is_visible_before_practice_and_does_not_create_history(
    db_session, learner
):
    profile = json.loads(teacher_text().splitlines()[-1])["programme"]
    profile.pop("last_session")
    set_programme(db_session, learner, profile)
    brief = talk.handle_talk(db_session, learner, "brief")
    assert brief.text.splitlines()[0].endswith("B2+")
    plan = _tap(db_session, learner, brief, "plan")
    assert "1. Собеседование" in plan.text and "По отчёту" not in plan.text
    clear = _tap(db_session, learner, plan, "clearplan")
    _tap(db_session, learner, clear, "hide:")
    assert "программы пока нет" in talk.handle_talk(db_session, learner, "plan").text
    assert db_session.scalar(select(TalkReport)) is None


def test_plan_clear_requires_a_fresh_owner_confirmation_and_preserves_reports(
    db_session, learner, settings
):
    raw = json.loads(teacher_text().splitlines()[-1])
    raw["programme"].update(starting_level="unknown", target_level="unknown")
    raw["programme"].pop("last_session")
    raw["programme"].pop("grammar_level")
    draft = _import(db_session, learner, json.dumps(raw))
    accepted = _tap(db_session, learner, draft, "accept:")
    active = talk.handle_talk(db_session, learner, "plan")
    assert "Словарный запас · B2" in active.text and "unknown" not in active.text
    assert "Грамматика ·" not in active.text and "По отчёту" not in active.text
    confirm = _tap(db_session, learner, active, "clearplan")
    assert "В истории останутся отчёты" in confirm.text
    assert confirm.text == talk.handle_talk(db_session, learner, "plan clear").text
    assert _tap(db_session, learner, confirm, "plan").text == active.text
    peer = ensure_user(db_session, 2, settings)
    assert "Программа скрыта" not in _tap(db_session, peer, confirm, "hide:").text
    _tap(db_session, learner, _import(db_session, learner), "accept:")
    assert "Программа скрыта" not in _tap(db_session, learner, confirm, "hide:").text
    assert talk.handle_talk(db_session, learner, "plan").text == active.text
    fresh = talk.handle_talk(db_session, learner, "plan clear")
    cleared = _tap(db_session, learner, fresh, "hide:")
    assert "Программа скрыта" in cleared.text
    assert "программы пока нет" in _tap(db_session, learner, cleared, "plan").text
    assert "Словарный запас · B2" in _tap(db_session, learner, accepted, "plan:").text
    assert "Программа скрыта" not in _tap(db_session, learner, fresh, "hide:").text
    assert len(db_session.scalars(select(TalkReport)).all()) == 2


@pytest.mark.parametrize("mode", ["simple", "advanced"])
def test_accept_is_separate_from_verification_revisit_and_add(
    db_session, learner, mode
):
    set_learning_mode(db_session, learner, mode)
    draft = _import(db_session, learner)
    assert "Черновик" in draft.text and "с подсказкой" in draft.text
    assert not any(b.startswith("talk:verify:") for b in _buttons(draft))
    preview = _tap(db_session, learner, draft, "chunk:")
    assert "обозначить риск" in preview.text
    assert not any(b.startswith("talk:add:") for b in _buttons(preview))
    obs = db_session.scalar(select(TalkObservation))
    report = db_session.scalar(select(TalkReport))
    assert report.status == "pending"
    version = memory.revision(db_session, learner)
    talk.handle_callback(db_session, learner, f"talk:add:{report.id}:0:{version}")
    assert memory.revision(db_session, learner) == version
    accepted = _tap(db_session, learner, draft, "accept:")
    assert report.status == "recorded" and obs.status == "reported"
    assert not _tap(db_session, learner, draft, "accept:").text.startswith(
        "Внешний отчёт"
    )
    chunk = _tap(db_session, learner, accepted, "chunk:")
    assert "Акцент · RISK" in chunk.text
    _tap(db_session, learner, chunk, "revisit:")
    assert report.payload["requested"] == "flag a RISK"
    _tap(db_session, learner, chunk, "add:")  # old keyboard
    assert db_session.scalar(select(LearningItem)) is None
    chunk = _tap(db_session, learner, accepted, "chunk:")
    _tap(db_session, learner, chunk, "add:")
    _tap(db_session, learner, chunk, "add:")
    item = db_session.scalars(select(LearningItem)).one()
    assert (item.user_id, item.type, item.text, item.meaning) == (
        learner.id,
        "chunk",
        "flag a RISK",
        "обозначить риск",
    )
    assert obs.status == "reported"


def test_review_correct_and_dispute_without_trusting_unclear_audio(db_session, learner):
    draft = _import(
        db_session,
        learner,
        json.dumps(
            {
                "topic": "Клиент",
                "shadowing": {"repeats": 2, "audio_observation": "Rhythm improved"},
                "checks": [
                    {"key": "costs.increase", "result": "echo", "help": "model"}
                ],
                "corrections": [
                    {
                        "turn": "one",
                        "key": "costs.increase",
                        "kind": "collocation",
                        "heard": "prices grow up",
                        "better": "costs go up",
                        "certainty": "unclear",
                    }
                ],
            }
        ),
    )
    assert "Rhythm improved" in draft.text and "повтор за учителем" in draft.text
    ready = _tap(db_session, learner, draft, "accept:")
    assert "уточнить" in ready.text
    assert not any(b.startswith("talk:verify:") for b in _buttons(ready))
    prompt = _tap(db_session, learner, ready, "edit:")
    assert prompt.force_reply
    talk.bind_prompt(db_session, learner, 83)
    corrected = talk.handle_reply(
        db_session, learner, "costs grow up -> costs rise", 83
    )
    obs = db_session.scalar(select(TalkObservation))
    assert obs.status == "reported" and obs.better == "costs rise"
    confirmed = _tap(db_session, learner, corrected, "verify:")
    assert obs.status == "verified"
    _tap(db_session, learner, corrected, "dispute:")
    assert obs.status == "verified"
    disputed = _tap(db_session, learner, confirmed, "dispute:")
    assert obs.status == "disputed" and "оспорено" in disputed.text
    assert "prices grow up" not in disputed.text


def test_distinct_examples_can_be_reviewed_then_focused_and_ignored(
    db_session, learner
):
    for i in range(3):
        draft = _import(db_session, learner, _REPORT.replace("Бюджет", f"Расходы {i}"))
        ready = _tap(db_session, learner, draft, "accept:")
    group = _tap(db_session, learner, ready, "similar:")
    assert group.text.count("costs grow up") == 3
    assert db_session.scalar(select(TalkPattern)) is None
    patterns = _tap(db_session, learner, group, "group:")
    pattern = db_session.scalars(select(TalkPattern)).one()
    assert pattern.event_count == 3 and pattern.confidence == "low"
    examples = _tap(db_session, learner, patterns, "examples:")
    assert examples.text.count("costs grow up") == 3
    focused = _tap(db_session, learner, patterns, "focus:")
    assert pattern.confidence == "high"
    hidden = _tap(db_session, learner, focused, "ignore:")
    assert pattern.status == "archived"
    assert "Предложение" not in hidden.text and "В фокусе" not in hidden.text
    assert "costs grow up" not in _tap(db_session, learner, patterns, "examples:").text


def test_next_day_private_brief_after_manual_import_and_restart(
    db_session, learner, settings
):
    draft = _import(
        db_session,
        learner,
        json.dumps(
            {
                "ended_at": (utc_now() - timedelta(days=1)).isoformat(),
                "topic": "Budget",
                "next_goal": "Explain a budget cut",
                "chunks": [{"text": "flag a risk"}],
                "corrections": [
                    {
                        "turn": "a",
                        "key": "costs.increase",
                        "heard": "costs grow up",
                        "better": "costs go up",
                    }
                ],
            }
        ),
    )
    assert "flag a risk" not in talk.handle_talk(db_session, learner, "brief").text
    ready = _tap(db_session, learner, draft, "accept:")
    assert "costs go up" not in talk.handle_talk(db_session, learner, "brief").text
    _tap(db_session, learner, ready, "verify:")
    db_session.commit()
    with sessionmaker(bind=db_session.get_bind())() as fresh:
        own = ensure_user(fresh, _UID, settings)
        peer = ensure_user(fresh, 2, settings)
        brief = talk.handle_talk(fresh, own, "brief")
        other = talk.handle_talk(fresh, peer, "brief")
        for line in ("flag a risk", "costs go up", "Explain a budget cut"):
            assert line in brief.text and line not in other.text
        assert "costs grow up" not in brief.text


def test_history_is_private_paginated_and_erasure_requires_a_fresh_button(
    db_session, learner, settings
):
    for i in range(6):
        draft = _import(db_session, learner, _REPORT.replace("Бюджет", f"Бюджет {i}"))
    history = talk.handle_talk(db_session, learner, "memory")
    assert len([b for b in _buttons(history) if b.startswith("talk:report:")]) == 5
    earlier = _tap(db_session, learner, history, "memory:1")
    assert "Бюджет 0" in _tap(db_session, learner, earlier, "report:").text
    other = ensure_user(db_session, 2, settings)
    assert "Бюджет" not in _tap(db_session, other, history, "report:").text
    assert "Бюджет" not in _tap(db_session, other, draft, "forget:").text
    confirmation = _tap(db_session, learner, draft, "forget:")
    assert "резервные копии" in confirmation.text
    ready = _tap(db_session, learner, draft, "accept:")
    _tap(db_session, learner, confirmation, "erase:")
    assert "Бюджет 5" in _tap(db_session, learner, history, "report:").text
    confirmation = _tap(db_session, learner, ready, "forget:")
    _tap(db_session, learner, confirmation, "erase:")
    assert "Бюджет" not in _tap(db_session, learner, history, "report:").text
    assert (
        "Черновик"
        not in _import(db_session, learner, _REPORT.replace("Бюджет", "Бюджет 5")).text
    )
    assert len(db_session.scalars(select(TalkObservation)).all()) == 5


def test_force_reply_binds_to_current_message_and_expires(db_session, learner):
    store = StateStore(db_session)
    store.set(_UID, _UID, "upload", {"type": "other"})
    assert not talk.handle_talk(db_session, learner, "import").force_reply
    talk.handle_talk(db_session, learner, "cancel")
    assert store.get(_UID, _UID).name == "upload"
    store.clear(_UID, _UID)
    for i in (42, 43):
        assert talk.handle_talk(db_session, learner, "import").force_reply
        talk.bind_prompt(db_session, learner, i)
    for stale in (42, None):
        talk.handle_reply(db_session, learner, _REPORT, stale)
        assert talk.capturing(db_session, learner, _UID)
    state = store.get(_UID, _UID)
    state.payload = {**state.payload, "expires": 0}
    assert talk.STALE_PROMPT in talk.handle_reply(db_session, learner, _REPORT, 43).text
    assert store.get(_UID, _UID) is None
    invalid = _import(db_session, learner, "malformed private fragment")
    assert "private fragment" not in invalid.text
    assert db_session.scalar(select(TalkReport)) is None
    assert db_session.scalar(select(LearningItem)) is None


@pytest.mark.parametrize("mode", ["read", "review", "auto"])
@pytest.mark.parametrize("reviews", [False, True])
def test_pairing_requires_explicit_mode_and_can_revoke_while_off(
    db_session, learner, monkeypatch, mode, reviews
):
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "1")
    start = talk.handle_talk(db_session, learner, "connect")
    instruction = _tap(db_session, learner, start, "pair")
    code = re.search(r"pair_code='([^']+)'", instruction.text)[1]
    subject = "a" * 64
    marker = auth.claim_pairing(db_session, code, subject, list(auth.SCOPES), _UID)
    prompt = _tap(db_session, learner, instruction, "connect")
    row = auth.get_connection(db_session, learner)
    assert row.mode == "off"
    assert marker in prompt.text and subject not in prompt.text
    assert code not in str(prompt) and row.binding not in str(prompt)
    choice = _find(prompt, f"allow:{auth.guard(row)}:{mode}:{int(reviews)}")
    talk.handle_callback(db_session, learner, choice)
    row = auth.get_connection(db_session, learner)
    assert row.mode == mode and row.review is reviews
    monkeypatch.delenv("FLUENTLOOP_TALK_MCP_ENABLED")
    confirm = talk.handle_talk(db_session, learner, "disconnect")
    assert auth.get_connection(db_session, learner).mode == mode
    _tap(db_session, learner, confirm, "revoke:")
    talk.handle_callback(db_session, learner, choice)
    assert auth.get_connection(db_session, learner).mode == "off"


def test_pairing_only_offers_granted_scopes(db_session, learner, monkeypatch):
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "1")
    code = auth.begin_pairing(db_session, learner)
    auth.claim_pairing(db_session, code, "a" * 64, ["context:read"], _UID)
    prompt = talk.handle_talk(db_session, learner, "connect")
    options = [b for b in _buttons(prompt) if b.startswith("talk:allow:")]
    assert len(options) == 1 and options[0].endswith(":read:0")
    talk.handle_callback(db_session, learner, options[0].replace(":read:0", ":auto:1"))
    assert auth.get_connection(db_session, learner).mode == "off"


class _Event:
    def __init__(self, text="", *, data=b"", chat_id=_UID, sender=_UID, original=None):
        self.raw_text = text
        self.chat_id = chat_id
        self.is_private = chat_id > 0
        self.data = data
        self.sender_id = sender
        self.original = original
        self.reply_to_msg_id = getattr(original, "id", None)
        self.message = SimpleNamespace(reply_to=None)
        self.answers = []
        self.edits = []

    async def get_sender(self):
        return SimpleNamespace(id=self.sender_id, bot=False)

    async def get_reply_message(self):
        return self.original

    async def answer(self, text):
        self.answers.append(text)

    async def reply(self, text):
        self.answers.append(text)

    async def edit(self, text, buttons, parse_mode):
        self.edits.append(
            SimpleNamespace(text=text, buttons=buttons, parse_mode=parse_mode)
        )


async def _bot(db_session, settings, monkeypatch):
    import telethon

    callbacks, sent = {}, []

    class Client:
        def __init__(self, *args):
            pass

        def on(self, *args):
            def register(function):
                callbacks[function.__name__] = function
                return function

            return register

        async def start(self, **kwargs):
            pass

        async def get_me(self):
            return SimpleNamespace(username="test_bot")

        async def run_until_disconnected(self):
            pass

        async def send_message(self, chat_id, text, buttons, parse_mode):
            sent.append(
                SimpleNamespace(
                    id=len(sent) + 1,
                    chat_id=chat_id,
                    raw_text=text,
                    buttons=buttons,
                    parse_mode=parse_mode,
                )
            )
            return sent[-1]

    async def no_channel(*args):
        return False

    monkeypatch.setattr(telethon, "TelegramClient", Client)
    monkeypatch.setattr(app, "maybe_record_channel", no_channel)
    monkeypatch.setattr(
        app,
        "build_scheduler",
        lambda *args, **kwargs: SimpleNamespace(
            start=lambda: None, shutdown=lambda **kwargs: None
        ),
    )
    db_session.commit()
    routed = replace(
        settings,
        telegram_forum_group_id=_FORUM,
        telegram_topic_practice_flow_id=44,
    )
    await app.run_bot(routed, sessionmaker(bind=db_session.get_bind()))
    return SimpleNamespace(**callbacks, sent=sent)


@pytest.mark.asyncio
async def test_real_routes_reject_workspace_substitution_and_bind_private_reply(
    db_session, settings, monkeypatch
):
    from telethon.tl.types import ReplyKeyboardForceReply

    bot = await _bot(db_session, settings, monkeypatch)
    for chat_id, sender in [(_FORUM, _UID), (_FORUM, 2), (_UID, 2), (2, 2)]:
        command = _Event("/talk import", chat_id=chat_id, sender=sender)
        await bot.on_command(command)
        assert "личном" in command.answers[-1]
        callback = _Event(data=b"talk:import", chat_id=chat_id, sender=sender)
        await bot.on_callback(callback)
        assert "личном" in callback.answers[-1]
        assert not callback.edits and not bot.sent
    await bot.on_command(_Event("/mistakes", chat_id=_FORUM))
    assert not bot.sent[-1].buttons
    await bot.on_command(_Event("/mistakes"))
    assert bot.sent[-1].buttons[-1][0].data == b"talk:memory"
    await bot.on_callback(_Event(data=b"talk:import"))
    prompt = bot.sent[-1]
    assert isinstance(prompt.buttons, ReplyKeyboardForceReply)
    assert prompt.chat_id == _UID and prompt.parse_mode is None
    await bot.on_free_text(_Event(_REPORT))
    assert "Ответь" in bot.sent[-1].raw_text
    assert db_session.scalar(select(TalkReport)) is None
    await bot.on_free_text(_Event(_REPORT, original=prompt))
    draft = bot.sent[-1]
    assert "Черновик" in draft.raw_text and draft.chat_id == _UID
    data = next(
        b.data
        for row in draft.buttons
        for b in row
        if b.data.startswith(b"talk:accept:")
    )
    spoofed = _Event(data=data, chat_id=_FORUM, sender=2)
    await bot.on_callback(spoofed)
    assert not spoofed.edits
    assert db_session.scalar(select(TalkReport.status)) == "pending"
    safe = _Event(data=data)
    await bot.on_callback(safe)
    assert "Внешний отчёт" in safe.edits[-1].text
    assert safe.edits[-1].parse_mode is None
    assert db_session.scalar(select(TalkReport.status)) == "recorded"


@pytest.mark.asyncio
async def test_failed_edit_does_not_log_private_text(caplog, monkeypatch):
    # Alembic's fileConfig disables existing loggers in migration tests.
    # Capture the actual formatted record independently of the global setup.
    logger = logging.Logger("talk.edit")
    logger.addHandler(caplog.handler)
    monkeypatch.setattr(app, "LOG", logger)
    event = _Event(data=b"talk:report:1")

    async def fail(text, **kwargs):
        raise RuntimeError(text)

    event.edit = fail
    assert not await app.edit_reply(event, app.BotReply("private learner note"))
    assert "private learner note" not in caplog.text
    assert "RuntimeError" in caplog.text


@pytest.mark.asyncio
async def test_unsolicited_recaps_never_enter_vocab_or_upload_capture(
    db_session, settings, monkeypatch
):
    bot = await _bot(db_session, settings, monkeypatch)
    short = "Topic: Budget\nChunks: flag a risk"
    assert app.looks_like_word_list(short)
    assert talk.looks_like_recap(
        "**Тема:** Travel\n**Микроцель на следующий урок:** Ask for a late checkout."
    )
    for raw in (
        short,
        _REPORT,
        "**Тема:** Урок\n- **Было:** x → y",
        '{"topic":"Budget","chunks":[{"text":"flag a risk"}]}',
    ):
        await bot.on_free_text(_Event(raw))
        assert "/talk import" in bot.sent[-1].raw_text
        assert raw not in bot.sent[-1].raw_text
        assert StateStore(db_session).get(_UID, _UID) is None
    assert db_session.scalar(select(LearningItem)) is None
    assert db_session.scalar(select(TalkReport)) is None
    await bot.on_free_text(_Event("negotiate"))
    assert db_session.scalar(select(LearningItem.text)) == "negotiate"


@pytest.mark.asyncio
@pytest.mark.parametrize("stop", ["/stop", "/talk cancel", "⏹ Stop"])
async def test_late_reply_after_cancel_cannot_become_words_or_replace_upload(
    db_session, settings, monkeypatch, stop
):
    bot = await _bot(db_session, settings, monkeypatch)
    await bot.on_command(_Event("/talk import"))
    prompt = bot.sent[-1]
    if stop.startswith("/"):
        await bot.on_command(_Event(stop))
    else:
        await bot.on_free_text(_Event(stop, original=prompt))
    assert "отменён" in bot.sent[-1].raw_text
    await bot.on_free_text(_Event("costs go up", original=prompt))
    assert bot.sent[-1].raw_text == talk.STALE_PROMPT
    await bot.on_command(_Event("/upload"))
    await bot.on_free_text(_Event(_REPORT, original=prompt))
    assert bot.sent[-1].raw_text == talk.STALE_PROMPT
    assert StateStore(db_session).get(_UID, _UID).name == "upload"
    assert db_session.scalar(select(TalkReport)) is None
    assert db_session.scalar(select(LearningItem)) is None


@pytest.mark.asyncio
async def test_new_exercise_takes_priority_but_cannot_receive_a_late_report(
    db_session, settings, monkeypatch, learner
):
    bot = await _bot(db_session, settings, monkeypatch)
    await bot.on_command(_Event("/talk import"))
    prompt = bot.sent[-1]
    run = PracticeSession(user_id=learner.id, target_date_local=local_date(learner))
    db_session.add(run)
    db_session.commit()
    received = []

    def fake_answer(session, user, provider, answer, **kwargs):
        received.append(answer)
        return app.BotReply("ok")

    monkeypatch.setattr(app, "handle_answer", fake_answer)
    await bot.on_free_text(_Event("My own answer."))
    await bot.on_free_text(_Event(_REPORT, original=prompt))
    assert received == ["My own answer."]
    assert bot.sent[-1].raw_text == talk.STALE_PROMPT
    await bot.on_command(_Event("/talk import"))
    assert "текущий ввод или урок" in bot.sent[-1].raw_text
    assert db_session.scalar(select(PracticeSession.status)) == "in_progress"
    assert db_session.scalar(select(TalkReport)) is None
    assert not talk.capturing(db_session, learner, _UID)
