from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy.orm import sessionmaker

from fluentloop.ai.factory import make_provider
from fluentloop.bot import talk
from fluentloop.bot.handlers import (
    ADD_WORDS_STATE,
    DRILL_STATE,
    BotReply,
    handle_add_text,
    handle_add_words_prompt,
    handle_answer,
    handle_approve_all,
    handle_article,
    handle_attempt_ack,
    handle_attempt_hard,
    handle_baseline,
    handle_brief,
    handle_candidate_action,
    handle_candidate_edit_menu,
    handle_candidate_edit_prompt,
    handle_candidate_edit_value,
    handle_candidates,
    handle_channel_help,
    handle_channel_hub,
    handle_confidence_rating,
    handle_debate,
    handle_delete,
    handle_dispute,
    handle_drill_answer,
    handle_drill_skip,
    handle_drill_start,
    handle_favorite_toggle,
    handle_favorites,
    handle_feedback_explain,
    handle_feedback_layer,
    handle_fluency432,
    handle_help,
    handle_item_status,
    handle_items,
    handle_keyboard_toggle,
    handle_learned,
    handle_lesson,
    handle_lesson_callback,
    handle_lessons,
    handle_library,
    handle_library_callback,
    handle_materials_channel_hub,
    handle_mentor,
    handle_mistake_action,
    handle_mistakes,
    handle_module_external,
    handle_more,
    handle_onboarding_callback,
    handle_onboarding_start,
    handle_outcomes,
    handle_pause,
    handle_plan,
    handle_poll_vote,
    handle_practice,
    handle_progress,
    handle_publish,
    handle_quiz_answer,
    handle_quiz_start,
    handle_reflect,
    handle_resume,
    handle_rules,
    handle_scene,
    handle_setting_update,
    handle_settings,
    handle_simple_answer,
    handle_simple_bonus_skip,
    handle_simple_bonus_start,
    handle_simple_bonus_text,
    handle_simple_issue,
    handle_simple_mode_change,
    handle_simple_more_menu,
    handle_simple_stop,
    handle_simple_text_guard,
    handle_skip_all,
    handle_skip_current,
    handle_start,
    handle_stats,
    handle_stop,
    handle_study,
    handle_subscribe,
    handle_today,
    handle_today_entry,
    handle_topics,
    handle_translate_lab,
    handle_upload,
    handle_upload_prompt,
    handle_upload_start,
    handle_upload_type_choice,
    handle_vocab_add,
    handle_vocab_cards,
    handle_vocab_undo,
    handle_words,
    handle_words_menu,
    quick_action_for,
)
from fluentloop.bot.polls import send_quiz_question
from fluentloop.bot.roadmap import handle_roadmap, handle_roadmap_callback
from fluentloop.bot.state import StateStore
from fluentloop.channel import record_channel_discovery
from fluentloop.config import Settings
from fluentloop.db.models import User
from fluentloop.db.session import session_scope
from fluentloop.materials import MAX_UPLOAD_CHARS
from fluentloop.scheduler import build_scheduler
from fluentloop.telegram_bot_api import pin_bot_api_message, send_bot_api_reply
from fluentloop.telegram_workspace import workspace_destination, workspace_enabled
from fluentloop.users import ensure_user
from fluentloop.vocab_loop import looks_like_word_list

LOG = logging.getLogger(__name__)
ITEM_STATUS_USAGE = "Use /item archive <id>, /item suspend <id>, or /item restore <id>."
CANDIDATE_USAGE = "Use /candidate add <id> or /candidate skip <id>."
CHANNEL_DISCOVERY_PATH = Path("data/channel_discovery.json")


def _argument(raw_text: str) -> str:
    """Everything after the command word, kept whole for multi-word arguments."""

    parts = raw_text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


def _is_forum_chat(chat_id: int | str | None, settings: Settings) -> bool:
    return (
        chat_id is not None
        and settings.telegram_forum_group_id is not None
        and str(chat_id) == str(settings.telegram_forum_group_id)
    )


def _effective_user_id(
    telegram_user_id: int, chat_id: int | str | None, settings: Settings
) -> int:
    if _is_forum_chat(chat_id, settings) and settings.telegram_allowed_user_id:
        return settings.telegram_allowed_user_id
    return telegram_user_id


async def _reject_or_ignore(event, settings: Settings) -> None:  # type: ignore[no-untyped-def]
    if _is_forum_chat(event.chat_id, settings):
        return
    await event.reply("This is a personal FluentLoop bot.")


def _here_or_workspace(event, settings: Settings, topic: str):  # type: ignore[no-untyped-def]
    """Where a reply to this request belongs.

    Answer where you were asked. Routing a private-chat request into a forum
    topic looks exactly like the bot ignoring you, which is what tapping
    Review in a DM used to do.
    """

    from fluentloop.telegram_workspace import TelegramDestination

    if _is_forum_chat(event.chat_id, settings):
        return workspace_destination(settings, topic)
    return TelegramDestination(None, None)


def _simple_sender_allowed(sender_id: int, settings: Settings) -> bool:
    return (
        settings.telegram_allowed_user_id is None
        or sender_id == settings.telegram_allowed_user_id
    )


def _private_talk(event, sender, settings: Settings) -> bool:  # type: ignore[no-untyped-def]
    """Never use the workspace owner substitution for conversation data."""
    return (
        not getattr(sender, "bot", False)
        and getattr(event, "is_private", True)
        and sender.id > 0
        and event.chat_id == sender.id
        and not _is_forum_chat(event.chat_id, settings)
        and _simple_sender_allowed(int(sender.id), settings)
    )


def _simple_event_authorized(
    sender_id: int,
    user: User,
    settings: Settings,
    *,
    action: str | None = None,
    state=None,
) -> bool:
    from fluentloop.learning_prefs import is_simple_mode

    protected = (
        is_simple_mode(user)
        or action
        in {
            "/study",
            "/progress",
            "/plan",
            "/roadmap",
            "study",
            "progress",
            "simple_menu",
        }
        or bool(action and action.startswith("simple:"))
        or (state is not None and state.name == "simple_bonus")
    )
    return not protected or _simple_sender_allowed(sender_id, settings)


def _incoming_forum_topic_id(event) -> int | None:  # type: ignore[no-untyped-def]
    """Return the forum topic attached to a message or its reply target."""

    reply_to = getattr(event.message, "reply_to", None)
    topic_id = getattr(reply_to, "reply_to_top_id", None)
    if topic_id is None:
        topic_id = getattr(reply_to, "reply_to_msg_id", None)
    return int(topic_id) if topic_id is not None else None


def _simple_bonus_topic_matches(event, state, settings: Settings) -> bool:  # type: ignore[no-untyped-def]
    thread_id = state.payload.get("message_thread_id")
    if not _is_forum_chat(event.chat_id, settings) or thread_id is None:
        return True
    return _incoming_forum_topic_id(event) == int(thread_id)


def _should_clear_simple_bonus_state(
    state, clicked_run_id: int, active_run_id: int | None
) -> bool:  # type: ignore[no-untyped-def]
    return (
        state is not None
        and state.name == "simple_bonus"
        and int(state.payload.get("run_id", 0)) == clicked_run_id
        and active_run_id != clicked_run_id
    )


def _cancel_simple_bonus_capture(session, user: User) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    from fluentloop.db.models import BotState
    from fluentloop.simple_learning import get_active_bonus, skip_bonus

    bonus = get_active_bonus(session, user)
    if bonus is not None:
        skip_bonus(session, user, bonus.id)
    states = session.scalars(
        select(BotState).where(
            BotState.user_id == user.telegram_user_id,
            BotState.name == "simple_bonus",
        )
    )
    for state in states:
        session.delete(state)


def _cancel_simple_answering(session, user: User) -> None:  # type: ignore[no-untyped-def]
    from fluentloop.simple_learning import get_active_stream, stop_stream

    _cancel_simple_bonus_capture(session, user)
    stream = get_active_stream(session, user)
    if stream is not None:
        stop_stream(session, user, run_id=stream.id)


def _active_simple_bonus_for_state(session, user: User, state):  # type: ignore[no-untyped-def]
    if state is None or state.name != "simple_bonus":
        return None
    from fluentloop.simple_learning import get_active_bonus

    bonus = get_active_bonus(session, user)
    if bonus is None or bonus.id != int(state.payload.get("run_id", 0)):
        return None
    return bonus


def _keyboard_action_clears_capture(action: str, state) -> bool:  # type: ignore[no-untyped-def]
    return action != "add" and state is not None and state.name != "simple_bonus"


def _telethon_buttons(reply: BotReply):  # type: ignore[no-untyped-def]
    if not reply.buttons:
        return None
    from telethon import Button

    return [
        [Button.inline(button.text, button.data.encode("utf-8")) for button in row]
        for row in reply.buttons
    ]


def _persistent_keyboard(*, simple: bool = False):  # type: ignore[no-untyped-def]
    """The quick-action panel.

    `single_use` collapses it after a tap: on a phone four rows of buttons are
    half the screen, and Telegram keeps a keyboard icon in the input field to
    bring it back. Three per row keeps it to three rows instead of four.
    """

    from telethon import Button

    from fluentloop.bot.handlers import QUICK_ACTIONS, SIMPLE_QUICK_ACTIONS

    actions = SIMPLE_QUICK_ACTIONS if simple else QUICK_ACTIONS
    labels = [label for label, _ in actions]
    rows = [labels[index : index + 3] for index in range(0, len(labels), 3)]
    return [
        [Button.text(label, resize=True, single_use=True) for label in row]
        for row in rows
    ]


def _clear_keyboard():  # type: ignore[no-untyped-def]
    from telethon import Button

    return Button.clear()


async def send_reply(  # type: ignore[no-untyped-def]
    client,
    fallback_chat_id,
    reply: BotReply,
    settings: Settings | None = None,
):
    if reply.message_thread_id is not None:
        if settings is None:
            raise RuntimeError("Forum topic replies need Settings for Bot API")
        message = await send_bot_api_reply(settings.telegram_bot_token, reply)
    else:
        if reply.force_reply:
            from telethon import Button

            buttons = Button.force_reply(single_use=True)
        elif reply.persistent_keyboard:
            buttons = _persistent_keyboard(simple=reply.simple_keyboard)
        elif reply.clear_keyboard:
            buttons = _clear_keyboard()
        else:
            buttons = _telethon_buttons(reply)
        message = await client.send_message(
            reply.target_chat_id or fallback_chat_id,
            reply.text,
            buttons=buttons,
            parse_mode=reply.parse_mode,
        )
    for extra in reply.extra_replies:
        await send_reply(client, fallback_chat_id, extra, settings)
    return message


async def edit_reply(event, reply: BotReply) -> bool:  # type: ignore[no-untyped-def]
    """Redraw the message the button belongs to. False if it could not be done.

    Keeps a multi-select keyboard in one message instead of posting a new one
    per tap. Telegram rejects an edit that changes nothing, which is harmless
    here: the caller falls back to sending.
    """

    try:
        await event.edit(
            reply.text,
            buttons=_telethon_buttons(reply),
            parse_mode=reply.parse_mode,
        )
        return True
    except Exception as exc:  # noqa: BLE001 - message may be gone or unchanged
        # Visible on purpose: falling back to a new message is exactly the
        # spam this is meant to avoid, so a silent failure is indistinguishable
        # from the bug.
        data = getattr(event, "data", None)
        private = isinstance(data, bytes) and data.startswith(b"talk:")
        LOG.warning(
            "Could not edit callback message, sending instead: %s: %s",
            type(exc).__name__,
            "private" if private else exc,
        )
        return False


async def answer_callback(event, text: str) -> None:  # type: ignore[no-untyped-def]
    try:
        await event.answer(text)
    except Exception as exc:  # noqa: BLE001 - Telegram may expire callback ids.
        LOG.warning("Could not answer callback query: %s", type(exc).__name__)


async def pin_reply(  # type: ignore[no-untyped-def]
    settings: Settings,
    client,
    fallback_chat_id,
    reply: BotReply,
) -> None:
    message = await send_reply(client, fallback_chat_id, reply, settings)
    try:
        if reply.message_thread_id is not None:
            await pin_bot_api_message(
                settings.telegram_bot_token,
                reply.target_chat_id or fallback_chat_id,
                message.message_id,
            )
        else:
            await client.pin_message(
                reply.target_chat_id or fallback_chat_id,
                message,
                notify=False,
            )
    except Exception:
        LOG.exception("Could not pin Telegram help message")


async def maybe_record_channel(event, settings: Settings) -> bool:  # type: ignore[no-untyped-def]
    chat = await event.get_chat()
    title = getattr(chat, "title", None)
    if title not in {settings.telegram_channel_title, settings.telegram_forum_title}:
        return False
    chat_id = event.chat_id
    if chat_id is None:
        return False
    record_channel_discovery(
        CHANNEL_DISCOVERY_PATH,
        title=title,
        channel_id=int(chat_id),
    )
    LOG.info("Discovered Telegram workspace chat %r from incoming event", title)
    return title == settings.telegram_channel_title


def _reply_in_workspace_topic(
    reply: BotReply, settings: Settings, topic: str
) -> BotReply:
    target = workspace_destination(settings, topic)
    if target.chat_id is None or target.message_thread_id is None:
        return reply
    return BotReply(
        reply.text,
        target.chat_id,
        reply.buttons,
        target.message_thread_id,
        reply.extra_replies,
        reply.parse_mode,
    )


def _material_upload_reply(reply: BotReply, event, settings: Settings) -> BotReply:  # type: ignore[no-untyped-def]
    if _is_forum_chat(event.chat_id, settings):
        return _reply_in_workspace_topic(reply, settings, "materials_upload")
    return reply


def _start_upload_capture(session, user_id: int, event, settings: Settings) -> BotReply:  # type: ignore[no-untyped-def]
    StateStore(session).set(event.chat_id, user_id, "upload", {"type": "other"})
    return _material_upload_reply(handle_upload_start(), event, settings)


async def _material_text_from_event(event) -> str:  # type: ignore[no-untyped-def]
    raw_text = str(event.raw_text or "").strip()
    file = getattr(event.message, "file", None)
    if file is None:
        return raw_text
    size = getattr(file, "size", None)
    if size is not None and size > MAX_UPLOAD_CHARS:
        raise ValueError("Material is too large; paste it in chunks")
    blob = await event.download_media(file=bytes)
    if not isinstance(blob, bytes) or not blob:
        raise ValueError("Could not read the attached file")
    if len(blob) > MAX_UPLOAD_CHARS:
        raise ValueError("Material is too large; paste it in chunks")
    try:
        file_text = blob.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise ValueError("Only UTF-8 text, .txt, or .md files are supported") from exc
    if raw_text and not raw_text.startswith("/"):
        return f"{raw_text}\n\n{file_text}".strip()
    return file_text


async def run_bot(settings: Settings, session_factory: sessionmaker) -> None:
    from telethon import TelegramClient, events

    provider = make_provider(settings)
    client = TelegramClient(
        "data/sessions/fluentloop-bot",
        settings.telegram_api_id,
        settings.telegram_api_hash,
    )

    @client.on(events.NewMessage(pattern=r"^/"))
    async def on_command(event) -> None:  # type: ignore[no-untyped-def]
        if await maybe_record_channel(event, settings):
            return
        sender = await event.get_sender()
        sender_id = int(sender.id)
        parts = event.raw_text.split(maxsplit=2)
        command = parts[0]
        if command in {"/talk", "/task"} and not _private_talk(event, sender, settings):
            await event.reply("Разговоры доступны только в личном чате с ботом.")
            return
        telegram_user_id = _effective_user_id(sender_id, event.chat_id, settings)
        with session_scope(session_factory) as session:
            if (
                settings.telegram_allowed_user_id is not None
                and settings.telegram_allowed_user_id != telegram_user_id
            ):
                await _reject_or_ignore(event, settings)
                return
            user = ensure_user(session, telegram_user_id, settings)
            from fluentloop.learning_prefs import is_simple_mode

            quiz_followup_id: int | None = None
            if not _simple_event_authorized(sender_id, user, settings, action=command):
                await _reject_or_ignore(event, settings)
                return
            if command in {"/talk", "/task"}:
                # The menu shortcut can only open the read-only catalogue.
                action = "lessons" if command == "/task" else _argument(event.raw_text)
                reply = talk.handle_talk(session, user, action)
            elif command == "/setup":
                reply = handle_onboarding_start(session, user, chat_id=event.chat_id)
            elif command == "/start":
                reply = handle_start(
                    session, settings, telegram_user_id, chat_id=event.chat_id
                )
                if workspace_enabled(settings):
                    # The hub posts are addressed to the workspace on purpose,
                    # unlike practice replies, which follow the request.
                    help_target = workspace_destination(settings, "help")
                    practice_target = workspace_destination(settings, "practice_flow")
                    materials_target = workspace_destination(
                        settings, "materials_upload"
                    )
                    await pin_reply(
                        settings,
                        client,
                        event.chat_id,
                        handle_channel_help(
                            str(help_target.chat_id),
                            message_thread_id=help_target.message_thread_id,
                        ),
                    )
                    await send_reply(
                        client,
                        event.chat_id,
                        handle_channel_hub(
                            str(practice_target.chat_id),
                            message_thread_id=practice_target.message_thread_id,
                        ),
                        settings,
                    )
                    await send_reply(
                        client,
                        event.chat_id,
                        handle_materials_channel_hub(
                            str(materials_target.chat_id),
                            message_thread_id=materials_target.message_thread_id,
                        ),
                        settings,
                    )
            elif command in {"/help", "/howto"}:
                private = _private_talk(event, sender, settings)
                reply = handle_help(user, private=private)
                if not private and workspace_enabled(settings):
                    help_target = workspace_destination(settings, "help")
                    await pin_reply(
                        settings,
                        client,
                        event.chat_id,
                        handle_channel_help(
                            str(help_target.chat_id),
                            message_thread_id=help_target.message_thread_id,
                        ),
                    )
            elif command == "/cards":
                has_count = len(parts) >= 2 and parts[1].isdigit()
                count = int(parts[1]) if has_count else None
                reply = handle_vocab_cards(session, user, count)
            elif command == "/today":
                if (
                    len(parts) == 1
                    and is_simple_mode(user)
                    and not _simple_sender_allowed(sender_id, settings)
                ):
                    await _reject_or_ignore(event, settings)
                    return
                if len(parts) == 1:
                    if is_simple_mode(user):
                        _cancel_simple_bonus_capture(session, user)
                    else:
                        _cancel_simple_answering(session, user)
                if len(parts) >= 2 and parts[1].isdigit():
                    # /today <n> stays a shortcut for /cards <n>.
                    reply = handle_vocab_cards(session, user, int(parts[1]))
                elif len(parts) == 1:
                    practice_target = _here_or_workspace(
                        event, settings, "practice_flow"
                    )
                    reply = handle_today_entry(
                        session,
                        user,
                        channel_id=(
                            str(practice_target.chat_id)
                            if practice_target.chat_id is not None
                            else None
                        ),
                        message_thread_id=practice_target.message_thread_id,
                    )
                else:
                    practice_target = _here_or_workspace(
                        event, settings, "practice_flow"
                    )
                    reply = handle_today(
                        session,
                        user,
                        channel_id=(
                            str(practice_target.chat_id)
                            if practice_target.chat_id is not None
                            else None
                        ),
                        message_thread_id=practice_target.message_thread_id,
                    )
            elif command == "/review":
                _cancel_simple_answering(session, user)
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_practice(
                    session,
                    user,
                    "review",
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
            elif command == "/study":
                _cancel_simple_bonus_capture(session, user)
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_study(
                    session,
                    user,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
            elif command == "/progress":
                progress_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_progress(
                    session,
                    user,
                    channel_id=(
                        str(progress_target.chat_id)
                        if progress_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=progress_target.message_thread_id,
                )
            elif command == "/roadmap":
                plan_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_roadmap(
                    session,
                    user,
                    _argument(event.raw_text),
                    channel_id=(
                        str(plan_target.chat_id)
                        if plan_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=plan_target.message_thread_id,
                )
            elif command == "/plan":
                plan_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_plan(
                    session,
                    user,
                    channel_id=(
                        str(plan_target.chat_id)
                        if plan_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=plan_target.message_thread_id,
                )
            elif command == "/practice":
                mode = parts[1] if len(parts) >= 2 else ""
                from fluentloop.lesson_formats import (
                    format_for_mode,
                    normalize_practice_mode,
                )

                if format_for_mode(normalize_practice_mode(mode)) is not None:
                    _cancel_simple_answering(session, user)
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_practice(
                    session,
                    user,
                    mode,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
            elif command == "/baseline":
                reply = handle_baseline(
                    session, user, event.raw_text.removeprefix("/baseline").strip()
                )
            elif command == "/outcomes":
                reply = handle_outcomes(
                    session, user, event.raw_text.removeprefix("/outcomes").strip()
                )
            elif command == "/topics":
                reply = handle_topics(session, user)
            elif command == "/library":
                query = event.raw_text.removeprefix("/library").strip()
                reply = handle_library(session, user, query)
            elif command == "/subscribe":
                if len(parts) < 2:
                    reply = BotReply("Use /subscribe <template_id>.")
                else:
                    try:
                        template_id = int(parts[1])
                    except ValueError:
                        reply = BotReply("Use /subscribe <template_id>.")
                    else:
                        reply = handle_subscribe(session, user, template_id)
            elif command == "/publish":
                if len(parts) < 2:
                    reply = BotReply("Use /publish <lesson_plan_id>.")
                else:
                    try:
                        plan_id = int(parts[1])
                    except ValueError:
                        reply = BotReply("Use /publish <lesson_plan_id>.")
                    else:
                        reply = handle_publish(
                            session,
                            user,
                            plan_id,
                            owner_telegram_user_id=settings.telegram_allowed_user_id,
                        )
            elif command == "/lessons":
                query = event.raw_text.removeprefix("/lessons").strip()
                reply = handle_lessons(session, user, query)
            elif command == "/lesson":
                payload = event.raw_text.removeprefix("/lesson").strip()
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_lesson(
                    session,
                    user,
                    payload,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
                if reply.lesson_started:
                    _cancel_simple_answering(session, user)
            elif command == "/scene":
                reply = handle_scene(event.raw_text.removeprefix("/scene").strip())
            elif command == "/brief":
                reply = handle_brief(event.raw_text.removeprefix("/brief").strip())
            elif command == "/mentor":
                reply = handle_mentor(session, user)
            elif command == "/article":
                reply = handle_article(
                    event.raw_text.removeprefix("/article").strip(),
                    session=session,
                    user=user,
                )
            elif command == "/debate":
                reply = handle_debate(event.raw_text.removeprefix("/debate").strip())
            elif command == "/translate_lab":
                reply = handle_translate_lab(
                    event.raw_text.removeprefix("/translate_lab").strip()
                )
            elif command == "/fluency432":
                reply = handle_fluency432(
                    event.raw_text.removeprefix("/fluency432").strip()
                )
            elif command == "/reflect":
                reply = handle_reflect(
                    session,
                    user,
                    event.raw_text.removeprefix("/reflect").strip(),
                )
            elif command == "/settings":
                if len(parts) == 3 and parts[1] == "set":
                    field, _, value = parts[2].partition(" ")
                    reply = handle_setting_update(session, user, field, value)
                else:
                    settings_target = _here_or_workspace(
                        event, settings, "practice_flow"
                    )
                    reply = handle_settings(
                        session,
                        user,
                        channel_id=(
                            str(settings_target.chat_id)
                            if settings_target.chat_id is not None
                            else None
                        ),
                        message_thread_id=settings_target.message_thread_id,
                    )
            elif command == "/add":
                _cancel_simple_bonus_capture(session, user)
                payload = event.raw_text.removeprefix("/add").strip()
                if payload:
                    reply = handle_add_text(session, user, payload)
                else:
                    StateStore(session).set(event.chat_id, telegram_user_id, "add", {})
                    reply = BotReply(
                        "Send one line:\n"
                        "expression | push back on | мягко возражать | meetings"
                    )
            elif command == "/upload":
                _cancel_simple_bonus_capture(session, user)
                upload_type = parts[1] if len(parts) >= 2 else "other"
                if getattr(event.message, "file", None) is not None:
                    try:
                        material_text = await _material_text_from_event(event)
                    except ValueError as exc:
                        reply = BotReply(f"Could not read material: {exc}")
                    else:
                        reply = handle_upload(
                            session, user, provider, material_text, type_=upload_type
                        )
                else:
                    StateStore(session).set(
                        event.chat_id,
                        telegram_user_id,
                        "upload",
                        {"type": upload_type},
                    )
                    reply = (
                        handle_upload_start()
                        if len(parts) < 2
                        else handle_upload_type_choice(upload_type)
                    )
                reply = _material_upload_reply(reply, event, settings)
            elif command == "/approve":
                if len(parts) < 2:
                    reply = BotReply("Use /approve <material_id>.")
                else:
                    try:
                        material_id = int(parts[1])
                    except ValueError:
                        reply = BotReply("Use /approve <material_id>.")
                    else:
                        reply = handle_approve_all(session, user, material_id, provider)
                reply = _material_upload_reply(reply, event, settings)
            elif command == "/candidates":
                if len(parts) < 2:
                    reply = BotReply("Use /candidates <material_id>.")
                else:
                    try:
                        material_id = int(parts[1])
                    except ValueError:
                        reply = BotReply("Use /candidates <material_id>.")
                    else:
                        reply = handle_candidates(session, user, material_id)
                reply = _material_upload_reply(reply, event, settings)
            elif command == "/candidate":
                if len(parts) < 3:
                    reply = BotReply(CANDIDATE_USAGE)
                else:
                    try:
                        candidate_id = int(parts[2])
                    except ValueError:
                        reply = BotReply(CANDIDATE_USAGE)
                    else:
                        reply = handle_candidate_action(
                            session, user, parts[1], candidate_id, provider
                        )
                reply = _material_upload_reply(reply, event, settings)
            elif command == "/stats":
                reply = handle_stats(session, user)
            elif command == "/dispute":
                if len(parts) < 3:
                    reply = BotReply("Use /dispute <attempt_id> <reason>.")
                else:
                    try:
                        attempt_id = int(parts[1])
                    except ValueError:
                        reply = BotReply("Use /dispute <attempt_id> <reason>.")
                    else:
                        reply = handle_dispute(session, user, attempt_id, parts[2])
            elif command == "/feedback":
                if len(parts) < 3 or parts[1] != "explain":
                    reply = BotReply("Use /feedback explain <attempt_id>.")
                else:
                    try:
                        attempt_id = int(parts[2])
                    except ValueError:
                        reply = BotReply("Use /feedback explain <attempt_id>.")
                    else:
                        reply = handle_feedback_explain(session, user, attempt_id)
            elif command == "/skip":
                next_target = _here_or_workspace(event, settings, "next_prompt")
                summary_target = _here_or_workspace(event, settings, "summary")
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_skip_current(
                    session,
                    user,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                    next_channel_id=(
                        str(next_target.chat_id)
                        if next_target.message_thread_id is not None
                        else None
                    ),
                    next_message_thread_id=next_target.message_thread_id,
                    summary_channel_id=(
                        str(summary_target.chat_id)
                        if summary_target.message_thread_id is not None
                        else None
                    ),
                    summary_message_thread_id=summary_target.message_thread_id,
                )
            elif command == "/mistakes":
                if len(parts) >= 3 and parts[1] in {
                    "focus",
                    "ignore",
                    "examples",
                }:
                    try:
                        pattern_id = int(parts[2])
                    except ValueError:
                        reply = BotReply(
                            "Use /mistakes focus <id> or /mistakes ignore <id>."
                        )
                    else:
                        reply = handle_mistake_action(
                            session, user, parts[1], pattern_id
                        )
                else:
                    reply = handle_mistakes(
                        session, user, private=_private_talk(event, sender, settings)
                    )
            elif command == "/favorites":
                reply = handle_favorites(session, user)
            elif command == "/favorite":
                if len(parts) < 2:
                    reply = BotReply("Use /favorite <item_id>.")
                else:
                    try:
                        item_id = int(parts[1])
                    except ValueError:
                        reply = BotReply("Use /favorite <item_id>.")
                    else:
                        reply = handle_favorite_toggle(session, user, item_id)
            elif command == "/items":
                status = parts[1] if len(parts) >= 2 else "active"
                reply = handle_items(session, user, status)
            elif command == "/item":
                if len(parts) < 3:
                    reply = BotReply(ITEM_STATUS_USAGE)
                else:
                    try:
                        item_id = int(parts[2])
                    except ValueError:
                        reply = BotReply(ITEM_STATUS_USAGE)
                    else:
                        reply = handle_item_status(session, user, item_id, parts[1])
            elif command == "/words":
                reply = handle_words(session, user)
            elif command == "/more":
                reply = handle_more(session, user, _argument(event.raw_text))
            elif command == "/learned":
                reply = handle_learned(session, user, _argument(event.raw_text))
            elif command == "/delete":
                reply = handle_delete(session, user, _argument(event.raw_text))
            elif command == "/quiz":
                _cancel_simple_answering(session, user)
                reply = handle_quiz_start(session, user, settings=settings)
            elif command == "/stop" and talk.capturing(session, user, event.chat_id):
                reply = talk.cancel(session, user)
            elif command == "/stop":
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_stop(
                    session,
                    user,
                    chat_id=event.chat_id,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
                _cancel_simple_bonus_capture(session, user)
            elif command == "/keyboard":
                reply = handle_keyboard_toggle(session, user)
            elif command == "/pause":
                reply = handle_pause(session, user)
            elif command == "/resume":
                reply = handle_resume(session, user)
            elif command == "/rules":
                reply = handle_rules(session)
            else:
                reply = handle_help(
                    user, private=_private_talk(event, sender, settings)
                )
            message = await send_reply(client, event.chat_id, reply, settings)
            if reply.force_reply:
                talk.bind_prompt(session, user, message.id)
            quiz_followup_id = reply.quiz_question_delivery_id
        if quiz_followup_id is not None:
            # After the commit, so the follow-up session sees the delivery row.
            with session_scope(session_factory) as quiz_session:
                await send_quiz_question(
                    client, quiz_session, settings, quiz_followup_id
                )

    @client.on(events.CallbackQuery)
    async def on_callback(event) -> None:  # type: ignore[no-untyped-def]
        sender = await event.get_sender()
        sender_id = int(sender.id)
        telegram_user_id = _effective_user_id(sender_id, event.chat_id, settings)
        raw_data = bytes(event.data or b"").decode("utf-8", errors="replace")
        if raw_data.startswith("talk:") and not _private_talk(event, sender, settings):
            await answer_callback(event, "Только в личном чате с ботом.")
            return
        quiz_followup_id: int | None = None
        with session_scope(session_factory) as session:
            if (
                settings.telegram_allowed_user_id is not None
                and settings.telegram_allowed_user_id != telegram_user_id
            ):
                await answer_callback(event, "This is a personal FluentLoop bot.")
                return
            user = ensure_user(session, telegram_user_id, settings)
            parts = raw_data.split(":", 2)
            simple_parts = raw_data.split(":")
            if not _simple_event_authorized(sender_id, user, settings, action=raw_data):
                await answer_callback(event, "This is a personal FluentLoop bot.")
                return
            if raw_data.startswith("talk:"):
                reply = talk.handle_callback(session, user, raw_data)
                await answer_callback(event, "")
            elif raw_data.startswith("simple:"):
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                channel_id = (
                    str(practice_target.chat_id)
                    if practice_target.chat_id is not None
                    else None
                )
                thread_id = practice_target.message_thread_id
                if raw_data == "simple:roadmap" or raw_data.startswith(
                    "simple:roadmap:"
                ):
                    reply = handle_roadmap_callback(
                        session,
                        user,
                        raw_data,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "Общий план")
                elif raw_data == "simple:study":
                    _cancel_simple_bonus_capture(session, user)
                    reply = handle_study(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "Продолжаем")
                elif raw_data == "simple:progress":
                    reply = handle_progress(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "Прогресс")
                elif raw_data == "simple:plan":
                    reply = handle_plan(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "План")
                elif raw_data == "simple:menu":
                    reply = handle_simple_more_menu(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "Ещё")
                elif raw_data == "simple:repeat":
                    _cancel_simple_bonus_capture(session, user)
                    reply = handle_study(
                        session,
                        user,
                        repeat_familiar=True,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "Повтор")
                elif len(simple_parts) == 5 and simple_parts[1] == "answer":
                    try:
                        run_id = int(simple_parts[2])
                        index = int(simple_parts[3])
                        choice = (
                            None
                            if simple_parts[4] == "unknown"
                            else int(simple_parts[4])
                        )
                    except ValueError:
                        reply = BotReply(
                            "Этот ответ больше недоступен.", edit_message=True
                        )
                    else:
                        reply = handle_simple_answer(
                            session,
                            user,
                            run_id,
                            index,
                            choice,
                            channel_id=channel_id,
                            message_thread_id=thread_id,
                        )
                        if reply.simple_choice_accepted:
                            _cancel_simple_bonus_capture(session, user)
                    await answer_callback(event, "Ответ сохранён")
                elif len(simple_parts) == 4 and simple_parts[1] == "issue":
                    try:
                        run_id = int(simple_parts[2])
                        index = int(simple_parts[3])
                    except ValueError:
                        reply = BotReply("Этот вопрос недоступен.", edit_message=True)
                    else:
                        reply = handle_simple_issue(session, user, run_id, index)
                    await answer_callback(event, "Отмечено")
                elif len(simple_parts) == 3 and simple_parts[1] == "stop":
                    try:
                        run_id = int(simple_parts[2])
                    except ValueError:
                        reply = BotReply("Поток уже завершён.", edit_message=True)
                    else:
                        reply = handle_simple_stop(
                            session, user, run_id, edit_message=True
                        )
                    await answer_callback(event, "Остановлено")
                elif len(simple_parts) == 4 and simple_parts[1] in {
                    "module_external",
                    "module_report",
                }:
                    try:
                        parent_run_id = int(simple_parts[2])
                        module_index = int(simple_parts[3])
                    except ValueError:
                        reply = BotReply("Это задание недоступно.", edit_message=True)
                    else:
                        reply = handle_module_external(
                            session,
                            user,
                            parent_run_id,
                            module_index,
                            report=simple_parts[1] == "module_report",
                            channel_id=channel_id,
                            message_thread_id=thread_id,
                        )
                    await answer_callback(event, "Внешняя практика")
                elif (len(simple_parts) == 3 and simple_parts[1] == "bonus") or (
                    len(simple_parts) == 4
                    and simple_parts[1] in {"module_write", "lexical_write"}
                ):
                    try:
                        parent_run_id = int(simple_parts[2])
                        module_index = (
                            int(simple_parts[3]) if len(simple_parts) == 4 else None
                        )
                    except ValueError:
                        reply = BotReply("Письменное задание недоступно.")
                    else:
                        reply = handle_simple_bonus_start(
                            session,
                            user,
                            parent_run_id,
                            module_index=module_index,
                            channel_id=channel_id,
                            message_thread_id=thread_id,
                        )
                        from fluentloop.simple_learning import get_active_bonus

                        bonus = get_active_bonus(session, user)
                        if bonus is not None and reply.buttons:
                            StateStore(session).set(
                                int(reply.target_chat_id or event.chat_id),
                                telegram_user_id,
                                "simple_bonus",
                                {
                                    "run_id": bonus.id,
                                    "message_thread_id": reply.message_thread_id,
                                },
                            )
                    await answer_callback(event, "Письменная практика")
                elif len(simple_parts) == 3 and simple_parts[1] == "bonus-skip":
                    try:
                        bonus_run_id = int(simple_parts[2])
                    except ValueError:
                        reply = BotReply(
                            "Письменное задание недоступно.", edit_message=True
                        )
                    else:
                        reply = handle_simple_bonus_skip(session, user, bonus_run_id)
                        state_store = StateStore(session)
                        bonus_state = state_store.get(event.chat_id, telegram_user_id)
                        from fluentloop.simple_learning import get_active_bonus

                        active_bonus = get_active_bonus(session, user)
                        if _should_clear_simple_bonus_state(
                            bonus_state,
                            bonus_run_id,
                            active_bonus.id if active_bonus is not None else None,
                        ):
                            state_store.clear(event.chat_id, telegram_user_id)
                    await answer_callback(event, "Пропущено")
                elif len(simple_parts) == 3 and simple_parts[1] == "mode":
                    if simple_parts[2] not in {"simple", "advanced"}:
                        reply = BotReply("Неизвестный режим.")
                    else:
                        if simple_parts[2] == "advanced":
                            _cancel_simple_answering(session, user)
                        reply = handle_simple_mode_change(
                            session,
                            user,
                            simple_parts[2],
                            channel_id=channel_id,
                            message_thread_id=thread_id,
                        )
                    await answer_callback(event, "Режим сохранён")
                elif raw_data == "simple:settings":
                    reply = handle_settings(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=thread_id,
                    )
                    await answer_callback(event, "Настройки")
                elif raw_data == "simple:upload":
                    _cancel_simple_bonus_capture(session, user)
                    reply = _start_upload_capture(
                        session, telegram_user_id, event, settings
                    )
                    await answer_callback(event, "Материал")
                else:
                    reply = BotReply("Кнопка больше недоступна.")
                    await answer_callback(event, "Недоступно")
            elif raw_data in {"start_today", "today:start", "today:lesson"}:
                _cancel_simple_answering(session, user)
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_today(
                    session,
                    user,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
                await answer_callback(event, "Starting practice")
            elif raw_data == "topics:list":
                reply = handle_topics(session, user)
                await answer_callback(event, "Topics")
            elif raw_data == "lessons:list":
                reply = handle_lessons(session, user, "")
                await answer_callback(event, "Lessons")
            elif raw_data == "library:list":
                reply = handle_library(session, user, "")
                await answer_callback(event, "Library")
            elif raw_data == "practice:modes":
                reply = handle_practice(session, user, "")
                await answer_callback(event, "Practice modes")
            elif len(parts) == 3 and parts[0] == "library":
                reply = handle_library_callback(session, user, parts[1], parts[2])
                await answer_callback(event, "Library")
            elif len(parts) == 3 and parts[0] == "lesson":
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_lesson_callback(
                    session,
                    user,
                    parts[1],
                    parts[2],
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
                if reply.lesson_started:
                    _cancel_simple_answering(session, user)
                await answer_callback(event, "Lesson")
            elif raw_data == "materials:start":
                _cancel_simple_bonus_capture(session, user)
                StateStore(session).set(
                    telegram_user_id,
                    telegram_user_id,
                    "upload",
                    {"type": "other"},
                )
                upload_reply = handle_upload_start()
                reply = BotReply(
                    upload_reply.text,
                    telegram_user_id,
                    upload_reply.buttons,
                )
                await answer_callback(event, "Open the bot DM to paste material")
            elif len(parts) == 3 and parts[0] == "settings":
                field, value = parts[1], parts[2]
                if field == "refresh":
                    settings_target = _here_or_workspace(
                        event, settings, "practice_flow"
                    )
                    reply = handle_settings(
                        session,
                        user,
                        channel_id=(
                            str(settings_target.chat_id)
                            if settings_target.chat_id is not None
                            else None
                        ),
                        message_thread_id=settings_target.message_thread_id,
                    )
                else:
                    reply = handle_setting_update(session, user, field, value)
                await answer_callback(event, "Settings updated")
            elif (
                len(parts) == 3
                and parts[0] == "approve"
                and parts[1]
                in {
                    "all",
                    "skip",
                }
            ):
                try:
                    material_id = int(parts[2])
                except ValueError:
                    reply = BotReply("Use /approve <material_id>.")
                else:
                    if parts[1] == "all":
                        reply = handle_approve_all(session, user, material_id, provider)
                    else:
                        reply = handle_skip_all(session, user, material_id)
                reply = _material_upload_reply(reply, event, settings)
                await answer_callback(event, "Approval updated")
            elif raw_data == "upload:confirm:pending":
                state_store = StateStore(session)
                state = state_store.get(event.chat_id, telegram_user_id)
                if (
                    state is None
                    or state.name != "confirm_upload"
                    or not state.payload.get("raw_text")
                ):
                    reply = BotReply("Nothing pending. Send /upload first.")
                else:
                    reply = handle_upload(
                        session, user, provider, str(state.payload["raw_text"])
                    )
                    state_store.clear(event.chat_id, telegram_user_id)
                reply = _material_upload_reply(reply, event, settings)
                await answer_callback(event, "Material upload")
            elif raw_data == "upload:cancel:pending":
                StateStore(session).clear(event.chat_id, telegram_user_id)
                reply = BotReply("Cancelled.")
                await answer_callback(event, "Cancelled")
            elif raw_data.startswith("upload_type:"):
                upload_type = raw_data.removeprefix("upload_type:")
                StateStore(session).set(
                    event.chat_id,
                    telegram_user_id,
                    "upload",
                    {"type": upload_type},
                )
                reply = handle_upload_type_choice(upload_type)
                reply = _material_upload_reply(reply, event, settings)
                await answer_callback(event, "Upload type")
            elif len(parts) == 3 and parts[0] == "candidates":
                try:
                    material_id = int(parts[2])
                except ValueError:
                    reply = BotReply("Use /candidates <material_id>.")
                else:
                    reply = handle_candidates(session, user, material_id)
                reply = _material_upload_reply(reply, event, settings)
                await answer_callback(event, "Candidate list")
            elif len(parts) == 3 and parts[0] == "candidate":
                try:
                    candidate_id = int(parts[2])
                except ValueError:
                    reply = BotReply(CANDIDATE_USAGE)
                else:
                    if parts[1] == "edit":
                        reply = handle_candidate_edit_menu(session, user, candidate_id)
                    else:
                        reply = handle_candidate_action(
                            session, user, parts[1], candidate_id, provider
                        )
                reply = _material_upload_reply(reply, event, settings)
                await answer_callback(event, "Candidate handled")
            elif raw_data.startswith("candidate_field:"):
                field_parts = raw_data.split(":", 2)
                try:
                    candidate_id = int(field_parts[1])
                except (IndexError, ValueError):
                    reply = BotReply("Candidate not found.")
                else:
                    field = field_parts[2] if len(field_parts) == 3 else ""
                    reply = handle_candidate_edit_prompt(candidate_id, field)
                    if field in {"text", "meaning", "tags"}:
                        StateStore(session).set(
                            telegram_user_id,
                            telegram_user_id,
                            "edit_candidate",
                            {"candidate_id": candidate_id, "field": field},
                        )
                reply = _material_upload_reply(reply, event, settings)
                await answer_callback(event, "Candidate edit")
            elif len(parts) == 3 and parts[0] == "favorite" and parts[1] == "toggle":
                try:
                    item_id = int(parts[2])
                except ValueError:
                    reply = BotReply("Use /favorite <item_id>.")
                else:
                    reply = handle_favorite_toggle(session, user, item_id)
                await answer_callback(event, "Favorite updated")
            elif len(parts) == 3 and parts[0] == "item":
                try:
                    item_id = int(parts[2])
                except ValueError:
                    reply = BotReply(ITEM_STATUS_USAGE)
                else:
                    reply = handle_item_status(session, user, item_id, parts[1])
                await answer_callback(event, "Item updated")
            elif raw_data == "today:words":
                reply = handle_words_menu(session, user, edit=True)
                await answer_callback(event, "Words")
            elif raw_data == "words:cards":
                reply = handle_vocab_cards(session, user)
                await answer_callback(event, "Cards")
            elif raw_data == "words:review":
                _cancel_simple_answering(session, user)
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_practice(
                    session,
                    user,
                    "review",
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
                await answer_callback(event, "Review")
            elif raw_data == "words:lesson":
                _cancel_simple_answering(session, user)
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_practice(
                    session,
                    user,
                    "vocab",
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                )
                await answer_callback(event, "Vocabulary lesson")
            elif len(parts) == 3 and parts[0] == "onb":
                reply = handle_onboarding_callback(
                    session, user, parts[1], parts[2], chat_id=event.chat_id
                )
                await answer_callback(event, "Saved")
            elif len(parts) == 3 and parts[0] == "vocab" and parts[1] == "undo":
                reply = handle_vocab_undo(session, user, parts[2])
                await answer_callback(event, "Removed")
            elif len(parts) == 3 and parts[0] == "vocab" and parts[1] == "ans":
                # parts[2] is "<delivery_id>:<option_index>".
                answer_parts = parts[2].split(":")
                if len(answer_parts) != 2 or not all(
                    piece.isdigit() for piece in answer_parts
                ):
                    reply = BotReply("That answer is no longer available.")
                else:
                    reply = handle_quiz_answer(
                        session,
                        user,
                        int(answer_parts[0]),
                        int(answer_parts[1]),
                    )
                await answer_callback(event, "Answer recorded")
            elif len(parts) == 3 and parts[0] == "vocab" and parts[1] == "drill":
                if parts[2].isdigit():
                    reply = handle_drill_start(
                        session, user, int(parts[2]), chat_id=event.chat_id
                    )
                else:
                    reply = BotReply("That drill is no longer available.")
                await answer_callback(event, "Send your answer")
            elif len(parts) == 3 and parts[0] == "vocab" and parts[1] == "skip":
                if parts[2].isdigit():
                    reply = handle_drill_skip(
                        session, user, int(parts[2]), chat_id=event.chat_id
                    )
                else:
                    reply = BotReply("That drill is no longer available.")
                await answer_callback(event, "Skipped")
            elif len(parts) == 3 and parts[0] == "mistake":
                try:
                    pattern_id = int(parts[2])
                except ValueError:
                    reply = BotReply(
                        "Use /mistakes focus <id> or /mistakes ignore <id>."
                    )
                else:
                    reply = handle_mistake_action(session, user, parts[1], pattern_id)
                await answer_callback(event, "Mistake pattern updated")
            elif len(parts) == 3 and parts[0] == "dispute":
                try:
                    attempt_id = int(parts[1])
                except ValueError:
                    reply = BotReply("Use /dispute <attempt_id> <reason>.")
                else:
                    reply = handle_dispute(session, user, attempt_id, parts[2])
                await answer_callback(event, "Dispute logged")
            elif len(parts) == 3 and parts[0] == "attempt" and parts[1] == "ack":
                try:
                    attempt_id = int(parts[2])
                except ValueError:
                    reply = BotReply("Attempt not found.")
                else:
                    reply = handle_attempt_ack(session, user, attempt_id)
                await answer_callback(event, "Got it")
            elif len(parts) == 3 and parts[0] == "attempt" and parts[1] == "hard":
                try:
                    attempt_id = int(parts[2])
                except ValueError:
                    reply = BotReply("Attempt not found.")
                else:
                    reply = handle_attempt_hard(session, user, attempt_id)
                await answer_callback(event, "Marked Hard")
            elif raw_data.startswith("feedback:layer:"):
                layer_parts = raw_data.split(":", 3)
                try:
                    attempt_id = int(layer_parts[2])
                    layer = layer_parts[3]
                except (IndexError, ValueError):
                    reply = BotReply("Attempt not found.")
                else:
                    reply = handle_feedback_layer(session, user, attempt_id, layer)
                await answer_callback(event, "Feedback layer")
            elif len(parts) == 3 and parts[0] == "feedback" and parts[1] == "explain":
                try:
                    attempt_id = int(parts[2])
                except ValueError:
                    reply = BotReply("Attempt not found.")
                else:
                    detail_target = _here_or_workspace(event, settings, "practice_flow")
                    reply = handle_feedback_explain(
                        session,
                        user,
                        attempt_id,
                        channel_id=(
                            str(detail_target.chat_id)
                            if detail_target.chat_id is not None
                            else None
                        ),
                        message_thread_id=detail_target.message_thread_id,
                    )
                await answer_callback(event, "Teacher details")
            elif raw_data.startswith("practice:confidence:"):
                confidence_parts = raw_data.split(":", 3)
                try:
                    exercise_index = int(confidence_parts[2])
                    rating = int(confidence_parts[3])
                except (IndexError, ValueError):
                    reply = BotReply("Use confidence 1-5.")
                else:
                    reply = handle_confidence_rating(
                        session, user, exercise_index, rating
                    )
                await answer_callback(event, "Confidence recorded")
            elif raw_data == "practice:skip":
                next_target = _here_or_workspace(event, settings, "next_prompt")
                summary_target = _here_or_workspace(event, settings, "summary")
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_skip_current(
                    session,
                    user,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                    next_channel_id=(
                        str(next_target.chat_id)
                        if next_target.message_thread_id is not None
                        else None
                    ),
                    next_message_thread_id=next_target.message_thread_id,
                    summary_channel_id=(
                        str(summary_target.chat_id)
                        if summary_target.message_thread_id is not None
                        else None
                    ),
                    summary_message_thread_id=summary_target.message_thread_id,
                )
                await answer_callback(event, "Skipped")
            else:
                reply = BotReply("Unknown button action. Send /help.")
                await answer_callback(event, "Unknown action")
            if reply.edit_message and await edit_reply(event, reply):
                for extra in reply.extra_replies:
                    await send_reply(client, event.chat_id, extra, settings)
                return
            message = await send_reply(client, event.chat_id, reply, settings)
            if reply.force_reply:
                talk.bind_prompt(session, user, message.id)
            quiz_followup_id = reply.quiz_question_delivery_id
        if quiz_followup_id is not None:
            with session_scope(session_factory) as quiz_session:
                await send_quiz_question(
                    client, quiz_session, settings, quiz_followup_id
                )

    from telethon.tl.types import UpdateMessagePollVote

    @client.on(events.Raw(UpdateMessagePollVote))
    async def on_poll_vote(update) -> None:  # type: ignore[no-untyped-def]
        with session_scope(session_factory) as session:
            reply = handle_poll_vote(
                session,
                int(update.poll_id),
                list(update.options or []),
            )
        if reply is None or reply.target_chat_id is None:
            return
        await send_reply(client, reply.target_chat_id, reply, settings)
        if reply.quiz_question_delivery_id is not None:
            with session_scope(session_factory) as quiz_session:
                await send_quiz_question(
                    client,
                    quiz_session,
                    settings,
                    reply.quiz_question_delivery_id,
                )

    @client.on(events.NewMessage)
    async def on_free_text(event) -> None:  # type: ignore[no-untyped-def]
        if str(event.raw_text).startswith("/"):
            return
        if await maybe_record_channel(event, settings):
            return
        sender = await event.get_sender()
        if getattr(sender, "bot", False):
            return
        sender_id = int(sender.id)
        telegram_user_id = _effective_user_id(sender_id, event.chat_id, settings)
        with session_scope(session_factory) as session:
            if (
                settings.telegram_allowed_user_id is not None
                and settings.telegram_allowed_user_id != telegram_user_id
            ):
                await _reject_or_ignore(event, settings)
                return
            user: User = ensure_user(session, telegram_user_id, settings)
            if not _simple_event_authorized(sender_id, user, settings):
                await _reject_or_ignore(event, settings)
                return
            # Persistent-keyboard taps arrive as ordinary text. Dispatch them
            # before every capture path, or "🃏 Cards" gets stored as a word.
            action = quick_action_for(event.raw_text)
            if action is not None:
                if not _simple_event_authorized(
                    sender_id, user, settings, action=action
                ):
                    await _reject_or_ignore(event, settings)
                    return
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                channel_id = (
                    str(practice_target.chat_id)
                    if practice_target.chat_id is not None
                    else None
                )
                capture_store = StateStore(session)
                capture_state = capture_store.get(event.chat_id, telegram_user_id)
                if action == "stop" and talk.is_capture(capture_state):
                    await send_reply(
                        client, event.chat_id, talk.cancel(session, user), settings
                    )
                    return
                if _keyboard_action_clears_capture(action, capture_state):
                    # A keyboard action leaves ordinary text-capture modes, but
                    # read-only actions keep the optional writing prompt armed.
                    capture_store.clear(event.chat_id, telegram_user_id)
                if action in {"study", "add"} and _simple_sender_allowed(
                    sender_id, settings
                ):
                    _cancel_simple_bonus_capture(session, user)
                elif (
                    action == "quiz" or action in {"review", "lesson"}
                ) and _simple_sender_allowed(sender_id, settings):
                    _cancel_simple_answering(session, user)
                if action == "add":
                    reply = handle_add_words_prompt(
                        session, user, chat_id=event.chat_id
                    )
                elif action == "cards":
                    reply = handle_vocab_cards(session, user)
                elif action == "words":
                    reply = handle_words_menu(session, user)
                elif action == "review":
                    reply = handle_practice(
                        session,
                        user,
                        "review",
                        channel_id=channel_id,
                        message_thread_id=practice_target.message_thread_id,
                    )
                elif action == "quiz":
                    reply = handle_quiz_start(session, user, settings=settings)
                elif action == "study":
                    reply = handle_study(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=practice_target.message_thread_id,
                    )
                elif action == "progress":
                    reply = handle_progress(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=practice_target.message_thread_id,
                    )
                elif action == "simple_menu":
                    reply = handle_simple_more_menu(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=practice_target.message_thread_id,
                    )
                elif action == "stop":
                    reply = handle_stop(
                        session,
                        user,
                        chat_id=event.chat_id,
                        channel_id=channel_id,
                        message_thread_id=practice_target.message_thread_id,
                    )
                else:
                    reply = handle_today(
                        session,
                        user,
                        channel_id=channel_id,
                        message_thread_id=practice_target.message_thread_id,
                    )
                await send_reply(client, event.chat_id, reply, settings)
                if reply.quiz_question_delivery_id is not None:
                    # The follow-up session must see the just-claimed rows.
                    session.commit()
                    with session_scope(session_factory) as quiz_session:
                        await send_quiz_question(
                            client,
                            quiz_session,
                            settings,
                            reply.quiz_question_delivery_id,
                        )
                return
            state_store = StateStore(session)
            state = state_store.get(event.chat_id, telegram_user_id)
            if not _simple_event_authorized(sender_id, user, settings, state=state):
                await _reject_or_ignore(event, settings)
                return

            if talk.is_capture(state) and not _private_talk(event, sender, settings):
                await _reject_or_ignore(event, settings)
                return
            if talk.is_capture(state) and talk.lesson_waiting(session, user):
                # A text exercise started after the prompt takes priority.
                # A late reply to that prompt must still hit stale_reply below.
                state_store.clear(event.chat_id, telegram_user_id)
                state = None
            if talk.is_capture(state):
                reply = talk.handle_reply(
                    session, user, event.raw_text, talk.reply_id(event)
                )
            elif _private_talk(event, sender, settings) and await talk.stale_reply(
                event
            ):
                reply = talk.stale_prompt()
            elif (
                state is None or state.name in {ADD_WORDS_STATE, "confirm_upload"}
            ) and talk.looks_like_recap(event.raw_text or ""):
                if _private_talk(event, sender, settings):
                    reply = talk.unsolicited_recap()
                else:
                    reply = BotReply("Используй /talk import в личном чате с ботом.")
            elif state is not None and state.name == "upload":
                try:
                    material_text = await _material_text_from_event(event)
                except ValueError as exc:
                    reply = BotReply(f"Could not read material: {exc}")
                else:
                    if not material_text:
                        reply = BotReply(
                            "Send material as pasted text or a UTF-8 .md/.txt file."
                        )
                    else:
                        reply = handle_upload(
                            session,
                            user,
                            provider,
                            material_text,
                            type_=str(state.payload.get("type", "other")),
                        )
                state_store.clear(event.chat_id, telegram_user_id)
                reply = _material_upload_reply(reply, event, settings)
            elif state is not None and state.name == "simple_bonus":
                if not _simple_sender_allowed(sender_id, settings):
                    await _reject_or_ignore(event, settings)
                    return
                if not _simple_bonus_topic_matches(event, state, settings):
                    await _reject_or_ignore(event, settings)
                    return
                bonus_run = _active_simple_bonus_for_state(session, user, state)
                if bonus_run is None:
                    state_store.clear(event.chat_id, telegram_user_id)
                    reply = BotReply(
                        "Письменное задание завершено. Напиши /study, чтобы продолжить."
                    )
                else:
                    practice_target = _here_or_workspace(
                        event, settings, "practice_flow"
                    )
                    reply = handle_simple_bonus_text(
                        session,
                        user,
                        provider,
                        bonus_run,
                        event.raw_text,
                        channel_id=(
                            str(practice_target.chat_id)
                            if practice_target.chat_id is not None
                            else None
                        ),
                        message_thread_id=practice_target.message_thread_id,
                    )
                    current_bonus = _active_simple_bonus_for_state(session, user, state)
                    if current_bonus is None:
                        state_store.clear(event.chat_id, telegram_user_id)
            elif state is not None and state.name == ADD_WORDS_STATE:
                reply = handle_vocab_add(
                    session, user, event.raw_text, settings=settings
                )
                state_store.clear(event.chat_id, telegram_user_id)
            elif state is not None and state.name == DRILL_STATE:
                reply = handle_drill_answer(
                    session,
                    user,
                    provider,
                    int(state.payload["delivery_id"]),
                    event.raw_text,
                    chat_id=event.chat_id,
                )
            elif state is not None and state.name == "add":
                reply = handle_add_text(session, user, event.raw_text)
                state_store.clear(event.chat_id, telegram_user_id)
            elif state is not None and state.name == "edit_candidate":
                reply = handle_candidate_edit_value(
                    session,
                    user,
                    int(state.payload["candidate_id"]),
                    str(state.payload["field"]),
                    event.raw_text,
                )
                state_store.clear(event.chat_id, telegram_user_id)
                reply = _material_upload_reply(reply, event, settings)
            elif (simple_guard := handle_simple_text_guard(session, user)) is not None:
                reply = simple_guard
            else:
                feedback_target = _here_or_workspace(event, settings, "feedback")
                next_target = _here_or_workspace(event, settings, "next_prompt")
                summary_target = _here_or_workspace(event, settings, "summary")
                practice_target = _here_or_workspace(event, settings, "practice_flow")
                reply = handle_answer(
                    session,
                    user,
                    provider,
                    event.raw_text,
                    channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.chat_id is not None
                        else None
                    ),
                    message_thread_id=practice_target.message_thread_id,
                    next_channel_id=(
                        str(next_target.chat_id)
                        if next_target.message_thread_id is not None
                        else None
                    ),
                    next_message_thread_id=next_target.message_thread_id,
                    feedback_copy_channel_id=(
                        str(feedback_target.chat_id)
                        if feedback_target.message_thread_id is not None
                        else None
                    ),
                    feedback_copy_message_thread_id=feedback_target.message_thread_id,
                    summary_channel_id=(
                        str(summary_target.chat_id)
                        if summary_target.message_thread_id is not None
                        else None
                    ),
                    summary_message_thread_id=summary_target.message_thread_id,
                    progress_channel_id=(
                        str(practice_target.chat_id)
                        if practice_target.message_thread_id is not None
                        else None
                    ),
                    progress_message_thread_id=practice_target.message_thread_id,
                )
                if reply.text.startswith("No active exercise."):
                    if looks_like_word_list(event.raw_text):
                        reply = handle_vocab_add(
                            session, user, event.raw_text, settings=settings
                        )
                        # Keep the upload path reachable from the reply button.
                        state_store.set(
                            event.chat_id,
                            telegram_user_id,
                            "confirm_upload",
                            {"raw_text": event.raw_text},
                        )
                    else:
                        state_store.set(
                            event.chat_id,
                            telegram_user_id,
                            "confirm_upload",
                            {"raw_text": event.raw_text},
                        )
                        reply = handle_upload_prompt()
            await send_reply(client, event.chat_id, reply, settings)

    await client.start(bot_token=settings.telegram_bot_token)
    me = await client.get_me()
    LOG.info("Telethon bot connected as @%s", getattr(me, "username", "<unknown>"))
    scheduler = build_scheduler(settings, session_factory, client=client)
    scheduler.start()
    try:
        await client.run_until_disconnected()
    finally:
        scheduler.shutdown(wait=False)
