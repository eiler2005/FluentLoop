"""EPIC-31. A private report can be read independently of receipt delivery."""

import json
import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from inspect import iscoroutinefunction

import pytest
from sqlalchemy import select
from test_epic08_scheduler import FakeClient
from test_talk_telegram import _FORUM, _bot, _buttons, _Event, _tap

from fluentloop import scheduler, talk_memory, talk_service
from fluentloop.bot import talk
from fluentloop.db.models import (
    LearningItem,
    TalkObservation,
    TalkReport,
    User,
    utc_now,
)
from fluentloop.db.session import make_session_factory
from fluentloop.learning_prefs import set_learning_mode
from fluentloop.users import ensure_user


@pytest.fixture()
def owner(db_session, settings):
    return ensure_user(db_session, 123456789, settings)


@pytest.mark.parametrize("mode", ["simple", "advanced"])
def test_open_report_and_distinguish_help_before_review(db_session, owner, mode):
    set_learning_mode(db_session, owner, mode)
    menu = talk.handle_talk(db_session, owner)
    assert "talk:report" in _buttons(menu)
    empty = _tap(db_session, owner, menu, "report")
    assert "Отчётов пока нет" in empty.text and "/talk report on" in empty.text
    assert "В исходном чате звонка" in empty.text
    assert "Где отчёт за урок? Проверь и сохрани итог в FluentLoop" in empty.text
    assert "/talk memory" in empty.text and "/talk import" in empty.text
    data = json.loads(talk_service.teacher_text().splitlines()[-1])
    data["programme"]["last_session"].update(
        grammar="past_continuous", outcome="needs_help"
    )
    data.update(
        success="Explained the decision.",
        next_goal="Describe the incident without a cue.",
        revisit=["Keep it short.", "We ran a trial."],
        chunks=[
            {
                "text": "We had a fallback.",
                "speaker": "learner",
                "help": "none",
                "result": "used",
                "ru": "У нас был запасной вариант.",
                "stress": "fallback",
            },
            {"text": "Keep it short.", "result": "echo", "help": "model"},
            {"text": "Take your time.", "speaker": "tutor", "result": "shown"},
            {"text": "We ran a trial.", "speaker": "learner", "help": "supplied"},
            {"text": "Any concerns?"},
        ],
        corrections=[{"turn": "a", "heard": "a advice", "better": "some advice"}],
    )
    report = talk_service.import_report(db_session, owner, json.dumps(data))
    draft = talk.handle_talk(db_session, owner, "report")
    assert draft.text == _tap(db_session, owner, menu, "report").text
    for part in (
        "Черновик",
        data["success"],
        "Past Continuous · нужна помощь",
        "was/were + -ing",
        "We had a fallback. · самостоятельно",
        "У нас был запасной вариант.",
        "Ударение · fallback",
        "Что доучить · Keep it short. / We ran a trial.",
        "Keep it short. · повтор за учителем",
        "Take your time. · пример учителя",
        "We ran a trial. · с подсказкой",
        "Any concerns? · нет данных",
        "a advice → some advice",
        data["next_goal"],
        "Дальше по отчёту · Собеседование",
    ):
        assert part in draft.text
    assert report.status == "pending"
    assert not any(action.startswith("talk:verify:") for action in _buttons(draft))
    saved = _tap(db_session, owner, draft, "accept:")
    assert report.status == "recorded"
    assert saved.text == talk.handle_talk(db_session, owner, "report").text
    assert db_session.scalar(select(TalkObservation.status)) == "reported"
    assert db_session.scalar(select(LearningItem)) is None


def test_private_notice_is_redacted_and_opens_one_report(db_session, owner, settings):
    peer = ensure_user(db_session, 2, settings)
    current = talk_service.import_report(
        db_session, owner, "Тема: Budget\nФразы: reduce costs"
    )
    talk_service.import_report(
        db_session, owner, "Тема: Logistics\nФразы: status update"
    )
    notice = talk.report_notice(db_session, owner, current.id)
    assert (
        notice.target_chat_id == owner.telegram_user_id and not notice.message_thread_id
    )
    assert "Черновик" in notice.text
    assert all(
        part not in str(notice)
        for part in ("Budget", "reduce costs", current.receipt, current.session_ref)
    )
    assert "Budget" not in _tap(db_session, peer, notice, "report:").text
    with pytest.raises(ValueError):
        talk.report_notice(db_session, peer, current.id)
    opened = _tap(db_session, owner, notice, "report:")
    assert "Budget" in opened.text and "Logistics" not in opened.text
    _tap(db_session, owner, opened, "accept:")
    assert "сохранён" in talk.report_notice(db_session, owner, current.id).text
    talk_memory.forget_report(
        db_session, owner, current.id, talk_memory.revision(db_session, owner)
    )
    with pytest.raises(ValueError):
        talk.report_notice(db_session, owner, current.id)
    assert "Budget" not in _tap(db_session, owner, notice, "report:").text


def test_latest_by_lesson_time_respects_owner_and_erasure(db_session, owner, settings):
    now = utc_now()
    current = talk_service.import_report(
        db_session, owner, "Тема: Current\nФразы: current", now=now
    )
    talk_service.import_report(
        db_session,
        owner,
        "Тема: Earlier\nФразы: earlier",
        now=now - timedelta(days=1),
    )
    peer = ensure_user(db_session, 2, settings)
    talk_service.import_report(db_session, peer, "Тема: Other\nФразы: other")
    assert "Current" in talk.handle_talk(db_session, owner, "report").text
    talk_memory.forget_report(
        db_session, owner, current.id, talk_memory.revision(db_session, owner)
    )
    latest = talk.handle_talk(db_session, owner, "report")
    assert "Earlier" in latest.text and "Other" not in latest.text


def test_missing_today_hint_only_on_latest_after_local_midnight(
    db_session, owner, monkeypatch
):
    owner.timezone = "Europe/Moscow"
    clock = datetime(2026, 12, 12, 20, 59, tzinfo=UTC)
    monkeypatch.setattr(talk, "utc_now", lambda: clock)
    report = talk_service.import_report(
        db_session, owner, "Тема: Budget\nФразы: reduce costs", now=clock
    )
    today = talk.handle_talk(db_session, owner, "report")
    assert today.text.startswith("Черновик") and "Где отчёт" not in today.text

    clock += timedelta(minutes=1)
    latest = talk.handle_talk(db_session, owner, "report")
    assert latest.text.startswith("За сегодня отчёта пока нет.")
    assert "В исходном чате звонка" in latest.text
    assert "Где отчёт за урок? Проверь и сохрани итог в FluentLoop" in latest.text
    assert "/talk memory" in latest.text and "/talk import" in latest.text
    assert latest.text.endswith(today.text)
    assert _buttons(latest) == _buttons(today)
    history = talk.handle_talk(db_session, owner, "memory")
    opened = _tap(db_session, owner, history, f"report:{report.id}")
    assert opened.text == today.text
    assert report.status == "pending"


def test_subscription_is_local_idempotent_and_preserves_open_lesson(
    db_session, owner, settings
):
    key = talk.REPORT_AFTER_ID
    set_learning_mode(db_session, owner, "simple")
    initial = dict(owner.preferences_json)
    version = talk_memory.revision(db_session, owner)
    assert key not in initial
    before = talk.handle_talk(db_session, owner)
    assert "выключены. Включить — /talk report on" in before.text
    talk.handle_talk(db_session, owner, "report on")
    after = talk.handle_talk(db_session, owner)
    assert "включены. Отключить — /talk report off" in after.text
    assert owner.preferences_json[key] == 0
    assert version == talk_memory.revision(db_session, owner)
    report = talk_service.import_report(db_session, owner, "Тема: Scope\nФразы: scope")
    peer = ensure_user(db_session, 2, settings)
    talk_service.import_report(db_session, peer, "Тема: Time\nФразы: time")
    talk.handle_talk(db_session, owner, "report on")
    assert owner.preferences_json[key] == 0
    assert "/talk report off" in talk.handle_talk(db_session, owner, "report").text
    talk.handle_talk(db_session, owner, "report off")
    assert owner.preferences_json == initial
    talk_memory.forget_report(
        db_session, owner, report.id, talk_memory.revision(db_session, owner)
    )
    talk.handle_talk(db_session, owner, "report on")
    db_session.commit()
    db_session.expire_all()
    assert owner.preferences_json == {**initial, key: report.id}
    assert key not in peer.preferences_json


@pytest.mark.parametrize("age_days", [0, 1])
def test_long_reports_preserve_whole_examples_and_review(db_session, owner, age_days):
    chunks = [
        {"text": "x" * 159 + letter, "stress": "x" * 159 + letter, "ru": "я" * 160}
        for letter in "abcdefg"
    ]
    data = {
        "topic": "Long lesson",
        "chunks": chunks,
        "success": "🌳" * 160,
        "next_goal": "Z" * 160,
        "corrections": [
            {"turn": letter, "heard": "a" * 159 + letter, "better": "b" * 159 + letter}
            for letter in "abc"
        ],
    }
    report = talk_service.import_report(
        db_session,
        owner,
        json.dumps(data, ensure_ascii=False),
        now=utc_now() - timedelta(days=age_days),
    )
    page = talk.handle_talk(db_session, owner, "report")
    history = talk.handle_talk(db_session, owner, "memory")
    first = _tap(db_session, owner, history, f"report:{report.id}")
    assert page.text.endswith(first.text)
    assert "Где отчёт" not in first.text
    assert _buttons(first) == _buttons(page)
    texts = []
    for index in range(1, 6):
        assert len(page.text.encode("utf-16-le")) <= 4096 * 2
        texts.append(first.text if index == 1 else page.text)
        next_page = f"talk:report:{report.id}:{index}"
        if next_page not in _buttons(page):
            break
        assert not any(a.startswith("talk:accept:") for a in _buttons(page))
        page = talk.handle_callback(db_session, owner, next_page)
    assert 1 < len(texts) < 6
    assert _tap(db_session, owner, page, "report:").text == texts[-2]
    for chunk in chunks:
        assert any(chunk["text"] in text and chunk["ru"] in text for text in texts)
    assert data["next_goal"] in texts[-1]
    _tap(db_session, owner, page, "accept:")
    assert report.status == "recorded"


async def test_report_and_opt_in_require_private_commands(
    db_session, settings, monkeypatch
):
    bot = await _bot(db_session, settings, monkeypatch)
    for command in ("report", "report on", "report off"):
        event = _Event("/talk " + command, chat_id=_FORUM)
        await bot.on_command(event)
        assert "личном" in event.answers[-1] and not bot.sent
    await bot.on_command(_Event("/talk report on"))
    assert bot.sent[-1].chat_id == 123456789
    assert db_session.scalar(select(User)).preferences_json[talk.REPORT_AFTER_ID] == 0
    await bot.on_command(_Event("/talk report off"))
    db_session.expire_all()
    assert talk.REPORT_AFTER_ID not in db_session.scalar(select(User)).preferences_json


def _connected_report(session, user, *, auto_log=True):
    now = utc_now()
    ref = talk_service.get_practice_context(session, user, "test", now=now)[
        "session_ref"
    ]
    payload = {
        "session_ref": ref,
        "source": "dot",
        "ended_at": now.isoformat(),
        "topic": "Confidential topic",
        "success": "Private sentence",
    }
    receipt = talk_service.record_practice_session(
        session, user, "test", payload, auto_log=auto_log, now=now
    )
    row = session.scalars(
        select(TalkReport).where(TalkReport.receipt == receipt["receipt"])
    ).one()
    return row, payload


@pytest.mark.parametrize("auto_log", [True, False])
async def test_report_job_delivers_only_new_private_receipts_once(
    db_session, settings, owner, auto_log
):
    factory = make_session_factory(db_session.get_bind())
    client = FakeClient()
    settings = replace(
        settings, telegram_forum_group_id=str(_FORUM), telegram_topic_summary_id=44
    )
    assert (
        scheduler.build_scheduler(settings, factory).get_job("talk_report_tick") is None
    )
    job = scheduler.build_scheduler(settings, factory, client=client).get_job(
        "talk_report_tick"
    )
    assert job.func is scheduler.send_report_notices and iscoroutinefunction(job.func)
    assert job.max_instances == 1 and job.coalesce
    set_learning_mode(db_session, owner, "simple")
    _connected_report(db_session, owner)
    talk.handle_talk(db_session, owner, "report on")
    talk_service.import_report(db_session, owner, "Тема: Budget\nФразы: reduce costs")
    erased, _ = _connected_report(db_session, owner)
    talk_memory.forget_report(
        db_session, owner, erased.id, talk_memory.revision(db_session, owner)
    )
    target, payload = _connected_report(db_session, owner, auto_log=auto_log)
    db_session.commit()
    assert await job.func(*job.args) == 1
    ((chat_id, text, controls),) = client.messages
    assert chat_id == owner.telegram_user_id
    assert ("сохранён" if auto_log else "Черновик") in text
    assert controls["parse_mode"] is None
    button = controls["buttons"][0][0]
    assert button.data == f"talk:report:{target.id}".encode()
    for part in (
        payload["topic"],
        payload["success"],
        target.receipt,
        target.session_ref,
    ):
        assert part not in str(client.messages)

    with factory() as fresh:
        learner = fresh.get(User, owner.id)
        assert learner.preferences_json[talk.REPORT_AFTER_ID] == target.id
        report = talk.handle_callback(fresh, learner, button.data.decode())
        assert payload["topic"] in report.text
        if not auto_log:
            _tap(fresh, learner, report, "accept:")
        retry = talk_service.record_practice_session(
            fresh, learner, "test", payload, auto_log=auto_log
        )
        assert retry["receipt"] == target.receipt and retry["status"] == "recorded"
        fresh.commit()
    assert await job.func(*job.args) == 0
    assert len(client.messages) == 1


async def test_notice_requires_consent_and_current_telegram_admission(
    db_session, owner, settings
):
    factory = make_session_factory(db_session.get_bind())
    client = FakeClient()
    peer = ensure_user(db_session, 2, settings)
    _connected_report(db_session, owner)
    talk.handle_talk(db_session, peer, "report on")
    report, _ = _connected_report(db_session, peer)
    db_session.commit()
    assert await scheduler.send_report_notices(client, factory, settings) == 0
    open_bot = replace(settings, telegram_allowed_user_id=None)
    forum = replace(open_bot, telegram_forum_group_id=str(peer.telegram_user_id))
    assert await scheduler.send_report_notices(client, factory, forum) == 0
    assert not client.messages
    assert await scheduler.send_report_notices(client, factory, open_bot) == 1
    assert client.messages[0][0] == peer.telegram_user_id
    button = client.messages[0][2]["buttons"][0][0]
    assert button.data == f"talk:report:{report.id}".encode()
    _connected_report(db_session, peer)
    talk.handle_talk(db_session, peer, "report off")
    db_session.commit()
    assert await scheduler.send_report_notices(client, factory, open_bot) == 0
    assert len(client.messages) == 1


@pytest.mark.parametrize("blocked", ["forum", "negative", "boolean"])
async def test_invalid_rows_do_not_starve_a_subscribed_learner(
    db_session, owner, settings, blocked
):
    settings = replace(settings, telegram_allowed_user_id=None)
    peer = ensure_user(db_session, 2, settings)
    if blocked == "forum":
        settings = replace(settings, telegram_forum_group_id=str(peer.telegram_user_id))
        talk.handle_talk(db_session, peer, "report on")
    else:
        # SQLite's JSON extractor otherwise treats false like an opted-in zero.
        bad_cursor = -1 if blocked == "negative" else False
        peer.preferences_json = {talk.REPORT_AFTER_ID: bad_cursor}
    for _ in range(20):
        _connected_report(db_session, peer)
    talk.handle_talk(db_session, owner, "report on")
    _connected_report(db_session, owner)
    db_session.commit()
    factory = make_session_factory(db_session.get_bind())
    client = FakeClient()
    assert await scheduler.send_report_notices(client, factory, settings) == 1
    assert [uid for uid, _, _ in client.messages] == [owner.telegram_user_id]


async def test_telegram_failure_cannot_log_private_details_or_replay_claim(
    db_session, owner, settings, monkeypatch, caplog
):
    factory = make_session_factory(db_session.get_bind())
    talk.handle_talk(db_session, owner, "report on")
    row, payload = _connected_report(db_session, owner)
    db_session.commit()
    logger = logging.Logger("test.private.notice")
    logger.addHandler(caplog.handler)
    monkeypatch.setattr(scheduler, "LOG", logger)
    client = FakeClient()

    async def timeout(*args, **kwargs):
        with factory() as read:
            assert (
                read.get(User, owner.id).preferences_json[talk.REPORT_AFTER_ID]
                == row.id
            )
        raise TimeoutError(payload["topic"])

    monkeypatch.setattr(client, "send_message", timeout)
    assert await scheduler.send_report_notices(client, factory, settings) == 0
    assert "TimeoutError" in caplog.text
    for secret in (payload["topic"], row.receipt, str(owner.telegram_user_id)):
        assert secret not in caplog.text
    assert await scheduler.send_report_notices(FakeClient(), factory, settings) == 0
    assert payload["topic"] in talk.handle_talk(db_session, owner, "report").text
