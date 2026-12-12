# ADR-0021 · Read in Telegram, practise with Dot

**Accepted · 2026-12-12** · [EPIC-31](../features/EPIC-31-conversation-tutor.md)
· [Source lessons](0020-source-lessons.md)

## Context

A learner needs to study the language before calling. A lesson preview and
a prompt alone do not let the learner compare an answer with a worked example.
The [private bridge](0019-dot-tutor-bridge.md) must keep private lesson notes
and reserved assessment material out of external context.

## Decision

- The private `/talk lessons` catalogue offers editorial reading cards and
  personal lessons. Only an eligible, active, owned plan may expose its
  approved items. Never reveal adaptive tasks or held-out material. The
  existing `/lessons` and lesson detail views link to the private reader.
- Keep rehearsal stateless. A callback identifies a question and a view.
  Showing a hint, solution or another question cannot interrupt an exercise,
  add items, log a call or change assessed progress. Use the existing explicit
  approval and written lesson path for the full pack.
- Only a deliberate selection of a public pack can add `prepared_lesson`
  to the existing authorised context. Store a versioned key, grant guard,
  time bound and report cursor under a private preference. Resolve fields
  from the public catalogue on each read. Sharing stops on cancellation,
  a different grant, 24 hours or the next connected report including a draft.
  Never consume a selection on a read or invalidate the current call reference.
- A generic personal lesson stays in the bot. Let the learner review and
  copy chosen expressions into Dot. Do not copy raw uploads, learner answers,
  private titles, source tags, mistake records or model answers into MCP.

## Consequences

The selection is a hint for Dot when the learner asks to practise. Explicit
instructions, including no sharing, take priority. There is no new OAuth
scope or write tool. The current context can omit the optional field and a
manual prompt works independently. Clearing the selection cannot erase an
already retrieved brief from the assistant's chat.
