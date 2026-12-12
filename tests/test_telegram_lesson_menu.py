"""Keep both Telegram command scopes discoverable and protect unrelated pins."""

from dataclasses import replace

import pytest
from sqlalchemy import select
from test_talk_telegram import _FORUM, _UID, _bot, _Event
from test_telegram_workspace_maintenance import _load_maintenance_module

from fluentloop import telegram_bot_api as api
from fluentloop.db.models import LessonPlan, PracticeSession, TalkReport
from fluentloop.learning_prefs import set_learning_mode
from fluentloop.users import ensure_user


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["simple", "advanced"])
async def test_task_shortcut_is_private_and_never_arms_a_write(
    db_session, settings, monkeypatch, mode
):
    learner = ensure_user(db_session, _UID, settings)
    set_learning_mode(db_session, learner, mode)
    bot = await _bot(db_session, settings, monkeypatch)
    rejected = _Event("/task", chat_id=_FORUM)
    await bot.on_command(rejected)
    assert "личном" in rejected.answers[-1] and not bot.sent
    for cmd in ("/task", "/talk lessons", "/task import"):
        await bot.on_command(_Event(cmd))
        menu = bot.sent[-1]
        assert menu.chat_id == _UID and "AI habits" in menu.raw_text
        buttons = [b.data for row in menu.buttons for b in row]
        assert len([b for b in buttons if b.startswith(b"talk:book:")]) == 3
    assert len({message.raw_text for message in bot.sent}) == 1
    for model in (LessonPlan, PracticeSession, TalkReport):
        assert db_session.scalar(select(model.id)) is None


def test_menu_sync_fixes_existing_override_without_clobbering_private_entries(
    monkeypatch,
):
    commands = [
        {"command": key, "description": key}
        for key in ("study", "progress", "plan", "roadmap", "stop", "settings", "help")
    ]
    original = commands.copy()
    writes = []

    def request(token, method, payload):
        assert payload["scope"] == {"type": "chat", "chat_id": _UID}
        if method == "getMyCommands":
            return {"result": commands.copy()}
        assert method == "setMyCommands"
        writes.append(payload)
        commands[:] = payload["commands"]
        return {"result": True}

    monkeypatch.setattr(api, "call_bot_api", request)
    assert api.sync_private_lesson_commands("token", _UID)
    assert not api.sync_private_lesson_commands("token", _UID)
    assert len(writes) == 1
    assert commands[:1] + commands[4:] == original
    assert [item["command"] for item in commands[1:4]] == ["task", "talk", "lessons"]
    for menu in (commands, api.bot_commands_payload()):
        names = [c["command"] for c in menu]
        assert len(names) == len(set(names)) <= 100
        assert {"study", "task", "talk", "lessons", "help"} <= set(names)
        assert all(1 <= len(c["description"]) <= 256 for c in menu)
    commands.clear()
    assert not api.sync_private_lesson_commands("token", _UID)
    assert len(writes) == 1
    with pytest.raises(ValueError):
        api.sync_private_lesson_commands("token", _FORUM)


@pytest.mark.parametrize("mismatch", ["topic", "author", "text", "missing", None])
def test_edit_only_a_recognised_help_pin_in_place(settings, monkeypatch, mismatch):
    maintenance = _load_maintenance_module()
    settings = replace(
        settings, telegram_forum_group_id=str(_FORUM), telegram_topic_help_id=42
    )
    pin = {
        "from": {"id": 7},
        "text": "#help\nHow to use FluentLoop\n\nOld guide",
        "message_id": 51,
        "message_thread_id": 42,
    }
    if mismatch == "topic":
        pin["message_thread_id"] = 12
    if mismatch == "author":
        pin["from"]["id"] = 1
    if mismatch == "text":
        pin["text"] = "Other bot announcement"
    if mismatch == "missing":
        pin.clear()
    edits = []

    def request(token, method, payload):
        if method == "getMe":
            return {"result": {"id": 7}}
        assert payload["chat_id"] == str(_FORUM)
        if method == "getChat":
            return {"result": {"pinned_message": pin}}
        assert method == "editMessageText"
        edits.append(payload)
        pin.update(payload)
        return {"result": pin}

    monkeypatch.setattr(maintenance, "call_bot_api", request)
    for _ in range(2):
        assert maintenance.update_pinned_help(settings) is (not mismatch)
    if mismatch:
        assert not edits
    else:
        assert len(edits) == 1 and edits[0]["message_id"] == 51
        assert "/task" in pin["text"] and "личном чате" in pin["text"]
        assert pin["reply_markup"]["inline_keyboard"]
