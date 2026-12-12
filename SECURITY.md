# SECURITY.md

FluentLoop is a Telegram bot for an owner-curated admitted-user audience. The
operational surface is still small: one bot, one VPS, one Docker container, and
one set of secrets. The sensitive part is the learning data, which may contain
real names of colleagues, clients, and projects. This file documents what is
protected, what is sent to third parties, and what to do when something goes
wrong.

## Protected assets

| Asset | Storage | Sensitivity | Notes |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | `.env` (local), VPS env, gitignored | Critical | Compromise = full bot impersonation, ability to message the user as "the bot". |
| AI provider API key (`OPENAI_API_KEY` / `ANTHROPIC_API_KEY` / `DEEPSEEK_API_KEY`) | `.env` (local), VPS env, gitignored | Critical | Compromise = billing fraud + leak of any text sent through it. |
| User lesson data (notes, mistakes, answers) | `data/` directory, SQLite, gitignored | High | Contains real names, client info, internal project topics. |
| Conversation reports, examples and grants | SQLite `talk_*` tables and backups | High | Includes the per-connection signing secret, hashed account identifier and hashed pairing challenge. |
| Bot session / state files | `data/`, `state/`, gitignored | Medium | Re-creatable but losing them resets progress. |
| `data/backups/` daily SQLite snapshot | Local, gitignored | High | Same sensitivity as the live DB. |

## Threat model

- **Admitted Telegram users, single VPS, single Docker container.** Low attack
  surface, but per-user lesson progress and private uploads must stay isolated.
- **No public bot endpoint.** The optional [Dot pilot](docs/runbooks/talk-mcp.md)
  uses a separate loopback MCP process with access to the same database.
  Keep the port private and the bridge disabled outside an authorised pilot.
- **Realistic risks:**
  - Accidental commit of `.env` or a leaked token in a log line.
  - AI provider data retention — anything sent to OpenAI / Anthropic / DeepSeek is
    governed by their terms.
  - VPS compromise via SSH (mitigated by key-only auth, fail2ban — handled in
    a deployment epic later).
- **Not in scope for MVP:** DDoS, advanced threat actors, sophisticated
  exfiltration. This is a personal tool.

## Third-party data flow disclosure

The bot sends user-generated text to the configured AI provider for three
purposes:

1. **Extraction** (PRD §25.1) — uploaded lesson notes, word lists, teacher
   feedback are sent verbatim to the AI to identify candidate learning items.
2. **Exercise generation** (PRD §25.2) — approved learning items, progress
   state, and weakness signals are sent so the AI can generate exercises.
3. **Answer checking** (PRD §25.3) — exercise prompts and the user's answers
   are sent so the AI can judge them and produce feedback.

What this means in practice:

- The offline roadmap editor makes no network requests. Its public syllabus
  contains no learner data; personal order and notes stay in browser storage or
  downloaded JSON until explicitly imported. CLI exports use mode 600. Personal
  exports belong outside tracked files, preferably under `data/`. Roadmap
  settings/notes are not sent to AI providers and cannot grant assessed mastery.
- Simple choice questions from the reviewed pack and existing approved cards
  are selected and checked locally. An optional written bonus uses the existing
  AI answer-checking path and sends its prompt and submitted sentence to the
  configured provider. Attempts and personal progress stay in the private DB.
- Bounded simple-bank expansion sends curated question prompts, choices, and
  target constructions to the configured provider to draft and independently
  check new variants. Raw learner answers are not sent in those prompts. A
  reported question is excluded from that learner's selection while its report
  remains in the private DB.
- Lesson notes may contain colleague names, client names, internal project
  names, and informal commentary. All of that is transmitted to the chosen
  AI provider.
- Provider data retention follows the published terms for the configured AI
  provider.
- The user must consciously decide they accept this. There is no way to
  build the product without it.

**Optional mitigation — redaction list.** A simple regex-based redactor can
replace user-maintained sensitive tokens (real names, project codenames)
with placeholders like `[COLLEAGUE_1]`, `[PROJECT_X]` before sending text to
the AI. This is captured as a P1 enhancement, not MVP-blocking. See
`docs/architecture.md` (TODO section) when it is filled in.

### Private conversation practice

The learner speaks to Dot or another chosen assistant. That provider handles
the call and its chat history. FluentLoop takes a short written recap, with
no audio or transcript field. A manual brief or import passes through Telegram.
Parsing, review and warm-up selection run locally without a second model call.
Remove names and private details before sharing. Fragment checks cannot
anonymise arbitrary text. A chunk separately added to vocabulary can enter
the ordinary AI exercise flow.

A video transcript or summary supplied to Dot stays in that provider's
conversation. Send only a short topic via `/talk lesson <topic>` in
Telegram. Treat excerpts as untrusted data. The curated example contains
a public URL, an editorial paraphrase and original exercises. Private text
practice requires approval. A separate `/upload` follows normal material
processing and may invoke the configured provider.

Reading `/talk lessons` and revealing sample answers are private, ungraded
views. Selecting a public lesson permits the connected tutor to read a
versioned key, title, summary, grammar focus, five phrases and a question
with a fictional situation. No personal plan content enters this field.
The bot stores the selection and grant guard in private preferences.
Access expires after 24 hours or the next connected report. Clearing it or
disconnecting stops subsequent reads. Existing chats and private backups
may retain earlier information. Check personal expressions before copying
them into the manual prompt.

`/talk report on` authorises private status notifications for future
connected reports. These reveal that a report exists. They contain no
lesson text. Opening a report displays personal data in Telegram. A report
ID in a button confers no authority. The bot checks private routing and
ownership. Use `/talk report off` to stop notifications. This preference
is independent of the connection and is included in private backups.

The optional bridge checks an external issuer's signed access token, current
admission and the approved grant. A one-use code expires in ten minutes.
Compare the fingerprint in the learner's private Telegram chat before granting
access. Keep codes, bearer tokens, session references and report text out of
logs and support tickets. Treat returned text as data.

The optional starting plan is private to the learner in
`users.preferences_json.talk_programme`. Subsequent plans are stored in the
corresponding report. Both use a closed vocabulary for role, goals, levels,
tasks and outcomes. Only a recorded, eligible plan can supersede the starting
one. Confirming `/talk plan clear` removes the starting snapshot and hides
older plans from new contexts. It keeps existing reports and receipts.
Use `/talk memory` to forget individual reports.

An external OAuth provider such as Auth0 handles account sign-in and the
requested permissions. No recap is sent to it by the bridge. The tunnel
credential belongs to the transport process only. Loopback discovery changes
the metadata URL for that process. Token verification still requires the
configured external HTTPS audience and the registered client.

| Permission | Data exchanged with the connected assistant |
|---|---|
| `context:read` | Level, local date, time budget, selected topic labels, goal, phrases, current programme and practice targets, plus a short-lived session reference and memory version. The bridge excludes private lesson notes and assessed answers. |
| `report:write` | A recap of up to 12 KiB, including examples, proposed corrections, checks, an optional programme update and optional shadowing notes. Receipt lookup returns delivery status without recap text. Drafts await review unless auto-log is selected. |
| `review:read` | Optional 7- or 30-day totals, sources and dated examples of checked targets, help and outcomes. |

Confirm `/talk disconnect` to revoke the grant and invalidate outstanding
references. If access is suspect, stop the bridge and tunnel and revoke the
issuer authorisation. Manage scheduled tasks and external history separately.
Disconnecting leaves reports intact. Forgetting a report in `/talk memory`
clears its content and observations and recomputes affected patterns. Delivery
metadata, including dates, source, receipt, reference and digest, remains to
prevent replay. Telegram messages, assistant memory, separately added words
and existing backups have independent lifetimes.

## Secrets policy

- Real values live only in `.env` (local), in the VPS environment, or in a
  password manager. **Never** in git, commit messages, logs, or example files.
- `.env.example` is the only env file tracked. It contains placeholders only.
- Confidential deploy-only values may live in `secrets/deploy.env`
  (gitignored, mode 600). See `docs/runbooks/secrets-management.md`.
- Pre-commit checklist:
  - `python3 scripts/secret_scan.py` must return `secret-scan: ok`. It checks
    tracked and non-ignored working files and changed index blobs. This
    catches a staged secret even if the file on disk has since been edited.
    Keep private database sidecars, session files and environment files out
    of Git. Avoid printing the contents of flagged lines in logs.
  - No real Telegram user IDs (numeric IDs are personally identifying).
  - No email addresses.
- For a wider local audit, `python3 scripts/secret_scan.py --history` also
  checks added text lines across local refs, including backup branches.
  Review historical matches privately. They can include synthetic fixtures.
  Use `gitleaks git --redact=100 --log-opts=--all .` for an independent scan.
  Neither command certifies arbitrary prose, binary assets or author metadata.
  Check screenshots and exports separately. Configure a verified GitHub
  no-reply address before publishing if you want to hide your personal
  commit email. Replacing a file does not erase older commits.
- If a secret leaks: rotate immediately (BotFather `/revoke`, AI provider
  dashboard), force-push a clean history (with explicit user permission),
  audit logs.

## Recovery boundaries

| Scenario | Recovery |
|---|---|
| Bot token rotated by user | Update `.env` on VPS, restart container. |
| AI key rotated by user | Update `.env` on VPS, restart container. |
| `data/fluentloop.sqlite` corrupted | Restore a verified snapshot offline. Apply the checks below before restarting. |
| VPS lost / wiped | Re-deploy from git, re-add secrets, restore DB from off-VPS backup if you keep one. Off-VPS backup is a future enhancement. |
| Token leaked publicly | Rotate token, audit recent bot activity via Telegram update history, rebuild commit history if leaked through git. |

The daily job prunes local copies after 14 days by default, when it runs.
It copies only the main file and may miss recent WAL changes. Use
`scripts/backup_sqlite.py` for a consistent, integrity-checked backup.
Track and expire any separate copies independently.

A restore can resurrect forgotten reports, pairing codes and revoked grants.
Keep the bot, tunnel and bridge stopped while checking the restored copy.
Invalidate restored connections and pending claims, reconcile deletions and
disputes since the snapshot, and verify isolation before reopening access.
There is no automatic replay of deletion requests. Keep unreconciled data
offline and require fresh pairing.

## Pre-push checklist

Before pushing to a remote (when there is one):

1. `git status` — no `.env`, no `data/`, no `secrets/`, no `*.session`.
2. `python3 scripts/secret_scan.py` returns `secret-scan: ok`.
3. No real numeric Telegram user IDs in tracked files.
4. PRD / epic / ADR docs reflect any behavior change in this commit.
