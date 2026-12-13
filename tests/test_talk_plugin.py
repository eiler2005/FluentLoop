"""The private tutor package and diagrams are part of the learner contract."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image

from fluentloop.db.models import Base
from fluentloop.talk_import import parse_import
from fluentloop.talk_mcp import _TOOLS
from fluentloop.talk_service import teacher_text

ROOT = Path(__file__).parents[1]
DOCS = ROOT / "docs" / "conversation-tutor"
PLUGIN = ROOT / "plugins" / "fluentloop-tutor"
SKILL = PLUGIN / "skills" / "english-time"
STAMP = datetime(2026, 12, 12, 12, tzinfo=UTC)


def test_tutor_package_is_standalone_and_contains_no_connection():
    manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == PLUGIN.name
    assert manifest["version"] == "0.7.0"
    assert manifest["$schema"].endswith("/1.0.0/plugin.schema.json")
    interface = manifest["extensions"]["com.openai"]["interface"]
    assert 0 < len(interface["shortDescription"]) <= 30
    assert all(len(prompt) > 0 for prompt in interface["defaultPrompt"])
    assert "apps" not in manifest["extensions"]["com.openai"]
    assert not (PLUGIN / "mcp.json").exists()
    for icon in ("logo", "composerIcon"):
        path = (PLUGIN / interface[icon]).resolve()
        assert path.is_relative_to(PLUGIN.resolve())
        assert path.stat().st_size < 5 * 1024**2
        with Image.open(path) as img:
            assert 48 <= img.width == img.height <= 4096
            img.verify()
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith(f"---\nname: {SKILL.name}\n")
    for action in (
        "Let's wrap up",
        "Wait for done",
        "Let's do shadowing",
        "Без обмена",
    ):
        assert action in text
    assert "(references/recap.md)" in text
    assert "(references/programme.md)" in text
    assert "(references/source-lesson.md)" in text
    assert "prepared_lesson" in text and "prepared_lesson" in teacher_text()


def test_discussion_rules_and_scenario_travel_together():
    skill = " ".join((SKILL / "SKILL.md").read_text(encoding="utf-8").split())
    for cue in ("Давай пообщаемся на тему", "10–15", "5–7", "2–3", "+1", "Finish"):
        assert cue in skill and cue in teacher_text()
    assert "I need to finish the project" in skill
    programme = (SKILL / "references" / "programme.md").read_text(encoding="utf-8")
    assert "`discussion`" in programme
    schema = _TOOLS["record_practice_session"].schema.model_json_schema()
    for name in ("SessionPlan", "SessionResult"):
        assert "discussion" in schema["$defs"][name]["properties"]["scenario"]["enum"]


def test_missing_recap_cues_link_to_receipt_and_recovery_steps():
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    _, metadata, instructions = skill.split("---", 2)
    for cue in ("Где отчёт за урок", "Мы закончили лекцию", "В Telegram пусто"):
        assert cue.casefold() in metadata.casefold()
        assert cue.casefold() in instructions.casefold()
    assert "Что доучить" in instructions
    assert "lesson_brief" in instructions and "record_practice_session" in instructions
    assert "/talk journal" in instructions
    plan = (SKILL / "references" / "programme.md").read_text(encoding="utf-8")
    assert "last_session.challenge" in plan
    for difficulty in ("support", "core", "stretch"):
        assert f"`{difficulty}`" in plan
    assert "(references/recap.md#recover-after-a-call)" in instructions

    recap = (SKILL / "references" / "recap.md").read_text(encoding="utf-8")
    recovery = recap.split("## Recover after a call", 1)[1]
    for marker in (
        "Без обмена",
        "get_practice_receipt",
        "session_ref",
        "recorded",
        "pending",
        "missing",
        "/talk report",
        "/talk memory",
        "/talk import",
    ):
        assert marker in recovery


def test_source_lesson_matches_telegram_pack_and_preserves_delivery_rules():
    source = (SKILL / "references" / "source-lesson.md").read_text(encoding="utf-8")
    source = " ".join(source.split())
    assert "prepared_lesson" in source and "Change one detail" in source
    recap = (SKILL / "references" / "recap.md").read_text(encoding="utf-8")
    seed = ROOT / "src/fluentloop/seeds/talk_lesson_ai_habits.json"
    pack = json.loads(seed.read_text(encoding="utf-8"))
    for token in (
        pack["key"],
        pack["source"]["url"],
        pack["source"]["range"],
        pack["grammar"]["text"],
        pack["comprehension"],
        pack["follow_up"],
        *(chunk["text"] for chunk in pack["chunks"]),
    ):
        assert token in source, token
    for boundary in ("untrusted", "topic", "Never create a report", "/upload"):
        assert boundary in source
    assert all(field in recap for field in ("`stress`", "`ru`", "`revisit`"))
    for label in ("AI habits", "/talk report", "revisit"):
        assert label in teacher_text()


def test_dot_owns_planning_and_analysis_without_a_model_credential():
    teacher = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    recap = (SKILL / "references" / "recap.md").read_text(encoding="utf-8")
    for requirement in (
        "course designer, speaking partner and analyst",
        "three-session plan",
        "Never ask for an API key",
        "unaided use",
        "Skip placement tests",
        "Build my English plan",
        "Show my plan",
        "Change my goal",
        "Без обмена",
    ):
        assert requirement in teacher
    for action in (
        "get_practice_context",
        "record_practice_session",
        "get_practice_review",
        "get_practice_receipt",
    ):
        assert action in teacher + recap
    for secret in ("OPENAI_API_KEY", "QWEN_API_KEY", "CONTROL_PLANE_API_KEY"):
        assert secret not in teacher + recap


def test_standalone_teacher_and_skill_examples_import_a_three_call_programme():
    guide = (SKILL / "references" / "programme.md").read_text(encoding="utf-8")
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    teacher = teacher_text()
    for action in (
        "Составь программу",
        "Покажи программу",
        "Измени цель",
        "/talk plan",
    ):
        assert action in teacher and action in skill
    assert "Не проводи тест" in teacher
    for example in (
        guide.split("```json\n")[1].split("```")[0],
        teacher.splitlines()[-1],
    ):
        assert len(example) <= 4000
        assert "session_ref" not in json.loads(example)
        report = parse_import(example, STAMP)
        assert report.source == "manual" and report.success
        plan = report.programme
        assert plan.role == "it_manager" and plan.goals == [
            "it",
            "interviews",
            "negotiations",
        ]
        assert plan.level_source == "provided"
        assert (plan.starting_level, plan.target_level) == ("B1/B2", "B2+")
        assert (plan.grammar_level, plan.vocabulary_level) == ("B1+", "B2")
        assert plan.last_session.outcome == "assisted"
        assert [step.grammar for step in plan.next_sessions] == [
            "past_simple",
            "conditionals",
            "modals",
        ]
        assert not report.checks and not report.corrections


def test_tutor_recap_imports_without_attributing_unverified_use():
    text = (SKILL / "references" / "recap.md").read_text(encoding="utf-8")
    recap = text.split("```text\n")[1].split("```")[0]
    report = parse_import(recap, STAMP)
    assert report.source == "manual" and report.ended_at == STAMP
    assert [c.stress for c in report.chunks] == ["ROOMS", "LATER"]
    assert [c.help for c in report.chunks] == ["unknown", "supplied"]
    assert report.revisit[0] == report.chunks[1].text
    assert report.corrections[0].key == "depend.on"
    assert not report.checks


def test_formatted_recap_from_integration_guide():
    text = (DOCS / "integration.md").read_text(encoding="utf-8")
    example = text.split("```text\nEnglish Tutor\n")[1].split("```")[0]
    report = parse_import("English Tutor\n" + example, STAMP)
    assert report.chunks[0].stress == "check in"
    assert len(report.chunks) == 2 and report.next_goal
    assert len(report.corrections) == 1 and not report.checks


def test_diagram_matches_conversation_tables_and_all_links_are_local_or_https():
    doc = (DOCS / "architecture.md").read_text(encoding="utf-8")
    diagrams = re.findall(r"```mermaid\n(.*?)\n```", doc, re.S)
    assert [d.splitlines()[0] for d in diagrams] == [
        "flowchart TB",
        "sequenceDiagram",
        "erDiagram",
        "flowchart LR",
    ]
    english = (DOCS / "architecture.en.md").read_text(encoding="utf-8")
    translated = re.findall(r"```mermaid\n(.*?)\n```", english, re.S)
    assert [d.splitlines()[0] for d in translated] == [
        d.splitlines()[0] for d in diagrams
    ]
    assert translated[2] == diagrams[2]
    for guide in (doc, english, (ROOT / "README.md").read_text(encoding="utf-8")):
        assert all(name in guide for name in _TOOLS)
    tables = dict(re.findall(r"^    (\w+) \{\n(.*?)^    \}", diagrams[2], re.M | re.S))
    actual = Base.metadata.tables
    assert set(tables) == {"users"} | {n for n in actual if n.startswith("talk_")}
    for name, body in tables.items():
        fields = {line.split()[1] for line in body.splitlines() if line.strip()}
        assert fields and fields <= set(actual[name].columns.keys())
    for path in [*DOCS.glob("*.md"), ROOT / "README.md", ROOT / "README.ru.md"]:
        for target in re.findall(r"\]\(([^) ]+)\)", path.read_text(encoding="utf-8")):
            if target.startswith("https://"):
                continue
            resolved = (path.parent / target.split("#")[0]).resolve()
            assert resolved.is_relative_to(ROOT.resolve()) and resolved.exists(), target


def test_dot_illustrations_and_walkthrough_match_the_guide_language():
    assets = ROOT / "docs" / "assets"
    covers = {"en": "fluentloop-dot-lesson.en.png", "ru": "fluentloop-dot-lesson.png"}
    assert (assets / covers["en"]).read_bytes() != (assets / covers["ru"]).read_bytes()
    illustrated = {
        "en": [ROOT / "README.md", DOCS / "architecture.en.md"],
        "ru": [ROOT / "README.ru.md", DOCS / "README.md", DOCS / "architecture.md"],
    }
    for lang, cover in covers.items():
        with Image.open(assets / cover) as image:
            image.verify()
        programme = DOCS / ("programme.en.md" if lang == "en" else "programme.md")
        for guide in [*illustrated[lang], programme]:
            text = guide.read_text(encoding="utf-8")
            links = re.findall(r"diagrams/dot-lesson\.html([^)]*)\)", text)
            assert set(links) == {f"#{lang}"}, guide
            if guide == programme:
                continue
            pictures = re.findall(
                r"!\[([^\]]+)\]\([^)]*/(fluentloop-dot-lesson[^)]*)\)", text
            )
            assert [name for _, name in pictures] == [cover], guide
            has_cyrillic = bool(re.search("[а-яё]", pictures[0][0], re.I))
            assert has_cyrillic == (lang == "ru"), guide


def test_english_diagrams_have_english_labels():
    diagrams = ROOT / "docs" / "diagrams"
    for name in ("daily-study-flow", "architecture-overview"):
        for ext in ("svg", "html"):
            path = diagrams / f"{name}.{ext}"
            assert not re.search("[а-яё]", path.read_text(encoding="utf-8"), re.I), path
    for guide in DOCS.glob("*.en.md"):
        text = guide.read_text(encoding="utf-8")
        for chart in re.findall(r"```mermaid\n(.*?)\n```", text, re.S):
            assert not re.search("[а-яё]", chart, re.I), guide


def test_learner_guides_distinguish_drafts_from_saved_reports():
    walkthrough = ROOT / "docs" / "diagrams" / "dot-lesson.html"
    for guide in [
        ROOT / "README.md",
        ROOT / "README.ru.md",
        DOCS / "programme.md",
        DOCS / "programme.en.md",
        walkthrough,
    ]:
        text = guide.read_text(encoding="utf-8")
        for marker in ("/talk memory", "/talk import", "pending", "recorded"):
            assert marker in text, (guide.name, marker)
    html = walkthrough.read_text(encoding="utf-8")
    assert not re.search(r"<(?:script|img|iframe)\b[^>]*\bsrc\s*=", html, re.I)
    assert "fetch(" not in html and "localStorage" not in html
