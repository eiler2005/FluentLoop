# FluentLoop

![FluentLoop — English for life and work. Islands of everyday English, travel, writing and client communication connected by a learning path.](docs/assets/fluentloop-hero.png)

**Practise English out loud with Dot. Keep your learning history in Telegram.**
Rehearse a difficult conversation, notice where you needed help and try the
same skill in a new situation tomorrow. FluentLoop also offers independent
text practice for everyday English, work and technology from B2 through
B2+ to introductory C1.

[![CI](https://github.com/eiler2005/FluentLoop/actions/workflows/ci.yml/badge.svg)](https://github.com/eiler2005/FluentLoop/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/docker-compose-blue.svg)](docker-compose.yml)
[![Telethon 1.36](https://img.shields.io/badge/telethon-1.36-2ca5e0.svg)](https://docs.telethon.dev/)
[![Status](https://img.shields.io/badge/status-MVP%20shipped-success.svg)](docs/features/README.md)

[Russian edition](README.ru.md) ·
[Start a voice lesson](#voice-lessons-with-dot) ·
[Learning programme and diagrams (RU)](docs/curriculum/learning-programme.md) ·
[English with Dot](docs/conversation-tutor/programme.en.md) ·
[Start learning](#start-here-if-you-want-to-learn) ·
[Personal plan](docs/curriculum/workplace-plan-guide.md) ·
[Words and expressions](docs/curriculum/lexical-programme.md) ·
[Visual planner](docs/curriculum/workplace-planner.html) ·
[Research](docs/research/README.md) ·
[Self-hosting](#quick-start) ·
[Documentation](#documentation-map)

## Choose how to practise

**In the bot’s private Telegram chat, type `/task`** even if it is missing
from the menu. It opens the same catalogue as `/talk lessons`. Use `/talk`
for conversation practice and reports, `/lessons` for personal lessons and
`/help` or `/howto` for the guide.

| I have… | Start here | What carries over |
|---|---|---|
| Time for a conversation | [Voice lesson with Dot](#voice-lessons-with-dot) · “English time” | A short recap, one goal and a rolling three-session plan |
| A few minutes before a call | [Read and rehearse](docs/conversation-tutor/source-lessons.en.md) · `/task` | Three video-based situations with grammar, useful phrases and sample answers |
| A topic of my own | [Start a discussion](#discuss-a-topic-now) or prepare with `/talk lesson Negotiating a deadline` | A conversation built around your ideas |
| A call just ended | `/talk report` · `/talk report on` for future notices | The latest report, hints, corrections and next goal |
| A minute to review a call | Private Telegram chat · `/talk memory` | Check what was heard, request another try, or dispute an example |
| Time for a text exercise | Telegram · `/study` | Saved questions, vocabulary reviews and separately assessed writing |

## Voice lessons with Dot

[![Practise one situation with Dot. FluentLoop saves phrases, corrections and a goal for the next warm-up.](docs/assets/fluentloop-dot-lesson.en.png)](docs/diagrams/dot-lesson.html#en)

[Interactive walkthrough](docs/diagrams/dot-lesson.html#en) (download and open offline, select **EN** if needed) ·
[Four-week course](docs/conversation-tutor/programme.en.md) ·
[Video lesson](docs/conversation-tutor/source-lessons.en.md) ·
[Course in Russian](docs/conversation-tutor/programme.md) ·
[Architecture](docs/conversation-tutor/architecture.en.md)

**Dot is your teacher.** It plans the lesson, plays the interviewer or joins
a discussion, listens, adapts the next task and writes the recap.
The [FluentLoop Tutor skill](plugins/fluentloop-tutor/skills/english-time/SKILL.md)
provides teaching instructions. **FluentLoop Memory** is a separate, optional
connection to the journal. You can practise with the skill alone.

### Discuss a topic now

Our illustrated guide imagines Dot as a young inventor in green headphones.
Her paper factory makes ten thousand pairs of shoes, all the same size.
She thinks the manager deserves a bonus. Do you agree?
[Meet Dot](docs/conversation-tutor/agent.md)

> English time. Let’s discuss the Soviet planned economy.

FluentLoop Tutor 0.6.0 opens with a story or an argument you can challenge.
Ask Dot to defend its view or change the subject. For the next 10–15 minutes
Dot keeps 5–7 expressions in reserve, picks 2–3 to practise and works on
one grammar contrast. You get to finish your thought, try a phrase in
your own words and recall it later in a new situation.

Keep going for as long as you like. Dot adapts the next part as you speak.
Say **“Finish”** or **“Let’s wrap up”** for one recap of the whole call.
With permission, Dot sends one report to FluentLoop. [Example conversation and a longer call (Russian)](docs/conversation-tutor/free-discussion.md)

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

## Text practice in Telegram

Send `/study`, answer one question and read a short explanation. Continue
until you send `/stop`. Optional short writing lets you apply what you learned.
Simple mode runs on request and resumes an unfinished question after a restart.

A saved personal plan connects this stream to **48 modules: 16 general-English
and 32 workplace supplements**, with **144 contextual questions and 300 writing
situations** across B2, B2+ and introductory C1. New plans allocate **30% general
English, 40% workplace and supporting language practice, and 30% lexical learning**.
These are three separate buckets of answered questions. Lexical slots teach new
words and expressions and revisit due senses; their work or life context does
not count them a second time in another bucket.
Existing saved plans keep their settings until explicitly edited. Edit priorities, order and
pauses in Telegram or the offline planner; future questions follow your plan.

Progress separates correct choices, fresh-context transfer and independently
checked writing. Module advancement requires spaced written application;
introductory C1 also retains the ten-topic language evidence gate. These are
practice milestones, not CEFR certification. Speaking and listening activities
are external practice and self-reported, not assessed by this text-only bot.

Your approved materials, shared lessons, vocabulary cards and full lessons
remain available. Each learner has isolated progress. The bot is owner/admitted-user
controlled and runs in one Docker container with SQLite and a configurable AI
provider. See [the architecture](docs/architecture.md) and
[the historical build record](docs/build-log/).

[![FluentLoop plan-driven Study loop: saved 30/40/30 plan chooses one readable question; answer, feedback, optional writing and session result preserve distinct learning signals](docs/assets/fluentloop-daily-study-flow.png)](docs/diagrams/daily-study-flow.html)

[Open the full plan-driven Study loop](docs/diagrams/daily-study-flow.html) · [SVG source](docs/diagrams/daily-study-flow.svg)

## Start here if you want to learn

If you are here as a learner, not as a developer, read these first:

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
**Connect plan** button. Merely viewing `/roadmap` does not activate it.
The owner's existing plan is already connected. `/plan` shows the next adaptive
language step; `/roadmap` edits the broader general/workplace programme.

The pilot is enabled per profile, initially only for the owner. Its keyboard
offers **Study**, **Progress** and **More**. The last menu opens the personal plan, materials,
cards, full lessons, and settings. No reminders, vocabulary pushes, or weekly
reports are sent while this profile uses simple mode. A bot restart resumes
the current question. Use `/stop` to finish so the next launch selects
again. Choose **Review familiar questions** to practise before they are due.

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

The [editable general/workplace programme](docs/curriculum/workplace-plan-guide.md)
adds 16 general-English modules and 32 optional areas of workplace focus, each
with B2/B2+/introductory-C1 tasks. General English receives 30% of default
answered practice units; client work and large-technology companies are supplementary tracks.
Use `/roadmap` for the plan and common edits, or download and open the
[offline visual planner](docs/curriculum/workplace-planner.html) to reorder
topics, pause them, add notes and export a personal JSON plan. With a saved plan,
**Study follows that plan.** The `/study` command draws on 144 additional contextual questions and
300 short writing situations across all 48 modules and three stages. The default
30/40/30 general/work/lexical split balances answered questions; weekly minutes remain a suggested
workload. Focus, order and pauses affect subsequent selection, while an already
displayed question resumes unchanged. Two independent, genuinely checked written
applications in distinct situations, on different local dates at least 24 hours
apart, plus correct recognition, support each module's progression; choices and
external practice reports are counted separately. Introductory C1 also requires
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

FluentLoop is built around a loop, not around random exercises:

```text
input -> lesson type -> practice mode -> exercise type -> feedback ->
SRS/mistakes -> outcomes -> next focus
```

What that means in practice:

- **Approved input.** You upload material or subscribe to a seed lesson. New
  learning targets become active only after approval, so the bot does not train
  noise.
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

Choose the practice surface that fits your session:

1. **Personal roadmap and adaptive stream** via `/study`: general and workplace
   module questions, lexical new/review slots, optional writing, phrases and grammar. The separate language
   banks contain 270 adaptive B2–C1 questions (including 90 reserved transfer
   checks) and 86 reviewed lang-lessons questions. See
   [the plan guide](docs/curriculum/workplace-plan-guide.md).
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

[![FluentLoop production architecture: Telegram reaches a small bot runtime with roadmap-based Study, content, configured AI, jobs and an isolated SQLite learner record](docs/assets/fluentloop-architecture-overview.png)](docs/diagrams/architecture-overview.html)

[Telegram architecture](docs/diagrams/architecture-overview.html) · [SVG source](docs/diagrams/architecture-overview.svg)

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
[Architecture and diagrams in Russian](docs/conversation-tutor/architecture.md) ·
[Private deployment](docs/runbooks/talk-mcp.md) ·
[Teaching rules](plugins/fluentloop-tutor/skills/english-time/SKILL.md)

Simple profiles receive no automatic learning messages. Scheduled vocabulary,
reminders and summaries serve advanced profiles; backups remain enabled.
Bounded adaptive-bank maintenance is separately opt-in.

Full architecture document: [`docs/architecture.md`](docs/architecture.md).
[Architecture decisions](docs/adr/) include [one report for an open-ended call](docs/adr/0022-open-ended-discussion.md).
Learner-facing methodology and daily workflow: [`docs/user-guide.md`](docs/user-guide.md).
Methodology map: [`docs/learning-methodology.md`](docs/learning-methodology.md).
Generated public lesson catalog: [`docs/lesson-catalog/index.md`](docs/lesson-catalog/index.md).
Practical first-week, 30-day, and 12-week plans:
[`docs/learning-plans.md`](docs/learning-plans.md).
Upload-ready material examples: [`docs/material-upload-guide.md`](docs/material-upload-guide.md).

## Sample session

An advanced lesson session, sanitized (simple mode uses `/study`):

```
You          /today
Bot          Practice — Step 1/15  •  Stakeholder pushback
             Cloze: "We need to ____ the timeline because the API
             schema isn't stable yet."
                     [ revisit ]   [ shift ]   [ extend ]

You          extend
Bot          ✅ Correct.
             Stronger: in this register native speakers also say
             "push back the timeline" or "buy ourselves another
             week." Both keep the polite-but-firm tone.

             Step 2/15  •  Risk mitigation
             Rewrite to a more neutral register:
               "We are absolutely positively going to miss the deadline."
             →

You          We're likely to miss the deadline.
Bot          ✅ Correct.
             Note: you dropped the "absolutely positively" intensifier,
             which is the right move for stakeholder updates. Saved as
             a positive example under pattern: register/intensifiers.

...

Bot          Session done — 15/15 in 14 min.
             SRS: 9 items advanced, 3 hard, 3 new.
             Mistake patterns: 1 candidate, confidence=low pending confirmation.
             /stats for the weekly view.
```

(Real sessions live in the gitignored `data/` directory.)

## Tech stack

- **Bot layer** — Telethon 1.36 in bot mode, Bot API for forum-topic sends
  and the command menu, custom in-memory FSM persisted to SQLite
  (`bot/state.py`).
- **Persistence** — SQLAlchemy 2.x ORM + Alembic migrations, SQLite single
  file mounted from the host into `/app/data`.
- **Scheduling** — APScheduler 3.10 in-process:
  daily reminder, 03:00 overnight pre-gen, 04:00 SQLite backup, weekly
  summary, and a minute tick that delivers the daily vocabulary loop at each
  learner's own local slot times. An additional opt-in job maintains the
  adaptive question bank.
- **AI** — provider abstraction in `src/fluentloop/ai/`; an
  OpenAI-compatible gateway in `src/fluentloop/llm/` with task-aware
  Pro/Flash routing, JSON contract, bounded timeout/retry/fallback policy.
  `AI_PROVIDER` selects `stub`, `openai`, `deepseek`, or `qwen`.
- **Ops** — Dockerfile + `docker-compose.yml`, `scripts/deploy.sh` for
  rsync+SSH+`docker compose` to the VPS, GitHub Actions CI on every push.

## What's built

| Slice | Status |
|---|---|
| **MVP foundation** — EPIC-01..14 (bot, profile, upload, AI extract+approve, items CRUD, SRS, daily session, exercise types, answer feedback, mistake patterns, grammar graph, stats, favorites) | ✅ Done |
| **Learning-engine roadmap** — EPIC-16..21 (staged engine, persistent lesson plans, DeepSeek gateway, AI exercise generator, grammar brain, light material context search) | ✅ Done |
| **Breakthrough roadmap** — EPIC-22 (layered feedback, sub-day SRS, lesson formats, curriculum, teacher layer, operational drills, polish) | ✅ Done |
| **Shared lesson library** — EPIC-23 (`/library`, `/subscribe`, seed catalog templates, per-user clones) | ✅ Done |
| **Learning outcomes loop** — EPIC-24 (`/baseline`, `/outcomes`, held-out retention, productive chunks, writing/L1 metrics, mistake extinction, Article probes) | ✅ Done |
| **Simple learning pilot** — EPIC-26 (`/study`, `/progress`, manual phrase/grammar stream, optional writing, reviewed lang-lessons pack) | Implemented; per-profile opt-in |
| **Adaptive learning and personal programme** — EPIC-27..29 (B2–C1 language evidence, editable general/workplace plan, module questions and independent writing inside `/study`) | Implemented; saved plan activates module selection |
| **Plan-driven lexical learning** — EPIC-30 (three-part allocation, 240 senses, spaced recognition and independently authored guided writing) | Done; 771-test local gate and release checks documented |
| **[Conversation tutor](docs/features/EPIC-31-conversation-tutor.md)** — EPIC-31 | Clip lessons, private reports and opt-in notices. Automatic execution on hang-up needs a device check |
| **EPIC-15** Web UI | ⏸ Deferred (re-evaluate after 4–6 weeks) |

Full per-epic table with dependency graph:
[`docs/features/README.md`](docs/features/README.md).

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
│   ├── runbooks/           deploy, demo data, secrets, telegram workspace.
│   ├── curriculum/         B2–C1 banks, editable roadmap and offline planner.
│   ├── diagrams/           Standalone HTML/SVG diagrams used in this README.
│   ├── research/           Sourced general-English and workplace coverage.
│   ├── assets/             README banner and documentation illustrations.
│   └── build-log/          Autonomous-build journal (frozen).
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
| [`PRD.md`](PRD.md) | Product requirements — verbatim, the source of product truth. |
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
