"""Telegram callbacks and authenticated MCP tools share a private SQLite journal."""

import json
import re
from datetime import UTC, datetime, timedelta

import pytest
import test_talk_mcp as mcp
from sqlalchemy import select
from test_talk_telegram import _bot, _Event

from fluentloop import talk_service
from fluentloop.bot import talk
from fluentloop.db.models import (
    LearningItem,
    MistakeEvent,
    PracticeSession,
    TalkObservation,
    TalkReport,
    User,
)
from fluentloop.talk_import import parse_import
from fluentloop.talk_programme import set_programme

# Reuse the isolated JWT issuer and the temporary database of the transport suite.
factory = mcp.factory
sign = mcp.sign


async def _command(bot, action):
    before = len(bot.sent)
    await bot.on_command(_Event(f"/talk {action}"))
    (reply,) = bot.sent[before:]
    assert reply.chat_id == 123456789
    return reply


async def _tap(bot, card, label):
    (data,) = [b.data for row in card.buttons for b in row if b.text == label]
    event = _Event(data=data)
    before = len(bot.sent)
    await bot.on_callback(event)
    (reply,) = event.edits + bot.sent[before:]
    return reply


async def _call(client, name, **args):
    result = await client.call_tool(name, args)
    assert not result.isError
    return result.structuredContent


async def _connect(bot, client, mode):
    start = await _command(bot, "connect")
    instruction = await _tap(bot, start, "Получить код")
    code = re.search(r"pair_code='([^']+)'", instruction.raw_text)[1]
    assert (await client.call_tool("get_practice_context", {})).isError
    pair = await _call(client, "pair_practice_account", pair_code=code)
    assert pair["status"] == "confirm_in_telegram"
    prompt = await _tap(bot, instruction, "Проверить связь")
    assert pair["fingerprint"] in prompt.text and code not in prompt.text
    assert (await client.call_tool("get_practice_context", {})).isError
    grant = await _tap(bot, prompt, mode + " + обзоры")
    assert f"Разрешено · {mode}" in grant.text and "Обзоры · да" in grant.text


async def test_hour_discussion_keeps_one_ref_and_one_plan(
    factory, settings, sign, monkeypatch
):
    clock = datetime(2026, 12, 12, 18, tzinfo=UTC)
    monkeypatch.setattr(talk_service, "utc_now", lambda: clock)
    monkeypatch.setattr(talk, "utc_now", lambda: clock)
    monkeypatch.setenv("FLUENTLOOP_TALK_TUNNEL", "true")
    with factory() as db:
        bot = await _bot(db, settings, monkeypatch)

    phrases = [
        "met its target",
        "went home empty-handed",
        "warned the planners",
        "despite strong sales",
        "take orders in advance",
        "forecast demand",
        "Although we met our target, complaints doubled.",
    ]
    step = {"scenario": "discussion", "skill": "summarise", "grammar": "linkers"}
    plan = json.loads(talk_service.teacher_text().splitlines()[-1])["programme"]
    plan["last_session"] = {**step, "outcome": "unaided"}
    plan["next_sessions"][0] = {**step, "skill": "disagree"}
    async with mcp._client(factory, settings, sign()) as client:
        await _connect(bot, client, "Автозапись")
        ctx = await _call(client, "get_practice_context", minutes=10, topic="Planning")
        ref = ctx["session_ref"]
        clock += timedelta(hours=1)
        report = {
            "topic": "Production targets and customer service",
            "next_goal": "Challenge a service measure without a cue.",
            "chunks": [
                {
                    "text": phrase,
                    "speaker": "learner",
                    "help": "supplied" if i == 0 else "none",
                    "result": "used",
                }
                for i, phrase in enumerate(phrases)
            ],
            "revisit": [phrases[0], phrases[3], phrases[-1]],
            "programme": plan,
        }
        manual = parse_import(json.dumps(report), clock)
        assert manual.programme.last_session.scenario == "discussion"
        payload = dict(report, session_ref=ref, ended_at=clock.isoformat())
        saved = await _call(client, "record_practice_session", **payload)
        assert saved["status"] == "recorded" and saved["active_items_added"] == 0
        assert await _call(client, "record_practice_session", **payload) == saved
        card = (await _command(bot, "report")).raw_text
        assert all(phrase in card for phrase in phrases)
        assert "Свободная дискуссия" in (await _command(bot, "plan")).raw_text
        clock += timedelta(days=1)
        following = await _call(client, "get_practice_context")
        assert following["programme"] == plan
        assert following["next_goal"] == report["next_goal"]
        assert following["last_chunks"] == [
            {"text": phrases[0], "help": "supplied"},
            {"text": phrases[3], "help": "none"},
            {"text": phrases[-1], "help": "none"},
        ]
        assert (await _call(client, "get_practice_review"))["reports"] == 1


@pytest.mark.parametrize("mode", ["Автозапись", "С проверкой"])
async def test_connected_interview_to_next_local_day(
    factory, settings, sign, monkeypatch, mode
):
    clock = datetime(2026, 3, 5, 20, 40, tzinfo=UTC)
    monkeypatch.setattr(talk_service, "utc_now", lambda: clock)
    monkeypatch.setattr(talk, "utc_now", lambda: clock)
    monkeypatch.setenv("FLUENTLOOP_TALK_TUNNEL", "true")
    starter = json.loads(talk_service.teacher_text().splitlines()[-1])["programme"]
    starter.pop("last_session")
    with factory() as db:
        owner = db.scalars(select(User)).one()
        level = owner.level
        set_programme(db, owner, starter, now=clock)
        bot = await _bot(db, settings, monkeypatch)

    async with mcp._client(factory, settings, sign()) as client:
        await _connect(bot, client, mode)
        initial = await _call(client, "get_practice_context", minutes=10)
        assert initial["programme"] == starter
        assert initial["level_goal"] == "B2+"
        assert (await _call(client, "get_practice_review"))["reports"] == 0
        ref = initial["session_ref"]
        first, *remaining = initial["programme"]["next_sessions"]
        updated = {
            **starter,
            "last_session": {**first, "outcome": "assisted"},
            "next_sessions": [{**first, "grammar": "past_continuous"}, *remaining],
        }
        clock += timedelta(minutes=10)
        phrase = "We postponed the launch."
        heard = "We postpone the launch yesterday."
        report = {
            "session_ref": ref,
            "source": "dot",
            "ended_at": clock.isoformat(),
            "topic": "Launch decision",
            "next_goal": "Describe what was happening when the tests failed.",
            "programme": updated,
            "chunks": [
                {
                    "text": phrase,
                    "speaker": "learner",
                    "help": "supplied",
                    "result": "used",
                }
            ],
            "checks": [{"key": "past.specific", "help": "supplied", "result": "used"}],
            "corrections": [
                {"turn": "a", "key": "past.specific", "heard": heard, "better": phrase}
            ],
        }
        first_save = await _call(client, "record_practice_session", **report)
        assert first_save["confirmed_events"] == first_save["active_items_added"] == 0
        pending = mode == "С проверкой"
        assert first_save["status"] == ("pending" if pending else "recorded")
        history = await _command(bot, "memory")
        label = ("Проверить · " if pending else "") + "05.03 · Launch decision"
        card = await _tap(bot, history, label)
        if pending:
            assert (await _call(client, "get_practice_context"))["programme"] == starter
            assert (await _call(client, "get_practice_review"))["reports"] == 0
            card = await _tap(bot, card, "Сохранить отчёт")
        assert f"{heard} → {phrase}" in card.text and "наблюдение" in card.text
        assert ref not in card.text
        plan = (await _command(bot, "plan")).raw_text
        assert "Грамматика · B1+" in plan and "Словарный запас · B2" in plan
        assert "1. Собеседование · рассказать о случае · Past Continuous" in plan
        assert (await _call(client, "get_practice_context"))["last_chunks"] == []

    # Resume in a fresh client after midnight in Moscow, still on the same UTC day.
    clock += timedelta(minutes=20)
    async with mcp._client(factory, settings, sign()) as client:
        receipt = await _call(client, "get_practice_receipt", session_ref=ref)
        replay = await _call(client, "record_practice_session", **report)
        assert receipt["status"] == replay["status"] == "recorded"
        assert first_save["receipt"] == replay["receipt"] == receipt["receipt"]
        review = await _call(client, "get_practice_review", days=7)
        assert review["sources"] == {"dot": 1} and review["external_only"]
        assert review["attempted"] == review["checks"]["assisted"] == 1
        assert review["checks"]["unaided"] == 0
        assert "С помощью: 1" in (await _command(bot, "review")).raw_text
        context = await _call(client, "get_practice_context")
        assert context["local_day"] == "2026-03-06"
        assert context["programme"] == updated and context["session_ref"] != ref
        assert context["last_chunks"] == [{"text": phrase, "help": "supplied"}]
        assert context["next_goal"] == report["next_goal"]
        assert phrase in (await _command(bot, "brief")).raw_text
        assert heard not in str((receipt, review, context))

    async with mcp._client(factory, settings, sign(sub="unpaired")) as other:
        result = await other.call_tool("get_practice_receipt", {"session_ref": ref})
        assert result.isError and receipt["receipt"] not in str(result)
    with factory() as db:
        assert db.scalars(select(TalkReport)).one().receipt == receipt["receipt"]
        assert db.scalars(select(TalkObservation)).one().status == "reported"
        assert db.scalars(select(User)).one().level == level
        for model in (LearningItem, MistakeEvent, PracticeSession):
            assert db.scalar(select(model)) is None
