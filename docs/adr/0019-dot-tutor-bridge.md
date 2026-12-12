# ADR-0019 — Dot orchestrates lessons through a private FluentLoop plugin

**Status:** Accepted for local implementation

**Date:** 2026-12-12

## Context

The learner wants the same assistant to prepare, conduct and follow up on a
voice call. [EPIC-31](../features/EPIC-31-conversation-tutor.md) needs limited
context and a reliable handoff. FluentLoop currently has no public web endpoint.
Plugin availability inside a mobile Dot call must be verified separately.

## Decision

Use an optional private MCP plugin. Dot owns the conversation, voice, topic
selection, examples, written recap and optional scheduled work. FluentLoop owns
authorisation, scoped records, eligibility, export and deletion. One read before
the lesson and one write after the learner requests the recap suffice. Require
no per-turn network access to FluentLoop and no call-end webhook. See the
[tool contract and device checks](../conversation-tutor/integration.md).

- Start with a synthetic profile. Prefer a private
  [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
  for a compatible pilot. This needs a tunnel client and workspace permissions.
  Keep MCP private inside the trusted network. Review any extra process,
  OAuth endpoints and operational change before production. A public HTTPS
  service would change the current threat model and needs separate approval.
- A tunnel provides transport. Use [OAuth 2.1 for MCP](https://developers.openai.com/plugins/build/auth)
  with resource-bound tokens, issuer, audience, expiry and scope validation on
  every request. Verify the authorisation flow is reachable independently of
  the MCP transport. Fail closed if authenticated account binding is unavailable.
  Allow up to five seconds of clock skew for issued-at and not-before checks.
  Enforce expiration against the current clock without any grace period.
- With `FLUENTLOOP_TALK_TUNNEL=true`, advertise the fixed loopback endpoint
  `http://127.0.0.1:8767/mcp` and its local metadata URL for discovery.
  [OpenAI's tunnel client](https://github.com/openai/tunnel-client/blob/master/docs/architecture.md#oauth-protected-mcp)
  can rewrite the challenge and resource. When the client displays loopback,
  set an explicit HTTPS resource in the connector and at the issuer. Pin this
  same resource in `FLUENTLOOP_TALK_RESOURCE` for both JWT audience
  validation and the MCP bearer middleware. Never derive it from request headers.
  Direct mode remains the default and advertises the pinned HTTPS resource.
- Bind the authenticated subject to one admitted profile through a short-lived,
  one-use pairing challenge confirmed in that learner's Telegram DM. Show the
  connection and requested permissions. Never accept a model-supplied identity.
  Resolve user and current admission on every call. Revocation invalidates
  grants, cached briefs and outstanding references immediately.
- Separate `context:read`, `report:write` and optional `review:read`. Receipt
  checks are scoped to that connection's writes. Default disconnected. Offer
  read-only, review-first and expressly enabled auto-log. No plugin actions to
  promote, delete, publish, message others, change settings or add active items.
- Use a short-lived opaque reference bound to connection, owner and memory
  revision. Validate a bounded report. Commit its digest, receipt, observations
  and revision atomically. An authorised retry of the same reference and digest
  returns the stored receipt. Reject conflicting writes. Keep revocation and
  erasure checks ahead of any replay. Expiry is never permission to reimport.
- Allow an optional `programme` in the existing report payload. Dot plans
  three sessions and may record the previous task's outcome. Use a closed
  vocabulary for the broad role, goals, supplied starting level, its source,
  optional grammar and vocabulary levels, target level, tasks and outcome.
  Use `unknown` for an undisclosed starting level. Skip placement and never
  infer a level from task outcomes.
  This adds no table, scope or tool.
  Include the programme in replay checks only when present, preserving old
  report digests. A report without a programme leaves the last plan available.
  The context read revalidates the latest snapshot on this user's recorded,
  context-eligible report up to the request time. Pending, disputed and erased
  reports cannot contribute. Removing one snapshot can reveal an earlier
  eligible plan still in the learner's journal. Apply the existing approval,
  revision and erasure rules. Keep this external evidence separate from Study
  and assessed levels.
- Allow an explicitly requested starting plan in the private
  `User.preferences_json["talk_programme"]` namespace. Reuse the closed
  programme schema without a previous outcome. Save the UTC change time and
  the learner's highest report ID atomically with a conversation revision
  bump. Only reports created after that ID and ending at or after the change
  may supersede this plan. A confirmed reset keeps just those two bounds.
  This prevents earlier drafts and backdated imports restoring old goals.
  Never mutate a historical report or a receipt to set a plan. Expose only
  the selected programme to the private context. No new MCP write permission,
  shared content, export field or schema migration is required.
- Return only selected language targets, neutral topics and the optional
  speaking programme. Exclude private Study roadmap settings and notes, raw
  answers, identifiers, full transcripts,
  credentials, assessed questions and audio. Never log content or tokens.
  Rate-limit reads and writes. Treat every returned text field as untrusted data.
  Define disclosure, backup expiry, deletion after restore and incident handling
  in [SECURITY.md](../../SECURITY.md) before enabling real data.

## Consequences

Keep text import/export as a fallback through the same validated service.
No access to a learner's computer, Telegram account session or production
database is granted to Dot. Plugin results may outlive access in Dot's own
[memory](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot).
Explain this before sharing. An offline conversation has no automatic sync.
On disconnect, users can separately stop scheduled Dot tasks and manage its
history. Local erasure cannot revoke external copies.

A dedicated real-time audio client would duplicate the requested assistant
experience and introduce microphone, audio processing and hosting work.
Reconsider only if the device pilot fails. The MVP stays text-only.
