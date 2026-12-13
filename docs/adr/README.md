# Architecture Decision Records

Lightweight ADRs. One file per significant decision. Numbered sequentially.

## Index

| # | Title | Status |
|---|---|---|
| [0001](0001-template.md) | ADR template | Template |
| [0002](0002-telegram-library-choice.md) | Telegram library choice (Telethon bot mode) | Accepted (2026-05-06) |
| [0003](0003-ai-model-tiering-and-cost.md) | AI model tiering and cost (OpenAI gpt-4o-mini + gpt-4o) | Accepted (2026-05-06), amended by 0010 |
| [0004](0004-exercise-pre-generation-strategy.md) | Exercise pre-generation strategy (overnight 03:00 user TZ) | Accepted (2026-05-06), amended by 0012 |
| [0005](0005-forum-workspace-routing.md) | Forum workspace routing (Telethon + Bot API topic sends) | Accepted (2026-05-07), amended 2026-08-17 |
| [0006](0006-public-git-secret-hygiene.md) | Public git secret hygiene | Accepted (2026-05-07) |
| [0007](0007-deepseek-llm-gateway.md) | DeepSeek LLM gateway for learning engine roadmap | Accepted (2026-05-08), amended by 0010 |
| [0008](0008-shared-lesson-library.md) | Shared lesson library with per-user clones | Accepted (2026-05-21) |
| 0009 | *(reserved: admission policy beyond the environment gate)* | Not written |
| [0010](0010-multi-provider-llm-gateway.md) | Multi-provider LLM gateway (Qwen alongside DeepSeek) | Accepted (2026-08-17) |
| [0011](0011-native-telegram-quiz-polls.md) | Native Telegram quiz polls over Telethon raw API | Accepted (2026-08-17) |
| [0012](0012-per-user-slot-dispatcher.md) | Per-user slot dispatcher for the daily vocabulary loop | Accepted (2026-08-17) |
| [0013](0013-simple-learning-stream.md) | Manual simple learning stream using existing practice storage | Accepted (2026-10-03) |
| [0014](0014-adaptive-topic-progression.md) | Topic mastery, delayed transfer, B2/C1 progression and reviewed variants | Accepted (2026-10-03) |
| [0015](0015-editable-workplace-roadmap.md) | Editable workplace roadmap | Accepted (2026-10-03), amended by 0016 |
| [0016](0016-roadmap-driven-study.md) | Execute the personal roadmap in Study | Accepted (2026-10-03) |
| [0017](0017-plan-driven-lexical-learning.md) | Three-part Study allocation with lexical learning | Accepted (2026-10-04) |
| [0018](0018-private-conversation-memory.md) | Private conversation reports and mistake evidence | Accepted for local implementation (2026-12-12) |
| [0019](0019-dot-tutor-bridge.md) | Dot orchestrates lessons through a private FluentLoop plugin | Accepted for local implementation (2026-12-12) |
| [0020](0020-source-lessons.md) | Source lessons and private report delivery | Accepted (2026-12-12) |
| [0021](0021-read-before-speaking.md) | Telegram reading and explicit lesson selection for Dot | Accepted (2026-12-12) |
| [0022](0022-open-ended-discussion.md) | One practice report for an open-ended conversation | Accepted (2026-12-13) |
| [0023](0023-speaking-journal.md) | Conversation journal and lesson handoff | Accepted (2026-12-13) |

## Conventions

- One decision per ADR.
- File name: `NNNN-short-kebab-title.md`.
- Status: `Proposed` → `Accepted` → (`Deprecated` | `Superseded by NNNN`).
- Keep ADRs short — one screen if possible.
- Decisions become ADRs *before* implementation. If you find yourself coding
  around a question, stop and write the ADR first.
- Superseding an ADR doesn't delete the old one; mark it `Superseded by NNNN`
  and keep the history.

## Template

See [`0001-template.md`](0001-template.md) and copy it for new entries.
