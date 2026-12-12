# ADR-0018 — Private conversation reports and mistake evidence

**Status:** Accepted for local implementation

**Date:** 2026-12-12

## Context

[PRD §17](../../PRD.md#17-mistake-based-training) and
[EPIC-31](../features/EPIC-31-conversation-tutor.md) need a useful next
conversation even after a single correction. An assistant can mishear speech
or paraphrase its own example. [EPIC-11](../features/EPIC-11-mistake-events-and-patterns.md)
requires three similar events within 14 days for a candidate and learner
confirmation for high confidence.

## Decision

Store private reports separately from assessed attempts. Apply the EPIC-11
rules to dedicated conversation tables. Keep the profile, plan
and reviewed content as inputs. Use the existing database and transactions.

| Record | Minimum contract |
|---|---|
| Conversation report | Owner, session reference, source, end instant, learner-local date, state, neutral topic, success, next goal, receipt and version. Unique owner and session reference. |
| Observation | Report and owner, source turn, type, narrow rule or sense key, short example, proposed alternative, author, help, result and review status. Keep accepted chunks and suggested stress apart from claims about sound. |
| Conversation event | A verified observation is the event. Its identity survives a dispute. |
| Conversation pattern | Use a stable, non-null grouping key. At most one row per owner, error type and key, including archived rows. |

- Keep existing events and patterns untouched. Physical separation protects
  existing readers, including readers that quote examples in generated lessons.
  Enforce ownership and uniqueness inside the conversation tables.
- Auto-log stores `recorded` external reports. Review-first and manual import
  start `pending` and stay out of context until accepted. Corrections enter
  as `reported`. An unverified report may supply a neutral practice phrase.
  Never assert that the learner made its alleged error. Unclear audio,
  style alternatives, translation requests, copied answers and shadowing
  repetitions are ineligible. A disputed observation is immediately excluded.
- Let the learner verify examples individually or together on a review card.
  Three matching reports can invite inspection in the private history.
  Only verified, distinct occurrences count. Deduplicate per source turn and
  rule, conservatively count at most one per report and rule without reliable
  turn identity. Count by original occurrence time, including late verification.
- Group by owner, scope, type and approved concept, item sense or reviewed rule
  (e.g. `costs.increase`). Never cluster unknown keys or null links by type
  alone. The server validates keys. Three qualifying events in a rolling
  14-day window create a single `low` candidate. Only learner Focus sets
  `high`. Ignoring archives it and suppresses future prompts for that key.
- Recheck ownership and revision on every action. On correction, dispute or
  erasure, retract the exact linked event, rebuild examples, counts, pending
  review and context, and invalidate cached briefs. Remove unsupported
  candidates. Suspend a focus if retraction invalidates its original basis.
  Ordinary passage of time does not revoke a learner decision. Preserve
  an ignore preference unless explicitly cleared.

## Selecting practice

- Use the learner's timezone and `vocab_loop.local_date` for calendar decisions.
  Start from the most recent eligible session. Return up to three prior chunks,
  requested ones first, plus up to two eligible foci, oldest due first. Resolve
  ties by stable ID. Respect pauses, disputes, holdouts, quarantine and deleted
  material. A verified isolated correction can anchor one next-day warm-up.
- For an active confirmed focus, try the next local day, then after 3 and 7
  local days following successful unaided uses in fresh contexts. After the last
  success rest automatic prompts until recurrence. A hint or new error returns
  it to the next day. These intervals are pilot settings only. Skip, duplicate,
  model repetition, unknown results and mere context reads earn no success.
  Filter already practised targets for the local day unless requested again.
- Dot chooses the actual task. Record only what the report says was attempted.
  Separate assisted application, verbatim echo, unaided use and a correct
  alternative expressing the meaning. The last can satisfy a meaning goal
  without proving recall of a specific chunk. All remain external observations.

## Consequences and implementation checks

The alternative of running every report through `feedback.apply_feedback`
would change SRS. The current `mistakes.ingest_mistake_event` fallback can
combine unrelated unlinked answers. Use an isolated grouping path instead.
Never match a dispute by answer text. Audit all readers before activation,
including `learning_engine._active_patterns`, `practice`, `stats`, `outcomes`,
grammar counts, dispute handlers, pattern callbacks and generated exercises.
Default existing readers to `practice`. Only private, owner-checked views may
opt into conversation records. Never copy their examples into public or shared
content. An enabled context may include a learner's active high-confidence
practice focus as a sanitised target, without exposing original answers.

No automatic LearningItem, PracticeAttempt, roadmap report, new reminder,
Study allocation, SRS change or advancement under ADR-0013 through ADR-0017.
Separate explicit vocabulary approval uses the existing per-user add flow.
