from __future__ import annotations

from collections.abc import Iterable

from fluentloop.db.models import ExtractedCandidate, MistakePattern
from fluentloop.lesson_overview import infer_lesson_overview

DOT_START = "English time. Use my prepared lesson from FluentLoop. Wait for my call."
FORUM_DOT = (
    "Уроки с Dot и отчёты доступны в личном чате с ботом. Открой там /task или /talk."
)


def voice_guide(*, simple: bool = False, private: bool = True) -> str:
    """Use the actual Telegram button labels alongside the message for Dot."""
    if not private:
        return FORUM_DOT
    if simple:
        return (
            "Звонок с Dot\n"
            "Для свободной беседы скажи «English time. Давай обсудим плановую "
            "экономику СССР» или назови свою тему. Говори, пока интересно. "
            "Для итога скажи «Finish».\n\n"
            "Урок из каталога\n"
            "1. Открой /task или /talk lessons и выбери тему. "
            "«Читать» → «Фразы и грамматика» → «Примеры ответов» или «Репетиция».\n"
            "2. Вернись к уроку и нажми «Выбрать для Dot». Отправь в чат Dot\n\n"
            f"{DOT_START}\n\n"
            "3. Дождись названия темы и позвони. В конце скажи «Let's wrap up». "
            "Проверь итог в Telegram через /talk report.\n"
            "Без подключения скопируй «Текст для Dot» вместо сообщения выше. "
            "Итог можно перенести через /talk import.\n"
            "«Ещё» → «Уроки с Dot» — каталог. Меню — /talk. "
            "Личные уроки — /lessons."
        )
    return (
        "Voice lessons with Dot\n"
        "For a free discussion say “English time. Let's discuss the Soviet "
        "planned economy” or pick your own subject. Talk as long as you like. "
        "Say “Finish” for a recap.\n\n"
        "A lesson from the catalogue\n"
        "1. Open /task or /talk lessons and pick a topic. "
        "Tap «Читать» → «Фразы и грамматика» → «Примеры ответов» or «Репетиция».\n"
        "2. Return to the lesson, tap «Выбрать для Dot» and send this in Dot chat\n\n"
        f"{DOT_START}\n\n"
        "3. Wait for Dot to name the topic, then call. Say “Let's wrap up” at the end. "
        "Check /talk report in Telegram.\n"
        "Without a connection, copy «Текст для Dot» instead. "
        "Bring the recap back via /talk import.\n"
        "Voice menu — /talk. Personal lessons — /lessons."
    )


_ADVANCED_HELP = """How to use FluentLoop

{voice}

Daily practice
/today lets you choose words or a full lesson. These options train the SAME words
with different amounts of practice.
• /cards 5 or /today 5 — read five cards with examples.
• /review — 2-3 min of recall on due words. Start here.
• /practice vocab — 15 min of collocations, paraphrase, translation and writing.
/quiz starts or resumes a quiz. /stop closes the current activity.

Scheduled vocabulary
Morning 08:00 — read the words and examples.
Midday  13:00 — tap Answer and reply with a message.
Evening 19:00 — quiz. Tap an option to see the answer and explanation.
Russian appears only after you answer in drills and quizzes. Correct answers
increase the review interval. A word graduates after a 120-day gap.
/settings changes times and pace. /pause and /resume control reminders.
/setup changes topics and vocabulary. /keyboard toggles the button panel.

Your words
Send phrases on separate lines or separated by commas, for example
cut corners, push back on, roll out
/words shows your list. /more <word> opens a full card with examples.
/learned <word> marks it mastered. /delete <word> removes it.

Lessons and writing
• /roadmap — plan general English and work practice.
• /topics and /lessons [query] — browse your lessons. Try /lessons risk.
• /lesson <id> — view the focus and examples. /lesson start <id> starts
  writing or resumes today's unfinished lesson.
• /lesson random or /lesson topic <query> — start by chance or by topic.
• /library [query] → /subscribe <template_id> — copy a shared lesson.
  Seed library topics include interviews, incidents, risks and trade-offs.
• /upload in #materials_upload — send notes, phrases, grammar and examples.
  Review the candidates before /approve <material_id> activates them.
• Answer in text. /skip reveals a model answer. /feedback explain <attempt_id>
  shows the teacher's full breakdown. /reflect <text> saves a note.

More practice
/practice notebook — writing and feedback
/practice diplomatic — workplace tone
/practice mistakes — recurring mistakes
/translate_lab <topic> — RU to EN practice
/article <text> — critical reading and an executive summary
/scene <topic> — role-play · /brief <agenda> — meeting preparation
/mentor — weekly question and Coach Journal

Progress
/baseline [answer] — monthly sample · /outcomes [full] — 30-day evidence
/stats — activity · /help or /howto — this guide"""


_SIMPLE_HELP = """FluentLoop в простом режиме

{voice}

«Учиться», /study или /today — короткие вопросы по фразам и грамматике.
Выбери ответ или «Не знаю». После объяснения появится следующий вопрос.
«Ошибка в вопросе» — сообщить о неточности. «Хватит» или /stop — закончить.
«Прогресс» или /progress — узнавание, письмо и шаги по темам.

«Ещё» → «Мои уроки» — личные занятия. Для поиска попробуй /lessons risk.
Открой карточку и нажми Start для письменной практики.
В «Ещё» также есть план, карточки, повтор, полный урок, библиотека и загрузка.
/roadmap — общий английский и дополнения для работы.
/settings — смена режима. /help и /howto — эта справка."""


def help_message(*, simple: bool = False, private: bool = True) -> str:
    template = _SIMPLE_HELP if simple else _ADVANCED_HELP
    return template.format(voice=voice_guide(simple=simple, private=private))


HELP = help_message()
SIMPLE_HELP = help_message(simple=True)


def start_message(
    channel_enabled: bool = False, *, simple: bool = False, private: bool = True
) -> str:
    guide = voice_guide(simple=simple, private=private)
    if simple:
        return (
            "FluentLoop готов.\n"
            "Нажми «Учиться» или /study для вопросов по фразам и грамматике. "
            "Выбери ответ или «Не знаю». /stop завершит занятие.\n"
            "«Прогресс» или /progress покажет результаты. "
            "В «Ещё» есть личные уроки и настройки. Справка — /help.\n\n"
            f"{guide}"
        )
    where = (
        "Channel mode is enabled for practice posts."
        if channel_enabled
        else "Practice runs here."
    )
    return (
        f"FluentLoop is ready.\n{where}\n\n"
        f"{guide}\n\n"
        "Use /today to choose a lesson or cards, /review for due words, "
        "/practice vocab for a vocabulary lesson or /quiz for a quiz.\n"
        "Send any word or phrase to add it. Daily defaults are words at 08:00, "
        "a drill at 13:00 and a quiz at 19:00. /pause stops reminders.\n"
        "/stop closes practice. /help explains the options."
    )


MAX_TELEGRAM_MESSAGE_CHARS = 3900


def candidate_summary(
    candidates: list[ExtractedCandidate],
    *,
    raw_text: str = "",
    material_type: str = "",
) -> str:
    counts: dict[str, int] = {}
    for candidate in candidates:
        counts[candidate.type] = counts.get(candidate.type, 0) + 1
    parts = ", ".join(f"{value} {key}" for key, value in sorted(counts.items()))
    material_id = candidates[0].source_material_id if candidates else "?"
    overview = infer_lesson_overview(
        raw_text,
        item_texts=[candidate.text for candidate in candidates],
        tags=[tag for candidate in candidates for tag in (candidate.tags or [])],
    )
    lines = [
        f"Lesson: {overview.title}",
        f"Theme: {overview.theme}",
        f"Focus: {overview.focus}",
        "Knowledge areas:",
        *_format_list("Topics", overview.knowledge_areas),
        *_format_list("Grammar", overview.grammar_rules),
        *_format_list("Skills", overview.communication_skills),
        *_format_list("Mistake risks", overview.mistake_risks),
        "",
        f"Found {len(candidates)} candidate(s): {parts or '0 candidates'}.",
    ]
    if candidates:
        lines.append("Candidates:")
        _append_bounded(
            lines,
            (_candidate_line(candidate) for candidate in candidates),
            overflow=(
                "List shortened only because Telegram has a message limit. "
                f"Use /candidates {material_id} to review the full list."
            ),
        )
    lines.append("After approval, I'll create a lesson pool and rotate it into /today.")
    lines.append(f"Send /approve {material_id} to add all pending candidates.")
    return "\n".join(lines)


def _format_list(label: str, values: Iterable[str]) -> list[str]:
    compact = [value for value in values if value]
    if not compact:
        return []
    return [f"- {label}: {', '.join(compact)}"]


def _candidate_line(candidate: ExtractedCandidate) -> str:
    meaning = candidate.meaning or candidate.explanation
    suffix = f" - {meaning[:80]}" if meaning else ""
    return f"- {candidate.type}: {candidate.text}{suffix}"


def _append_bounded(
    lines: list[str], extra_lines: Iterable[str], *, overflow: str
) -> None:
    current_length = len("\n".join(lines))
    for line in extra_lines:
        projected = current_length + len(line) + 1
        if projected > MAX_TELEGRAM_MESSAGE_CHARS:
            lines.append(overflow)
            return
        lines.append(line)
        current_length = projected


def mistake_patterns(patterns: list[MistakePattern]) -> str:
    if not patterns:
        return "No active mistake patterns yet."
    lines = ["Mistake patterns"]
    for pattern in patterns:
        lines.append(
            f"- #{pattern.id} {pattern.description} "
            f"({pattern.confidence}, {pattern.event_count})"
        )
    return "\n".join(lines)
