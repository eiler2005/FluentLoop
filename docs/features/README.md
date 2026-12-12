# Features

Each epic file maps a chunk of [`../../PRD.md`](../../PRD.md) onto a concrete
unit of work. EPIC-01 through EPIC-15 are the original PRD backlog; EPIC-16
through EPIC-21 extend the learning engine; EPIC-22 adds the breakthrough
learning loop; EPIC-23 adds the shared seed lesson library, lesson-type layer,
and generated public catalog; EPIC-24 adds the measurable learning-outcomes
layer; EPIC-25 adds the daily vocabulary loop; EPIC-26 adds the manual simple
phrase/grammar stream and reviewed reference bank. EPIC-27..29 add adaptive
evidence and the editable programme that drives Study; EPIC-30 adds new lexical
senses and spaced retrieval as a separate allocation bucket.
EPIC-31 adds private conversation reports and an optional Dot connection.

## Epic index

| # | File | Status | Summary |
|---|---|---|---|
| 01 | [bot-foundation](EPIC-01-bot-foundation.md) | Done | Telegram bot up, `/start`, `/help`, project skeleton. |
| 02 | [user-profile-settings](EPIC-02-user-profile-settings.md) | Done | Profile creation, `/settings`, level/focus/timezone/reminder. |
| 03 | [material-upload](EPIC-03-material-upload.md) | Done | `/upload`, plain text ingestion, source storage. |
| 04 | [ai-extraction-and-approval](EPIC-04-ai-extraction-and-approval.md) | Done | AI extraction → candidates → approval flow in chat. |
| 05 | [learning-items](EPIC-05-learning-items.md) | Done | CRUD for words / expressions / rules / mistakes. |
| 06 | [spaced-repetition](EPIC-06-spaced-repetition.md) | Done | Simple Again/Hard/Good/Easy intervals + due queue. |
| 07 | [automatic-practice-generation](EPIC-07-automatic-practice-generation.md) | Done | Daily session composer + overnight pre-generation. |
| 08 | [daily-practice-telegram](EPIC-08-daily-practice-telegram.md) | Done | `/today`, reminders, session resume, daily backups. |
| 09 | [exercise-types](EPIC-09-exercise-types.md) | Done | Exercise template registry and practice-mode metadata. |
| 10 | [answer-checking-feedback](EPIC-10-answer-checking-feedback.md) | Done | AI judging + user override + dispute log. |
| 11 | [mistake-events-and-patterns](EPIC-11-mistake-events-and-patterns.md) | Done | Mistake log, pattern detection (≥3/14d threshold). |
| 12 | [grammar-rules-graph](EPIC-12-grammar-rules-graph.md) | Done | Grammar concepts as a graph with parent/child links. |
| 13 | [stats-and-weekly-summary](EPIC-13-stats-and-weekly-summary.md) | Done | `/stats` + weekly digest. |
| 14 | [favorites](EPIC-14-favorites.md) | Done | `is_favorite` flag and prioritization. |
| 15 | [optional-web-interface](EPIC-15-optional-web-interface.md) | **Deferred** | Re-evaluate after 4–6 weeks of bot usage. |
| 16 | [learning-engine-v1](EPIC-16-learning-engine-v1.md) | Done | Staged `/today` Learning Engine with 15-20 micro-drills. |
| 17 | [persistent-lesson-plans](EPIC-17-persistent-lesson-plans.md) | Done | LessonPlan pools, lesson browser commands, and deterministic B2/B2+ curriculum seed. |
| 18 | [deepseek-llm-gateway](EPIC-18-deepseek-llm-gateway.md) | Done | Centralized DeepSeek JSON gateway with fallback. |
| 19 | [ai-exercise-generator](EPIC-19-ai-exercise-generator.md) | Done | Selective AI-generated high-value exercise prompts. |
| 20 | [grammar-brain-v1](EPIC-20-grammar-brain-v1.md) | Done | Practical business/IT grammar concepts and knowledge areas in practice. |
| 21 | [light-material-context-search](EPIC-21-light-material-context-search.md) | Done | Local material chunks and keyword retrieval. |
| 22 | [breakthrough-roadmap](EPIC-22-breakthrough-roadmap.md) | Done | Phase 1-2 implemented, deployed, and validated: in-session GIR, negative-path tests, schema verification, and live smoke. |
| 23 | [shared-lesson-library](EPIC-23-shared-lesson-library.md) | Done | Shared seed lesson library via `/library` and `/subscribe`, English for Tech public series, lesson-type labels, generated catalog, cloned per-user progress (ADR-0008). |
| 24 | [learning-outcomes-loop](EPIC-24-learning-outcomes-loop.md) | Done | Measurement-first layer: `/baseline`, `/outcomes`, held-out retention, productive chunks, writing/L1 metrics, mistake extinction, Article/Critical Reading probes; deployed and smoke validated. |
| 25 | [daily-vocabulary-loop](EPIC-25-daily-vocabulary-loop.md) | Done | Three daily pushes in the learner's timezone (cards, drill, quiz poll), item graduation, `/setup` wizard, in-repo starter word bank, own words by plain message, Qwen provider (ADR-0010/0011/0012). |
| 26 | [simple-learning-stream](EPIC-26-simple-learning-stream.md) | Done | Manual per-profile stream, concise feedback, resumable questions, optional writing, recognition metrics, reviewed 86-question bank, and owner pilot. |
| 27 | [adaptive-topic-progression](EPIC-27-adaptive-topic-progression.md) | Done | Per-topic B2/C1 roadmap, delayed fresh transfer, genuine writing evidence, 270-question curriculum and bounded bank improvement. |
| 28 | [workplace-roadmap](EPIC-28-workplace-roadmap.md) | Done | General-English foundation with client/business/Big Tech supplements, sourced research, editable offline and Telegram plan. |
| 29 | [roadmap-driven-study](EPIC-29-roadmap-driven-study.md) | Done | Actual module practice under Учиться, weighted general/work selection, independent written evidence and external self-reports. |
| 30 | [plan-driven-lexical-learning](EPIC-30-plan-driven-lexical-learning.md) | Done | Three-part general/work/lexical allocation, 240 reviewed senses, new/review balance, spaced recognition and guided independent use. |
| 31 | [conversation-tutor](EPIC-31-conversation-tutor.md) | In progress | Private reports, verified mistake memory and next-day practice available. Connected Dot pilot pending. |

## Dependency graph

```
                EPIC-01 (bot foundation)
                    │
                    ▼
                EPIC-02 (profile / settings)
                    │
                    ▼
                EPIC-05 (learning items CRUD)
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
   EPIC-06 (SRS)         EPIC-03 (upload)
        │                       │
        ▼                       ▼
   EPIC-09 (exercise        EPIC-04 (AI extract
    types)                   + approval)
        │                       │
        └───────────┬───────────┘
                    ▼
               EPIC-07 (auto practice
               + pre-generation)
                    │
                    ▼
               EPIC-08 (daily practice
               + reminders + backups)
                    │
                    ▼
               EPIC-10 (answer checking
               + feedback + dispute log)
                    │
                    ▼
               EPIC-11 (mistake events
               and patterns)
                    │
                    ▼
               EPIC-12 (grammar graph)
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
   EPIC-13 (stats)        EPIC-14 (favorites)


   EPIC-15 (web UI) — deferred, not on critical path.

   EPIC-16 → EPIC-17 → EPIC-18 → EPIC-19 → EPIC-20 → EPIC-21
    (learning engine, lesson plans, DeepSeek, AI exercises, grammar brain,
    light material context search)

   EPIC-22 → EPIC-23
   (breakthrough learning loop, shared seed lesson library)
```

## Suggested implementation order

```
EPIC-01 → EPIC-02 → EPIC-05 → EPIC-06 → EPIC-09 → EPIC-08 → EPIC-07 → EPIC-10
                                              ↓
                                          EPIC-04 ← EPIC-03 (parallelizable)
                                              ↓
                                          EPIC-11 → EPIC-12
                                              ↓
                                          EPIC-13, EPIC-14
                                              ↓
                                          EPIC-15 (deferred)
                                          ↓
              EPIC-16 → EPIC-17 → EPIC-18 → EPIC-19 → EPIC-20 → EPIC-21
                                           ↓
                                      EPIC-22 → EPIC-23
```

The order above prioritizes the **end-to-end loop** as early as possible:
get a daily practice session running with hand-seeded data (EPIC-08 + 09),
*then* layer on automatic generation (EPIC-07) and AI feedback (EPIC-10).
That way every later epic adds visible value to a working bot.

## Epic file template

```markdown
# EPIC-NN — Title

**Status:** Planned | In progress | Done | Deferred
**PRD references:** §X.Y, §A.B
**Depends on:** EPIC-…
**Blocks:** EPIC-…

## Goal
One paragraph — what user-visible outcome this epic delivers.

## In scope
- Concrete deliverables.

## Out of scope
- What is explicitly NOT this epic.

## Acceptance criteria
- Adapted from PRD acceptance criteria for this area.

## Open questions
- Architectural decisions still to make (will become ADRs).

## Verification plan
- How to manually test this end-to-end once implemented.
```

## How to update an epic

- When you start work, change `Status: Planned` → `In progress` and add the
  date.
- If a decision turns into an ADR, link it from `Open questions`.
- If the epic grows beyond ~150 lines, split it into sub-epics rather than
  letting one file become a small specification of its own.
- Keep epic content focused on *what* and *acceptance*. Code-level design
  goes into the source itself or into `docs/architecture.md`.
