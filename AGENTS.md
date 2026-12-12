# AGENTS.md — Durable rules for AI agents working in this repo

This file is shared by Claude Code, Codex, and any other AI agent working on
FluentLoop. Keep it short and load-bearing — durable rules only, not session
notes.

## Project at a glance

- **Product:** FluentLoop — Telegram bot for English learning (B2+/C1-,
  business and IT focus). Started as a personal tool; now also serves
  an owner-curated shared lesson library for additional admitted users.
- **Interface:** Telegram, text-only. No voice in MVP.
- **Audience:** The bot is operationally owner/admitted-user controlled.
  EPIC-23 adds owner-curated lesson templates; each subscriber gets cloned
  per-user copies with isolated progress (ADR-0008). Admission policy beyond
  the current environment gate is still a separate ADR-0009 concern.
- **Deployment target:** One Docker container on a VPS.
- **Source of product truth:** [`PRD.md`](PRD.md).
- **Source of implementation truth:** [`docs/features/`](docs/features/) — 31
  numbered epics plus the EPIC-16..21 roadmap overview. EPIC-01 through
  EPIC-15 mirror the PRD §28 backlog (EPIC-15 is Deferred); EPIC-16 through
  EPIC-30 cover the post-MVP learning engine, breakthrough roadmap, shared
  lesson library, outcomes loop, daily vocabulary loop, adaptive stream and
  plan-driven lexical learning. EPIC-31 adds private Dot-led practice. See
  [`docs/features/README.md`](docs/features/README.md).
- **Source of architectural truth:** [`docs/architecture.md`](docs/architecture.md)
  + ADRs in [`docs/adr/`](docs/adr/) (0002-0019 Accepted, 0009 reserved).
- **Build provenance (history):** [`docs/build-log/`](docs/build-log/) holds the
  autonomous overnight session brief and morning report. Frozen artifacts —
  read for context, do not treat as living documentation.

## Karpathy-style workflow

- **Think before coding.** State assumptions, surface ambiguity, confirm before
  large changes.
- **Read the PRD section and the relevant epic file before writing code.**
- **Smallest useful change.** Don't refactor adjacent code "while you're there".
- **Surgical edits.** Touch only files needed for the task.
- **Match local style.** Existing naming, indentation, doc tone wins.
- **Preserve user work.** Never revert unrelated local edits.
- **Verifiable goals.** Every change ends with a check that proves it works
  (test, manual flow, syntax check, smoke script).
- **Update docs before recommending a commit.** PRD, epic file, ADR, README —
  whichever applies.

## Safety rules — never without explicit user permission

- Never run `git commit`, `git push`, `git reset --hard`, `git clean -f`, or
  `git checkout --` on the user's behalf.
- Never run a deploy command (anything that touches the VPS).
- Never `docker rm`, `docker compose down`, `docker system prune`, or `rm -rf`
  on user data or volumes.
- Never disable or bypass hooks (`--no-verify`, `--no-gpg-sign`).
- Never `apt full-upgrade`, `sudo`, or modify system files outside the
  container.

When in doubt — ask. The cost of confirming is low; the cost of an unwanted
destructive action is high.

## Secrets & privacy

- Real `TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` never appear
  in git, in commit messages, in logs, or in agent outputs.
- Only `.env.example` is committed. Real `.env` is gitignored.
- **`secrets/` catalog** (gitignored entirely via `.gitignore:5`) — canonical
  location for confidential data: `secrets/fluentloop.env` is the
  ready-to-copy version of `.env` (preloaded with real values where
  available, placeholders for the rest). Same pattern as
  `aiprojects/openclaw_firststeps/secrets/` per service. Never commit
  anything from `secrets/`. Set mode 600 on all files inside.
- User lesson notes, mistakes, and answers are sensitive — they may contain
  names of colleagues, clients, projects. Treat the contents of `data/` as
  private. See [`SECURITY.md`](SECURITY.md) for the third-party data flow
  disclosure (what gets sent to OpenAI / Anthropic and why).
- Before any commit, scan staged files for `BOT_TOKEN`, `API_KEY`, `sk-`,
  `xoxb-`, real Telegram user IDs, and email addresses. If unsure, ask.
- **Gate the commit on the scan, don't just run it.** Chain it:
  `python scripts/secret_scan.py && git commit ...`. Running it as a separate
  line lets a commit proceed over a printed warning — that is how a real
  Telegram user id reached the public history on 2026-08-17.
- Tests use the `123456789` placeholder id. Never paste a real chat or user id
  into a fixture, even as "just a sample value".

## Architectural invariants

- **Saved roadmaps drive Study selection.** General English is the foundation;
  work tracks supplement it. Plan edits change future selection, never pending
  snapshots or mastery. Module writing needs genuine independent spaced evidence;
  C1 retains the ten-topic language gate. External reports are self-reports.
  Keep exports private; regenerate public views after edits. See ADR-0015/0016.
- **Study has three disjoint allocation buckets.** New plans use 30% general,
  40% work and 30% lexical; legacy plans missing `lexical_share` retain zero.
  Lexical contexts never earn a second general/work allocation credit. Keep
  new and due-review senses inside the lexical share, sense-wide cooldowns,
  spaced distinct recognition and genuine independent writing separate.
  Writing supplies its target: independence means own authored application,
  not uncued retrieval. Stage placement is editorial, not calibrated CEFR.
  Lexical evidence cannot advance module/adaptive mastery or bypass C1.
  Quarantine is per user and sense; public authored bank edits retain stable IDs.
  See ADR-0017/EPIC-30.
- **Simple mode is per profile.** Missing mode means advanced. Skip simple users
  before automatic learning claims/sends; backups still run. Recognition is
  distinct from production and cannot graduate items. See ADR-0013/EPIC-26.
- **Adaptive transfer stays held out.** Keep curriculum items out of generic
  cards, previews and lessons. Only genuine checked independent writing can
  certify mastery; stub/fallback feedback cannot. Variant maintenance is opt-in,
  bounded, independently reviewed and never sends pushes. See ADR-0014/EPIC-27.
- **PRD §29 stays out of the PRD.** Framework, library, DB, AI provider,
  prompts, deployment — these belong in `docs/architecture.md` and ADRs, not
  in the PRD.
- **Approval is required for adding new active learning items** from uploaded
  materials (PRD §5.1, §5.5, §13). Exercise generation from already-approved
  data is automatic.
- **Mistake patterns are auto-created with `confidence=low` only** after ≥3
  similar mistake events within 14 days. User confirmation promotes them to
  `confidence=high`. See `docs/features/EPIC-11-mistake-events-and-patterns.md`.
- **Conversation memory stays private and separate.** A reported correction
  requires verification to count. Only the learner can confirm a focus or
  approve a vocabulary item. Never feed reports into graded practice, shared
  lessons or SRS. Check admission and connection permissions on every tool call.
  See ADR-0018/0019.
- **Scheduler jobs are coroutine functions, never `lambda: create_task(...)`.**
  The lambda form drops the task reference and swallows exceptions. Date
  arithmetic for a user is always local (`vocab_loop.local_date`), never UTC —
  it has to agree with `PracticeSession.target_date_local`. See ADR-0012.
- **`Settings` fields added from now on must carry a default and go at the
  end.** The dataclass is frozen and constructed with explicit kwargs in
  `tests/conftest.py`; a non-defaulted field in the middle breaks every call
  site. See ADR-0010.
- **Native quiz polls require `public_voters=True`.** Telegram delivers no
  vote update at all for an anonymous poll, and the Bot API HTTP path cannot
  receive votes under any setting. See ADR-0011.
- **Answer where you were asked.** Use `_here_or_workspace(event, ...)` for
  replies; `workspace_destination(...)` is only for broadcasts the workspace
  is the audience for. Routing a private-chat reply into a forum topic looks
  exactly like the bot ignoring the user. See the ADR-0005 amendment.
- **Persistent-keyboard taps arrive as plain text.** `quick_action_for` must
  stay ahead of every free-text capture path in `on_free_text`, or a button
  label gets stored as a vocabulary item.
- **A card carries form, meaning and use**: the phrase, a Russian gloss, an
  English gloss, and an example containing the phrase. Read the Russian one
  with `word_cards.stored_russian` and the example with
  `word_cards.usable_example` — a translation can live in `meaning`,
  `explanation`, or `metadata_json`, and any predicate that disagrees makes
  the backfill loop forever. Enrichment only fills blanks; it never overwrites
  a curated gloss. See EPIC-25 §4a.
- **Never hand a JSON Schema to the model.** `user_prompt` lists the fields
  plainly instead: given a schema, models answer with its envelope
  (`{"description": ..., "properties": {...}}`) rather than an instance, and
  every field parses as empty.
- **A quiz is a sequence of `vocab_deliveries` rows**, one per question, with
  the `seq=0` claim as the idempotency lock for the whole set. Rows stay
  `claimed` until answered — that is what lets `/quiz` resume. Anything that
  reports "nothing pending" must count them first.
- **Single tenancy, shared content.** One bot, one container, one set of
  secrets. Lesson plans flagged as templates can be discovered via `/library`
  and cloned per-user on subscribe (ADR-0008, EPIC-23). The current deployment
  still uses the existing environment-based admission gate; broader admission
  policy is a separate concern (ADR-0009, to be written).
- **Architectural decisions become ADRs before implementation.** If a task
  forces a decision that will affect future work, write the ADR first.

## Where things live

```
FluentLoop/
├── PRD.md                        Product requirements (verbatim).
├── README.md                     Project overview, quick links.
├── AGENTS.md                     This file. Durable rules.
├── CLAUDE.md                     Thin Claude Code entrypoint, imports AGENTS.md.
├── SECURITY.md                   Threat model, secrets policy, privacy disclosure.
├── CHANGELOG.md                  Versioned release notes.
├── CONTRIBUTING.md               Dev setup, test commands, ADR-first rule.
├── LICENSE                       MIT.
├── .env.example                  Environment template. Never put real values here.
├── .gitignore
├── .pre-commit-config.yaml       Local hooks: secret scan + ruff.
├── .claude/
│   └── settings.json             Permissions for Claude Code in this project.
├── .github/
│   └── workflows/ci.yml          GitHub Actions: secret scan + ruff + pytest.
├── docs/
│   ├── README.md                 Doc index.
│   ├── architecture.md           Tech architecture (Telegram, SQLite, scheduler, AI).
│   ├── testing.md                Standard test gate and what tests cover.
│   ├── adr/                      Architecture decision records (0002-0019, 0009 reserved).
│   ├── features/                 31 numbered epics + EPIC-16..21 overview.
│   ├── user-guide.md             Learner guide and learning-loop map.
│   ├── material-upload-guide.md  Upload formats and LLM prep prompt.
│   ├── runbooks/                 Operational procedures.
│   ├── curriculum/               Generated B2/B2+ lesson catalog.
│   └── build-log/                Autonomous-build journal (frozen history).
├── migrations/                   Alembic schema migrations.
├── scripts/                      Deploy, smoke, seed, and operational helpers.
├── secrets/                      Local-only confidential data (gitignored).
├── data/                         Runtime artifacts: SQLite, sessions, backups (gitignored).
├── src/fluentloop/               Python package — bot, db, ai, llm, learning engine.
│   └── seeds/                    Shipped starter words and reviewed question pack.
├── ansible/                      Deploy playbooks (placeholder for future deployment epic).
└── tests/                        Pytest suite; see tests/README.md.
```

## Verification commands

Used by agents and humans to confirm a change is safe:

```bash
# Structure & sanity
find . -maxdepth 3 -type f | sort
ls docs/features/EPIC-*.md | wc -l    # 31 numbered epics + EPIC-16..21 overview

# No secrets staged
python scripts/secret_scan.py
git diff --cached | grep -E '(BOT_TOKEN|API_KEY|sk-[A-Za-z0-9]{20})' && echo "LEAK!" || echo "clean"

# Style and tests
ruff check src tests scripts
pytest -q
```

## Working with the PRD and epic files

- The PRD is the *what*. Epic files are the *how*. Don't duplicate PRD content
  into epic files — link to the relevant section.
- If reality diverges from the PRD (e.g. a constraint forces a change), update
  the PRD first, then the epic, then the code.
- An epic file may be in `Status: Planned`, `In progress`, `Done`, or
  `Deferred`. Update the status when you start or finish work.
- New ideas that don't fit the existing epics → add a P1/P2 entry to PRD §6
  first; only carve out a new epic file once scope is concrete enough to
  estimate.

<!-- lean-ctx -->
## lean-ctx

Prefer lean-ctx MCP tools over native equivalents for token savings.
Full rules: @LEAN-CTX.md
<!-- /lean-ctx -->
