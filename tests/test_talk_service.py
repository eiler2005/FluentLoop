"""Exercise the same conversation contract through DM import and connected calls."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier

import pytest
from sqlalchemy import func, select

from fluentloop import talk_memory, talk_service
from fluentloop.db.models import (
    GrammarConcept,
    LearningItem,
    LessonPlan,
    MistakePattern,
    PracticeAttempt,
    TalkObservation,
    TalkReport,
    User,
)
from fluentloop.db.session import make_engine, make_session_factory
from fluentloop.grammar import seed_concepts
from fluentloop.talk_import import parse_import
from fluentloop.talk_schema import Chunk, Report
from fluentloop.workplace_roadmap import default_plan, save_plan

NOW = datetime(2026, 12, 12, 20, 45, tzinfo=UTC)
TOMORROW = NOW + timedelta(minutes=20)
BINDING = "test-connection"
MANUAL = """Тема: Бюджет
Фразы: flag a risk | costs will go UP — расходы вырастут
С помощью: flag a risk
Было: costs grow up → costs go up
Цель: Explain a cost increase.
Повторить: costs will go UP"""


@pytest.fixture
def learner(db_session):
    user = User(telegram_user_id=123456789)
    db_session.add(user)
    db_session.flush()
    return user


def _context(session, user, now=NOW):
    return talk_service.get_practice_context(session, user, BINDING, now=now)


def _report(session, user, now=NOW):
    example = (
        (Path(__file__).parents[1] / "docs/conversation-tutor/integration.md")
        .read_text(encoding="utf-8")
        .split("```json\n")[2]
        .split("```")[0]
    )
    return {
        **json.loads(example),
        "session_ref": _context(session, user, now)["session_ref"],
        "ended_at": now.isoformat(),
    }


def _write(session, user, data, now=NOW, auto=True):
    return talk_service.record_practice_session(
        session, user, BINDING, data, now=now, auto_log=auto
    )


def test_local_import_review_and_explicit_revisit(db_session, learner):
    s = db_session
    r = talk_service.import_report(s, learner, MANUAL, now=NOW)
    assert r.status == "pending" and r.source == "manual"
    assert _context(s, learner, TOMORROW)["last_chunks"] == []
    with pytest.raises(ValueError):
        talk_service.accept_report(s, learner, r.id, 0)
    talk_service.accept_report(s, learner, r.id, 1)
    assert _context(s, learner)["last_chunks"] == []
    data = _context(s, learner, TOMORROW)
    assert data["last_chunks"] == [
        {"text": "costs will go UP", "help": "unknown"},
        {"text": "flag a risk", "help": "supplied"},
    ]
    assert data["next_goal"] == "Explain a cost increase."
    assert r.payload["chunks"][1]["stress"] == "UP"
    assert r.payload["chunks"][1]["ru"] == "расходы вырастут"
    assert _context(s, learner, TOMORROW)["memory_version"] == 2
    talk_service.revisit_chunk(s, learner, r.id, 0, 2, now=NOW)
    assert _context(s, learner)["last_chunks"] == [
        {"text": "flag a risk", "help": "supplied"}
    ]
    assert _context(s, learner, TOMORROW)["last_chunks"][0]["text"] == "flag a risk"
    obs = s.scalar(select(TalkObservation))
    assert obs.key == "costs.increase" and obs.status == "reported"
    with pytest.raises(ValueError):
        talk_service.import_report(s, learner, MANUAL, now=NOW + timedelta(seconds=30))
    assert s.scalar(select(LearningItem)) is None
    assert s.scalar(select(PracticeAttempt)) is None


def test_receipt_retry_revocation_and_erase(db_session, learner):
    s = db_session
    data = _report(s, learner)
    stale = _report(s, learner)
    ref = data["session_ref"]
    assert talk_service.get_practice_receipt(s, learner, BINDING, ref, now=NOW) == {
        "status": "missing"
    }
    received = _write(s, learner, data)
    assert received["status"] == "recorded" and received["reported_corrections"] == 1
    assert _write(s, learner, data) == received
    assert (
        talk_service.get_practice_receipt(s, learner, BINDING, ref, now=NOW)["receipt"]
        == received["receipt"]
    )
    with pytest.raises(ValueError):
        _write(s, learner, {**data, "topic": "other"})
    with pytest.raises(ValueError):
        _write(s, learner, {**data, "source": "live"})
    with pytest.raises(ValueError):
        _write(s, learner, {**stale, "topic": "changed"})
    with pytest.raises(ValueError):
        _write(s, learner, data, NOW + timedelta(days=1))
    with pytest.raises(ValueError):
        talk_service.get_practice_receipt(s, learner, "rotated", ref, now=NOW)
    with pytest.raises(ValueError):
        talk_service.import_report(s, learner, json.dumps(data), now=NOW)
    with pytest.raises(ValueError, match="уже передавался"):
        talk_service.import_report(
            s,
            learner,
            "Тема: client update\nФразы: costs will go UP! | roll it out in STAGES\n"
            "Было: costs will grow up → costs will go up\n"
            "Цель: Explain a higher bill without a verb cue.",
            now=NOW + timedelta(minutes=5),
        )
    assert talk_memory.revision(s, learner) == 1
    assert s.scalar(select(func.count(TalkObservation.id))) == 1
    assert "grow up" not in json.dumps(_context(s, learner, TOMORROW))
    assert "roll it out in stages" in talk_service.brief_text(s, learner, now=TOMORROW)
    row = s.scalar(select(TalkReport))
    talk_memory.forget_report(s, learner, row.id, 1)
    assert _context(s, learner, TOMORROW)["last_chunks"] == []
    with pytest.raises(ValueError):
        _write(s, learner, data)
    with pytest.raises(ValueError):
        talk_service.get_practice_receipt(s, learner, BINDING, ref, now=NOW)


def test_other_profile_cannot_use_another_ref_or_modify(db_session, learner):
    s = db_session
    other = User(telegram_user_id=1)
    s.add(other)
    s.flush()
    data = _report(s, learner)
    with pytest.raises(ValueError):
        _write(s, other, data)
    assert _write(s, learner, data, auto=False)["status"] == "pending"
    r = s.scalar(select(TalkReport))
    with pytest.raises(ValueError):
        talk_service.accept_report(s, other, r.id, 0)
    talk_service.accept_report(s, learner, r.id, 1)
    with pytest.raises(ValueError):
        talk_service.revisit_chunk(s, other, r.id, 0, 0)
    assert talk_memory.revision(s, other) == 0
    assert _context(s, other, TOMORROW)["last_chunks"] == []
    assert talk_service.get_practice_review(s, other, now=TOMORROW)["reports"] == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"user_id": 1},
        {"transcript": "unwanted"},
        {"topic": "x" * 161},
        {"topic": "/upload"},
        {"topic": "https://example.invalid/"},
        {"topic": "t.me/sample"},
        {"topic": "tg://test"},
        {"topic": "a\nb"},
        {"topic": "a" * 14000},
        {"chunks": [{"text": "x"}] * 8},
        {"revisit": ["not present"]},
        {"checks": [{"key": "unknown", "result": "used"}]},
        {"ended_at": "2026-12-12T20:45:00"},
        {"ended_at": TOMORROW.isoformat()},
        {"session_ref": "x" * 80},
        {"shadowing": {"repeats": True}},
        {"chunks": [{"text": "costs will rise", "stress": "buy"}], "revisit": []},
        {
            "chunks": [{"text": "costs", "speaker": "tutor", "result": "used"}],
            "revisit": [],
        },
    ],
)
def test_bad_input_leaves_no_trace(db_session, learner, changes):
    data = _report(db_session, learner)
    with pytest.raises(ValueError):
        _write(db_session, learner, {**data, **changes})
    assert talk_memory.revision(db_session, learner) == 0
    assert db_session.scalar(select(TalkReport)) is None


def test_repeated_turn_and_ambiguous_import():
    pair = {"turn": "t1", "heard": "bad", "better": "good"}
    with pytest.raises(ValueError):
        Report(
            session_ref="trial", ended_at=NOW, topic="test", corrections=[pair, pair]
        )
    with pytest.raises(ValueError, match="Проверьте итог") as exc:
        parse_import("Тема: Тест\nНеизвестный секретный текст", NOW)
    assert "секретный" not in str(exc.value)
    example = parse_import(
        "Topic: City\nChunks:\n- go up\n- look ahead\nCorrections:\n"
        "1. prices grow up -> prices rise\n2. ask → request",
        NOW,
    )
    assert [c.key for c in example.corrections] == ["prices.increase", "other"]
    with pytest.raises(ValueError):
        parse_import("Тема: Test\nФразы: a chunk\nЗаметки: personal", NOW)
    first_person = parse_import("Тема: Test\nФразы: I can DO that", NOW)
    assert first_person.chunks[0].stress == "DO"


@pytest.mark.parametrize("file", ["conversation-tutor/integration.md", "user-guide.md"])
def test_documented_recap_can_be_pasted(file):
    doc = (Path(__file__).parents[1] / "docs" / file).read_text(encoding="utf-8")
    recap = doc.split("```text\nТема: Бюджет\n")[1].split("```")[0]
    parsed = parse_import("Тема: Бюджет\n" + recap, NOW)
    assert parsed.source == "manual" and parsed.corrections[0].key == "costs.increase"
    assert len(parsed.chunks) == 2 and parsed.chunks[1].stress == "UP"


def test_packaged_teacher_fits_private_message():
    teacher = talk_service.teacher_text()
    assert 0 < len(teacher) < 3800
    for instruction in (
        "Let's do shadowing",
        "Let's wrap up",
        "Wait for done",
        "get_practice_context",
        "get_practice_receipt",
        "Без обмена",
    ):
        assert instruction in teacher


@pytest.mark.parametrize("stress", ["CHECK in", "check in early", "You’re", "you're"])
def test_stress_can_mark_an_entire_phrase(stress):
    assert (
        Chunk(text="You’re welcome to check in early.", stress=stress).stress == stress
    )


@pytest.mark.parametrize(
    "stress", ["in ear", "check early", "re", "!", "welcome to check in early"]
)
def test_stress_cannot_add_text_or_match_a_partial_word(stress):
    with pytest.raises(ValueError):
        Chunk(text="You’re welcome to check in early.", stress=stress)


def test_warmup_filters_misheard_or_protected_fragments(db_session, learner):
    s = db_session
    s.add(
        LearningItem(
            user_id=learner.id, type="chunk", text="flag a risk", status="archived"
        )
    )
    report = talk_service.import_report(
        s,
        learner,
        "Тема: Test\nФразы: I will FLAG a risk! | costs GROW up. | flag a riskier one\n"
        "Было: costs grow up → costs go up\nЦель: Try to flag a risk.",
        now=NOW,
    )
    talk_service.accept_report(s, learner, report.id, 1)
    talk_service.revisit_chunk(s, learner, report.id, 0, 2, now=NOW)
    ctx = _context(s, learner, TOMORROW)
    assert ctx["last_chunks"] == [{"text": "flag a riskier one", "help": "unknown"}]
    assert ctx["next_goal"] is None


def test_review_does_not_inflate_evidence(db_session, learner):
    for i, (result, help_kind) in enumerate(
        (
            ("alternative", "none"),
            ("echo", "model"),
            ("skipped", "none"),
            ("used", "none"),
            ("used", "supplied"),
            ("used", "unknown"),
            ("needs_help", "none"),
            ("used", "none"),
        )
    ):
        now = NOW - timedelta(days=i)
        data = _report(db_session, learner, now)
        data["checks"] = [
            {"key": "costs.increase", "result": result, "help": help_kind}
        ]
        _write(db_session, learner, data, now)
    week = talk_service.get_practice_review(db_session, learner, now=NOW)
    assert week["reports"] == 7 and week["attempted"] == 5
    assert set(week["checks"].values()) == {1}
    assert "grow up" not in json.dumps(week)
    assert (
        talk_service.get_practice_review(db_session, learner, 30, now=NOW)["checks"][
            "unaided"
        ]
        == 2
    )
    with pytest.raises(ValueError):
        talk_service.get_practice_review(db_session, learner, 14)
    assert (
        talk_service.get_practice_review(db_session, learner, now=TOMORROW)["reports"]
        == 6
    )


def test_private_notes_and_held_out_sources_never_leave(db_session, learner):
    s = db_session
    seed_concepts(s)
    concept = s.scalar(select(GrammarConcept).where(GrammarConcept.title == "Articles"))
    plan = default_plan()
    plan["notes"] = {plan["order"][0]: "PRIVATE"}
    plan["paused"] = [plan["order"][0]]
    save_plan(s, learner, plan)
    s.add_all(
        [
            MistakePattern(
                user_id=learner.id,
                description="PRIVATE",
                mistake_type="grammar",
                confidence="high",
                linked_grammar_concept_id=concept.id,
                wrong_examples=["PRIVATE"],
            ),
            LessonPlan(user_id=learner.id, title="PRIVATE", topic="PRIVATE travel"),
            LearningItem(
                user_id=learner.id,
                type="chunk",
                text="flag a risk",
                metadata_json={"simple_question": {"adaptive": {"role": "transfer"}}},
            ),
        ]
    )
    report = talk_service.import_report(s, learner, MANUAL, now=NOW)
    talk_service.accept_report(s, learner, report.id, 1)
    result = _context(s, learner, TOMORROW)
    assert "PRIVATE" not in json.dumps(result)
    assert result["focus"] == [{"basis": "practice", "target": "Articles"}]
    assert "travel" in result["topics"]
    assert "flag a risk" not in json.dumps(result)
    obs = s.scalar(select(TalkObservation))
    talk_memory.change_observation(s, learner, obs.id, "dispute", 2)
    after = _context(s, learner, TOMORROW)
    assert after["last_chunks"] == [] and after["next_goal"] is None


def test_parallel_retries_and_fresh_session_after_restart(tmp_path):
    factory = make_session_factory(make_engine(f"sqlite:///{tmp_path}/talk.db"))
    with factory.begin() as s:
        learner = User(telegram_user_id=123456789)
        s.add(learner)
        s.flush()
        user_id = learner.id
        report = _report(s, learner)
    barrier = Barrier(2)

    def send():
        with factory.begin() as s:
            user = s.get(User, user_id)
            barrier.wait(timeout=5)
            return _write(s, user, report)["receipt"]

    with ThreadPoolExecutor(2) as pool:
        a, b = pool.submit(send), pool.submit(send)
        assert a.result() == b.result()
    with make_session_factory(make_engine(f"sqlite:///{tmp_path}/talk.db"))() as s:
        info = _context(s, s.get(User, user_id), TOMORROW)
        assert info["last_chunks"][0]["text"] == "roll it out in stages"
        assert s.scalar(select(func.count(TalkReport.id))) == 1
        assert s.scalar(select(func.count(TalkObservation.id))) == 1
