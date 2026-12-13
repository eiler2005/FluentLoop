# ADR-0023 · Conversation journal and lesson handoff

**Accepted · 2026-12-13** · [EPIC-31](../features/EPIC-31-conversation-tutor.md) · [Bridge](0019-dot-tutor-bridge.md)

## Context

A call summary may remain in Dot chat without reaching the journal. Learners
also need to know whether a change in support reflects a harder task or a
repeat at the same level. A transcript, a second grade book and a new CEFR
estimate are unnecessary for these questions.

## Decision

- Reuse the private conversation journal and the single report per lesson.
  Add an optional `challenge` to `programme.last_session`. Use `support` for
  a deliberately simplified task, `core` for the current target or `stretch`
  for one added demand. Describe the task actually attempted. Record help
  independently in the outcome. Omit unknown challenge from storage and
  digests so existing reports replay identically. No schema migration.
- Keep the history available as `/talk journal` and `/talk memory`. Show
  dates, task, challenge, outcome and follow-up when available. Label drafts
  and missing data explicitly. Use only recorded, eligible reports for
  comparisons. Compare the latest two distinct local days for the same
  skill, grammar and challenge in the selected window. Skip unknown and
  skipped attempts. Show the observations and sample size without awarding
  mastery. Recalculate on read so a dispute or erasure takes effect.
- Keep aggregates behind the existing review permission. Context reads
  can return a short `lesson_brief` based on the already eligible programme
  and warm-up, plus the effective write mode and notification setting.
  Use controlled values and fixed instructions. Keep user-supplied content
  separate as data. Include a short version in the private manual brief.
- Assign delivery at the explicit finish. With permission, run the write
  immediately or continue the assigned work in the same private conversation
  when tools become available. Verify the receipt before any retry. The
  service has no call-end event or independent access to the conversation.
  Keep [ADR-0020](0020-source-lessons.md) notification semantics and the
  original reference, expiry and permission checks. The user can recover
  a missing result from the actual recap via reviewed private import.
- If the live client cannot timestamp an immediate finish, accept an omitted
  `ended_at` on the connected tool. The first accepted write fixes the time.
  An identical retry with the time still omitted reuses that stored instant.
  Explicit timestamps remain subject to the original bounds. A client with
  no tools at the start can obtain its first reference when explicitly
  finishing the still-open lesson. This cannot replace an existing reference,
  backdate a report or recover a past call with no evidence.

## Consequences

Upgrade both readers before writing the new field. Legacy tools can omit it.
No background polling of personal chats or change to scheduled learning,
Study, vocabulary, confirmed mistakes, admission or connection grants.
