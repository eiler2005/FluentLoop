from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path


def load_secret_scan_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "secret_scan.py"
    spec = importlib.util.spec_from_file_location("secret_scan", path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_secret_scan_placeholder_values_are_safe() -> None:
    scanner = load_secret_scan_module()

    assert scanner.is_placeholder("<telegram-allowed-user-id>")
    assert scanner.is_placeholder("${VPS_HOST:-}")
    assert scanner.is_placeholder("STUB_OVERNIGHT_BUILD")


def test_secret_scan_public_ip_detection() -> None:
    scanner = load_secret_scan_module()

    assert scanner.is_public_ip(".".join(("93", "184", "216", "34")))
    assert not scanner.is_public_ip("192.168.1.10")
    assert not scanner.is_public_ip("127.0.0.1")


def test_connection_and_identity_findings_do_not_quote_the_value() -> None:
    scanner = load_secret_scan_module()
    for label, value in [
        ("pair_code", "A-b_" * 4),
        ("session_ref", "aB-_" * 20),
        ("refresh_token", "C4_" * 12),
        ("client_secret", "F5x" * 10),
        ("FLUENTLOOP_TALK_CLIENT_ID", "client" * 4),
        ("QWEN_API_KEY", "K7-" * 10),
        ("account", str(123456789 + 100)),
        ("endpoint", ".".join(("93", "184", "216", "34"))),
        ("login", "dev-" + "Z" * 16 + ".eu.auth0.com"),
        ("private_chat", "https://chatgpt.com/dots/" + "f" * 36),
    ]:
        result = scanner.scan_text("sample.md", f'{label}="{value}"')
        assert result and all(value not in finding for finding in result)
    assert not scanner.scan_text("demo.md", 'session_ref="example-session"')
    assert not scanner.scan_text("demo.md", "account=123456789")


def test_git_index_and_private_binary_are_checked_even_after_local_edit(
    tmp_path, monkeypatch
) -> None:
    scanner = load_secret_scan_module()
    monkeypatch.setattr(scanner, "ROOT", tmp_path)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    db = tmp_path / "lesson.sqlite-wal"
    db.write_bytes(b"\x00\xff")
    note = tmp_path / "lesson draft.md"
    code = "U8v_" * 4
    note.write_text(f"pair_code='{code}'", encoding="utf-8")
    subprocess.run(
        ["git", "add", "-f", "--", db.name, note.name], cwd=tmp_path, check=True
    )
    note.write_text("example", encoding="utf-8")
    assert not scanner.scan_file(note)
    assert scanner.scan_file(db)
    result = scanner.scan_staged()
    assert any(db.name in f for f in result)
    assert any(note.name in f for f in result)
    assert all(code not in f for f in result)


def test_history_reports_only_revision_location_and_finding(monkeypatch) -> None:
    from io import StringIO
    from unittest.mock import MagicMock

    scanner = load_secret_scan_module()
    code = "Ab_7" * 4
    log = MagicMock()
    process = log.return_value.__enter__.return_value
    process.returncode = 0
    process.stdout = StringIO(
        "revision abcdefabcdef\n"
        "diff --git a/demo.md b/demo.md\n--- a/demo.md\n+++ b/demo.md\n"
        "@@ -1 +2,2 @@\n-previous\n+hello\n"
        f"+private data pair_code='{code}'\n"
    )
    monkeypatch.setattr(scanner.subprocess, "Popen", log)
    assert scanner.scan_history() == [
        "history:abcdefabcdef:demo.md:3: private connection value"
    ]
