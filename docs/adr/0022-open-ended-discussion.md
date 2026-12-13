# ADR-0022 · One practice report for an open-ended conversation

**Accepted · 2026-12-13** · [EPIC-31](../features/EPIC-31-conversation-tutor.md) · [Bridge](0019-dot-tutor-bridge.md)

## Context

A learner may start a discussion without a prepared lesson, change subjects
and speak for an hour. Dot needs a manageable set of expressions and a
grammar goal for the next part of the call. Splitting the call into reports
would inflate practice counts, refresh the journal revision and consume a
prepared selection while the learner is still talking.

## Decision

- Keep the lesson and its rolling plan in Dot. With permission, read the
  context once. The existing `minutes` input (5–15, default 10) sizes the
  initial activity. Dot adapts subsequent 10–15 minute plans locally as
  the learner responds. There is no lesson timer or per-turn service call.
- Let an explicit discussion request override the suggested topic and any
  reading selection for the current conversation. Preserve the learner's
  goals and supplied levels. The skill and copyable prompts govern teaching.
- Extend the closed `SessionPlan.scenario` vocabulary with `discussion`.
  It can describe the actual last task and future tasks. Keep `everyday`
  for everyday situations. Use the existing neutral report topic for the
  subject. Keep in-call notes and the phrase reserve out of the bridge.
- On explicit wrap-up after practice, use one report and the original
  reference. Select up to seven attested chunks across the whole lesson,
  preserving help, speaker and outcome. Include up to three exact revisits,
  one self-contained next goal and the eligible three-session programme.
  Apply the [existing evidence and review rules](0018-private-conversation-memory.md).

## Consequences

The database and report digest format are unchanged. Existing reports still
validate. Update Telegram and the bridge together before using `discussion`
in stored plans. An older reader can reject the new enum value. When a
connected tool lacks it, the tutor uses a compatible plan or omits the
optional plan while retaining practice details. Use a reader that understands
both versions when rolling back. The normal reference expiry, revocation,
receipt checks and manual fallback still apply. A client interruption is
insufficient evidence that the lesson finished or a report was saved.
