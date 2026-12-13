# Architecture

[Обзор на русском](architecture.ru.md) · [Exercise bank](#exercise-bank) · [VPS](#runtime-topology) · [Auth0 and account linking](#auth0-and-account-linking) · [Lesson delivery](#lesson-delivery) · [Decisions](adr/)

**Telegram handles text practice. Dot leads conversations in ChatGPT.**
The learner can pick a reading card in Telegram, discuss it with Dot and open
the resulting report in a private bot chat. The two experiences share a
learner profile. Speaking observations and graded Study attempts have
separate histories.

[![Telegram reaches the bot and its exercise bank. Dot uses Tutor and an authorised Memory connection through an outbound tunnel. Both services use one private SQLite database.](diagrams/architecture-overview.svg)](diagrams/architecture-overview.svg)

[Standalone system map](diagrams/architecture-overview.html) ·
[Voice lesson diagrams](conversation-tutor/architecture.en.md) ·
[Software and data flow](conversation-tutor/stack.en.md) ·
[Deployment and recovery](runbooks/talk-mcp.md)

## Two ways to use FluentLoop

| Interface | Where it runs | What the learner does |
|---|---|---|
| Telegram assistant | [Bot](../src/fluentloop/bot/handlers.py) on the VPS | Answer a question with `/study`, practise writing, review cards and open lessons. Use private [`/talk` controls](../src/fluentloop/bot/talk.py) to approve access, prepare a call or inspect the journal. |
| Dot voice and chat | Learner's ChatGPT account | Choose a topic or a prepared reading, talk with Dot and ask for feedback. The [FluentLoop Tutor plugin](../plugins/fluentloop-tutor/plugin.json) supplies the [English time skill](../plugins/fluentloop-tutor/skills/english-time/SKILL.md) with teaching rules, examples and the recap format. |
| FluentLoop Memory | Separate ChatGPT connection to the [MCP service](../src/fluentloop/talk_mcp.py) on the VPS | Authorise a short brief, a single report and optionally a progress review. The skill contains no credentials. Each tool call needs its own permission checks. |

The default installation supports manual handoff. Copy `/talk brief` into
the tutor chat, then reply to the bot's private `/talk import` prompt with
the recap. `/talk teacher` supplies the teaching instructions. The connected
installation adds direct exchange through Model Context Protocol (MCP).
Neither path sends audio or a full call transcript to the journal.

This document describes implementation choices. See the [PRD](../PRD.md)
for product requirements, [EPIC-31](features/EPIC-31-conversation-tutor.md)
for the private conversation pilot and [ADRs through 0023](adr/) for decisions.

## TL;DR

- **One Python 3.11 bot container** by default. The private Dot pilot adds
  a memory service and an outbound tunnel client on the same host.
- **Telethon 1.36.0 in bot mode** as the Telegram client (ADR-0002).
- **Text exercises** use the provider selected by `AI_PROVIDER`. The bot
  supports OpenAI, DeepSeek and Qwen (DashScope) plus a local stub.
  Dot plans and leads calls in ChatGPT independently of this setting.
- **SQLite** via SQLAlchemy 2.x, single-file DB, mounted from host.
- **APScheduler** in-process for daily reminders, overnight pre-gen
  (ADR-0004), daily SQLite backups, the weekly digest, the per-user
  vocabulary tick (ADR-0012), opt-in adaptive question maintenance and
  requested private report notifications.
- **Telegram updates** arrive over Telethon's outbound MTProto connection.
  The bot needs no webhook or published ports.
- **Private conversation practice** in Dot voice and chat. Telegram DMs hold
  learner controls and history. The [MCP connection](runbooks/talk-mcp.md)
  defaults to off. Manual handoff works without it.
- **Telegram workspace maintenance** syncs Bot API commands, refreshes the
  pinned Help topic, and safely removes only identifiable bot-authored stale
  help/smoke messages.

## Exercise bank

The [seed directory](../src/fluentloop/seeds/) ships with the application.
Some packs supply personal copies on subscription. The roadmap and lexical
selectors read other packs directly. A learner's answer changes their own
record in SQLite. It leaves the shipped question unchanged.

```mermaid
flowchart TB
    A["Templates and uploaded material"] -->|Subscribe or approve| B["Personal learning items"]
    B --> C["Study selector"]
    D["Module and lexical packs"] -->|With a saved plan| C
    P["Plan, due dates and prior attempts"] --> C
    C --> Q["Saved question snapshot"]
    Q -->|Answer| F["Check and give feedback"]
    F --> H[("Personal attempt history")]
    H -.->|Next selection| C
    classDef focus fill:#e4f2dc,stroke:#4b893f,color:#20312b
    class C,Q focus
```

| Source | Selection and ownership |
|---|---|
| [Language lessons](../src/fluentloop/seeds/lang_lessons_v1.json) and [adaptive stages](../src/fluentloop/seeds/adaptive_curriculum_v1.json) | 86 questions across 19 templates and 270 adaptive questions in 10 topics. Subscriptions create personal items. The adaptive selector reserves 90 of its questions for fresh-context checks. |
| [Roadmap](../src/fluentloop/seeds/workplace_curriculum_v1.json) and [module tasks](../src/fluentloop/seeds/roadmap_question_pack_v1.json) | [Roadmap Study](../src/fluentloop/roadmap_study.py) selects from 48 modules with 144 choice questions and 300 writing situations. |
| [Lexical bank](../src/fluentloop/seeds/workplace_lexicon_v1.json) | [Lexical selection](../src/fluentloop/lexical_learning.py) tracks 240 senses, each with two recognition variants and two writing situations. Variants share a sense-wide cooldown. |
| [Library](../src/fluentloop/lesson_library.py) and [uploads](material-upload-guide.md) | A subscription creates a private lesson with personal items. Uploaded candidates enter active practice only after approval. |
| [Reading cards](../src/fluentloop/talk_preparation.py) | Selecting a public card for Dot can add its key, title, idea, grammar, phrases and question to the brief. Memory does not expose a bank browser, raw personal uploads, answer keys or held-out exercises. |

Without an active roadmap, [Study](../src/fluentloop/simple_learning.py)
uses eligible personal items. The bot stores the pending question in
`practice_sessions.exercises` and the response in `practice_attempts`.
An unanswered question survives a restart or plan edit. Full-mode
[`/today`](../src/fluentloop/practice.py) has a separate session composer
and pre-generation cache. See the [Study diagram](diagrams/daily-study-flow.svg)
and [programme guide](curriculum/learning-programme.md).

## Plan allocation and evidence

The general/workplace roadmap (ADR-0015/0016, EPIC-28/29) drives Study for
profiles with an explicitly saved, valid personal plan.
`workplace_roadmap.py` validates public catalogue references and portable plans;
`User.preferences_json.workplace_plan` contains only private planning preferences.
`bot/roadmap.py` provides `/roadmap`, and `roadmap_export.py` renders a generated
Markdown map and standalone HTML editor from the packaged public seed. The
editor's browser storage is independent of Telegram; applying an exported JSON
requires the explicit owner CLI. `roadmap_study.py` selects from a separate
144-question module pack and the reviewed lexical bank. ADR-0017 allocates normal
answered questions to three disjoint buckets: 30% general, 40% work, 30% lexical
for new plans. Existing language practice is interleaved in work slots.
Lexical snapshots keep their truthful contextual strand but count only in the
lexical bucket; writing and familiar practice do not count toward allocation.
Order, focus and pauses affect the next selection; the pending immutable
snapshot resumes unchanged. Weekly minutes are advisory, not measured time.

Existing saved plans retain their allocation, order, notes and pauses. The owner
may explicitly switch to the new recommendation; defaults are not a bulk migration.
Version-1 plans without `lexical_share` normalise to zero. Plan validation accepts
20–90 general and 0–60 lexical, with their sum at most 90; work is the remainder.
Allocation edits begin a new cohort and retain previous evidence.

Module snapshots and attempt feedback contain module/stage/variant evidence in
existing sessions; no schema or active-target migration is needed. Optional
writing uses the existing genuine answer checker and BONUS capture. Two distinct
independent correct writing situations on local dates at least 24 hours apart,
plus recognition, advance a module. C1 additionally retains the ten-topic
adaptive gate. Model rewrites, reused answers, fallback checks and external
self-reports cannot supply writing evidence. External reports have a separate
modality and idempotent per-user claim. Module issue reports quarantine only
that user's question; the existing automatic variant maintainer does not
rewrite the public module pack. See [the runbook](runbooks/roadmap-study.md).

`lexical_learning.py` validates and selects packaged sense-level entries from
`seeds/workplace_lexicon_v1.json`. Each entry carries stable sense/question IDs,
Russian and English meanings, original example, grammar frame, register, plain
alternative and source attribution. Two recognition variants and two production
situations distinguish contexts. New and due-review phases share lexical slots
and alternate when both are eligible. Active module references, plan focus,
order, pauses and the existing C1 gate bound availability; explicit fallback
annotations explain when the requested pool is unavailable.

Lexical attempts reuse `PracticeSession`/`PracticeAttempt` and BONUS capture;
no active LearningItems or schema changes are needed. Successful sense retrieval
waits 24 hours and a different local date; failure waits five other normal
answers. Cooldowns apply across sibling variants. Two different successful
recognition variants with that spacing establish recognized status. Two different
genuinely checked independent writings with the same spacing establish a local
independent-use milestone. Copied examples, choices, prior answers, model rewrites,
unchecked fallback and familiar practice do not count. Lexical milestones do not
advance module or adaptive mastery. Per-user sense quarantine preserves the public
bank and removes that sense from future selection and credited milestones.
The production prompt supplies the target expression: independent use means
independently authored guided application, not uncued spontaneous retrieval.
Stage labels express editorial curriculum placement rather than calibrated CEFR.
See [ADR-0017](adr/0017-plan-driven-lexical-learning.md) and
[the lexical runbook](runbooks/lexical-learning.md).

Answer-check verdicts are validated as `correct`, `partial` or `incorrect`.
Compatibility aliases `pass`/`passed` and `fail`/`failed` normalize to those
values; unknown verdicts fail validation and cannot become verified evidence.
The checker prompt preserves the supplied stage and situation, evaluates task
completion and permits omitted optional fields. Evaluation provenance remains
provider-controlled; model output cannot turn a fallback into a genuine check.

### Full-mode daily practice

The full-mode `/today` flow reuses a prepared session when available.

```
   night                                              morning
  ──────────────────────────────────────────────────────────────
  03:00 bot TZ                                        ~09:00 (or whenever
  APScheduler                                         the reminder fires)
   │                                                          │
   ▼                                                          ▼
  compose_tomorrow_session(user)              /today handler
   │                                                  │
   │  pulls due items + weak items + mistake          │  reads from
   │  patterns + recent material chunks +             │  practice_session_cached
   │  active LessonPlans                              │  (instant start)
   │                                                  │
   ▼                                                  ▼
  practice_session_cached                     learner answers ─┐
  (target_date_local, user_id)                                 │
                                                       answer-check  ──► AI
                                                       (configured)      gateway
                                                              │
                                                              ▼
                                                       feedback + SRS update
                                                       + mistake event log
                                                       + stats / favorites
```

## Runtime topology

The [checked-in Compose file](../docker-compose.yml) starts just the bot.
The connected deployment runs three processes on the same host. The bot
connects out to Telegram and the tunnel client connects out to OpenAI.
The VPS publishes no inbound port and receives no call-end webhook.

| VPS process | Responsibility | Access |
|---|---|---|
| `fluentloop-bot` | [Telethon handlers](../src/fluentloop/bot/app.py), [workspace routing](../src/fluentloop/telegram_workspace.py), Study selection, answer checks and [APScheduler](../src/fluentloop/scheduler.py). Only the bot sends Telegram notices. | Telegram credentials and session, optional model keys, packaged content and the full data mount. |
| `fluentloop-memory` (optional) | `python -m fluentloop.talk_mcp` serves five tools on `127.0.0.1:8767/mcp`. It validates each request and reads or updates the learner's private conversation data. It runs no scheduler, migration or model call. | Its own OAuth verifier settings and the same SQLite file, WAL and SHM as the bot. Keep sessions, backups, exports and bot credentials outside its reach. |
| `fluentloop-tunnel` (optional) | Initiates an outbound connection to OpenAI and forwards requests to Memory over their shared network namespace. | Its own transport credential. No database mount. |

The storage boundary between Study and the speaking journal is enforced
by application logic inside one database. The bot can read the journal to
show reports. The bridge exposes only the operations below. Replacing the
bridge container requires recreating the tunnel against its new network
namespace. See [private operations](runbooks/talk-mcp.md#7-operate-a-private-deployment).

The bot's host-mounted `/app/data` directory contains the following.

- the SQLite database at `/app/data/fluentloop.sqlite`,
- session files on `/app/data/sessions/`,
- daily backups on `/app/data/backups/` (14-day rotation),
- the dispute log on `/app/data/feedback_disputes/`.

The persisted Telethon session and SQLite state survive a bot restart.

## 1. Telegram client — Telethon (bot mode)

**Decision:** [ADR-0002](adr/0002-telegram-library-choice.md).

- Library: `telethon==1.36.0` (matches `aiprojects/openclaw_firststeps`
  for operational continuity).
- Mode: `TelegramClient.start(bot_token=…)`. No phone, no 2FA.
- Required env: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_API_ID`,
  `TELEGRAM_API_HASH` (the latter two are needed even in bot mode
  because Telethon speaks MTProto).
- Session file: `data/sessions/fluentloop-bot.session`. Mount the
  `data/` dir into the container so the session persists across
  restarts.
- [StateStore](../src/fluentloop/bot/state.py) persists the conversation
  state per `(chat_id, user_id)` in SQLite via `BotState`.
- Inline keyboards: `telethon.tl.custom.Button.inline(...)`.
- Four Telethon handlers: `NewMessage(pattern="^/")` for commands,
  `CallbackQuery` for inline buttons, `NewMessage` for free text, and
  `Raw(UpdateMessagePollVote)` for native quiz-poll answers (EPIC-25).
- **Telethon owns the update stream.** The Bot API path below can send but
  never receive, so anything needing a reply — quiz polls in particular — must
  go through MTProto. See [ADR-0011](adr/0011-native-telegram-quiz-polls.md).
- **Answer where you were asked.** `_here_or_workspace(event, settings, topic)`
  routes a reply to a forum topic only when the request arrived from the
  workspace; otherwise it answers in the originating chat. Broadcasts (the
  pinned help hub, the `/start` channel hubs) still address the workspace
  directly. See the 2026-08-17 amendment to
  [ADR-0005](adr/0005-forum-workspace-routing.md).
- **A persistent reply keyboard** (Cards / Review / Lesson / My words / Add
  words / Quiz / Stop) is installed by `/start`. Taps arrive as plain text, so
  `handlers.quick_action_for` must run before every free-text capture path.
  Simple profiles use Учиться / Прогресс / Ещё instead; the same dispatch
  precedence and answer-in-originating-chat rule apply.
- **Card content is filled once, off the delivery path.**
  `word_cards.enrich_item` adds a Russian gloss, an English gloss and an
  example when they are missing, at add time or via
  `scripts/enrich_word_cards.py`. The minute tick never calls it, so a slow or
  dead LLM cannot delay a slot. Composition rules live in EPIC-25 §4a.
- **A quiz is a sequence of deliveries**, one `vocab_deliveries` row per
  question, with the `seq=0` claim as the idempotency lock for the set. Rows
  stay `claimed` until answered, which is what makes `/quiz` resumable. See
  the 2026-08-17 amendment to
  [ADR-0011](adr/0011-native-telegram-quiz-polls.md).
- Bot API is used for forum-topic sends, pins, command-menu sync, and Help-topic
  maintenance where MTProto topic ergonomics are weaker.
- `/help` and `/howto` render the same learner guide. `/start` and `/help`
  refresh the forum Help topic when workspace routing is configured; operators
  can also run `scripts/telegram_workspace_maintenance.py`.
- Rate limiting: Telethon handles `FloodWait` automatically.

## 2. Database — SQLite

- Engine: SQLite via SQLAlchemy 2.x.
- File: `data/fluentloop.sqlite`, mounted from host into the container
  at `/app/data/fluentloop.sqlite`.
- Migrations: Alembic from day 1.
- SQLite runs in WAL mode. The bot is the default writer. An enabled local
  MCP process shares the same file and serializes writes with the bot.

## 2.1 Simple learning stream

[ADR-0013](adr/0013-simple-learning-stream.md) and
[EPIC-26](features/EPIC-26-simple-learning-stream.md) define a manual path
alongside the staged learning engine. `learning_prefs.py` stores the mode under
`User.preferences_json.learning.mode`; missing or malformed settings default to
`advanced`. Other preference namespaces are preserved. The pilot enables only
the configured owner's profile.

`simple_learning.py` reuses `PracticeSession` and `PracticeAttempt`. A session
holds one pending exercise snapshot, a monotonic stream index, and a dedicated
`simple_active` or `simple_bonus` status. Answer history lives in attempts rather
than an expanding exercise list. Selection scans approved active personal items;
templates and other users' rows are excluded. Reviewed phrase/grammar questions
and deterministic vocabulary questions alternate when both are eligible.
Existing cards need an English gloss, stored Russian gloss, and usable example;
incomplete cards are skipped without model calls on the choice path.

An owner/status/index compare-and-swap claims each answer. The attempt, SRS
change, and next snapshot commit atomically. Duplicate or stale buttons cannot
write a second attempt. Start returns the saved unanswered question, including
after a process restart; stop completes the run, so the next start reselects.
Simple sessions bypass the full engine's cache and in-session GIR appenders.
Optional writing capture uses persisted chat/user/topic state and bonus ID.
Full practice closes the open simple flow; read-only menus preserve optional
writing. Simple-profile forum interactions authorize the actual sender before
applying workspace routing.

Normal successful recognition waits for both SRS due time and a 24-hour floor.
An error or unknown needs five other answered fingerprints and its due time.
Recent displayed questions are avoided when alternatives exist. Exhaustion
offers explicit familiar practice; an early correct familiar answer leaves SRS
unchanged. Recognition cannot graduate an item and is excluded from production
outcomes. Optional writing is a separate linked bonus session.

[ADR-0014](adr/0014-adaptive-topic-progression.md) adds topic evidence replay in
`adaptive_learning.py`: versioned question snapshots carry the topic, stage,
practice/transfer role, and variant. Five distinct practice successes, at least
80% recent accuracy, two local dates spanning 24 hours, and delayed unseen
transfer unlock the next stage. Strong B2 additionally requires independently
checked writing. All ten topics must reach strong B2 before introductory C1.
Familiar repeats, legacy answers, copied writing, and quarantined questions do
not establish mastery. Two distinct recent failures trigger topic repair.
Generic cards, quizzes, lessons, previews and evaluation pools exclude adaptive
items to preserve the unseen transfer pool; `/study` owns their selection.

`question_quality.py` repairs or extends curated approved personal targets.
An hourly coroutine runs maintenance in a worker thread, without Telegram pushes
or model calls on answer callbacks. A committed per-profile local-day claim
allows at most two candidates daily; each item has at most 12 generated variants,
and each profile at most 120. Network work happens outside database transactions.
Local validation rejects malformed keys, language mismatches and near duplicates.
A separate planner-model call solves each candidate without its answer key and
reviews ambiguity, target, level, explanation and context novelty. Failed reviews
publish nothing. Learner reports quarantine that personal question and remove
its evidence from mastery; repeated errors request review rather than silently
changing the key. Verified replacements preserve original content and attempt
history. `learning.adaptive_auto_expand` opts in explicitly; the owner importer
sets it. Legacy reviewed questions may be repaired without gaining adaptive
mastery metadata. Private uploaded cards are not sent to this maintenance path.

`lang_lessons.py` validates the shipped pack and publishes owner-curated templates
with idempotent personal subscriptions. One question maps to one learning item;
metadata retains the original record, level, topic, source hash, fingerprint,
and contextual quiz overlay. Activation is an explicit apply operation; normal
uploaded candidates still require approval. No schema migration is needed.

## 2.2 Private conversation practice

[Component, sequence, database and review diagrams](conversation-tutor/architecture.en.md)
· [Схемы на русском](conversation-tutor/architecture.md)
· [Teacher behaviour](conversation-tutor/agent.md)
· [English walkthrough](conversation-tutor/programme.en.md)
· [Руководство на русском](conversation-tutor/programme.md)

[EPIC-31](features/EPIC-31-conversation-tutor.md) leaves the call, teaching,
shadowing and written recap with the learner's assistant. In either profile
mode, `bot/talk.py` provides a private `/talk brief` and accepts a recap
only in reply to the current `/talk import` prompt. The optional
`talk_mcp.py` process serves pairing, context,
report delivery, receipt lookup and review on `127.0.0.1:8767/mcp`.
It requires a prepared database, external OAuth issuer and Telegram approval
([ADR-0019](adr/0019-dot-tutor-bridge.md)).

### Auth0 and account linking

In the private deployment, **Auth0** is the external authorisation server.
ChatGPT uses the [OAuth Authorization Code flow with PKCE](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow-with-pkce).
Memory is the [MCP resource server](https://modelcontextprotocol.io/specification/latest/basic/authorization).
Auth0 issues access tokens. Lesson data goes to Memory through the tunnel.
The tunnel key authenticates the transport and confers no journal rights.

```mermaid
sequenceDiagram
    actor U as Learner
    participant B as Telegram bot
    participant D as ChatGPT
    participant A as Auth0
    participant M as Memory
    D->>A: Sign in with consent and PKCE
    A-->>D: Access token for Memory
    U->>B: /talk connect in a private chat
    B-->>U: One-use code valid for 10 minutes
    U->>D: Supply the pairing code
    D->>M: pair_practice_account
    M-->>D: Fingerprint, no journal access yet
    D-->>U: Display fingerprint
    U->>B: Match fingerprint and choose permissions
    Note over B,M: Bot stores the grant in shared SQLite
    D->>M: get_practice_context
    M-->>D: Permitted brief and session reference
```

The [verifier](../src/fluentloop/talk_mcp.py) checks the RS256 signature
against the issuer's public keys, token type, issuer, HTTPS audience,
client, lifetime and scopes. It hashes the issuer, client ID and subject
together to identify the connection. A name spoken in a call cannot select
an account. Each journal operation rechecks admission and the current
[Telegram grant](../src/fluentloop/talk_auth.py) in its database transaction.
`/talk disconnect` revokes the link and leaves previous reports intact.

Every tool requires `context:read`. The table shows further conditions.

| Memory tool | Additional requirements | Result |
|---|---|---|
| `pair_practice_account` | Live one-use code | A claim awaiting Telegram confirmation |
| `get_practice_context` | Confirmed connection | Warm-up, programme, teaching cues, effective permissions, notice setting and `session_ref` |
| `record_practice_session` | `report:write` with `review` or `auto` grant | One draft or accepted report per lesson |
| `get_practice_receipt` | Same write access and lesson reference | Delivery status without report contents |
| `get_practice_review` | `review:read` with separate review consent | A summary for 7 or 30 local days |

The `read` grant supports preparation only. A `review` grant stages a
draft for acceptance. An `auto` grant records the validated recap directly.
Permission to read aggregate reviews is independent of the write mode.

### Lesson delivery

1. **Start.** Dot calls `get_practice_context` once. The
   [service](../src/fluentloop/talk_service.py) signs a 24-hour reference
   bound to the profile, connection and data revision. Dot keeps the same
   reference across topic changes and uses the returned `lesson_brief`.
2. **Finish.** After actual practice and an explicit wrap-up, Dot writes
   the recap in chat and, when permitted, calls `record_practice_session`.
   A `pending` receipt means a draft needs acceptance. A `recorded` receipt
   confirms the journal entry. If the reply is lost, check
   `get_practice_receipt` first. Retry the identical submission once only
   on `missing`. A conflicting report for the same reference is rejected.
3. **Notify.** The bot checks new connected reports and drafts every minute
   for opted-in learners. A missed notification leaves the report intact.
   Open `/talk journal` before attempting a manual import.

The VPS receives no hang-up event. If the client could not call tools
during speech, continue the same lesson in Dot chat to finish delivery.
[Recovery instructions](conversation-tutor/integration.md) cover unavailable
tools, missing receipts and manual import.

Dot's harness coordinates planning, voice, chat and tool calls. The private
pilot verified Telegram pairing, a context read, a seven-day review and one
connected report recorded after a call. A local MCP test verified report
replay and receipt lookup on disposable data. Whether a client can invoke
tools during a call or trigger delivery automatically at hang-up requires
separate device checks. A chat summary alone cannot confirm a write.

### Open-ended voice lessons

[ADR-0022](adr/0022-open-ended-discussion.md) keeps the rolling lesson
plan in [Tutor](../plugins/fluentloop-tutor/skills/english-time/SKILL.md).
A live topic overrides a prepared selection. Dot reads the authorised
context once, using `minutes` (5–15, default 10) to size the opening task.
It adapts the next 10–15 minutes locally, with five to seven candidate
expressions, two or three active targets and one grammar contrast.
Topic changes and retries share the same reference. Only explicit wrap-up
after practice can produce the single bounded report for the entire call.

The [programme](../src/fluentloop/talk_programme.py) accepts `discussion`
for a previous or planned scenario. Telegram renders it as «Свободная
дискуссия». The subject lives in `Report.topic` and the specific next
task in `next_goal`. The bridge advertises support in the recording tool
and its schema. Older servers receive compatible programme values.

### Source material and Telegram reports

[ADR-0021](adr/0021-read-before-speaking.md) connects private reading to
the next conversation. The Telegram bot serves `/talk lessons` from the
[release lesson](../src/fluentloop/seeds/talk_lesson_ai_habits.json)
and [two further exercises](../src/fluentloop/seeds/talk_readers.json).
Callbacks address a card, view and question. Reading or revealing an answer
does not start a session. The personal reader checks ownership, active
status and visibility each time. It excludes adaptive and reserved items.

An explicit selection writes a versioned key, grant guard, timestamp and
report cursor to `User.preferences_json["talk_preparation"]` under the
existing write lock. [The resolver](../src/fluentloop/talk_preparation.py)
projects only editorial fields into `get_practice_context.prepared_lesson`.
The bot and bridge must ship the same catalogue. Reads check the current
grant, a 24-hour limit and any later connected report, including drafts.
A cancelled or stale selection yields no field. The operation preserves the
report notification cursor, journal revision and any open session reference.
No database migration or new tool is required.

[ADR-0020](adr/0020-source-lessons.md) reuses the five existing MCP tools.
The bot previews a [versioned lesson](../src/fluentloop/seeds/talk_lesson_ai_habits.json)
via `/talk lesson` or builds a prompt
from `/talk lesson <topic>`. Dot combines the learner's excerpt or topic with
the permitted brief and designs the conversation. The bridge receives a
bounded recap. It does not retrieve the video or archive the transcript.
Activating the example as a text lesson needs separate learner approval.
For other topics, a [regular material submission](material-upload-guide.md)
follows the bot's own review and provider rules.

The private chat shows the latest visible report with `/talk report` and
the full history with `/talk memory`. The bot alone can send an optional
notice. With `/talk report on` it starts from the learner's current highest
report ID. The cursor in `User.preferences_json["talk_report_after_id"]`
advances before delivery for each new connected report. A failure after
the claim can lose the notice. The journal and receipt remain available.
`/talk report off` removes the cursor. The message has a button to open the
report privately and omits the topic, phrases and corrections.

[ADR-0023](adr/0023-speaking-journal.md) adds the private `/talk journal`
alias. A validated `programme.last_session.challenge` distinguishes a simplified,
core or stretch task from the help received. Review joins observations by skill,
grammar and challenge across distinct learner-local dates. Only authorised
reviews return those aggregates. The pre-call `lesson_brief` projects the
eligible task, warm-up and feedback cues. MCP adds the effective write mode
and private notice setting after grant and OAuth checks. The live write can
omit the end timestamp, in which case the first write fixes it for retries.
An explicit finish starts this work. The bot receives no hang-up event.

### Plan selection and evidence

Dot owns the full course outline, voice conversation and analysis. The
optional `programme` in `talk_reports.payload` is a rolling three-session
snapshot. It holds a role, goal codes, a learner-provided starting level
or unknown, optional grammar and vocabulary levels, a target level and an
optional outcome from the last session. Each next step specifies a scenario,
speaking skill and grammar point. A planning request by itself stays in Dot.

On the learner's explicit request an operator can use `set_programme` to
store a starting plan without `last_session` in
`User.preferences_json["talk_programme"]`. No practice report is created.
`/talk plan` and `get_practice_context` prefer the owner's latest eligible
recorded snapshot over the starting plan. Drafts and reports without a
programme leave the previous plan in place.

Confirming `/talk plan clear` removes the starting plan and records the
same two boundaries as setup. A later plan must come from a report with
`id > after_report_id` and `ended_at >= set_at`. History is preserved.
No extra model call or new MCP permission is needed. The Study roadmap,
profile level and assessments stay unchanged.

Both paths use `talk_service.py` and the limits in `talk_schema.py`. Migration
`0005_epic31` adds five tables isolated from assessed practice. `TalkProfile`
holds the revision and `TalkConnection` the grant. A connected reference binds
the learner, connection and revision for 24 hours. An owner-scoped transaction
stores the `TalkReport`, receipt and `TalkObservation` rows and advances the
revision. An authorised retry of the same delivery returns the existing receipt.

Manual and review-first reports await acceptance. Auto-log records a report
directly. Only learner-verified observations count toward `TalkPattern`.
Three distinct matching reports in 14 days create a low-confidence candidate.
Only the learner can promote it. `talk_memory.py` schedules confirmed targets
after 1, 3 and 7 local days as unaided use succeeds in fresh contexts.
`talk_context.py` selects up to three prior phrases and two foci without
consuming a review. Reports cannot advance Study, SRS or mastery. Adding a
chunk to vocabulary takes a separate action
([ADR-0018](adr/0018-private-conversation-memory.md)).

## 3. AI provider — OpenAI two-tier plus an OpenAI-compatible gateway

**Decision:** [ADR-0003](adr/0003-ai-model-tiering-and-cost.md).
**Roadmap update:** [ADR-0007](adr/0007-deepseek-llm-gateway.md).
**Multi-provider:** [ADR-0010](adr/0010-multi-provider-llm-gateway.md).

`AI_PROVIDER` selects one of:

| Value | Provider | Env prefix | Notes |
|---|---|---|---|
| `stub` | none | — | Local rules. Default when `AI_PROVIDER` is unset. |
| `openai` | OpenAI | `OPENAI_` | Original MVP path, two-tier (below). |
| `deepseek` | DeepSeek | `DEEPSEEK_` | Learning-engine gateway from EPIC-18. |
| `qwen` | Qwen (DashScope) | `QWEN_` | Added in EPIC-25. Ignores `reasoning_effort`. |

`deepseek` and `qwen` share one gateway: it speaks the OpenAI-compatible chat
protocol against a configurable `base_url`, and `llm/router.provider_config`
picks the endpoint, models, and usage-log attribution.

| Tier | Model | Tasks |
|---|---|---|
| Light | `gpt-4o-mini` | Cloze checking, exact-match translation, mistake-type classification. |
| Heavy | `gpt-4o` | Material extraction, grammar feedback, "more natural" rewrites, weekly report, mistake-pattern detection. |

- SDK: `openai>=1.40.0`.
- The [OpenAI provider](../src/fluentloop/ai/provider.py) requests
  `json_object` and validates results locally with
  [Pydantic models](../src/fluentloop/ai/schemas.py).
- Abstraction: `src/fluentloop/ai/provider.py` exposes `light_call()`
  and `heavy_call()`, both returning Pydantic-validated results. Tier
  choice is per *task type*, not per call site.
- The bot tracks per-call model usage in `data/usage_log.jsonl`. This log
  covers the bot's provider calls and excludes conversations in Dot.
- Privacy: lesson notes, mistakes, and answers go to the configured AI
  provider. See
  [`../SECURITY.md`](../SECURITY.md) for the disclosure and the
  P1-tracked optional redaction list.

For EPIC-18 onward, DeepSeek is available through `src/fluentloop/llm/` using
the OpenAI-compatible API. Runtime can select it with `AI_PROVIDER=deepseek`
and the `DEEPSEEK_*` env variables. Business modules must call the gateway or
`AIProvider` abstraction rather than constructing provider clients directly.
The router uses task-aware profiles: Pro for teacher planning and substantial
lesson extraction, Flash for high-frequency answer checks and concise exercise
generation.

Current learning-engine runtime behavior:

- Material extraction and lesson planning try the planner/extractor profile
  first, then the fast profile, then deterministic fallback.
- Answer checking defaults to the fast profile and stores layered teacher
  feedback for compact and detailed rendering.
- The DeepSeek client's hidden SDK retries are disabled; FluentLoop owns the
  bounded timeout/retry/fallback policy so Telegram flows do not hang.
- The upload prompt is compact and requests a lesson overview, knowledge areas,
  and a 20-30 item candidate pool for substantial lesson notes.

## 4. Pre-generation pipeline

**Decision:** [ADR-0004](adr/0004-exercise-pre-generation-strategy.md).

- APScheduler `cron` trigger fires `compose_tomorrow_session` at 03:00
  local user TZ.
- Output cached in `practice_session_cached` keyed by
  `(user_id, target_date_local)`.
- `/today` and the daily reminder serve from cache → instant start.
- Answer checking is real-time (not cacheable).
- On-demand fallback if the cache is missing or stale; user sees
  "preparing exercises…".
- Tunable via env: `PRE_GEN_HOUR=3`, `PRE_GEN_MINUTE=0`.
- Current Learning Engine sessions are keyed by the user's local date
  (`User.timezone`). If an in-progress legacy/stale session conflicts with a
  newly approved active LessonPlan, the stale session is marked `superseded`
  and `/today` starts the current lesson-plan session.

## 5. Scheduler — APScheduler in-process

- `apscheduler==3.10.4` (matches `openclaw_firststeps`).
- With a Telegram client, [APScheduler](../src/fluentloop/scheduler.py)
  registers seven jobs in the bot process.
  1. **Daily reminder** — uses `settings.reminder_time_default` in the
     scheduler timezone.
  2. **Overnight pre-gen** — see §4.
  3. **Daily SQLite backup** — snapshot
     `data/fluentloop.sqlite` to `data/backups/db-YYYY-MM-DD.sqlite`,
     keep 14 days.
  4. **Weekly summary** — Sunday digest (EPIC-13).
  5. **`vocab_loop_tick`** — fires every minute and delivers any daily-loop
     slot that is due in the learner's own timezone (EPIC-25).
  6. **Adaptive question bank** — runs hourly at minute 17 with an opt-in
     daily budget.
  7. **`talk_report_tick`** — checks every minute for new connected
     reports for opted-in learners in either profile mode (ADR-0020).
- Async jobs are registered as coroutine functions with `args=[...]`. They must never
  be wrapped in `lambda: asyncio.create_task(...)`: that drops the task
  reference, swallows exceptions, and makes `misfire_grace_time` and
  `max_instances` measure the wrapper rather than the work.
- **Per-user timing** ([ADR-0012](adr/0012-per-user-slot-dispatcher.md))
  uses `vocab_loop_tick` to resolve local time from `User.timezone`. A slot
  stays deliverable for 90 minutes, and a `vocab_deliveries` row is claimed
  before sending — its unique constraint on
  `(user_id, local_date, slot, seq)` is what makes the tick idempotent across
  restarts, overlapping ticks, and the repeated hour at the end of DST.
- Date arithmetic for a user is always local, never UTC, so it agrees with
  `PracticeSession.target_date_local`.
- Misfire grace handles container restarts.
- Simple profiles are excluded before pre-generation, reminder, vocabulary
  delivery claims, and weekly summaries. The global backup job still runs.

## 6. Prompt structure

- Legacy AI prompts live as constants in `src/fluentloop/prompts/*.py`; the
  learning-engine gateway prompts live in `src/fluentloop/llm/prompts.py`.
  Prompts list expected fields plainly; schemas validate responses in code and
  are never pasted into the model's user prompt.
- Output schemas live in `src/fluentloop/ai/schemas.py` and
  `src/fluentloop/llm/schemas.py` (Pydantic). Mismatched output goes through
  bounded retry/fallback rather than crashing the Telegram flow.
- Prompt versions are tagged in code (`EXTRACT_PROMPT_VERSION = "v1"`)
  and logged with each call so model upgrades or prompt tweaks are
  traceable in the cost log.

## 7. Secrets management

- Plain `.env` file on the VPS, mounted into the container via
  `env_file: .env` in `docker-compose.yml`. No vault for MVP.
- Pre-commit: scan staged diff for token-shaped strings. See
  [`../SECURITY.md`](../SECURITY.md).
- Real values never appear in logs (mask token-shaped strings in the
  formatter).

## 8. Backups

- APScheduler copies the main file to `data/backups/db-YYYY-MM-DD.sqlite`
  and prunes old copies (`BACKUP_RETENTION_DAYS` defaults to 14). This copy
  can omit committed WAL writes. Use `scripts/backup_sqlite.py` for a verified
  snapshot before migration. Follow the [restore rules](../SECURITY.md#recovery-boundaries)
  before reopening the database.
- Off-VPS backup (B2 / restic / rsync to a second host) is a P1
  enhancement, not MVP. Captured in `docs/runbooks/backup-offsite.md`
  when that runbook is written.

## 9. Logging & observability

- [Bot logging](../src/fluentloop/logging.py) defaults to `INFO` on the
  standard error stream. Docker handles collection.
- Mask any string matching the bot-token / OpenAI-key shape.
- Optional `/health` HTTP endpoint inside the container (not exposed
  publicly) for VPS-side monitoring — defer to a deployment epic.
- The [Compose health check](../docker-compose.yml) checks the mounted
  data directory. Verify the [tunnel, OAuth and a scoped journal read](runbooks/talk-mcp.md)
  independently. The MCP process disables Uvicorn access logs. Keep request
  bodies, journal excerpts, pairing codes and credentials out of diagnostics.
- AI feedback disputes (EPIC-10): user thumbs-down writes to
  `feedback_disputes/YYYY-MM-DD.jsonl` for later audit.
- Telegram callback acknowledgements can expire during slower live operations
  such as approving a large candidate pool. Callback-answer failures should be
  logged and ignored after the DB work has succeeded; they must not roll back
  extraction approval or practice progress.

## 10. Deployment

- The default deployment builds the bot from `python:3.11-slim`.
  The connected pilot runs the bridge and tunnel client separately.
  Follow the [private deployment runbook](runbooks/talk-mcp.md) for
  coordinated migrations, bridge upgrades and credential rotation.
- `docker-compose.yml` mounts `./data:/app/data` (DB, sessions,
  backups, dispute logs).
- For a dedicated bot-only directory, `scripts/deploy.sh` syncs code and `.env`, builds the Docker image,
  runs `alembic upgrade head`, starts the container and tails logs. Its
  `rsync --delete` can remove unmanaged files from the target directory.
  The script does not deploy or update Memory and the tunnel.
- `scripts/smoke_telegram.py` confirms the bot token is reachable and sends a
  Telegram smoke message after deploy.
- `scripts/telegram_workspace_maintenance.py --update-pinned-help` updates
  the default menu and checks the owner’s private command list. An existing
  chat-specific list takes precedence over the default. Keep its other entries
  and insert `/task`, `/talk` and `/lessons` together. A DM with no override
  continues to inherit the default. No language-specific overrides are created.
  The script also edits a matching pinned guide from this bot in the configured
  Help topic. If the latest pin does not match, it leaves the forum untouched.
  See the [operator checks](runbooks/talk-mcp.md#telegram-command-menu-and-help).

## 11. Web UI — deferred

EPIC-15 is `Status: Deferred — re-evaluate after 4–6 weeks of real bot
usage`. Adding auth + hosting + framework + CSP early creates a second
project inside the first. In-Telegram editing via inline keyboards
covers ~90% of management needs.

## Bot container health

The [Compose health check](../docker-compose.yml) runs every 60 seconds
and checks that `/app/data` exists. It does not test a database query,
Telegram delivery or the optional bridge. Telethon receives updates over
a persistent outbound MTProto connection. Check the bridge and tunnel
[separately](runbooks/talk-mcp.md#7-operate-a-private-deployment).

## Data model overview

PRD §24 is the product-level source of truth. Key runtime entities:

- `User` — one row per admitted Telegram user/profile. `preferences_json`
  also stores `learning.mode` (`simple` or `advanced`, default `advanced`) while
  preserving the vocabulary namespace. It
  carries the EPIC-25 daily-loop settings (slot times, pause flag, words per
  day, chosen topics/kinds/fun sets, starter size, onboarding stamp) as one
  JSON blob rather than eight columns.
- `SourceMaterial` + `ExtractedCandidate` — upload-and-approve pipeline.
- `MaterialChunk` — bounded local chunks for keyword context search over
  uploaded materials.
- `LearningItem` — words, expressions, grammar rules, mistake patterns.
  EPIC-25 adds `priority` (10 for words the learner typed in themselves, 0 for
  seeded content) and a fourth `status` value, `graduated`, for items that have
  been mastered. Every existing query already filters on `status == "active"`,
  so graduated items leave the rotation without any query change.
- `vocab_deliveries` — one row per delivered daily-loop unit (EPIC-25). Serves
  both slot idempotency and the `poll_id → item` lookup for quiz votes.
- `GrammarConcept` — graph (parent/child) for grammar topics.
- `MistakeEvent` + `MistakePattern` — mistake-as-training loop.
- `ReviewState` — spaced-repetition bookkeeping per learning item.
- `PracticeSession` + `PracticeAttempt` — what happened during practice.
  Practice sessions use `target_date_local` and may be `superseded` when a
  newer active lesson plan replaces an older in-progress daily session.
- `practice_session_cached` — overnight pre-gen output (ADR-0004).
- `LessonPlan` + `LessonStep` + `LessonPlanItem` — reusable staged lesson
  plans linked to source materials and existing learning items. EPIC-23 adds
  `is_template` / `template_of` on lesson plans, source materials, and learning
  items so shared seed lessons can be cloned into per-user progress.
- `EvaluationRun` + `LearningMetricSnapshot` — EPIC-24 learning-outcome data:
  monthly baselines, held-out item sets, Article Lab probes, and 30-day metric
  snapshots for `/outcomes` and Coach Journal context.
- `usage_log` — per-AI-call token counts (cost telemetry).

## TODOs

- [ ] Add a redact-list mechanism for sending lesson notes to the configured
      AI provider (P1 — see [`../SECURITY.md`](../SECURITY.md)).
- [ ] Off-VPS backup strategy (P1).
- [ ] Write a dedicated ADR if/when we add a redact-list mechanism; privacy
      policy and provider behavior make this architectural, not just prompt
      tuning.
