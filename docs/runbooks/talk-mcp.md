# Dot and FluentLoop · private MCP pilot

**Default state** — disabled. The Telegram bot can prepare a brief and import
a recap without a plugin. The optional process below serves five tools over
Streamable HTTP on `127.0.0.1:8767`. It never starts a voice call or schedules a job.

Read [ADR-0019](../adr/0019-dot-tutor-bridge.md) and the [privacy and restore
rules](../../SECURITY.md) before sharing any learner data. Keep the pilot on
a disposable profile with invented examples. A successful local test proves
neither mobile call support nor access for a particular workspace.

## 1. Test the transport offline

From the repository root with the development dependencies installed, run

```sh
uv run --extra dev pytest -q tests/test_talk_mcp.py
```

The tests run an MCP client and server in process, sign short-lived test
tokens with an ephemeral key and serve the public key from a fixture. The
database is temporary. No Telegram, Dot, tunnel or real issuer is involved.
The suite checks discovery, authorisation, pairing, replay, revocation,
admission changes and limits.

## 2. Configure a test issuer and a private resource

Use a separate pilot environment with a fresh SQLite file. Set `DB_URL` to
the **same absolute SQLite URL** for the test bot and bridge. Set the same
`TELEGRAM_ALLOWED_USER_ID` in both processes to restrict the pilot to the
tester. With no ID configured the normal bot admission policy applies. The
bridge always needs an existing profile and a grant approved in its private
Telegram chat. Run `uv run --extra talk python -m fluentloop --check` in this
isolated environment to initialise the schema. The bridge does no migrations.

For an existing, versioned **test** database, stop both writers and verify a
WAL-aware backup before applying migration `0005_epic31`. Check the actual
`sqlalchemy.url` in the Alembic configuration you selected. The project's
`alembic.ini` defaults to a relative database path and `migrations/env.py`
does not read `DB_URL`. Use a separate test configuration pointing to the
intended absolute path. Check the current revision, upgrade the copy and
confirm the five `talk_*` tables and the existing lesson count. The bot's
startup creates missing tables but does not stamp an Alembic revision.

FluentLoop is the OAuth resource server. Provision an external authorisation
server and a dedicated registered client using [OpenAI's plugin authentication
guide](https://developers.openai.com/plugins/build/auth) and the
[MCP authorisation specification](https://modelcontextprotocol.io/specification/latest/basic/authorization).
Enable the authorisation code flow with PKCE S256, the current ChatGPT
redirect URLs in the guide, issuer metadata and resource indicators. The
browser and client must be able to reach the issuer. Configure a stable
per-user subject and short-lived access tokens. Keep client secrets at the
issuer and in the plugin's protected authentication settings.

Example values below are placeholders. Enable the first setting in **both**
processes only for the test. The remaining values configure the bridge.

```dotenv
FLUENTLOOP_TALK_MCP_ENABLED=true
FLUENTLOOP_TALK_TUNNEL=false
FLUENTLOOP_TALK_ISSUER=https://issuer.example.invalid/
FLUENTLOOP_TALK_JWKS_URL=https://issuer.example.invalid/jwks
FLUENTLOOP_TALK_RESOURCE=https://talk.example.invalid/mcp
FLUENTLOOP_TALK_CLIENT_ID=example-client
```

- The issuer and audience must match `iss` and `aud` exactly, including the
  trailing slash. Use the same canonical HTTPS resource for OAuth and MCP.
  Pin the issuer's HTTPS signing key set URL in the environment.
- The verifier requires an RS256 access JWT with `kid` and `typ` equal to
  `at+jwt` or `application/at+jwt`. Include `iat`, `exp`, `sub`, `client_id`
  and a space-separated `scope` string. ID tokens and static keys fail.
- Request `context:read` for pairing and every invocation. Include
  `report:write` for report delivery and receipt checks, and `review:read`
  for optional reviews. Request the desired scopes **before pairing**.
  The Telegram menu shows only the permissions available at that point.
- The bridge needs no Telegram bot credentials, model keys or OAuth signing
  key. Avoid sharing the live bot's `.env`. Run in an isolated working
  directory or checkout. Exclude credentials, headers, pairing codes,
  references and learner text from logs and support tickets.

### Optional issuer · Auth0 Free

[Auth0 Free](https://auth0.com/pricing) lists MCP authentication. Verify the
settings below on a dedicated test tenant with [hosted Universal Login](https://auth0.com/docs/authenticate/login/auth0-universal-login).
The bridge stays private. A successful login alone does not grant journal access.

1. Register a [custom API](https://auth0.com/docs/get-started/apis/api-settings).
   Set its Identifier to the exact external `FLUENTLOOP_TALK_RESOURCE`.
   For a tunnel, determine the connector-facing resource in step 3 first.
   Select RS256 and [JWT Profile → RFC 9068](https://auth0.com/docs/get-started/apis/configure-access-token-profile)
   for [`at+jwt` and `client_id`](https://auth0.com/docs/secure/tokens/access-tokens/access-token-profiles).
   Enable [Resource Parameter Compatibility Profile](https://auth0.com/docs/get-started/tenant-settings)
   in tenant advanced settings. An explicit `audience` overrides `resource`.
   Copy `issuer` and `jwks_uri` from the tenant's `/.well-known/openid-configuration`
   into `FLUENTLOOP_TALK_ISSUER` and `FLUENTLOOP_TALK_JWKS_URL` respectively.
2. Register a [dedicated application](https://auth0.com/docs/get-started/applications/application-settings)
   with Authorization Code and PKCE S256. Pin its ID in `FLUENTLOOP_TALK_CLIENT_ID`.
   In step 3 choose [OAuth with pre-registered credentials](https://developers.openai.com/api/docs/guides/custom-mcp-server).
   For a public client use the ID with token endpoint authentication `none`
   and require PKCE. For a confidential client enter its ID and secret only
   in ChatGPT's protected OAuth fields. Copy the
   [exact redirect URI](https://developers.openai.com/plugins/build/auth) from
   the MCP management page to Allowed Callback URLs. It may be specific to the
   connection. Verify PKCE `S256` in discovery and matching `iss` on the callback
   if the issuer advertises RFC 9207. Stop if the client and issuer disagree.
3. Define the three API permissions above. Start with `context:read` alone.
   Verify the granted `scope` string before pairing. For optional
   [refresh tokens](https://auth0.com/docs/secure/tokens/refresh-tokens/get-refresh-tokens),
   enable the app's Refresh Token grant and the API's Allow Offline Access only
   if the client requests `offline_access`. Test again after access token expiry.
   Otherwise expect another login.
4. In step 4 confirm a read succeeds and a write fails. Disconnect, authorise
   `report:write` alongside `context:read` and pair again for a synthetic draft.
   Add `review:read` only for summaries. Verify one receipt on identical retry.
   Run the denial checks in step 5 immediately after `/talk disconnect`.
   Separately [revoke the Auth0 grant](https://auth0.com/docs/secure/tokens/refresh-tokens/revoke-refresh-tokens)
   under Users → test user → Authorized Applications. Already issued access
   tokens can remain valid until expiry.

## 3. Check discovery and the workspace

Start one bridge process using `uv run --extra talk python -m fluentloop.talk_mcp`.
In a second terminal check the local endpoints without sending credentials.

```sh
curl -i -X POST http://127.0.0.1:8767/mcp
curl -i http://127.0.0.1:8767/.well-known/oauth-protected-resource/mcp
```

Expect HTTP 401 with `resource_metadata` in `WWW-Authenticate`, then HTTP 200
with the resource, issuer and scopes. In direct mode (default) both discovery
URLs use the configured HTTPS origin. Adjust the second curl path if the
resource path differs from `/mcp`.

For [OpenAI's OAuth tunnel](https://github.com/openai/tunnel-client/blob/master/docs/architecture.md#oauth-protected-mcp),
set `FLUENTLOOP_TALK_TUNNEL=true` on the bridge and restart it. The local
challenge must point to `http://127.0.0.1:8767/.well-known/oauth-protected-resource/mcp`
and the local metadata must return `resource` equal to `http://127.0.0.1:8767/mcp`.
Check the connector-facing `resource` in Advanced OAuth settings before
sign-in. Some clients still show the loopback address. In that case set
Resource to the unique HTTPS identifier of your private API. Use the same
HTTPS value in `FLUENTLOOP_TALK_RESOURCE` and the issuer's API identifier.
Keep Connection set to Tunnel. Restart the bridge if changed. For example,
`https://example.invalid/v1/mcp/tunnel_example` needs no extra `/mcp`.
Only the external HTTPS audience passes authentication. Keep the same issuer,
JWKS and client ID checks in both modes.

If sign-in succeeds but the connector asks to reconnect, check the issuer
and VPS clocks before repeating the login. Tokens issued more than five
seconds ahead of the server clock are rejected. Expired tokens always fail.
Inspect only status codes and timings. Do not copy tokens or refresh codes
into support messages. Retry the same account to avoid duplicate connections.

For an authorised workspace, check [Platform → Tunnels](https://platform.openai.com/settings/organization/tunnels)
and follow the [Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels).
The operator needs Tunnels Read + Manage to create the tunnel. Selecting
and running it requires Tunnels Read + Use. Provision a runtime key for
the tunnel client separately from learner OAuth. Keep it out of the bot
environment and the teaching package.
Use an outbound tunnel client in the same network namespace, pointed at
`http://127.0.0.1:8767/mcp`. Verify the workspace association, operator
permissions, client readiness and polling. In [ChatGPT web](https://developers.openai.com/plugins/deploy/connect-chatgpt)
select Plugins → + → Add custom MCP server → Connection → Tunnel. Choose the pilot tunnel,
configure OAuth and keep the plugin private. Verify that the client can
discover the canonical resource metadata, complete the issuer's login and
send a resource-bound bearer token. A healthy tunnel alone proves none of
these. Keep the port private and use the manual flow if any step fails.

## 4. Authorise one learner and try a call

1. Install the private MCP connection for the test account. The separate
   [FluentLoop Tutor package](../../plugins/fluentloop-tutor/skills/english-time/SKILL.md)
   supplies the lesson instructions and has no access to the database.
   In the bot's private
   chat choose `/talk connect` → **Получить код**. Send the one-use code
   only to your own Dot for `pair_practice_account`. It expires in ten minutes.
   A replacement invalidates the previous code.
2. Select **Проверить связь** in Telegram. Compare the 12-character fingerprint
   with Dot's result. Choose **Отменить** if it differs or if the request was
   unexpected. The code only stages a request. No read is possible yet.
3. Choose **Чтение** for context only, **С проверкой** to receive drafts,
   or **Автозапись** to record external reports directly. Add **+ обзоры**
   to allow 7- and 30-day summaries. Auto-log still leaves language errors
   unverified. These reports never award mastery.
4. Give Dot the [teacher instructions](../conversation-tutor/dot-teacher.md).
   Ask for a five-minute lesson with an invented scenario. Check that
   `get_practice_context` ran. The returned `session_ref` expires in 24 hours.
   When testing a write-enabled grant, say “Let's wrap up” and check that
   `record_practice_session` returns one receipt with `pending` or `recorded`.
   Inspect `/talk memory`. Confirm one draft in Telegram if applicable.
5. On a timeout ask Dot to call `get_practice_receipt` with the same reference.
   Retry the identical report only on `missing`. If uncertain, inspect Telegram
   before any manual import. A changed, revoked or expired reference requires
   reconciliation. Never assume a write succeeded.
6. Run the separate [device and next-day checks](../conversation-tutor/integration.md).
   Test chat, in-call access, post-call work and scheduled access independently.
   When tools are unavailable, carry the brief into Dot and send the recap
   via `/talk import`.

### Free discussion and version compatibility

Release the Telegram reader and MCP bridge together before accepting
`discussion` in a saved programme. Check that the recording tool advertises
it for both `last_session` and `next_sessions`. Keep a compatible reader
when rolling back. Older clients may keep using their previous scenarios.
Tutor 0.6.0 checks for support before sending the new value. For manual
transfer to an older bot, use a plain recap to preserve the existing plan.

Try “English time. Let's discuss production targets”. Change the subject,
say “I need to finish the project”, then continue past the opening task.
Expect one context read. Ask for a Russian explanation and check that Dot
resumes English. Say “Finish”. With write access, verify one receipt,
one entry in `/talk report` and a discussion step in `/talk plan` after
acceptance. Check a fresh warm-up on the next local day.

## 5. Diagnose and disconnect

| Symptom | Check |
|---|---|
| HTTP 401 | Issuer, signing key reachability, JWT type, audience, registered client and clock. |
| HTTP 403 | `context:read`, Host and Origin. Preserve the supported local or canonical host. |
| HTTP 413 or invalid report | Bound the HTTP body to 16 KiB and the report to 12 KiB. Send short anonymised examples. |
| Tool access denied | Current profile admission, Telegram grant, token scopes and the requested operation. |
| Rate limit | Wait a minute. Per subject and tool, one process permits five pairing attempts or 30 other calls per fixed minute. |
| Stale Telegram button | Open `/talk connect` again and verify the current fingerprint. |

If login succeeds but the connection still needs authentication, compare
the issuer and server clocks before changing scopes. After correcting the
cause, reopen the plugin settings and select **Reconnect** on the primary
account, then **Refresh tools**. Creating a second account can leave an
extra failed connection. Recheck tool access from Dot itself.

Use `/talk disconnect` → **Отключить** to revoke the connection or cancel a
pending claim. Confirm that a subsequent context read and an old receipt
lookup fail. Pair again to change permissions. Data already recorded stays
in the journal. Manage deletion, Dot memory and scheduled work separately.

To end the pilot, revoke the plugin authorisation at the issuer, remove
the plugin, stop the tunnel client and bridge, and turn off the flag in both
environments. Restart the test bot with the flag disabled. Changing an
environment file alone cannot stop a running bridge.

## 6. Roll back without discarding the journal

Turning off the bridge leaves manual import and private history available.
To stop manual imports too, stop the pilot bot and use the prior bot build
with the additional tables left in place. Keep a protected copy for journal
review and follow the [restore procedure](../../SECURITY.md) before restarting
the bridge. Downgrading below `0005_epic31` drops the journal, observations,
patterns, profile revisions and connection grants. Only exercise that path on
a disposable copy. The automated migration test checks preservation of
pre-existing learner data in both directions.

## 7. Operate a private deployment

The [system map](../architecture.md#runtime-topology) shows the three
processes in the private deployment. The bot owns Telegram and its
model configuration. The bridge shares the SQLite directory with the bot
so both see the same WAL and shared memory files. The outbound tunnel
shares the bridge network namespace. The tunnel has no database mount.
No inbound ports are published. Keep bot sessions, backups and exports
inaccessible to the bridge. Verify the allowed profile matches in both
processes without printing its ID.

- Before a migration, stop the tunnel, then both writers and make a
  WAL-aware backup. Start the bot on the migrated database and verify the
  revision. Build the bridge from the same release with the `talk` extra.
  Restarting the bot alone does not update the bridge or the tunnel.
- Before starting the tunnel, run the [local discovery checks](#3-check-discovery-and-the-workspace)
  inside the bridge network namespace. Wait for HTTP 200 on the metadata
  endpoint and HTTP 401 on a credential-free MCP POST. The bot container's
  data-directory health check tells you nothing about bridge readiness.
  If you replaced the bridge container, recreate the tunnel against its new
  network namespace.
- Check the tunnel client's loopback endpoints `/readyz`, `/health/oauth`,
  `/health/harpoon` and `/health/control-plane` on its configured health
  port. Verify the unauthenticated MCP POST still returns 401. Check
  access again from a linked account in Dot chat.
- Track the runtime key expiry separately from user token expiry.
  Before rotation, provision a replacement limited to Tunnels Read and
  Use. Store it privately, recreate the client with the new file mounted
  read-only, verify readiness and a real context read, then retire the
  previous key. Never reuse a model key.

**Verification boundary, 12 December 2026.** A private deployment accepted
the OAuth login and denied journal access before Telegram pairing. After
fingerprint confirmation, Dot chat retrieved the rolling programme and a
seven-day review. A connected report was recorded after a call. A synthetic
test exercised replay, lookup and next-day recall in an isolated database.
Test in-call access and automatic execution on hang-up separately.

## Clip lesson and private notice check

### Telegram command menu and Help

After a bot release, run the following in the configured deployment directory.

```bash
docker compose exec -T fluentloop python scripts/telegram_workspace_maintenance.py --update-pinned-help --dry-run
docker compose exec -T fluentloop python scripts/telegram_workspace_maintenance.py --update-pinned-help
```

Use `--skip-help-refresh` instead of `--update-pinned-help` for a menu-only
update. The legacy command without either flag can unpin messages and post a
new guide. In-place mode checks the latest pin's topic, bot author and title
and never falls back to posting. A skip leaves existing posts alone.

Check `getMyCommands` for both the default and the owner's chat. A compact
override should keep its other commands. If a client still differs, inspect
the [language-specific command scopes](https://core.telegram.org/bots/api#determining-list-of-commands)
before making changes. Never log the token, chat ID or message contents.
In a DM verify that `/task` opens the same three lessons as `/talk lessons`
and `/help` opens a guide with direct navigation. In a group, `/task`
must direct the learner to their DM.

### Reading before a call

1. Ship identical `talk_preparation.py`, `talk_context.py` and both
   `seeds/talk_lesson_ai_habits.json` and `seeds/talk_readers.json` to the
   bot and bridge. Verify the bridge can import its catalogue before changing
   the bot. Tutor 0.5.0 reads the optional field. Older clients can still
   use the copyable prompt. No migration or extra OAuth scope is needed.
2. With a paired test account, open `/talk lessons` and rehearse a question.
   Verify that no personal plan, notification or practice attempt appeared.
   Select a pack. Two context reads should return the same editorial brief.
   Cancel the choice and check that another read omits `prepared_lesson`.
3. Select a different card. Ask Dot in text to use the prepared lesson
   and wait for a call. Verify the title, then place the call manually.
   Check for a changed detail and a pause before giving a model. After
   wrap-up check the receipt and verify the selection has expired. Avoid
   synthetic writes to a real learner's profile.
4. On failure check both catalogue versions, the active grant, age and next
   connected report. Revert to the previous matched images if necessary.
   Earlier versions ignore the optional preference. Keep the database intact.

### Approval and receipt

1. In a private test chat open `/talk lesson`, then the prompt for Dot.
   The preview must not create active items or a receipt. Test activation
   on a disposable account only. The same approval twice returns one plan.
2. Subscribe with `/talk report on`. Old reports stay silent. Submit one
   authorised recap, replay it under the same reference and verify a single
   report. After the next minute tick expect one button in the private chat.
   Its callback must open the correct report even after a later submission.
3. If the button is missing, check `/talk report` and `/talk memory` first.
   Verify admission, subscription, bot connectivity and the `talk_report_tick`
   job. A delivery error after claim does not trigger a retry. Never resend
   a report to reproduce a missing notification. Manual imports do not notify.
4. Disable with `/talk report off`. Confirm existing history remains readable.
   The subscription is separate from the MCP grant. When restoring a database,
   verify learner opt-ins and delivery cursors before enabling the scheduler.
