# FluentLoop

[![CI](https://github.com/eiler2005/FluentLoop/actions/workflows/ci.yml/badge.svg)](https://github.com/eiler2005/FluentLoop/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![FluentLoop Tutor](https://img.shields.io/badge/FluentLoop%20Tutor-0.7.0-315D47)](plugins/fluentloop-tutor/skills/english-time/SKILL.md)

**Practise English with Dot in ChatGPT and a self-hosted Telegram bot.**
Discuss a subject you care about, rehearse a job interview or practise a negotiation.
Save a private recap in Telegram and try the same expressions in a new situation
on your next call. The bot also offers vocabulary reviews, grammar and writing
for everyday English, business and technology.

[По-русски](README.ru.md) · [Talk to Dot](#voice-lessons-with-dot) · [Practise in Telegram](#text-practice-in-telegram) · [Self-host](#quick-start) · [Architecture](#architecture-at-a-glance) · [Docs](#documentation-map)

## Voice lessons with Dot

<img align="right" width="36%" src="docs/assets/dot-inventor.png" alt="Dot, a young inventor in green headphones, shows a model shoe factory that makes a single size.">

### Discuss a topic now

> **You** — English time. Let’s discuss the Soviet planned economy.
>
> **Dot** — Imagine a factory that delivers all ten thousand pairs of shoes on order. Every pair is size 45. I’d still give the manager a bonus.
>
> **You** — Why? Most customers went home empty-handed.
>
> **Dot** — I’d hold the planners responsible. The factory **met its target**. The planners chose what to count.

Later, Dot brings up a factory that made 500 radios on schedule.
Half of them failed. Can you explain the problem using the phrase
you picked up earlier?

[Meet Dot](docs/conversation-tutor/agent.md) · [Full dialogue with Russian commentary](docs/conversation-tutor/free-discussion.md)

<br clear="right">

1. **Start in ChatGPT.** Give your Dot the [FluentLoop Tutor skill](plugins/fluentloop-tutor/skills/english-time/SKILL.md)
   or copy the instructions from `/talk teacher` in Telegram. Call Dot and
   say “English time” with your topic. You can also ask for a role-play.
2. **Talk as long as you like.** Dot plans 10–15 minutes ahead, keeps
   5–7 expressions ready, picks 2–3 to practise and works on one grammar contrast.
   As you speak, Dot adapts the plan, raises one challenge at a time and
   brings back phrases without hints.
3. **Say “Finish”.** Get one recap of the whole call, including what you
   said independently, where you needed help and what to try next.
   Save it through [FluentLoop Memory or manual import](#save-the-lesson-and-find-it-tomorrow).
   The private journal can carry your next three speaking tasks across calls.

### Choose how to practise

| Goal | Start here | What you get |
|---|---|---|
| Discuss a topic | “English time. Let’s talk about…” | A discussion shaped by your replies |
| Prepare for a call | `/task` or `/talk lessons` | [Three video-based lessons](#turn-38-seconds-of-video-into-a-ten-minute-interview) with examples and rehearsal prompts |
| Rehearse an interview | [Try the interview](#try-a-ten-minute-interview) | Feedback on a real decision and the grammar you used |
| Review speaking practice | `/talk report` or `/talk journal` | See what to revisit and compare similar tasks over 7 or 30 days |
| Practise writing | `/study` in simple mode | One question at a time, optional writing and feedback |
| Work on vocabulary | `/setup` in advanced mode | Word cards, spaced reviews and quizzes |

Send `/talk` in the bot’s private Telegram chat for voice lesson settings,
`/lessons` for personal lessons and `/help` or `/howto` for the guide.
The Telegram bot handles text. Voice calls take place in ChatGPT.

[![Practise one situation with Dot. FluentLoop saves phrases, corrections and a goal for the next warm-up.](docs/assets/fluentloop-dot-lesson.en.png)](docs/diagrams/dot-lesson.html#en)

[Interactive walkthrough](docs/diagrams/dot-lesson.html#en) (download and open offline, select **EN** if needed) ·
[Four-week course](docs/conversation-tutor/programme.en.md) ·
[Video lesson](docs/conversation-tutor/source-lessons.en.md) ·
[Course in Russian](docs/conversation-tutor/programme.md) ·
[Architecture](docs/conversation-tutor/architecture.en.md)

### Turn 38 seconds of video into a ten-minute interview

Watch [05:46–06:24 of the AI habits video](https://www.youtube.com/watch?v=3BFMS3Wirq8&t=346s).
The narrator suggests giving an agent a way to verify a result. What happens
if a check fails just before release? Practise telling a hiring manager what
your team **was doing**, what **went wrong** and what you **decided**.

1. **Read in Telegram.** Send `/talk read` to open **AI habits** directly.
   The catalogue also offers a project update and a vendor negotiation.
   Open **Phrases and grammar** for five expressions,
   stress cues and a worked example. Button names here are translations.
2. **Rehearse.** Try each question out loud or in your notes. Use **Hint**
   if needed, then **Show answer** and **Next question**. **Sample answers**
   collects the models. Reading creates no attempt or report.
3. **Choose the lesson.** Tap **Back to lesson**. With FluentLoop Memory
   connected, tap **Select for Dot**. In Dot chat, send the line below. Without a connection,
   choose **Text for Dot** and paste the full prompt instead.

   > English time. Use my prepared lesson from FluentLoop. Wait for my call.

4. **Call from that chat.** Check the topic before calling, as tool access
   during a call varies by client. Finish with **“Let's wrap up. Save the
   lesson to FluentLoop and check the receipt.”** If saving is authorised,
   check `/talk report`. Use `/talk report on` for a private button on future
   connected reports and drafts, or `/talk report off` to stop notices.

The selection lasts up to 24 hours or until the next connected report,
including a draft. You can clear it earlier. **Only the AI habits interview**
has a companion 16-exercise text lesson. Preview it with `/talk lesson`
and approve **Add to my lessons** to practise five expressions and one
grammar pattern in writing. The two other cards are for reading and rehearsal.

For another topic try `/talk lesson Negotiating a deadline`. Send a short
excerpt or summary directly to Dot for another clip. [Lesson template and
more clips](docs/conversation-tutor/source-lessons.en.md) ·
[Software and services](docs/conversation-tutor/stack.en.md)

### Try a ten-minute interview

If you already connected Memory, use the same Dot chat throughout.
For a first session, tell Dot your role, current level and goal. For example,
“I’m preparing for IT manager interviews. My grammar is B1+, vocabulary B2.
I want to negotiate at B2+.” You can skip unknown details. There is no
placement test.

1. **Prepare in chat.** “English time. Get my FluentLoop context and prepare
   a ten-minute interview about a delayed release. Wait for my call.”
2. **Call Dot.** “Let’s start the interview.” Try two or three available
   phrases from an earlier day, then tackle one situation. With no history,
   start in character. Dot waits for your answer and offers at most one
   correction per turn. Speak Russian for a missing phrase if you need to.
   Dot supplies a natural English expression. Grammar explanations start
   in English. Ask for a brief clarification in Russian and Dot switches
   back to English for your next attempt.
3. **Choose the pace.** Say “Wait for done” for longer pauses, “Normal pace”
   to resume or “Let’s do shadowing” to hear and repeat one or two lines.
   Dot only comments on rhythm or stress if it can hear the audio.
4. **Finish.** “Let’s wrap up. Save the lesson to FluentLoop and check the
   receipt.” Expect a written recap with five to seven useful chunks
   when available, Russian meanings, sentence stress, corrections and a
   micro-goal. If only a call card appears, repeat the request **in chat
   for that same call**. Check the receipt before importing anything.

> **Interviewer** — What was your team doing when the client changed the deadline?
>
> **Learner** — We tested the release when the client called.
>
> **Dot** — If testing was still in progress, say “We were testing the release when the client called.” What did you decide next?

The next practice might move from an interview to a supplier negotiation.
Dot can check the same contrast between an ongoing action and a completed
event without giving you the answer first. An echo, a prompted answer and
independent use remain distinct in the report.

### Save the lesson and find it tomorrow

The Telegram buttons are in Russian. This guide translates their labels.
See the [Russian edition](README.ru.md) for the wording in the bot.

| Connection | Before a call | After a call |
|---|---|---|
| **Automatic logging** | Allow context and report delivery through `/talk connect` | Look for a `recorded` receipt and one entry in `/talk memory` |
| **Review first** | Select **Review first** | `pending` means a draft. Inspect it in Telegram and choose **Save report** before the new plan takes effect |
| **Manual or read-only** | Share `/talk brief` and `/talk plan`, or let a read-only connection fetch them | Reply to `/talk import` within 15 minutes. A [structured recap with programme](plugins/fluentloop-tutor/skills/english-time/references/programme.md) can update the plan. Plain text keeps the prior plan |

**First connection.** Install the teaching skill or copy `/talk teacher`
into Dot. An operator must separately [configure the private MCP connection](docs/runbooks/talk-mcp.md).
In a private Telegram chat choose `/talk connect` → **Get code**. Send
the one-use command only to your own Dot. Choose **Check connection**, compare
the fingerprints and grant the access you want. Cancel on any mismatch.
**+ Reviews** adds summary access. To skip all service calls for one lesson,
give Dot the [no-sharing instruction](plugins/fluentloop-tutor/skills/english-time/SKILL.md#plan-and-adapt-the-course)
before preparation. Revoke the grant with `/talk disconnect`.

**Your journal.** Use `/talk memory` to inspect, correct, confirm, dispute
or forget examples. Only three confirmed occurrences of a known mistake
in different lessons within 14 days can propose a recurring focus. You
choose whether to practise it. `/talk review 7` and `/talk review 30` show
recent practice. `/talk plan` shows your next three calls. Adding vocabulary
to active study requires separate approval.

**What travels between the two systems**

| When | Information exchanged |
|---|---|
| Before | FluentLoop returns the latest eligible speaking plan, supplied levels and goals, a next goal, up to three prior phrases, two focus areas and two topic suggestions when available. Selecting a public card also includes its brief, without model answers or personal lesson content |
| After | Dot can submit a short anonymised report with observed examples, help received, corrections, a new target and a revised plan. The journal stores no call recording or full transcript |
| On request | A permitted 7- or 30-day review gives counts and examples of practice outcomes. External reports do not certify a CEFR level or advance `/study` mastery |

**Verified scope.** Pairing, context, seven-day review and a connected
post-call report worked in a private pilot. Automated tests cover retries
and the next warm-up in isolated databases. In-call tool access and automatic work after
hang-up still need device checks. A written Dot recap alone does not confirm
a save. On timeout, ask Dot to check `get_practice_receipt` for the original
lesson and compare with `/talk memory`.

**Before your call**, Dot checks the speaking plan, available warm-up targets
and whether this connection can save a recap. See `/talk brief` for the
opening instructions. Say **Finish** to start delivery before you hang up.
If nothing appears, ask in the original call chat “Check and save this
lesson in FluentLoop.” Check the date in `/talk report` before importing.

Open **Lesson journal** with `/talk journal` or `/talk memory`. Difficulty
belongs to the task. Help belongs to the attempt. The 7- and 30-day
views compare the same skill, grammar and challenge across distinct days.
Older lessons may have no difficulty label.

## Text practice in Telegram

Send `/study`, answer one question and read a short explanation. Continue
until you send `/stop`. Optional short writing lets you apply what you learned.
Simple mode runs on request and resumes an unfinished question after a restart.

A new study plan allocates **30%** of answered questions to general English,
**40%** to workplace communication and **30%** to new vocabulary and review.
A word used at work counts once in the vocabulary share. Older plans keep
their existing settings until you edit them.

The curriculum spans B2, B2+ and introductory C1. The tracker distinguishes
recognition, transfer to a fresh situation and independently checked writing.
Your voice journal can guide a future conversation. Written progress depends
on your answers in Telegram.

The operator controls access to the bot. Each learner keeps a separate
practice history, including when several people use the same lesson template.

[![FluentLoop plan-driven Study loop: saved 30/40/30 plan chooses one readable question; answer, feedback, optional writing and session result preserve distinct learning signals](docs/assets/fluentloop-daily-study-flow.png)](docs/diagrams/daily-study-flow.html)

[Open the full plan-driven Study loop](docs/diagrams/daily-study-flow.html) · [SVG source](docs/diagrams/daily-study-flow.svg)

## Start here if you want to learn

Choose a guide for your next goal. [View the illustrated learning path](docs/assets/fluentloop-hero.png)

| What you need | Where to look |
|---|---|
| See what to learn and how progression works | [Programme, diagrams and a flexible 12-week plan](docs/curriculum/learning-programme.md) |
| Practise IT interviews, team leadership and negotiations with Dot | [Four weeks of speaking tasks](docs/conversation-tutor/programme.en.md) · [Russian version](docs/conversation-tutor/programme.md) |
| Understand what FluentLoop does | [`docs/user-guide.md`](docs/user-guide.md) |
| Understand the learning methodology | [`docs/learning-methodology.md`](docs/learning-methodology.md) |
| Start this week without thinking too much | [`docs/learning-plans.md`](docs/learning-plans.md) |
| Set up the plan that drives `/study` | [Personal plan guide](docs/curriculum/workplace-plan-guide.md) |
| Learn new words and expressions | [Lexical programme](docs/curriculum/lexical-programme.md) and [readable bank](docs/curriculum/lexical-bank.md) |
| Edit priorities, order and notes visually | [Download and open the offline planner](docs/curriculum/workplace-planner.html) |
| Prepare your own lesson notes for `/upload` | [`docs/material-upload-guide.md`](docs/material-upload-guide.md) |
| See lesson types and public catalogs | [`docs/lesson-catalog/index.md`](docs/lesson-catalog/index.md) |

<details>
<summary>Preview the vocabulary bank and personal planner</summary>

**Words and expressions.** Search the public bank by expression, context or
task stage. Each sense includes its meaning, example, grammar frame, register,
plain alternative and writing tasks.

![English-language preview of the offline lexical bank, showing push back on, its meaning, grammar frame and original writing tasks](docs/assets/lexical-bank-preview.png)

[Read the bank on GitHub](docs/curriculum/lexical-bank.md) ·
[Download the searchable HTML](https://github.com/eiler2005/FluentLoop/raw/refs/heads/main/docs/curriculum/lexical-bank.html)

**Personal planner.** Edit your weekly workload and the general/work/lexical
allocation, then choose module priorities, focus and pauses. Export JSON and
follow the [plan guide](docs/curriculum/workplace-plan-guide.md) to import it
into Telegram; edits in the offline page stay local until imported.

![English-language preview of the offline planner, showing the 30/40/30 allocation and a suggested 45/60/45-minute weekly workload](docs/assets/workplace-planner-preview.png)

[Download the planner HTML](https://github.com/eiler2005/FluentLoop/raw/refs/heads/main/docs/curriculum/workplace-planner.html) ·
[Read the plan guide](docs/curriculum/workplace-plan-guide.md)

These static previews use English labels for this README. The downloadable
tools currently use a Russian interface. Save each HTML file and open it in a
browser to use its controls.

</details>

For an admitted profile in simple mode, start with:

```text
/study
tap answers until you are ready to finish
/stop
/progress
/roadmap
/roadmap general 30
/roadmap lexical 30
```

To connect a plan for the first time, use `/roadmap activate` or the
**Connect plan** button. Use `/plan` to see the next language skill and
`/roadmap` to edit the broader programme.

Simple mode is a per-profile setting. Its keyboard offers **Study**,
**Progress** and **More**. Open **More** for the personal plan, materials,
cards, full lessons and settings. Automatic learning messages are paused
in this mode. A restart resumes the current question. Use `/stop` to finish
and get a fresh selection next time. Choose **Review familiar questions**
to practise before they are due.

`/progress` separates recognition, fresh-context transfer, and writing by
language topic, and shows started roadmap modules with their next evidence gap.
`/plan` shows the next B2 → B2+ → introductory C1 step; these are
practice indicators, not a CEFR certification. A learner can flag an answered
question for review, which excludes that personal question from selection.

The reviewed lang-lessons pack adds 86 B1/B2 phrase and grammar questions in
19 topic templates. Each subscriber receives isolated personal copies. See
[`docs/runbooks/simple-learning.md`](docs/runbooks/simple-learning.md).
The [adaptive B2–C1 curriculum](docs/curriculum/adaptive-b2-c1.md) adds another
270 questions across ten topics and thirty stage plans, including 90 reserved
transfer questions. Spaced practice, fresh-context checks and genuine written
application determine progression. Opted-in background maintenance generates and
independently reviews bounded variants of approved targets; see the
[activation and maintenance runbook](docs/runbooks/adaptive-learning.md).

The [editable programme](docs/curriculum/workplace-plan-guide.md) covers
16 general-English modules and 32 workplace modules. With an active plan,
`/study` selects from 144 contextual questions and 300 short writing situations.
Use `/roadmap` or the [offline planner](docs/curriculum/workplace-planner.html)
to reorder topics, pause them, add notes and export your own plan. Changes
apply to future selections. A question already on screen stays available.
To progress in a module, recognise the target and use it in two independently
written, checked answers in different situations. The two answers must fall
on different local dates at least 24 hours apart. Introductory C1 also requires
the existing ten-topic language gate. See the
[Study integration runbook](docs/runbooks/roadmap-study.md).
Six work modules include two additional C1 writing situations each: negotiation,
escalation, stakeholder updates, strategy, architecture and incident handover.
The [research reports](docs/research/README.md) explain sources and coverage gaps.

The reviewed [lexical bank](docs/curriculum/lexical-bank.md) adds **240 senses
across 16 functions: 180 workplace and 60 general**, with 480 recognition
variants and 480 writing tasks. Twenty entries carry an introductory-C1 task
label. These labels describe editorial curriculum placement, not calibrated
CEFR levels for expressions. The bank covers words, collocations, phrasal verbs
and frames inside Study. Feedback supplies
Russian and English meanings, an example, grammar frame, register and a plain
alternative. Two different successful recognition variants on different local
dates at least 24 hours apart establish spaced recognition. Two genuinely checked
independent writing situations with the same spacing establish a separate local
use milestone. Writing supplies the target expression: independent means the
learner authors the answer, rather than demonstrating uncued spontaneous recall.
Copies, model rewrites, unchecked fallback and familiar practice
do not supply that evidence. Lexical practice does not unlock module mastery or C1.
Use `/roadmap lexical 30` to enable it in an existing plan; old plans missing
`lexical_share` retain zero. Edit the public bank in
[`workplace_lexicon_v1.json`](src/fluentloop/seeds/workplace_lexicon_v1.json),
following the [validation and release runbook](docs/runbooks/lexical-learning.md).

### Advanced lessons and vocabulary

The advanced path inside Telegram:

```text
/setup
/library
/subscribe <template_id>
/baseline <your 120-180 word answer>
/today
/outcomes full
```

`/setup` runs a short wizard — topics, vocabulary kinds, list size, words per
day — and seeds a starter list from the word bank shipped with the repo. In
advanced mode the bot reaches out three times a day on its own:

```text
🌅 Morning   your words with example sentences
✍️ Midday    a quick drill; some days you write your own sentence
🌙 Evening   a short quiz
```

Right answers push a word further out; it graduates once you have mastered it.
Send any word or phrase as a plain message to add it — commas or new lines for
several at once. Your own words always get top priority. `/pause` and `/resume`
turn the daily messages off and back on.

The cards and the lessons train the same words; the commands differ in how hard
they make you work:

| Command | Time | What it does |
|---|---|---|
| `/cards` | 0 min | shows cards — you only read them |
| `/review` | 2-3 min | five recall drills plus a cold-recall closer |
| `/practice vocab` | 15 min | the full vocabulary lesson |
| `/today` | — | simple profile: starts the stream; advanced profile: chooses words or lesson |

`/start` installs a keyboard under the input field — Cards, Review, Lesson,
My words, Add words, Quiz, Stop — so practice is one tap from anywhere in the
chat.

The evening quiz is a set of questions, not one: an intro announces how many
and roughly how long, each answer is followed by the next, and the last one
carries the score. Size is 5/10/15/20 in `/settings`, default 10. `/quiz`
starts or resumes it on demand without waiting for 19:00; `/stop` pauses it.

If you already have material from a teacher, work, Slack, email, an article, or
meeting notes, start with:

```text
/upload
/approve <material_id>
/today
```

## Learning methodology in plain English

The bot uses your answers to select practice and track progress.

- **Approved input.** Upload material or subscribe to a shared lesson.
  Review and approve the words and patterns extracted from your notes.
- **Lesson type.** Every lesson is shown as vocabulary, chunks, grammar,
  mistakes, diplomatic, notebook, reading, writing, genre, scenario, review,
  mixed, or outcomes. This tells you what the lesson trains and where to go
  next.
- **Daily recall.** Full lessons ask you to produce English from memory. This is
  stronger than rereading phrase lists.
- **Layered feedback.** Feedback is split into `Errors`, `Native`, and `Why`:
  fix mistakes, sound more natural, and understand the pattern.
- **Sub-day SRS.** Weak items can come back quickly, even inside the same day,
  until you can use them actively.
- **Mistake and L1 loop.** Repeated errors and Russian-transfer traps become
  explicit practice targets.
- **Reflection.** `/reflect` and `/mentor` turn hard moments into a private
  Coach Journal.
- **Recognition and production.** `/progress` reports choices and writing
  separately. Correct choices do not count as productive chunk use or writing.
- **Outcome measurement.** `/baseline` records a monthly starting point;
  `/outcomes` shows learning evidence: retention, chunk use, L1 density,
  writing metrics, mistake extinction, and reading probes.

For the full methodology map, see
[`docs/learning-methodology.md`](docs/learning-methodology.md).

## Current lessons and practice surfaces

1. **Personal roadmap** — `/study` draws on your saved plan, vocabulary
   reviews and adaptive questions. [Plan guide](docs/curriculum/workplace-plan-guide.md)
2. **Your own materials** via `/upload`: teacher notes, phrase lists, Slack or
   email drafts, articles, and meeting notes. See
   [`docs/material-upload-guide.md`](docs/material-upload-guide.md).
3. **Shared seed lessons** via `/library` and `/subscribe`. The generated public
   catalog lives in [`docs/lesson-catalog/index.md`](docs/lesson-catalog/index.md):
   B2/B2+ seed lessons, the English for Tech series, lesson types, and scenario
   cards.
4. **40 business/IT scenario cards** via `/scene <topic or number>` for quick
   roleplay and pre-meeting rehearsal. Examples: design review, code review
   feedback, incident postmortem, scope negotiation, customer escalation,
   performance review, deadline refusal, and admitting "I do not know" without
   losing face.

After subscribing or approving material, browse your personal lessons via
`/topics` or search by title or topic with `/lessons [query]`. For example,
`/lessons --page 2 risk` opens the second page for “risk”. In private,
open `/lesson <id>` → **Read** to review available words, phrases and rules
before starting. Personal lesson details stay in Telegram. To practise
with Dot, copy only the expressions you choose. To start written practice
in the bot, send `/lesson start <id>`.

## Architecture at a glance

[![Telegram practice and Dot voice lessons share one private learner profile. The exercise bank feeds Study. Auth0, an outbound tunnel and Memory connect Dot to the speaking journal.](docs/assets/fluentloop-architecture-overview.png)](docs/diagrams/architecture-overview.svg)

[System map](docs/diagrams/architecture-overview.html) · [Exercise bank](docs/architecture.md#exercise-bank) · [Auth0 and account linking](docs/architecture.md#auth0-and-account-linking) · [Lesson delivery](docs/architecture.md#lesson-delivery) · [Обзор по-русски](docs/architecture.ru.md)

### Connected voice architecture

The base deployment runs one Telegram bot. A private installation can add
an MCP bridge and an outbound tunnel client. The bot and bridge share
SQLite. Only the bot needs Telegram and model credentials. Dot runs in the
learner’s ChatGPT account. The bridge performs checks and data exchange
without calling a model. A tunnel credential authenticates the transport.
OAuth and a separately confirmed Telegram grant control journal access.

| Tool | Responsibility |
|---|---|
| `pair_practice_account` | Stage a one-use request. Access starts after Telegram confirmation |
| `get_practice_context` | Read a bounded brief and issue one private reference for this lesson |
| `record_practice_session` | Validate and store a draft or accepted report. An identical retry with the same reference returns the same receipt |
| `get_practice_receipt` | Check a delivery without returning the full report |
| `get_practice_review` | Return a permitted summary for 7 or 30 local days |

[Components, sequence, storage and error states](docs/conversation-tutor/architecture.en.md) ·
[Voice architecture in Russian](docs/conversation-tutor/architecture.md) ·
[Private deployment](docs/runbooks/talk-mcp.md) ·
[Teaching rules](plugins/fluentloop-tutor/skills/english-time/SKILL.md)

Simple profiles receive no automatic learning messages. Scheduled vocabulary,
reminders and summaries serve advanced profiles; backups remain enabled.
Bounded adaptive-bank maintenance is separately opt-in.

[Full architecture](docs/architecture.md) · [Architecture decisions](docs/adr/) ·
[One report for an open-ended call](docs/adr/0022-open-ended-discussion.md)

## Sample session

Try this workplace writing task in Telegram and then use it in a call.

> **Task** — A deadline is at risk. Tell a client without claiming the delay is certain.
>
> **First attempt** — We are absolutely going to miss the deadline.
>
> **Revision** — We’re likely to miss the deadline. I’ll confirm the new date tomorrow.

*Likely to* communicates uncertainty. The second sentence gives the client
a concrete next step. Ask Dot to play the client and challenge your estimate.
On the next call, try the same wording with a supplier.

## Tech stack

- **Voice lessons** — [Tutor](plugins/fluentloop-tutor/) supplies the teaching
  instructions for Dot. An optional private MCP server connects ChatGPT to
  the learner's journal with OAuth and explicit Telegram approval.
- **Bot layer** — Telethon 1.36 in bot mode, Bot API for forum-topic sends
  and the command menu. `StateStore` persists each chat and user’s
  conversation state in SQLite (`bot/state.py`).
- **Persistence** — SQLAlchemy 2.x ORM + Alembic migrations, SQLite single
  file mounted from the host into `/app/data`.
- **Scheduling** — APScheduler 3.10 runs seven jobs in the bot process.
  These include a daily reminder, 03:00 overnight pre-gen, 04:00 SQLite backup, weekly
  summary, and a minute tick that delivers the daily vocabulary loop at each
  learner's own local slot times. An hourly job maintains the adaptive
  bank for opted-in profiles. A separate minute tick checks for requested
  private report notices in both profile modes.
- **AI** — provider abstraction in `src/fluentloop/ai/`; an
  OpenAI-compatible gateway in `src/fluentloop/llm/` with task-aware
  Pro/Flash routing, JSON contract, bounded timeout/retry/fallback policy.
  `AI_PROVIDER` selects `stub`, `openai`, `deepseek`, or `qwen`.
- **Ops** — Dockerfile + `docker-compose.yml`, `scripts/deploy.sh` for
  rsync+SSH+`docker compose` to the VPS, GitHub Actions CI on every push.

## What's built

| Area | Available today |
|---|---|
| [Speaking with Dot](docs/features/EPIC-31-conversation-tutor.md) | Open-ended discussions, role-play, shadowing, clip lessons, a three-call plan and private recaps |
| [Vocabulary](docs/features/EPIC-25-daily-vocabulary-loop.md) | Daily cards, drills, quizzes, spaced retrieval and writing |
| [Personal curriculum](docs/curriculum/learning-programme.md) | General English, workplace modules, adaptive grammar and a bank of 240 word senses |
| [Lesson library](docs/lesson-catalog/index.md) | Shared templates, individual copies and learner-approved imports |
| [Learning outcomes](docs/learning-methodology.md) | Baselines, retention, writing and recurring mistakes |

See the [feature index](docs/features/README.md) for implementation status,
dependencies and planned work.

## Quick start

```bash
# 1. clone and install
git clone https://github.com/eiler2005/FluentLoop.git
cd FluentLoop
uv sync --extra dev          # or: pip install -e ".[dev]"

# 2. config
cp .env.example .env
# edit .env: TELEGRAM_BOT_TOKEN, TELEGRAM_API_ID, TELEGRAM_API_HASH,
#           TELEGRAM_ALLOWED_USER_ID, AI_PROVIDER, AI keys, DB_URL, TIMEZONE
uv run python scripts/check_env.py  # validates non-empty + non-placeholder

# 3. run locally (foreground, for testing)
uv run python -m fluentloop

# or 3'. run via Docker
docker compose up -d --build
docker compose logs -f fluentloop
```

After the bot is up, send `/start` from your Telegram account (the one in
`TELEGRAM_ALLOWED_USER_ID`). For the production deploy path see
[`docs/runbooks/deploy.md`](docs/runbooks/deploy.md).

## Project layout

```
FluentLoop/
├── PRD.md                  Product requirements (the *what*).
├── README.md               You are here.
├── AGENTS.md               Durable rules for AI agents and humans.
├── CLAUDE.md               Thin Claude Code entrypoint.
├── SECURITY.md             Threat model, secrets policy, privacy disclosure.
├── CHANGELOG.md            Versioned release notes.
├── CONTRIBUTING.md         Dev setup, PR workflow.
├── LICENSE                 MIT.
├── docs/
│   ├── architecture.md     Tech architecture (the *how*).
│   ├── testing.md          Standard test gate.
│   ├── adr/                Architecture decisions (0009 reserved).
│   ├── features/           Epic files and roadmap index.
│   ├── conversation-tutor/  Dot lessons, examples and private journal architecture.
│   ├── runbooks/           deploy, demo data, secrets, telegram workspace.
│   ├── curriculum/         B2–C1 banks, editable roadmap and offline planner.
│   ├── diagrams/           Standalone HTML/SVG diagrams used in this README.
│   ├── research/           Sourced general-English and workplace coverage.
│   ├── assets/             README banner and documentation illustrations.
│   └── build-log/          Autonomous-build journal (frozen).
├── plugins/fluentloop-tutor/ Teaching skill and report format for Dot.
├── src/fluentloop/         Python package.
├── tests/                  Pytest suite.
├── scripts/                Deploy, smoke, seed, secret-scan helpers.
├── migrations/             Alembic migrations.
├── ansible/                Deploy playbooks (placeholder).
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Documentation map

| File | Purpose |
|---|---|
| [Voice tutor](docs/conversation-tutor/README.md) · [English guide](docs/conversation-tutor/programme.en.md) | Lesson workflow, scenarios, [teacher behaviour](docs/conversation-tutor/agent.md) and [recap examples](docs/conversation-tutor/integration.md). |
| [Voice architecture](docs/conversation-tutor/architecture.en.md) · [MCP runbook](docs/runbooks/talk-mcp.md) | Data boundaries, call sequence, storage, permissions, troubleshooting and recovery. |
| [`PRD.md`](PRD.md) | Product requirements and planned capabilities. |
| [`docs/architecture.md`](docs/architecture.md) | Tech architecture, runtime topology, data model. |
| [`docs/adr/`](docs/adr/) | One ADR per significant decision (Telethon, AI tiering, pre-gen, forum routing, secret hygiene, DeepSeek, shared library). |
| [`docs/features/README.md`](docs/features/README.md) | Epic index with dependency graph and statuses. |
| [`docs/user-guide.md`](docs/user-guide.md) | Learner-facing methodology, process map, daily workflow, and modes. |
| [`docs/learning-plans.md`](docs/learning-plans.md) | Practical first-week, 30-day, and 12-week learning plans. |
| [`docs/curriculum/learning-programme.md`](docs/curriculum/learning-programme.md) | Russian visual guide: 30/40/30 programme, module sequence, learning loop and progression. |
| [`docs/curriculum/workplace-plan-guide.md`](docs/curriculum/workplace-plan-guide.md) | Activate and edit the general/workplace plan used by Study. |
| [`docs/curriculum/lexical-programme.md`](docs/curriculum/lexical-programme.md) | New words and expressions, retrieval, independent use and an editable learning route. |
| [`docs/curriculum/lexical-bank.md`](docs/curriculum/lexical-bank.md) | Complete readable sense bank; [editable JSON source](src/fluentloop/seeds/workplace_lexicon_v1.json). |
| [`docs/runbooks/lexical-learning.md`](docs/runbooks/lexical-learning.md) | Enable lexical slots, validate content, smoke and roll back safely. |
| [`docs/diagrams/`](docs/diagrams/) | Standalone HTML/SVG views of the current plan-driven Study loop and production architecture shown above. |
| [`docs/research/README.md`](docs/research/README.md) | Research sources, coverage and limitations for B2–introductory C1. |
| [`docs/runbooks/roadmap-study.md`](docs/runbooks/roadmap-study.md) | Module bank, progression rules, verification and release checks. |
| [`docs/material-upload-guide.md`](docs/material-upload-guide.md) | Upload-ready material formats and LLM prep prompt. |
| [`docs/runbooks/`](docs/runbooks/) | Operational procedures — deploy, demo data, secrets, telegram workspace, curriculum seed. |
| [`docs/testing.md`](docs/testing.md) | Standard pre-commit / pre-deploy gate. |
| [`tests/README.md`](tests/README.md) | What each test module covers, patterns used, CI gate. |
| [`docs/build-log/`](docs/build-log/) | The autonomous overnight build session — brief, morning report, deferred questions. |
| [`SECURITY.md`](SECURITY.md) | Secrets policy, threat model, third-party data flow. |
| [`AGENTS.md`](AGENTS.md) | Durable workflow rules for any AI agent (or human) editing the repo. |

## Tests

```bash
uv run --locked --extra dev pytest -q tests/test_talk_*.py
uv run --locked --extra dev pytest -q
uv run --locked python scripts/secret_scan.py
```

The CI gate (`.github/workflows/ci.yml`) runs `secret_scan` →
`ruff check src tests scripts` → `pytest -q` on every push and PR.
Full breakdown: [`tests/README.md`](tests/README.md).

## Roadmap and non-goals

**Planned · video library.** A catalogue with licensed playback and timed
transcripts is [on the roadmap](PRD.md#6-mvp-scope). You can already
bring a permitted TED or conference excerpt to Dot. FluentLoop itself
does not download or transcribe videos.

**Likely next** — flagged as P1 in the PRD or in epic "Open questions":

- Off-VPS backup target (B2 / restic / rsync) for `data/backups/`.
- A redact-list mechanism for material text sent to the AI provider.
- Optional `/health` endpoint for VPS-side monitoring.

**Explicitly not goals** — please don't open PRs for these without prior
discussion:

- Full multi-tenant SaaS auth. Admission policy beyond the current environment
  gate is tracked separately from the shared lesson library.
- Hosting audio calls or recording voice inside the Telegram bot.
- A public web UI (EPIC-15 is `Deferred`).
- Unreviewed generic content import beyond the user's own lesson notes and the
  deterministic shared seed catalog.

## Secrets and privacy

- Keep credentials, account identifiers, pairing codes, session references
  and real lesson data out of files and commit messages. CI runs
  `scripts/secret_scan.py` against common leak patterns. Review changes manually too.
- Local confidential data lives in the gitignored `secrets/` catalog
  (e.g. `secrets/fluentloop.env` is the ready-to-copy source for `.env`).
- Lesson notes, answers, and mistakes are private learning data. They
  may be sent to the configured AI provider (OpenAI, DeepSeek or Qwen
  depending on `AI_PROVIDER`). Read [`SECURITY.md`](SECURITY.md) before
  changing provider or logging behavior.

## License

[MIT](LICENSE) — © 2026 Denis Ermilov.
