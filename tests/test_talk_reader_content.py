"""The Telegram reader and the interview use one pack without pre-filling the answer."""

import json
import re
from pathlib import Path

from fluentloop import talk_lesson as lesson

PACK = json.loads(
    (Path(lesson.__file__).parent / "seeds/talk_lesson_ai_habits.json").read_text(
        encoding="utf-8"
    )
)


def test_reading_is_a_short_paraphrase_and_a_separate_open_case():
    page = lesson.read_text()
    reading = PACK["reading"]
    assert lesson.LESSON_KEY == PACK["key"] == "ai-habits-v1"
    assert PACK["source"]["url"] in page and PACK["source"]["range"] in page
    assert "адаптированный" in page and "вымышленной" in page
    paragraphs = [reading[key] for key in ("idea", "setup", "discovery", "stakes")]
    assert 90 <= len(" ".join(paragraphs).split()) <= 125
    assert all(part in page for part in paragraphs)
    assert PACK["comprehension"] in page and reading["decision"] in page
    assert "Past Continuous" in page and "Past Simple" in page
    assert len(page) < 1600


def test_vocabulary_reuses_all_five_cards_and_models_the_grammar():
    page = lesson.vocabulary_text()
    assert len(PACK["chunks"]) == 5
    for card in PACK["chunks"]:
        assert card["text"] in page.lower() and card["stress"].upper() in page
        assert card["example"] in page and card["ru"] in page
    assert PACK["grammar"]["text"] in page
    assert PACK["grammar"]["example"] in page
    assert len(page) < 1800


def test_only_the_optional_page_gives_model_answers():
    models = lesson.examples_text()
    prompt = lesson.dot_prompt()
    assert "не засчитывается" in models and len(models) < 3400
    for key in ("retell", "answer", "customer"):
        answer = PACK["practice"][key]["answer"]
        assert answer in models
        for other in (lesson.read_text(), lesson.vocabulary_text(), prompt):
            assert answer not in other
    assert PACK["reading"]["discovery"] in prompt
    assert PACK["interview"] in prompt and PACK["follow_up"] in prompt
    assert "from memory" in prompt and "No model before my attempt" in prompt
    assert "actual practice" in prompt
    assert "Exclude source text" in prompt


def test_three_rehearsal_turns_match_models_and_keep_hints_separate():
    turns = lesson.rounds()
    assert len(turns) == 3
    assert turns[1]["question"] == PACK["interview"]
    assert turns[2]["question"] == PACK["follow_up"]
    models = lesson.examples_text()
    for turn in turns:
        assert set(turn) == {"question", "answer", "hint", "why"}
        assert "?" in turn["question"]
        assert re.search("[а-я]", turn["hint"]) and re.search("[а-я]", turn["why"])
        assert turn["answer"] not in turn["hint"]
        assert turn["answer"] not in turn["question"]
        for field in ("question", "answer", "why"):
            assert turn[field] in models


def test_two_additional_management_examples_are_optional_two_sentence_answers():
    page = lesson.examples_text()
    extra = PACK["extra_examples"]
    assert [turn["question"] for turn in extra] == [
        "How do you verify the results of AI-generated work?",
        "Would you trust an AI agent to approve a release? Why?",
    ]
    for turn in extra:
        assert turn["answer"].count(".") == 2
        assert turn["question"] in page and turn["answer"] in page
        assert turn["why"] in page and re.search("[а-я]", turn["why"])
        assert turn["answer"] not in lesson.read_text()
        assert turn["answer"] not in lesson.dot_prompt()
