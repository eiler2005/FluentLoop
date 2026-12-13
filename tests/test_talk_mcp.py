"""Synthetic MCP client ↔ OAuth-protected ASGI transport, no remote access."""

from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import func, select

from fluentloop import talk_auth, talk_mcp, talk_service
from fluentloop.db.models import TalkObservation, TalkReport, User
from fluentloop.db.session import make_engine, make_session_factory
from fluentloop.users import ensure_user

_ISSUER = "https://issuer.example.invalid/"
_RESOURCE = "https://talk.example.invalid/mcp"
_LOCAL = "http://127.0.0.1:8767/mcp"


@pytest.fixture
def factory(tmp_path, settings, monkeypatch):
    monkeypatch.delenv("FLUENTLOOP_TALK_TUNNEL", raising=False)
    for suffix, value in {
        "MCP_ENABLED": "true",
        "ISSUER": _ISSUER,
        "RESOURCE": _RESOURCE,
        "CLIENT_ID": "test-client",
        "JWKS_URL": _ISSUER + "jwks",
    }.items():
        monkeypatch.setenv("FLUENTLOOP_TALK_" + suffix, value)
    engine = make_engine(f"sqlite:///{tmp_path / 'talk.sqlite'}")
    create = make_session_factory(engine)
    with create.begin() as session:
        ensure_user(session, 123456789, settings)
    yield create
    engine.dispose()


@pytest.fixture
def sign(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    public.update(kid="test-key", alg="RS256", use="sig")
    monkeypatch.setattr(jwt.PyJWKClient, "fetch_data", lambda _: {"keys": [public]})

    def issue(typ="at+jwt", **values):
        now = int(time.time())
        claims = {
            "iss": _ISSUER,
            "sub": "test-subject",
            "aud": _RESOURCE,
            "exp": now + 300,
            "iat": now,
            "scope": "context:read report:write review:read",
            "client_id": "test-client",
            **values,
        }
        return jwt.encode(
            claims,
            key,
            algorithm="RS256",
            headers={"kid": "test-key", "typ": typ},
        )

    return issue


@asynccontextmanager
async def _http(factory, settings):
    app = talk_mcp.create_app(settings, factory)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url=_LOCAL.removesuffix("/mcp"),
        ) as http,
    ):
        yield http


@asynccontextmanager
async def _client(factory, settings, bearer):
    async with _http(factory, settings) as http:
        http.headers["Authorization"] = "Bearer " + bearer
        async with (
            streamable_http_client(_LOCAL, http_client=http) as (read, write, _),
            ClientSession(read, write) as client,
        ):
            await client.initialize()
            yield client


def _begin(factory):
    with factory.begin() as session:
        return talk_auth.begin_pairing(session, session.scalar(select(User)))


def _confirm(factory, mode="auto", review=True):
    with factory.begin() as session:
        user = session.scalar(select(User))
        row = talk_auth.get_connection(session, user)
        assert talk_auth.pairing_pending(row)
        before = talk_auth.guard(row)
        grant = talk_auth.confirm_pairing(session, user, before, mode, review)
        assert grant.subject and grant.mode == mode
        return talk_auth.guard(grant)


def test_talk_requires_explicit_enable_and_https(
    factory, settings, monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("FLUENTLOOP_TALK_MCP_ENABLED")
    with pytest.raises(SystemExit, match="MCP is disabled"):
        talk_mcp.main()
    with pytest.raises(ValueError):
        talk_mcp.create_app(settings, factory)
    with pytest.raises(ValueError):
        _begin(factory)
    monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "true")
    monkeypatch.setenv("FLUENTLOOP_TALK_JWKS_URL", "http://auth.example.invalid/")
    with pytest.raises(ValueError):
        talk_mcp.create_app(settings, factory)


async def test_resource_discovery_and_jwt_validation(factory, settings, sign):
    async with _http(factory, settings) as http:
        challenge = await http.post("/mcp")
        assert challenge.status_code == 401
        path = "/.well-known/oauth-protected-resource/mcp"
        url = _RESOURCE.removesuffix("/mcp") + path
        assert f'resource_metadata="{url}"' in challenge.headers["www-authenticate"]
        metadata = (await http.get(path)).json()
        assert metadata["resource"] == _RESOURCE
        assert metadata["authorization_servers"] == [_ISSUER]
        assert metadata["scopes_supported"] == list(talk_auth.SCOPES)

        for invalid in (
            "bogus",
            sign(typ="JWT"),
            sign(iss="other"),
            sign(aud="other"),
            sign(exp=1),
            sign(sub=""),
            sign(client_id="foreign"),
            sign()[:-8] + "abcdefgh",
        ):
            result = await http.post(
                "/mcp", headers={"Authorization": "Bearer " + invalid}
            )
            assert result.status_code == 401
        http.headers["Authorization"] = "Bearer " + sign(scope="review:read")
        assert (await http.post("/mcp")).status_code == 403
        http.headers["Authorization"] = "Bearer " + sign()
        assert (await http.post("/mcp", content=b"a" * 17000)).status_code == 413
        response = await http.post(
            "/mcp", json={}, headers={"Origin": "https://unrelated.example.invalid"}
        )
        assert response.status_code == 403


async def test_clock_skew_never_extends_access(factory, settings, sign):
    now = int(time.time())
    for token in (sign(iat=now + 3, nbf=now + 3), sign(iat=now)):
        async with _client(factory, settings, token) as client:
            assert len((await client.list_tools()).tools) == 5

    async with _http(factory, settings) as http:
        for token in (
            sign(iat=now + 30),
            sign(nbf=now + 30),
            sign(iat=now - 100, exp=now - 1),
            sign(iat=now - 100, exp=now),
            sign(iat=now + 3, aud="https://another.example.invalid/mcp"),
        ):
            result = await http.post(
                "/mcp", headers={"Authorization": "Bearer " + token}
            )
            assert result.status_code == 401


async def test_tunnel_rewrites_discovery_only(factory, settings, sign, monkeypatch):
    external = "https://example.invalid/v1/mcp/tunnel_example"
    monkeypatch.setenv("FLUENTLOOP_TALK_TUNNEL", "true")
    monkeypatch.setenv("FLUENTLOOP_TALK_RESOURCE", external)
    async with _http(factory, settings) as http:
        url = "http://127.0.0.1:8767/.well-known/oauth-protected-resource/mcp"
        challenge = await http.post("/mcp")
        assert challenge.status_code == 401
        assert f'resource_metadata="{url}"' in challenge.headers["www-authenticate"]
        response = await http.get(url)
        assert response.status_code == 200
        metadata = response.json()
        assert metadata["resource"] == _LOCAL
        assert metadata["authorization_servers"] == [_ISSUER]
        assert metadata["scopes_supported"] == list(talk_auth.SCOPES)
        for audience in (_LOCAL, _RESOURCE, external + "/mcp"):
            result = await http.post(
                "/mcp", headers={"Authorization": "Bearer " + sign(aud=audience)}
            )
            assert result.status_code == 401

    bearer = sign(aud=external, scope="context:read")
    code = _begin(factory)
    async with _client(factory, settings, bearer) as client:
        pair = await client.call_tool("pair_practice_account", {"pair_code": code})
        assert not pair.isError
        _confirm(factory, mode="read", review=False)
        context = await client.call_tool("get_practice_context", {})
        assert not context.isError and context.structuredContent["session_ref"]
        assert context.structuredContent["lesson_brief"]["report_mode"] == "read_only"

    monkeypatch.setenv("FLUENTLOOP_TALK_RESOURCE", _LOCAL)
    with pytest.raises(ValueError, match="Expected HTTPS URL"):
        talk_mcp.create_app(settings, factory)


async def test_authenticated_mcp_roundtrip_and_revoke(factory, settings, sign):
    code = _begin(factory)
    async with _client(factory, settings, sign()) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
        assert set(tools) == {
            "pair_practice_account",
            "get_practice_context",
            "record_practice_session",
            "get_practice_receipt",
            "get_practice_review",
        }
        assert tools["get_practice_context"].annotations.readOnlyHint
        assert not tools["record_practice_session"].annotations.readOnlyHint
        schema = tools["record_practice_session"].inputSchema
        assert "programme" in schema["properties"]
        assert "programme" not in schema["required"]
        assert "ended_at" not in schema["required"]
        assert (await client.call_tool("get_practice_context", {})).isError
        pair = await client.call_tool("pair_practice_account", {"pair_code": code})
        assert pair.structuredContent["status"] == "confirm_in_telegram"
        assert (await client.call_tool("get_practice_context", {})).isError
        assert (
            await client.call_tool("pair_practice_account", {"pair_code": code})
        ).isError
        active = _confirm(factory)
        with factory.begin() as session:
            user = session.scalar(select(User))
            row = talk_auth.get_connection(session, user)
            assert pair.structuredContent["fingerprint"] == row.subject[:12]
            assert not row.challenge_hash
        context = await client.call_tool("get_practice_context", {"minutes": 5})
        assert not context.isError
        ref = context.structuredContent["session_ref"]
        assert row.binding not in str(context)
        payload = {
            "session_ref": ref,
            "source": "dot",
            "ended_at": datetime.now(UTC).isoformat(),
            "topic": "client update",
            "success": "explained a release",
            "chunks": [{"text": "roll it out in stages"}],
        }
        first, replay = await asyncio.gather(
            client.call_tool("record_practice_session", payload),
            client.call_tool("record_practice_session", payload),
        )
        assert first.structuredContent["status"] == "recorded"
        assert first.structuredContent == replay.structuredContent
        receipt = await client.call_tool("get_practice_receipt", {"session_ref": ref})
        assert (
            receipt.structuredContent["receipt"] == first.structuredContent["receipt"]
        )
        assert payload["topic"] not in str(receipt)
        review = await client.call_tool("get_practice_review", {"days": 7})
        assert not review.isError
        invalid = await client.call_tool(
            "record_practice_session", {**payload, "private": "do-not-echo"}
        )
        assert invalid.isError and "do-not-echo" not in str(invalid)
        assert (await client.call_tool("get_practice_context", {"user_id": 1})).isError
        with factory.begin() as session:
            assert session.scalar(select(func.count()).select_from(TalkReport)) == 1
            user = session.scalar(select(User))
            talk_auth.disconnect(session, user, active)
            with pytest.raises(ValueError):
                talk_auth.disconnect(session, user, active)
        assert (
            await client.call_tool("get_practice_receipt", {"session_ref": ref})
        ).isError
        assert (await client.call_tool("get_practice_context", {})).isError
        fresh = _begin(factory)
        assert not (
            await client.call_tool("pair_practice_account", {"pair_code": fresh})
        ).isError
        _confirm(factory)
        assert (
            await client.call_tool("get_practice_receipt", {"session_ref": ref})
        ).isError


@pytest.mark.parametrize(
    ("mode", "expected_status"), [("auto", "recorded"), ("review", "pending")]
)
async def test_two_submissions_one_lesson_next_morning(
    factory, settings, sign, monkeypatch, mode, expected_status
):
    """Recover a missed wrap-up on a fresh client using the original reference."""
    clock = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
    monkeypatch.setattr(talk_service, "utc_now", lambda: clock)
    code = _begin(factory)
    prompts = [
        "Could we change the booking?",
        "It depends on the weather.",
        "Can I move it to next week?",
    ]
    async with _client(factory, settings, sign()) as client:
        pair = await client.call_tool("pair_practice_account", {"pair_code": code})
        assert not pair.isError
        _confirm(factory, mode=mode)
        ctx = await client.call_tool("get_practice_context", {"minutes": 10})
        assert ctx.structuredContent["last_chunks"] == []
        assert ctx.structuredContent["programme"] is None
        original_ref = ctx.structuredContent["session_ref"]
        brief = ctx.structuredContent["lesson_brief"]
        assert brief["report_mode"] == mode
        assert brief["telegram_notifications"] is False
        assert "receipt" in brief["finish"]
        clock += timedelta(minutes=10)
        task = {"scenario": "everyday", "skill": "clarify", "grammar": "questions"}
        programme = {
            "role": "unknown",
            "goals": ["general", "negotiations"],
            "starting_level": "unknown",
            "level_source": "unknown",
            "target_level": "B1",
            "last_session": {**task, "outcome": "assisted"},
            "next_sessions": [
                task,
                {**task, "grammar": "modals"},
                {**task, "scenario": "negotiation"},
            ],
        }
        report = {
            "session_ref": original_ref,
            "source": "dot",
            "ended_at": clock.isoformat(),
            "topic": "a postponed trip",
            "next_goal": "Give a reason without a cue.",
            "chunks": [
                {
                    "text": prompts[0],
                    "speaker": "learner",
                    "help": "none",
                    "result": "used",
                },
                {
                    "text": prompts[1],
                    "speaker": "learner",
                    "help": "supplied",
                    "result": "used",
                },
                {
                    "text": prompts[2],
                    "speaker": "tutor",
                    "help": "model",
                    "result": "shown",
                },
            ],
            "corrections": [
                {
                    "turn": "t1",
                    "key": "depend.on",
                    "kind": "preposition",
                    "heard": "It depends of the weather.",
                    "better": prompts[1],
                }
            ],
            "revisit": [prompts[1]],
            "programme": programme,
        }

    clock += timedelta(minutes=5)
    async with _client(factory, settings, sign()) as client:
        reference = {"session_ref": original_ref}
        missing = await client.call_tool("get_practice_receipt", reference)
        assert missing.structuredContent == {"status": "missing"}
        with factory() as session:
            assert session.scalar(select(TalkReport.id)) is None

        invalid = await client.call_tool(
            "record_practice_session",
            {**report, "programme": {**programme, "note": "do-not-echo"}},
        )
        assert invalid.isError and "do-not-echo" not in str(invalid)
        first = await client.call_tool("record_practice_session", report)
        repeat = await client.call_tool("record_practice_session", report)
        assert first.structuredContent["status"] == expected_status
        assert first.structuredContent["confirmed_events"] == 0
        assert first.structuredContent == repeat.structuredContent
        receipt = await client.call_tool("get_practice_receipt", reference)
        assert receipt.structuredContent == {
            "status": expected_status,
            "receipt": first.structuredContent["receipt"],
            "reports": 1,
        }
    with factory() as session:
        stored = session.scalars(select(TalkReport)).one()
        assert stored.session_ref == original_ref
        assert stored.receipt == first.structuredContent["receipt"]
        assert stored.status == expected_status
        obs = session.scalars(select(TalkObservation)).one()
        assert obs.status == "reported"

    clock += timedelta(days=1)
    async with _client(factory, settings, sign()) as new_client:
        next_day = await new_client.call_tool("get_practice_context", {})
        data = next_day.structuredContent
        assert data["session_ref"] != original_ref and data["local_day"] == "2026-12-13"
        if expected_status == "pending":
            assert data["programme"] is None
            assert data["last_chunks"] == []
            assert data["next_goal"] is None
            return
        assert data["programme"] == programme
        assert data["last_chunks"] == [
            {"text": prompts[1], "help": "supplied"},
            {"text": prompts[0], "help": "none"},
            {"text": prompts[2], "help": "model"},
        ]
        assert data["next_goal"] == report["next_goal"]
        assert "depends of" not in str(next_day)


async def test_live_finish_without_client_clock_can_retry(
    factory, settings, sign, monkeypatch
):
    clock = datetime(2026, 12, 12, 15, 0, tzinfo=UTC)
    monkeypatch.setattr(talk_service, "utc_now", lambda: clock)
    code = _begin(factory)
    async with _client(factory, settings, sign()) as client:
        await client.call_tool("pair_practice_account", {"pair_code": code})
        _confirm(factory, mode="auto")
        with factory.begin() as s:
            user = s.scalar(select(User))
            user.preferences_json = {talk_service.REPORT_AFTER_ID: 0}
        ctx = (await client.call_tool("get_practice_context", {})).structuredContent
        assert ctx["lesson_brief"]["telegram_notifications"] is True
        report = {
            "session_ref": ctx["session_ref"],
            "topic": "a weekend trip",
            "success": "Explained a change to the route.",
        }
        tool = "record_practice_session"
        for invalid in (None, (clock - timedelta(hours=1)).isoformat()):
            assert (
                await client.call_tool(tool, {**report, "ended_at": invalid})
            ).isError
        clock += timedelta(minutes=45)
        first = await client.call_tool(tool, report)
        assert first.structuredContent["status"] == "recorded"
        clock += timedelta(minutes=3)
        retry = await client.call_tool(tool, report)
        assert retry.structuredContent == first.structuredContent
        assert (
            await client.call_tool(tool, {**report, "topic": "a new topic"})
        ).isError
        with factory() as s:
            row = s.scalars(select(TalkReport)).one()
            assert row.ended_at.replace(tzinfo=UTC) == clock - timedelta(minutes=3)


async def test_pairing_expiry_rotated_buttons_and_scope_limits(factory, settings, sign):
    stale = _begin(factory)
    code = _begin(factory)
    with factory.begin() as session:
        user = session.scalar(select(User))
        row = talk_auth.get_connection(session, user)
        stale_guard = talk_auth.guard(row)
    async with _client(factory, settings, sign(scope="context:read")) as client:
        assert (
            await client.call_tool("pair_practice_account", {"pair_code": stale})
        ).isError
        pair = await client.call_tool("pair_practice_account", {"pair_code": code})
        assert not pair.isError
        with factory.begin() as session:
            user = session.scalar(select(User))
            with pytest.raises(ValueError):
                talk_auth.confirm_pairing(session, user, stale_guard, "read")
        with pytest.raises(ValueError):
            _confirm(factory, "auto", False)
        with pytest.raises(ValueError):
            _confirm(factory, "read", True)
        with factory.begin() as session:
            user = session.scalar(select(User))
            row = talk_auth.get_connection(session, user)
            row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
            session.flush()
            with pytest.raises(ValueError):
                talk_auth.confirm_pairing(session, user, talk_auth.guard(row), "read")
        fresh = _begin(factory)
        assert not (
            await client.call_tool("pair_practice_account", {"pair_code": fresh})
        ).isError
        _confirm(factory, "read", False)
        assert not (await client.call_tool("get_practice_context", {})).isError
        assert (await client.call_tool("get_practice_review", {})).isError
    with pytest.raises(ValueError):
        _begin(factory)
    async with _client(factory, settings, sign()) as client:
        assert (await client.call_tool("get_practice_review", {})).isError
        assert (
            await client.call_tool("get_practice_receipt", {"session_ref": "unused"})
        ).isError


async def test_ownership_admission_and_rate_limit(factory, settings, sign, monkeypatch):
    monkeypatch.setattr(
        talk_mcp, "time", SimpleNamespace(monotonic=lambda: 60, time=time.time)
    )
    code = _begin(factory)
    restricted = replace(settings, telegram_allowed_user_id=1)
    async with _client(factory, restricted, sign()) as client:
        assert (
            await client.call_tool("pair_practice_account", {"pair_code": code})
        ).isError
    async with _client(factory, settings, sign()) as client:
        assert not (
            await client.call_tool("pair_practice_account", {"pair_code": code})
        ).isError
        _confirm(factory, "review", True)
        report = await client.call_tool("get_practice_context", {})
        pending = await client.call_tool(
            "record_practice_session",
            {
                "session_ref": report.structuredContent["session_ref"],
                "ended_at": datetime.now(UTC).isoformat(),
                "topic": "lunch",
                "success": "asked for directions",
            },
        )
        assert pending.structuredContent["status"] == "pending"
    async with _client(factory, settings, sign(scope="context:read")) as client:
        ctx = await client.call_tool("get_practice_context", {})
        assert ctx.structuredContent["lesson_brief"]["report_mode"] == "read_only"
        assert (await client.call_tool("get_practice_review", {})).isError
        ref = report.structuredContent["session_ref"]
        assert (
            await client.call_tool("get_practice_receipt", {"session_ref": ref})
        ).isError
    async with _client(factory, restricted, sign()) as client:
        assert (await client.call_tool("get_practice_context", {})).isError
    async with _client(factory, settings, sign(sub="other")) as client:
        assert (await client.call_tool("get_practice_context", {})).isError
        for _ in range(6):
            limited = await client.call_tool(
                "pair_practice_account", {"pair_code": code}
            )
        assert limited.isError and "Rate limit" in str(limited)
    async with _client(factory, settings, sign()) as client:
        monkeypatch.setenv("FLUENTLOOP_TALK_MCP_ENABLED", "false")
        assert (await client.call_tool("get_practice_context", {})).isError
