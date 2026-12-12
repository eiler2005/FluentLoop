"""Editorial checks for the two short rehearsals, independent of Telegram state."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
READERS = json.loads(
    (ROOT / "src/fluentloop/seeds/talk_readers.json").read_text(encoding="utf-8")
)
RU = re.compile("[а-яё]", re.I)


def test_readers_match_the_two_follow_up_clips_and_teacher_targets():
    teacher = (
        ROOT
        / "plugins/fluentloop-tutor/skills/english-time/references/source-lesson.md"
    ).read_text(encoding="utf-8")
    expected = [
        (
            "brief-v1",
            "03:07–03:30",
            187,
            "Past Simple",
            {"spell out the constraints", "agree on what done looks like"},
        ),
        (
            "pilot-v1",
            "08:23–08:51",
            503,
            "Indirect questions",
            {"run a pilot", "agree on a pass mark"},
        ),
    ]
    for reader, row in zip(READERS, expected, strict=True):
        key, segment, seconds, grammar, targets = row
        assert reader["key"] == key
        assert reader["grammar"] == grammar
        assert reader["range"] == segment and segment in teacher
        assert (
            reader["url"] == f"https://www.youtube.com/watch?v=3BFMS3Wirq8&t={seconds}s"
        )
        assert targets <= {chunk["text"] for chunk in reader["chunks"]}
        assert all(target in teacher for target in targets)


@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader["key"])
def test_short_reading_separates_the_source_from_the_fictional_case(reader):
    assert 80 <= len(reader["text"].split()) <= 115
    idea, case = reader["text"].split("\n\n")
    assert idea and case.startswith("Imagine ")
    assert not RU.search(reader["title"] + reader["text"] + reader["grammar"])
    summary = reader["summary_ru"].splitlines()
    assert len(summary) == 2 and all(RU.search(line) for line in summary)
    assert RU.search(reader["rule_ru"]) and re.search("[A-Za-z]", reader["rule_ru"])


@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader["key"])
def test_every_phrase_has_a_translation_stress_and_an_example(reader):
    chunks = reader["chunks"]
    assert len(chunks) == len({c["text"].casefold() for c in chunks}) == 5
    for chunk in chunks:
        assert RU.search(chunk["ru"])
        assert chunk["stress"] in chunk["text"].split()
        assert chunk["text"] in chunk["example"]
        assert not RU.search(chunk["text"] + chunk["example"])


@pytest.mark.parametrize("reader", READERS, ids=lambda reader: reader["key"])
def test_three_spoken_attempts_are_separate_from_the_models(reader):
    rounds = reader["rounds"]
    assert len(rounds) == len({turn["question"] for turn in rounds}) == 3
    for turn in rounds:
        assert turn["question"].endswith("?")
        assert RU.search(turn["hint"]) and RU.search(turn["why"])
        assert not RU.search(turn["question"] + turn["answer"])
        assert 8 <= len(turn["answer"].split()) <= 40
        for field in (reader["text"], turn["question"], turn["hint"]):
            assert turn["answer"] not in field
    if reader["key"] == "brief-v1":
        assert "didn’t change" in rounds[-1]["answer"]
    else:
        assert "how you measured" in rounds[1]["answer"]
        assert "whether we can" in rounds[-1]["answer"]
