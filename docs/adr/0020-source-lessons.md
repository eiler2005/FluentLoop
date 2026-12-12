# ADR-0020 · Source lessons and private report delivery

**Accepted · 2026-12-12** · [EPIC-31](../features/EPIC-31-conversation-tutor.md) · [Bridge](0019-dot-tutor-bridge.md)

## Context

A learner may bring a clip, transcript or topic. The same situation should
support a live interview and a later text lesson. Saving practice and approving
active items require separate decisions. The MCP process has no Telegram
credentials and the bot already owns private delivery.

## Decision

- Keep preparation in Dot. Treat source text as untrusted material. Ask for
  an excerpt if a link is inaccessible, or offer topic practice. Use the
  five existing tools. Keep the recording and transcript out of the bridge.
- Ship one versioned example with a link, bounded paraphrase and original
  practice. Telegram previews it and supplies a prompt. Only explicit
  approval adds it to personal lessons and spaced practice. Other topics
  can use a separate handoff to material review. No media downloader,
  source store, public upload, new provider or automatic change to Study.
- The private report shortcut opens the latest visible report. A draft
  stays pending. Notifications use a per-user high-water mark in
  `preferences_json.talk_report_after_id`. Enable from the current highest
  report ID. Erased reports keep tombstones. Only newly received connected
  reports qualify. A bot job claims a notice before sending it to the
  learner's own private chat. A generic message links to the authorised
  report. Never send text to a workspace or put examples in a notification.
  Opting out clears the cursor. This is a requested receipt in either profile
  mode, independent of automatic learning jobs and reminders.

## Consequences

At most one delivery attempt per report. A failure after claim can lose a
notice. The report remains available in `/talk report` and `/talk memory`.
Delivery cannot establish whether a phone client can run tools at hang-up.
The transcript stays with the learner and Dot. A Telegram topic or a later
manual upload follows the normal Telegram and material privacy boundaries.
