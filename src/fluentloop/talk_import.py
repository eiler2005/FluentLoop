"""Local Telegram import. Never send a recap to a second provider."""

from __future__ import annotations

import json
import re
from datetime import datetime

from fluentloop.talk_schema import MAX_BYTES, Report

_LABELS = {
    "тема": "topic",
    "topic": "topic",
    "фразы": "chunks",
    "чанки": "chunks",
    "chunks": "chunks",
    "получилось": "success",
    "success": "success",
    "с помощью": "help",
    "с подсказкой": "help",
    "правки": "corrections",
    "ошибки": "corrections",
    "было": "corrections",
    "было → естественнее": "corrections",
    "corrections": "corrections",
    "цель": "next_goal",
    "микроцель": "next_goal",
    "next goal": "next_goal",
    "повторить": "revisit",
}
# Use only narrow, recognisable pairs. Unmapped examples stay individual.
_PAIRS = (
    (
        r"\bcosts?\b.*\bgrow up\b",
        r"\bcosts?\b.*\b(go up|rise)\b",
        "costs.increase",
        "collocation",
    ),
    (
        r"\bprices?\b.*\bgrow up\b",
        r"\bprices?\b.*\b(go up|rise)\b",
        "prices.increase",
        "collocation",
    ),
    (r"\bdiscuss about\b", r"\bdiscuss (?!about\b)", "discuss.object", "preposition"),
    (r"\bdepends? (of|from)\b", r"\bdepends? on\b", "depend.on", "preposition"),
)


def classify_pair(heard: str, better: str) -> tuple[str, str]:
    """Reclassify learner edits as conservatively as new manual examples."""
    for wrong, right, key, kind in _PAIRS:
        if re.search(wrong, heard, re.I) and re.search(right, better, re.I):
            return key, kind
    return "other", "other"


def _correction(line: str, i: int) -> dict:
    parts = re.split(r"→|->", line)
    if len(parts) != 2:
        raise ValueError("Expected one correction")
    heard, better = [part.strip() for part in parts]
    key, kind = classify_pair(heard, better)
    return {"turn": f"t{i}", "heard": heard, "better": better, "key": key, "kind": kind}


def _unquote(text: str) -> str:
    text = text.strip()
    if (text[:1], text[-1:]) in {("“", "”"), ("«", "»"), ('"', '"'), ("‘", "’")}:
        return text[1:-1].strip()
    return text


def _dot_fields(text: str) -> dict:
    """Read only labelled lesson data. Date captions have no reliable time or zone."""
    fields: dict = {"chunks": [], "corrections": []}
    section = "intro"
    count = 0
    for original in text.splitlines():
        raw = re.sub(r"^(?:[-•*]\s+|\d+[.)]\s+)", "", original.strip())
        line = raw.replace("**", "").strip()
        if not line:
            continue
        label = line.casefold()
        if label.startswith("тема:") and section == "intro":
            fields["topic"] = line.partition(":")[2].strip()
            section = "summary"
        elif match := re.fullmatch(
            r"([1-7]) (?:фраза|фразы|фраз) для повторения(?:\s*\([^()]*\))?:?", label
        ):
            if section != "summary":
                raise ValueError("Unexpected phrase list")
            count = int(match[1])
            section = "chunks"
        elif label.rstrip(":") in {"было → естественнее", "было -> естественнее"}:
            if section != "chunks":
                raise ValueError("Unexpected corrections")
            section = "corrections"
        elif label.startswith("главное из грамматики:"):
            if section not in ("chunks", "corrections"):
                raise ValueError("Unexpected grammar section")
            section = "commentary"
        elif label.startswith("микроцель на следующий урок:"):
            if section not in ("chunks", "corrections", "commentary"):
                raise ValueError("Unexpected goal")
            fields["next_goal"] = line.partition(":")[2].strip()
            section = "done"
        elif section == "chunks":
            phrase, gloss = re.split(r"\s+[—–-]\s+", raw)
            item = {
                "text": _unquote(phrase.replace("**", "")),
                "ru": gloss.replace("**", "").strip(),
            }
            if (
                ":" in line
                or not re.search("[a-z]", item["text"], re.I)
                or not re.search("[а-яё]", item["ru"], re.I)
            ):
                raise ValueError("Expected bilingual phrase")
            # Telegram may drop Markdown during paste. Omit unknown stress.
            marks = re.findall(r"\*\*([^*]+)\*\*", phrase)
            if len(marks) == 1 and phrase.count("**") == 2:
                item["stress"] = marks[0].strip().strip(".,?!")
            fields["chunks"].append(item)
        elif section == "corrections":
            if ":" in line:
                raise ValueError("Unexpected correction field")
            before, after = re.split(r"→|->", line)
            pair = f"{_unquote(before)} → {_unquote(after)}"
            fields["corrections"].append(
                _correction(pair, len(fields["corrections"]) + 1)
            )
        elif label.startswith("тема:"):
            raise ValueError("Multiple lessons")
        # Ignore preamble, tutor narrative, grammar explanation and transfer status.
    if section != "done" or len(fields["chunks"]) != count:
        raise ValueError("Incomplete lesson")
    return fields


def _text_fields(text: str) -> dict:
    if (
        "для повторения" in text.casefold()
        and "микроцель на следующий урок:" in text.replace("**", "").casefold()
    ):
        return _dot_fields(text)
    fields: dict = {"chunks": [], "corrections": [], "revisit": []}
    section = ""
    supplied: set[str] = set()
    for original in text.splitlines():
        line = re.sub(r"^(?:[-•]\s+|\d+[.)]\s+)", "", original.strip()).replace(
            "**", ""
        )
        if not line:
            continue
        label, colon, content = line.partition(":")
        if colon and label.strip().casefold() not in _LABELS:
            raise ValueError("Unknown field")
        if colon:
            section = _LABELS[label.strip().casefold()]
            line = content.strip()
            if not line:
                continue
        if section == "corrections":
            fields[section].append(_correction(line, len(fields[section]) + 1))
        elif section == "chunks":
            for pair in line.split("|"):
                parts = re.split(r"\s+[—–-]\s+", pair.strip(), maxsplit=1)
                item = {"text": parts[0]}
                if len(parts) == 2:
                    item["ru"] = parts[1]
                stressed = [
                    word
                    for word in parts[0].split()
                    if word.isupper() and word.strip(".,?!") != "I"
                ]
                if len(stressed) == 1:
                    item["stress"] = stressed[0].strip(".,?!")
                fields["chunks"].append(item)
        elif section == "help":
            supplied.update(v.strip().casefold() for v in line.split("|"))
        elif section == "revisit":
            fields[section].extend(v.strip() for v in line.split("|"))
        elif section and section not in fields:
            fields[section] = line
        else:
            raise ValueError("Unsupported line")
    for item in fields["chunks"]:
        if item["text"].casefold() in supplied:
            item["help"] = "supplied"
            supplied.discard(item["text"].casefold())
    if supplied:
        raise ValueError("Missing hinted chunk")
    return fields


def parse_import(text: str, now: datetime) -> Report:
    """Supply local import defaults. Never trust a pasted source or session ref."""
    try:
        if len(text.encode()) > MAX_BYTES:
            raise ValueError("Too long")
        text = text.strip()
        if text.startswith("```") and text.endswith("```"):
            text = text.partition("\n")[2][:-3].strip()
        fields = json.loads(text) if text.startswith("{") else _text_fields(text)
        fields["source"] = "manual"
        fields["session_ref"] = "manual"
        fields.setdefault("ended_at", now)
        return Report.model_validate(fields)
    except (ValueError, RecursionError, TypeError, OverflowError):
        raise ValueError(
            "Проверьте итог. Нужны «Тема: …» и хотя бы одна строка "
            "«Фразы: … | …», «Было: … → …» или «Цель: …». "
            "До 7 фраз, 3 правок, 160 знаков на фрагмент. "
            "Уберите личные данные, ссылки и команды."
        ) from None
