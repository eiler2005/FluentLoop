# How the voice tutor works

[System architecture](../architecture.md) · [Russian edition](architecture.md) · [First call](programme.en.md) ·
[Teaching skill](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md) ·
[Deployment and recovery](../runbooks/talk-mcp.md)

[Software and services](stack.en.md) · [Video and topic template](source-lessons.en.md) · [ADR-0020](../adr/0020-source-lessons.md)

**Dot teaches, FluentLoop keeps the practice record, and the learner controls access.**
Once Dot has a plan, the call can continue through a journal outage. After the call,
check delivery or transfer a short recap in the bot’s private chat.

[![A call with Dot, the private FluentLoop journal and the next warm-up](../assets/fluentloop-dot-lesson.en.png)](../diagrams/dot-lesson.html#en)

## System boundaries

**The Dot harness** coordinates voice, chat and tool calls. Dot chooses a role,
designs exercises, adjusts the conversation and writes the recap.
[FluentLoop Tutor](../../plugins/fluentloop-tutor/plugin.json) supplies the
[English time skill](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md)
and [recap format](../../plugins/fluentloop-tutor/skills/english-time/references/recap.md).
Learners can also copy the instructions from `/talk teacher`. The teaching
package has no credentials or journal access.

**FluentLoop Memory** connects separately via Model Context Protocol (MCP).
The default install runs only the bot, with MCP disabled. The private pilot
uses three processes on one host.

```mermaid
flowchart TB
    U["Learner"] <-->|"Voice and chat"| D["Dot · planning and feedback"]
    U <-->|"Private chat"| B
    S["FluentLoop Tutor"] -.->|"Teaching rules"| D
    D <-->|"OAuth · PKCE"| A["Auth0 · sign-in"]
    subgraph V["FluentLoop host · no public ports"]
        B["Telegram bot · /talk"] <-->|"Verification and history"| DB[("SQLite · shared WAL")]
        T["Tunnel client"] <-->|"Loopback MCP"| M["FluentLoop Memory"]
        M <-->|"Context and reports"| DB
    end
    D <-->|"Via OpenAI tunnel"| T
    classDef primary fill:#e5edcb,stroke:#315d47,color:#243d35
    class D,M,DB primary
```

Two-way arrows show data exchange. The client initiates the connection
outbound and shares the bridge’s network namespace to reach MCP over loopback.
Only the tunnel client needs its runtime key. Only the bot needs Telegram
credentials and its own model keys, such as Qwen. Preparing a warm-up, storing
a report and producing a review require no additional model call in FluentLoop.
The bot and bridge share SQLite and its write-ahead log (WAL). The tunnel
client has no database mount.

## Authorising one learner

1. ChatGPT obtains an OAuth token from Auth0 using PKCE. The
   [MCP bridge](../../src/fluentloop/talk_mcp.py) verifies the signature,
   issuer, audience, token type, timestamps, client and scopes. The account
   lookup uses a hash of `iss`, `client_id` and `sub`. Tools accept no learner ID.
2. In a private Telegram chat the learner requests a code via `/talk connect`.
   Dot submits the one-use code to
   `pair_practice_account` within ten minutes. Journal access remains closed.
3. The learner checks the connection in Telegram, compares the
   12-character fingerprint in both chats and chooses a mode. Cancel on any
   mismatch. Each invocation checks bot admission, [pairing](../../src/fluentloop/talk_auth.py)
   and permissions.

| Tool | Requirement beyond `context:read` | Result |
|---|---|---|
| `pair_practice_account` | Valid code | Fingerprint to compare |
| `get_practice_context` | Any active grant | Plan, warm-up and `session_ref` |
| `record_practice_session` | `report:write` and approval-first or automatic logging | Status and receipt |
| `get_practice_receipt` | Same write access and original `session_ref` | Delivery status without report text |
| `get_practice_review` | `review:read` and reviews enabled | Summary over 7 or 30 local days |

`/talk disconnect` rotates the binding. Existing references stop working and
the journal remains intact. Manage Dot memory, OAuth authorisation and backups
separately. The [no-sharing instruction](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md#plan-and-adapt-the-course)
directs Dot to skip all service calls for one lesson while keeping the grant in place.

## One lesson from preparation to follow-up

[Reading before speaking](../adr/0021-read-before-speaking.md) is optional.
The learner can browse three public cards or review their own approved
language. Only the public cards have a selection button. The bot stores
a choice for the current connection. Dot retrieves a short teaching brief
when asked to prepare. The first subsequent connected report, 24 hours,
revocation or cancellation ends access to the selection. Retrieving the
brief twice leaves it available. Private notes and model answers stay out
of this field. Reading gives no credit for independent production.

```mermaid
sequenceDiagram
    actor U as Learner
    participant D as Dot
    participant F as FluentLoop
    participant B as Telegram DM
    opt Prepare in Telegram
        U->>B: /talk lessons
        B-->>U: Reading, grammar, phrases, optional worked answers
        U->>B: Select a public lesson for Dot
        B->>F: Save selection for this connection
    end
    U->>D: English time
    alt Context access granted
        D->>F: get_practice_context
        F-->>D: Plan, warm-up, optional prepared_lesson, session_ref
    else Manual preparation
        U->>B: /talk brief and /talk plan
        B-->>U: Warm-up and programme
        U->>D: Selected lines
    end
    loop While the learner wants to talk
        D-->>U: Opinion, example or new situation
        U->>D: Response, counterquestion or change of subject
        Note over D: Adapt the next 10–15 minutes
    end
    U->>D: Finish or Let's wrap up
    D-->>U: Written recap in the same chat
    alt Write access and a valid session_ref
        D->>F: record_practice_session
        alt Response received
            F-->>D: pending or recorded with a receipt
        else Response lost
            D->>F: get_practice_receipt
            F-->>D: Delivery status
        end
    else Manual handoff needed
        U->>B: /talk import and reply to prompt
        B->>F: Validate and create a draft
    end
    opt Draft available
        U->>B: Accept in /talk memory
        B->>F: Record with unverified corrections
    end
    Note over D,F: Fetch fresh context for the next lesson
```

**Delivery.** Hanging up does not write a report. Successful delivery with
automatic logging returns `recorded`. Approval-first and manual reports remain
`pending` until the learner accepts them. Manual transfer requires a direct
reply to the current `/talk import` prompt. JSON can include a revised programme.
Plain text preserves the previous plan.

**Retry.** The [service](../../src/fluentloop/talk_service.py) signs a
`session_ref` valid for 24 hours, bound to the owner, connection and memory
revision. After a timeout, check the receipt first. Only retry on `missing`
with the same reference and payload. The service returns an existing matching
receipt before checking the revision. It rejects conflicting payloads for
the same reference and new writes against a stale revision. Check `/talk memory`
before importing manually, especially if the reference has expired.

### Open-ended discussion

The learner's live topic takes precedence over a prepared card or queued
lesson. Dot reads the context once. The `minutes` preference (5–15)
sizes the first task. Dot replans locally, keeping five to seven useful
expressions ready, inviting active use of two or three and teaching one
grammar contrast. Independent success raises one demand at a time.

Even an hour of conversation uses one `session_ref` and one report at
explicit wrap-up. The programme supports `discussion` for past and future
tasks. Use `topic` for the neutral subject and `next_goal` for a self-contained
follow-up. The detailed in-call plan stays with Dot.
[ADR-0022](../adr/0022-open-ended-discussion.md)

## What Dot can exchange

| Stage | Contract and limits |
|---|---|
| Preparation | `programme`, `level_goal`, `next_goal`, up to three `last_chunks` with help labels, two `focus` targets and two `topics`. Local date and duration frame the lesson. Reading context never consumes a review. |
| Wrap-up | A [report](../../src/fluentloop/talk_schema.py) of up to 12 KiB, seven chunks, three corrections for distinct turns and three checks. Optional fields include a next goal, shadowing note and revised plan. |
| Review | The [summary](../../src/fluentloop/talk_context.py) counts accepted reports by source, separates check outcomes and includes up to five examples labelled by rule. The attempt count excludes skipped and unknown results. |

Keep audio, full transcripts and client details out of the report. Short fields
have a 160-character limit and a filter for obvious identifiers. Remove names
and project details before transfer. Context excludes notes, answer keys, the
full Study roadmap and response history. See [privacy and retention](../../SECURITY.md).

## Data model and ownership

Selected columns from the [models](../../src/fluentloop/db/models.py) and
[migration 0005](../../migrations/versions/0005_epic31_conversation_memory.py).

```mermaid
erDiagram
    users ||--o| talk_profiles : owns
    users ||--o| talk_connections : authorises
    users ||--o{ talk_reports : receives
    users ||--o{ talk_patterns : selects
    talk_reports ||--o{ talk_observations : contains
    users {
        int id PK
        json preferences_json
    }
    talk_profiles {
        int user_id FK
        int revision
    }
    talk_connections {
        int user_id FK
        string subject
        string binding
        string mode
        boolean review
        datetime expires_at
    }
    talk_reports {
        int id PK
        int user_id FK
        string session_ref
        string digest
        string source
        date local_day
        datetime ended_at
        string status
        json payload
        string receipt
        boolean context_ok
    }
    talk_observations {
        int user_id FK
        int report_id FK
        string turn
        string key
        string kind
        string certainty
        string status
    }
    talk_patterns {
        int user_id FK
        string key
        string kind
        string confidence
        json basis
        string status
    }
```

- `talk_profiles.revision` guards against stale changes. Both entry points
  share the transaction that stores a report, observations and receipt.
- `user_id` and `session_ref` form a unique pair in `talk_reports`. Imports
  always use the `manual` source and check both digests and same-day copies.
- An observation’s composite foreign key includes the owner and report.
  Each turn allows one correction. `talk_patterns.basis` stores a recomputed
  list of supporting reports.

## How a plan changes

Dot manages the [course outline](programme.en.md). The journal can retain
[three upcoming tasks](../../plugins/fluentloop-tutor/skills/english-time/references/programme.md).
Each combines a scenario, speaking skill and grammar target. If any starting
level is known, `level_source` is `provided`. Overall level, grammar,
vocabulary and target remain separate. Dot leaves missing details unknown
and skips placement testing.

For example, with B1+ grammar and B2 vocabulary, Dot might ask about an
interrupted task in an interview (`interview`, `tell_story`, `past_continuous`).
If a cue was needed, Dot can mark
`last_session.outcome` as `assisted` and revisit the structure in a team update.
Reviews use the separate `checks` field. Plans and external practice leave
the profile level, Study assessments and flashcard intervals unchanged.

[Plan selection](../../src/fluentloop/talk_programme.py) works even on the day
of practice. At the learner’s request an operator can call `set_programme` to
place a starter without `last_session` in `User.preferences_json["talk_programme"]`.
It creates no report. The latest eligible `recorded` report with `context_ok`
and a `programme` takes precedence. Drafts and reports without plans preserve
the prior selection. Confirming `/talk plan clear` keeps the boundaries
`id > after_report_id` and `ended_at >= set_at` so earlier reports cannot
restore the cleared plan.

## How a correction becomes a focus

```mermaid
flowchart LR
    A["Suggestion"] --> B{"Learner review"}
    B -->|"Dispute"| X["Exclude"]
    B -->|"Edit"| A
    B -->|"Verify"| C["Evidence"]
    C -->|"3 reports in 14 days"| L["Candidate · low"]
    L -->|"Focus"| H["Review · high"]
    classDef primary fill:#e5edcb,stroke:#315d47,color:#243d35
    class C,H primary
```

The usual warm-up draws from the latest eligible session before the start
of the current local day. A phrase the learner explicitly requested can
appear sooner. A recurring focus requires
verified evidence of the same known rule and type across separate reports.
Style preferences, unclear audio and echoes do not count as evidence. Only
the learner selects Focus and separately approves vocabulary additions.

[Memory](../../src/fluentloop/talk_memory.py) distinguishes unaided use, cues
and imitation. Unaided use in a fresh topic when due advances the review
interval from one to three to seven local days. Disputes, edits and deletion trigger recalculation.
Forgetting a report clears its contents and observations while retaining
delivery metadata.

## Verification boundaries

| Surface | Evidence |
|---|---|
| Private pilot, 12 December 2026 | Login, denial before confirmation, Telegram pairing, programme retrieval and a seven-day review in Dot chat. |
| Disposable database | [MCP tests](../../tests/test_talk_mcp.py) cover delivery, replay, receipts and revocation. A [journey test](../../tests/test_talk_journey.py) checks next-day selection after restart. |
| Connected report | The journal received a real post-call report. In-call tool access and automatic execution on hang-up still need device tests. |

Run `uv run --locked --extra dev pytest -q tests/test_talk*.py` locally.
[Device checks](../runbooks/talk-mcp.md) · [Memory decision](../adr/0018-private-conversation-memory.md) ·
[Connection decision](../adr/0019-dot-tutor-bridge.md)
