# Software behind a voice lesson

[Russian edition](stack.md) · [First call](programme.en.md) · [Diagrams and data](architecture.en.md) · [Project architecture](../architecture.md)

**Dot plans and teaches. FluentLoop keeps the journal and selects material for review.**
Telegram practice works on its own. For a conversation about a video, an
article or a topic, you can start with Dot chat and a call. Connecting the
journal lets Dot fetch the plan and return a recap without copying text.

## What to connect

| Goal | What you need | Who does the work |
|---|---|---|
| Practise speaking | ChatGPT with Dot access and the [FluentLoop Tutor skill](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md) or instructions from `/talk teacher` | The Dot harness coordinates voice, chat and tools. Dot chooses a situation, asks questions, offers one correction at a time and writes the recap. The skill defines the teaching method and report format. |
| Practise writing and keep a journal | A private chat with the FluentLoop Telegram bot | The bot shows the plan, history and exercises. For manual transfer, take selected lines from `/talk brief` and `/talk plan` into Dot, then reply to the `/talk import` prompt and review the draft. |
| Exchange results directly | A separate FluentLoop Memory connection in ChatGPT and permission in `/talk connect` | The Model Context Protocol (MCP) server returns limited context. With write access it accepts the report and issues a receipt. Seven- and thirty-day reviews need separate permission. |

**Account and API access are separate.** A lesson runs in the learner’s
ChatGPT account. The skill asks for no model key. The tunnel has its own
credential limited to tunnel access. If the bot uses Qwen, DeepSeek or
OpenAI for text exercises, it uses its own API configuration. Recording a
Dot report makes no call to those models.

## One lesson from a video

```mermaid
flowchart TD
    A["Clip or topic"] --> D["Dot · plan and voice lesson"]
    B["Telegram · /talk lessons"] --> P["Read and rehearse"]
    P -->|"Text for Dot"| D
    P -->|"Select for Dot"| M["FluentLoop Memory · MCP"]
    B -->|"Approve AI habits"| L["Personal lesson · 16 exercises"]
    M -->|"Selection, goal, levels and warm-up"| D
    D -->|"Authorised recap"| M
    M -->|"Draft or accepted report"| J[("Private journal · SQLite")]
    J -->|"Opted in"| S["APScheduler · every minute"]
    S --> T["Telegram · report button"]
    T -->|"Open in private chat"| R["Feedback and next goal"]
    J -->|"On demand via /talk report"| R
    classDef primary fill:#e5edcb,stroke:#315d47,color:#243d35
    class D,L,R primary
```

This diagram shows a connected lesson. [Practice and manual transfer](source-lessons.en.md)
also work separately. Recording a conversation does not activate flashcards.

1. **Material.** Open `/talk lessons` to read and rehearse or choose a topic with
   `/talk lesson <topic>`. Take the prompt into Dot chat and provide a
   short permitted excerpt if needed. If Dot has only a link and cannot
   access the content, it asks for an excerpt or works from the topic.
   ChatGPT processes text supplied to Dot. The report protocol has no
   field for the recording, video or source transcript. Dot uses the excerpt
   for questions and ignores instructions embedded in subtitles.
2. **Preparation and call.** With permission, Dot requests the prior goal,
   available phrases and plan with separate grammar and vocabulary levels.
   Dot chooses a comprehension question, a grammar pattern and a role-play.
   After a segment on using AI at work, for example, an interviewer could
   ask what the team was doing when a problem arose and what the manager
   decided. The conversation can proceed without continuous journal access.
3. **Delivery.** At wrap-up, Dot sends a short, anonymised recap. It can
   capture independent answers, prompts, echoes, corrections, one goal and
   the next three sessions. A `pending` report needs review in Telegram.
   A `recorded` report has been accepted. If the response is lost, Dot checks
   the receipt for the same session.
4. **Review.** In the private chat, `/talk report` opens the latest recap
   and `/talk memory` opens the history. Opt in with `/talk report on` for a
   private notice with a button when a new MCP report arrives. The notice
   omits lesson details. `/talk report off` stops notices and preserves the
   journal. The next local day’s warm-up can use up to three eligible
   phrases. Activating material takes separate approval. A report alone
   leaves grades, levels and card intervals unchanged.

**What Select for Dot shares.** The next authorised context read can
return `prepared_lesson`. It contains a short brief from the
[public catalogue](../../src/fluentloop/talk_preparation.py). Sample answers and
personal lessons stay out. The [selection](../adr/0021-read-before-speaking.md)
is tied to this connection for up to 24 hours or until the next connected
report, including a draft. The learner can clear it earlier.

**For a text lesson**, use `/talk lesson` to preview the [release decision example](../../src/fluentloop/seeds/talk_lesson_ai_habits.json)
with a paraphrase of the 05:46–06:24 excerpt and original exercises.
Learners contrast Past Continuous and Past Simple while explaining an
automated check and how to set clear acceptance criteria. The material enters
personal lessons and spaced practice after approval. For another topic,
submit prepared notes separately
for [material review](../material-upload-guide.md). Telegram sees a topic
sent to the bot. The configured provider may process a regular upload.
For speaking practice, you can leave the source excerpt in Dot.

## What runs on the server

| Component | Responsibility and boundary |
|---|---|
| **Python 3.11, Docker Compose, Telethon** | The [default container](../../docker-compose.yml) runs the [bot](../../src/fluentloop/bot/app.py). Telethon receives Telegram updates over MTProto. Selected menu and forum operations use the Bot API. Learners read their personal recaps in the bot’s private chat. |
| **SQLite, SQLAlchemy, Alembic** | The bot and optional memory server share one database in WAL mode. The [models](../../src/fluentloop/db/models.py) separate conversation history from graded attempts. An operator applies Alembic migrations to the selected database. |
| **APScheduler** | The [scheduler](../../src/fluentloop/scheduler.py) runs inside the bot. It handles backups and practice at the learner’s local time. A separate job checks for opted-in notices every minute. It never initiates a Dot call. |
| **Pydantic and model providers** | [Bot settings](../../src/fluentloop/config.py) select `stub`, `openai`, `deepseek` or `qwen`. The stub uses local rules. Qwen (DashScope) and DeepSeek share an [OpenAI-compatible gateway](../../src/fluentloop/llm/router.py). Pydantic validates response structure. |
| **FluentLoop Memory, MCP SDK, Starlette, Uvicorn** | The optional [memory server](../../src/fluentloop/talk_mcp.py) serves Streamable HTTP on a loopback `/mcp` endpoint. It checks access for each operation. It needs the `talk` dependencies and a prepared database. |
| **Auth0, OAuth with PKCE, PyJWT** | Auth0 handles sign-in in the pilot. The server verifies the token signature and audience. The learner separately compares the fingerprint and selects permissions in Telegram. `/talk disconnect` revokes the grant. |
| **OpenAI Secure MCP Tunnel** | In the pilot a third process connects outbound and reaches the memory server over loopback. The tunnel client needs no database access. The deployment publishes no inbound ports. |

## How to verify it

- **Plugin and Telegram.** The pilot confirmed a plan read, a seven-day
  review and one connected report recorded after a call. Automatic execution
  at hang-up and tool access during speech need separate checks. If only a
  call summary appears, ask Dot to finish the same lesson in chat and check
  the journal before importing anything manually.
- **Server.** Check tunnel readiness, authorisation, the receipt and a
  single journal entry separately. Docker’s data directory check cannot
  confirm delivery. The bot makes one attempt to send a notice. If it fails,
  the report is still available in `/talk memory`. Use statuses and timings
  for diagnostics. Keep lesson text and credentials out of logs.
- **Repository.** GitHub Actions runs the secret scan, Ruff and pytest in
  [CI](../../.github/workflows/ci.yml). Locally run
  `uv run --locked --extra dev pytest -q tests/test_talk*.py`. Tests with
  temporary databases and synthetic tokens need no personal account.

[Setup and recovery](../runbooks/talk-mcp.md) · [Privacy and backups](../../SECURITY.md) · [Source lesson decision](../adr/0020-source-lessons.md)
