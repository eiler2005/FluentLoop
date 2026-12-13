# Testing FluentLoop

This page explains the checks used before deploy, commit, and push.

## Telegram reading and Dot

The [discussion case](../tests/test_talk_connected_journey.py) starts
with a ten-minute plan, advances the test clock an hour and submits seven
phrases and a discussion step. It exercises manual parsing, authenticated
delivery, retry, Telegram display and the next local day's warm-up.
The [device pilot](runbooks/talk-mcp.md#free-discussion-and-version-compatibility)
checks teaching behaviour during a voice call.

The menu tests in `test_telegram_lesson_menu.py` and `test_talk_help.py`
exercise the actual command router, both learning modes, compact overrides,
inherited defaults and repeat updates. The pinned guide tests reject an
unrelated author, title or forum topic and verify an idempotent edit.

Run `uv run --extra dev pytest -q tests/test_talk*.py tests/test_lesson_reader_entry.py`.
The tests follow actual Telegram callbacks from the catalogue through a
question, hint, answer, retry and handoff. They check all three packs,
message size, private routing, personal search, resumable writing and
reserved assessment material. The service tests pair fake profiles, read
the prepared brief twice, rotate grants, cancel or expire a selection
and submit a draft or final receipt. An open call must keep its reference.
See the [deployment checks](runbooks/talk-mcp.md#reading-before-a-call)
for the separate device test.

## Standard gate

```bash
uv run --extra dev pytest -q
uv run --extra dev ruff check src tests scripts
uv run python -m fluentloop --check
uv run python scripts/secret_scan.py
git diff --check
```

For the local conversation suite run `uv run --extra dev pytest -q tests/test_talk*.py`.
The `dev` extra includes the optional MCP dependencies. Tests use synthetic
learners, temporary SQLite databases, simulated Telegram events and an
in-process MCP client with ephemeral signing keys. No live accounts are needed.

## What the tests cover

- Simple stream: pending-question recovery, atomic duplicate/stale/foreign
  answer rejection, stop/restart, category mixing, cooldowns, small banks,
  explicit familiar practice, and optional writing.
- Broad roadmap: strict catalogue references, portable-plan types and limits,
  general/work retention, user isolation, safe import/export, command routing,
  HTML escaping, generated-view freshness and unchanged assessed progress.
- Roadmap Study: all 48 modules and 144 stages/questions, retained legacy two-part
  allocations and the new three-part allocation,
  selection, focus/order/pauses, pending recovery, language interleaving, cooldowns,
  genuine independent spaced writing, reused/copy rejection, retained C1 gate,
  self-report separation, personal quarantine and owner/duplicate callback checks.
- Lexical Study: bank references and bounds, actual disjoint 30/40/30 selection,
  legacy zero-share compatibility, new/review rotation, contextual provenance,
  focus/pauses/C1, sense-wide success/error spacing, immutable pending recovery,
  foreign/duplicate actions, different spaced recognition variants and genuine
  independent writing, copy/reuse/fallback/familiar exclusion, user quarantine
  and annotated empty-pool fallback. Public bank validation and generated views
  complement synthetic evidence checks; content review remains necessary.
  Writing checks establish independently authored use of a supplied target,
  not spontaneous retrieval without a cue; stage placement is editorial.
- Answer feedback: canonical verdicts and legacy aliases, rejected unknown
  statuses, provider-controlled provenance, and writing prompts that preserve
  the supplied level, general/workplace context and task requirements.
- Reviewed pack: schema/content validation, all 86 records, provenance,
  template publication and personal subscription idempotency, and level retention.
- Simple UI and operations: originating chat/topic replies, keyboard dispatch,
  mode changes, scheduler isolation, and recognition/production metric separation.
- Adaptive UI: per-topic `/progress`, personal `/plan`, CEFR wording, Telegram
  message length, advanced-mode compatibility, owner-scoped issue reports,
  hidden transfer keys in generic previews, and unverified writing status.
- Adaptive engine: distinct spaced evidence, 80% readiness, delayed fresh
  transfer, per-topic repair, global ten-topic C1 gate, cross-user isolation,
  genuine model-evaluated independent writing and duplicate callback handling.
- Advanced curriculum: all 270 records and thirty topic stages, content hashes,
  source provenance, preserved legacy pack and idempotent personal subscriptions.
- Question maintenance: blind independent review, invalid/near-duplicate rejection,
  provider failure, per-local-day concurrent claims, item caps, legacy repair,
  issue quarantine, and exclusion of private uploaded content from model payloads.
- Bot foundation and Telegram workspace: command catalog, help text, forum-topic
  routing, command-menu payloads, admission gate, and state storage.
- Material upload: UTF-8 markdown/text intake, extraction fallback, candidate
  approval, LessonPlan creation, and upload-topic replies.
- Learning engine: daily sessions, explicit lesson starts, 15-20 micro-drills,
  practice modes, skip/show-answer flow, SRS updates, and summaries.
- Feedback: compact teacher feedback, stored detailed explanations, disputes,
  weak-item suggestions, and mistake-pattern behavior.
- `test_talk_memory.py` covers migration round trips, concurrent revisions,
  ownership, verification across distinct reports, 14-day grouping, dispute,
  ignore, erasure and 1/3/7-day local reviews.
- `test_talk_service.py` covers bounded imports, acceptance, private context,
  receipt retries, restart, duplicate rejection and external review counts.
- `test_talk_dot_recap.py` covers the formatted Russian recap and stress spans.
- `test_talk_lesson.py` covers the clip preview, a custom topic, the Dot
  prompt, personal approval, duplicate clicks, ownership, concurrent writes
  and the authored exercises. `test_talk_plugin.py` compares the teaching
  template with the approved seed, including the clip and grammar target.
- `test_talk_report.py` covers the latest report, paginated detail, pending
  reports, subscription boundaries, private delivery, retries and failure.
  Run the [device checks](runbooks/talk-mcp.md#clip-lesson-and-private-notice-check)
  separately from automated tests. No test places a real call.
- `test_talk_programme.py` covers separate starting levels, course selection,
  user isolation, clear boundaries and stable receipts for older reports.
  `test_talk_journey.py` follows a learner from a manual report through
  Telegram review, restart, connected follow-up and erasure.
  `test_talk_plugin.py` validates the teaching package, imports its example
  and checks that the database diagram refers to real columns.
- `test_talk_telegram.py` checks both profile modes, private routing, stale
  replies, capture conflicts, separate vocabulary approval and connection controls.
- `test_talk_mcp.py` exercises OAuth discovery and signature checks, scope
  limits, pairing, replay, revocation, admission and request limits.
  `test_two_submissions_one_lesson_next_morning` sends one invented report
  twice, checks for a single receipt and journal entry, then opens a new
  MCP client the next day to verify the warm-up, help labels and goal.
- `test_talk_connected_journey.py` runs the Telegram command and button
  handlers against the same temporary journal as the authenticated MCP
  client. It covers denial before pairing, verified fingerprints, both
  report modes, replay after midnight, programme changes and unchanged
  assessed progress. Run the full voice suite without a live account with
  `uv run --locked --extra dev pytest -q tests/test_talk_*.py`.
- `test_secret_scan.py` exercises redaction, credential patterns, staged
  content that differs from disk, and private SQLite files.
- Curriculum and library: deterministic B2/B2+ seed idempotency, lesson-browser
  commands, shared template publishing, subscription clones, duplicate subscribe
  reuse, and migration roundtrip checks.
- Learning outcomes: monthly baseline runs, held-out retention, productive
  chunk usage, writing/L1 metrics, mistake extinction, Article Lab probe events,
  outcome snapshots, and template-row isolation.
- Operations: smoke message formatting with build/time/plan notes, safe
  Telegram workspace maintenance helpers and WAL-aware backup verification
  for `scripts/backup_sqlite.py`.

## Live smoke

For an authorised [Dot pilot](runbooks/talk-mcp.md), use a disposable profile
and fictional examples. Check chat, in-call tool access and post-call delivery
separately. Verify one receipt after a retry, next-day recall after a restart
and denial after disconnect. Record [device results](conversation-tutor/integration.md)
separately from local tests. Mobile call support remains unverified.

For the broad plan, open `/roadmap`, set a track and inspect a general and a
work module. Confirm `/plan` still reports adaptive evidence. Use a rollback
transaction for release smoke edits. Open the downloaded HTML on desktop and
mobile widths: change time/share, search, choose stage, reorder/pause, edit notes,
export/import JSON and reject an invalid file without losing current changes.
`uv run python scripts/workplace_plan.py --check-render docs/curriculum` checks
that the committed views match the source and renderer. The unit suite performs
this check too; live browser verification complements it.

For the integrated Study flow, use [roadmap-study.md](runbooks/roadmap-study.md):
verify the saved plan actually selects a module, answer once, reject the duplicate,
inspect writing and external actions, change the plan while a question is pending,
and verify resume. Run server-side handler smoke in a rolled-back transaction;
never retain artificial learner progress or send unsolicited test messages.

For lexical slots follow [lexical-learning.md](runbooks/lexical-learning.md):
validate the real packaged bank and generated view, exercise `/roadmap lexical`,
check all three allocation buckets, inspect bilingual teaching feedback and
optional writing, and confirm sense quarantine and unchanged legacy preferences.
Use rollback transactions and isolated test data for spacing and model checks;
do not create artificial live evidence.

The repeatable browser check uses an isolated headless Chrome profile and no
network calls from the editor. It verifies filtering, stage selection, edits,
pause/resume, persistence, JSON roundtrip, rejected imports, text escaping and
mobile overflow, and saves screenshots in a temporary directory:

```bash
npm install --prefix /tmp/fluentloop-browser playwright
NODE_PATH=/tmp/fluentloop-browser/node_modules node scripts/check_workplace_planner.cjs
```

This optional check requires Chrome; `PLANNER_BROWSER=chromium` selects a
Playwright-installed Chromium instead. It is separate from the Python-only CI.

For the owner simple pilot, follow [simple-learning.md](runbooks/simple-learning.md):
verify `/study`, choices, unknown, stop, resume, per-topic `/progress`,
**Ещё → План**, question issue reporting, and optional writing.
For the adaptive curriculum and bounded maintenance, follow
[adaptive-learning.md](runbooks/adaptive-learning.md). Live profile smoke uses a
rollback transaction; authored model checks use isolated test data and do not
create learner evidence.
For the full mode, run a real Telegram smoke:

1. Run `/help` and `/howto`.
2. Confirm the Help topic has one fresh pinned guide.
3. Run `/library`, `/library risk`, and `/subscribe <template_id>` for one seed
   template.
4. Confirm the subscribed clone appears in `/lessons` and `/lesson <id>`.
5. Run `/topics`, `/lesson random`, and `/today`.
6. Answer at least two prompts.
7. Run `/baseline`, submit one short `/baseline <answer>`, then run
   `/outcomes` and `/outcomes full`.
8. Use `/skip` once and confirm the answer/explanation appears.
9. Check that the smoke message includes build, time, and plan notes.
