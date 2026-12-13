# EPIC-31 — Dot-led conversation practice with private mistake memory

**Status:** In progress — 2026-12-13

**PRD references:** [§6 P1](../../PRD.md#6-mvp-scope), [§17](../../PRD.md#17-mistake-based-training)

**Depends on:** EPIC-02, EPIC-04/05, EPIC-11. Preserve EPIC-24 and EPIC-26–30 boundaries.

**Decisions:** [ADR-0018](../adr/0018-private-conversation-memory.md) · [ADR-0019](../adr/0019-dot-tutor-bridge.md)

## Goal

Start an English call with the learner's own Dot. Let it prepare and lead
a personalised conversation, practise earlier corrections, leave a written recap
and return a compact report to FluentLoop. The next session must work from
saved evidence even if the voice assistant has forgotten the previous call.

[Design and annotated video](../conversation-tutor/README.md) ·
[Teacher instructions](../conversation-tutor/dot-teacher.md) ·
[Integration and pilot](../conversation-tutor/integration.md)

## Free discussion and shared teaching rules

**Implemented in Tutor 0.6.0 · device pilot pending.**
[Lesson guide and sample dialogue (RU)](../conversation-tutor/free-discussion.md)
cover PRD §6 P1.22 and §17. [ADR-0022](../adr/0022-open-ended-discussion.md)
defines one report per conversation and the `discussion` scenario.

- Route a live request in English practice straight to discussion. Preserve
  explicit preparation, selected lessons, role-play and ordinary chat.
- Keep lesson duration open. Use the existing 5–15 minute preference to
  size the first activity. Dot replans locally for the next 10–15 minutes
  as the discussion develops. Try 45- and 60-minute calls, a turn-ending
  “Done”, a change of subject and a short call. Expect one context read
  with permission and one eligible report only on explicit wrap-up.
- Keep five to seven expressions in reserve for each rolling plan. Choose
  two or three to elicit and revisit, with one grammar contrast. Apply the
  shared feedback rules in the tutor skill, standalone teacher and
  Telegram prompt. Check the English → requested Russian explanation →
  English transition and return to the same conversation after a retry.
- In the pilot, verify that Dot answers a counterquestion, develops its own
  argument and elicits later use of a phrase without supplying it. Compare
  an independent answer with a hinted one and a correct paraphrase.
- Validate a representative report through the existing private bridge and
  check the next local day's suggestions. Verify voice behaviour separately
  from report validation. See [ADR-0020](../adr/0020-source-lessons.md).

## Lesson journal and opening instructions

[ADR-0023](../adr/0023-speaking-journal.md) defines the optional challenge
field, comparisons across local days and the scope of the teacher briefing.
Test a first lesson, an unlabelled legacy entry, an assisted attempt followed
by independent use on a later day, a harder task, a draft and a dispute.
Verify that neither a different learner's entries nor review-only history
are exposed by a context read. Confirm pre-upgrade reports replay unchanged.

## Post-call recovery

A request to check a missing result resumes the original call. Show the
delivery status and what to revisit even when notifications are off. Test a
client reconnect before submission, an original receipt returning `missing`,
one authorised submission and a repeat check. A status question alone
does not authorise a write. Retain the same payload on retry. For an expired
or unavailable reference, check history before manual import. A call card
alone supplies no lesson evidence.

In private Telegram, `/talk report` distinguishes a previous day's result
from a new recap using the learner's local day. Keep older results accessible,
including drafts. Show recovery instructions for a missing result and the
current notification setting. Preserve the opt-in rule from [ADR-0020](../adr/0020-source-lessons.md).

## Material and topic lessons

[ADR-0020](../adr/0020-source-lessons.md) covers a private `/talk lesson`
preview, explicit approval for personal text practice, user-supplied topics
and a separate private receipt. Test ownership, duplicate approval, the
absence of writes during preview, opt-in and delivery after retry.

[ADR-0021](../adr/0021-read-before-speaking.md) adds a private reading
catalogue and self-check before the call. Verify explicit selection, grant
isolation, expiry, manual handoff and unchanged journal and written progress
while revealing sample answers.

Expose `/task` as a private shortcut to `/talk lessons`. Verify both the
default and owner-specific command lists, the private route in both learning
modes, `/start`, `/help` and `/howto`. A shared guide can redirect learners to
the bot DM. It must not include private data or a working journal button.

## Implementation and verification

[Teacher behaviour](../conversation-tutor/agent.md) · [Architecture diagrams](../conversation-tutor/architecture.md)

The Telegram path and migration `0005_epic31` were deployed on 2026-12-12.
Checks covered an integrity-verified backup, a trial migration, preservation of
legacy row counts, startup, private history and next-day selection. In a
private Dot chat pilot, reading before pairing was denied. After OAuth,
fingerprint confirmation and a Telegram grant, both the three-session
programme and seven-day practice review were retrieved. The connected
journal received a post-call report. In-call tool use, automatic execution
on hang-up and longitudinal follow-up remain separate checks.

| Surface | Implementation | Offline checks |
|---|---|---|
| [Free discussion](../conversation-tutor/free-discussion.md) | Tutor 0.6.0, Telegram prompts, `SessionPlan.scenario`, MCP report | `tests/test_talk_plugin.py`, `tests/test_talk_connected_journey.py`, `tests/test_talk_lesson.py` |
| [Clip or topic](../conversation-tutor/source-lessons.en.md) | Tutor 0.5.0, `talk_lesson.py`, `ai-habits-v1`, personal lesson exercises | `tests/test_talk_lesson.py`, `tests/test_talk_plugin.py` |
| Reading, rehearsal and selection | `bot/reader.py`, `bot/personal_reader.py`, `talk_preparation.py` | `tests/test_talk_reader*.py`, `tests/test_talk_personal_reader.py`, `tests/test_talk_preparation.py`, `tests/test_lesson_reader_entry.py` |
| Private result and optional notifications | `bot/talk.py`, `scheduler.send_report_notices` | `tests/test_talk_report.py` |
| Personal history | Migration `0005_epic31`, `db/models.py`, `talk_memory.py` | `tests/test_talk_memory.py` |
| Speaking goals and three-session plan | `talk_programme.py`, `Report.programme` and the existing context and report tools | `tests/test_talk_programme.py`, `tests/test_talk_mcp.py` |
| Shared contract and next-day selection | `talk_schema.py`, `talk_import.py`, `talk_context.py`, `talk_service.py` | `tests/test_talk_service.py` |
| Both Telegram profile modes | `bot/app.py`, `bot/talk.py` and [teacher text](../../src/fluentloop/prompts/talk_teacher.txt) | `tests/test_talk_telegram.py` |
| Private MCP server | `talk_auth.py` and `talk_mcp.py` with the optional `talk` extra | `tests/test_talk_mcp.py` |
| Connected journey | Telegram pairing, authenticated tools, automatic and reviewed reports, next local day | `tests/test_talk_connected_journey.py` |

Run `uv run --extra dev pytest -q tests/test_talk*.py`. These checks cover
the local application boundary. [Device pilot](../runbooks/talk-mcp.md)
and seven-day follow-up remain open. Record separate results for plugin
availability in chat, in-call access, post-call continuation and background
tasks. Use the manual exchange wherever the device lacks support.

## Delivery order

1. **Capability pilot.** Test the instructions with a fictional situation.
   Demonstrate a synthetic context read, call, receipt and retry. Record which
   operations work in Dot chat, Dot call and Live separately. Select the most
   capable verified path. No production data or infrastructure change.
2. **Private memory.** Add scoped storage, per-profile controls, local dates,
   history, example verification, dispute, ignore, erasure and safe context
   selection. Check existing readers before enabling writes.
3. **Telegram controls.** Implement private `/talk` actions and short manual
   brief/import. Test the next-day loop with two isolated profiles and no
   plugin. Provide a private link to recurring patterns from `/mistakes`.
4. **Connected pilot.** After the data-flow review, pair one consenting account. Enable scoped reads first,
   then report delivery and receipt checks. Offer auto-log only by opt-in.
5. **Follow-up.** Let Dot prepare upcoming sessions and weekly reviews with
   learner permission. Run a seven-day pilot before wider availability.

## Acceptance and verification plan

| Case | Expected observation |
|---|---|
| First lesson, no history | One meaningful question or immediate role. No invented previous mistake. |
| Optional intake | Preserve a supplied range such as B1/B2, skip placement and ask only about missing role or goals. A learner may decline. |
| Before the first lesson | An explicitly supplied plan is available immediately to this learner. No invented outcomes, reports, receipts or changes to Study. |
| Clear the current plan | Confirm `/talk plan clear` privately. Existing journal entries stay readable. Older plans, pending reports and backdated imports cannot restore it. |
| Programme | A new client gets the latest eligible snapshot with a speaking skill and grammar target per session. A pending report cannot replace it. A report without a plan leaves it available. |
| Assisted task | The report distinguishes use with a hint from independent use or echo. Dot can repeat the task in another setting. No automatic Study, profile level or mastery changes. |
| Prior lesson with 1, 3 or 7 chunks | About one minute, at most three available chunks, one prompt at a time. Main practice has one focus. |
| Russian insertion, pause, two errors | Wait for completion, answer in English, give a useful chunk, surface at most one correction. No hidden second error. |
| Shadowing and return | One or two sentences, wait, one audible cue if supported, then repeat or resume the same role. Text alone produces no acoustic verdict. |
| Wrap-up during or after the call | English spoken close when applicable. Written recap in the same chat with up to seven attested chunks, translations, stress, corrections and one next goal. |
| Missing result, timeout or interruption | Report status stays unknown until checked. Retrying, concurrent submission and manual duplicate import cannot add evidence twice. |
| Misheard or disputed example | Excluded from selection and counts. Editing or retracting one occurrence invalidates linked examples and cached context. |
| Three distinct verified matches in 14 days | One low candidate. Only learner Focus sets high. Two events, different senses, missing keys, old occurrences and foreign profiles cannot trigger it. |
| Ignore or forget | No resurfacing via selection, prior summary or replay. State the separate limits of external memory and backups. |
| Midnight, travel, restart | Correct local day, original dates retained, no automatic same-day repeat. A fresh client retrieves the previous result. |
| Wrong account, group, stale callback or revoked connection | No personal data read or changed. Reject before calling any model. |
| Both profile modes | Existing captures, quizzes, Study allocation, pending snapshots, SRS, outcomes, written mastery and C1 gate stay unchanged. No new automatic learning sends. |
| Approval | Saving a report creates zero active items. Only the learner's separate approval can add a selected chunk. |
| Pilot review | Count completed calls with receipts, eligible goals revisited, unaided uses out of attempted checks, hinted uses, disputed observations and unknowns. Keep source labels and sample sizes. |

## Integration constraints

- In `bot/app.py` check the actual sender, admission and private chat on every
  entry and callback. Reply via `_here_or_workspace`. Keep `quick_action_for`
  ahead of captures. Never reinterpret navigation, a pending answer or an
  upload as a report. Require a reply to the current import prompt. Reject
  a conflicting capture before `StateStore.set`. After a stale prompt, offer
  a fresh import without sending the text to automatic word capture.
- Use `/talk cancel` for an import. Scope stop and keyboard handling before
  broad cleanup in `handle_stop`. Existing `/pause` and `/resume` retain
  their meaning. No scheduler changes for either profile mode.
- Resolve permitted topic labels locally from the selected material, profile
  and active plan. Never send the Study plan, notes, answer keys or held-out tasks.
  A saved target must pass current eligibility on every read.
- Dot selects the speaking programme and can revise it after actual practice.
  Accept only enumerated role, goals, starting level and source, optional
  grammar and vocabulary levels, target level and three planned sessions.
  Each step pairs a scenario, skill and
  grammar focus. An optional last session adds an outcome. Require normal
  practice details even when a plan is attached. Use the same validation for
  MCP and manual JSON. Plain-text recaps never infer a programme.
- An operator can call `talk_programme.set_programme` for one learner on
  their explicit request. This initial plan omits `last_session`. Keep the
  setting and reset controls outside MCP and public exports. A supplied
  target becomes the conversation context's `level_goal` only.
- Before a real pilot update the privacy disclosure, learner guide, migrations,
  tests and rollback runbook. Disable connection grants and imports on rollback.
  Preserve existing practice data and allow inspection of stored reports.

## Out of scope

Hosting real-time audio, recording calls, automatic pronunciation scoring,
native Telegram calls, a public plugin, reading unrelated apps by default,
a second bot-side tutor model and automatic grading of external conversations.
