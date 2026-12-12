#!/usr/bin/env python3
"""Repository-specific secret scanner for public-git hygiene.

The scanner is intentionally small and conservative. It checks tracked and
untracked non-ignored text files for FluentLoop's common leak modes: Telegram
tokens and numeric IDs, AI keys, private key markers, public VPS IPs, and
secret-looking env assignments.
"""

from __future__ import annotations

import argparse
import ipaddress
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKIP_PREFIXES = (
    ".git/",
    ".mypy_cache/",
    ".pytest_cache/",
    ".ruff_cache/",
    ".venv/",
    "build/",
    "data/",
    "dist/",
    "feedback_disputes/",
    "logs/",
    "reports/",
    "secrets/",
    "state/",
)

BINARY_SUFFIXES = (
    ".db",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".pyc",
    ".session",
    ".sqlite",
    ".sqlite3",
    ".webp",
)

ALLOW_PUBLIC_IPS = {
    "1.1.1.1",
    "1.0.0.1",
    "8.8.8.8",
    "8.8.4.4",
    "9.9.9.9",
    "149.112.112.112",
}

ALLOW_PUBLIC_IP_FILES: set[str] = set()

SECRET_ENV_NAMES = {
    "ANTHROPIC_API_KEY",
    "DEEPSEEK_API_KEY",
    "OPENAI_API_KEY",
    "QWEN_API_KEY",
    "DASHSCOPE_API_KEY",
    "FLUENTLOOP_TALK_ISSUER",
    "FLUENTLOOP_TALK_JWKS_URL",
    "FLUENTLOOP_TALK_RESOURCE",
    "FLUENTLOOP_TALK_CLIENT_ID",
    "OPENAI_TUNNEL_ID",
    "OPENAI_TUNNEL_KEY",
    "TELEGRAM_API_HASH",
    "TELEGRAM_API_ID",
    "TELEGRAM_ALLOWED_USER_ID",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHANNEL_ID",
    "TELEGRAM_FORUM_GROUP_ID",
    "VPS_HOST",
    "VPS_PORT",
    "VPS_USER",
}

SAFE_ENV_VALUES = {
    "",
    "0",
    "22",
    "false",
    "null",
    "STUB_OVERNIGHT_BUILD",
    "true",
}

PLACEHOLDER_MARKERS = (
    "<",
    ">",
    "example",
    "placeholder",
    "FILL_ME",
    "your-",
)

# Match shapes, never store the production addresses or account IDs in the scanner.
ACCOUNT_RE = re.compile(r"(?<![\w.])\d{9,14}(?![\w.])")
LINK_RE = re.compile(r"https?://[^\s)]+")
TALK_VALUE_RE = re.compile(
    r"""(?ix)\b(?:
        pair_code["']?\s*[:=]\s*["']?[\w-]{16}
        |session_ref["']?\s*[:=]\s*["']?[\w-]{80}
        |(?:access_token|refresh_token|client_secret)["']?\s*[:=]\s*["']?[\w.~-]{20,}
        |bearer\s+[\w.~-]{24,}
        |eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{12,}
        |tunnel_[a-zA-Z0-9_-]{20,}
        |dev-[\w-]{8,}\.[a-z]+\.auth0\.com
        |chatgpt\.com/dots/[\w~-]{20,}
    )(?![\w-])"""
)
BOT_TOKEN_RE = re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{30,}\b")
OPENAI_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")
ANTHROPIC_KEY_RE = re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")
PRIVATE_KEY_RE = re.compile(r"BEGIN (?:(?:OPENSSH|RSA|EC|DSA|ENCRYPTED) )?PRIVATE KEY")
IPV4_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
ENV_ASSIGN_RE = re.compile(r"^\s*([A-Z][A-Z0-9_]+)\s*=\s*['\"]?([^'\"\s#]+)?")
GENERIC_SECRET_ASSIGN_RE = re.compile(
    r"(?i)\b(password|passwd|token|api[_-]?key|private[_-]?key|secret)\s*[:=]\s*['\"]?([^'\"\s#]+)"
)


def git_paths(*args: str) -> list[str]:
    output = subprocess.check_output(["git", *args, "-z"], cwd=ROOT, text=True)
    return [name for name in output.split("\0") if name]


def candidate_files() -> Iterator[Path]:
    for rel in git_paths("ls-files", "--cached", "--others", "--exclude-standard"):
        path = ROOT / rel
        if not path.is_symlink() and path.is_file():
            yield path


def private_path(rel: str) -> bool:
    path = Path(rel)
    name = path.name.lower()
    return (
        path.parts[0] in {"secrets", "data", "state", "reports", "feedback_disputes"}
        or (name.startswith(".env") and name != ".env.example")
        or name.endswith((".key", ".pem"))
        or bool(re.search(r"\.(?:session|db|sqlite3?)(?:-(?:wal|shm|journal))?$", name))
    )


def possible_account(rel: str, line: str) -> bool:
    for number in ACCOUNT_RE.findall(LINK_RE.sub("", line)):
        if number in {"123456789", "100123456789", "1001234567890"}:
            continue
        # Older multi-user tests use adjacent, reversed or repeating dummy IDs.
        if rel.startswith("tests/") and (
            int(number) - 123456789 in {-9, -1, 1}
            or number == "123456789"[::-1]
            or len(set(number)) == 1
        ):
            continue
        return True
    return False


def is_placeholder(value: str) -> bool:
    if value in SAFE_ENV_VALUES:
        return True
    if any(marker in value for marker in PLACEHOLDER_MARKERS):
        return True
    return value.startswith("${") or value.startswith("$")


def is_public_ip(ip: str) -> bool:
    try:
        parsed = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return not (
        parsed.is_private
        or parsed.is_loopback
        or parsed.is_link_local
        or parsed.is_multicast
        or parsed.is_reserved
        or parsed.is_unspecified
    )


def fake_context(line: str) -> bool:
    markers = ("FAKE", "example.invalid", "<", "{{", "placeholder")
    return any(marker in line for marker in markers)


def scan_file(path: Path) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    if private_path(rel):
        return [f"{rel}: private file in git"]
    if rel.startswith(SKIP_PREFIXES) or path.suffix.lower() in BINARY_SUFFIXES:
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []

    return scan_text(rel, text)


def scan_text(rel: str, text: str, start: int = 1) -> list[str]:
    findings: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start):
        if PRIVATE_KEY_RE.search(line):
            findings.append(f"{rel}:{lineno}: private key marker")
        if BOT_TOKEN_RE.search(line):
            findings.append(f"{rel}:{lineno}: Telegram bot token-looking value")
        if OPENAI_KEY_RE.search(line) or ANTHROPIC_KEY_RE.search(line):
            findings.append(f"{rel}:{lineno}: AI API key-looking value")
        if TALK_VALUE_RE.search(line):
            findings.append(f"{rel}:{lineno}: private connection value")
        if possible_account(rel, line):
            findings.append(f"{rel}:{lineno}: possible numeric account ID")
        env_match = ENV_ASSIGN_RE.match(line)
        if env_match:
            key, value = env_match.group(1), env_match.group(2) or ""
            if key in SECRET_ENV_NAMES and not is_placeholder(value):
                findings.append(f"{rel}:{lineno}: real-looking {key} assignment")
        if not rel.endswith(".py"):
            for generic in GENERIC_SECRET_ASSIGN_RE.finditer(line):
                value = generic.group(2) or ""
                if value and not is_placeholder(value) and not fake_context(line):
                    findings.append(f"{rel}:{lineno}: secret-looking assignment")
        if rel not in ALLOW_PUBLIC_IP_FILES:
            for ip in IPV4_RE.findall(line):
                if is_public_ip(ip) and ip not in ALLOW_PUBLIC_IPS:
                    findings.append(f"{rel}:{lineno}: public IPv4 outside allowlist")
        if EMAIL_RE.search(line) and not fake_context(line):
            findings.append(f"{rel}:{lineno}: email address")
    return findings


def scan_staged() -> list[str]:
    """Inspect index blobs even when the working tree has since been edited."""
    findings = []
    for rel in git_paths(
        "diff", "--cached", "--name-only", "--no-renames", "--diff-filter=AMT"
    ):
        if private_path(rel):
            findings.append(f"{rel}: private file in git index")
        elif not rel.endswith(BINARY_SUFFIXES):
            blob = subprocess.check_output(["git", "show", f":{rel}"], cwd=ROOT)
            if b"\0" not in blob:
                findings.extend(scan_text(rel, blob.decode(errors="replace")))
    return findings


def scan_history() -> list[str]:
    """Check added lines in reachable revisions without echoing their contents."""
    findings = []
    cmd = [
        "git",
        "log",
        "--all",
        "--format=revision %H",
        "--no-color",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--unified=0",
        "--diff-merges=first-parent",
        "--",
    ]
    revision = rel = ""
    lineno = 0
    with subprocess.Popen(
        cmd, cwd=ROOT, text=True, errors="replace", stdout=subprocess.PIPE
    ) as log:
        assert log.stdout is not None
        for line in log.stdout:
            if line.startswith("revision "):
                revision = line.split()[1][:12]
            elif line.startswith("diff --git "):
                rel = ""
                lineno = 0
            elif not lineno and line.startswith("+++ b/"):
                rel = line[6:].rstrip("\n")
                if private_path(rel):
                    findings.append(f"history:{revision}:{rel}: private file in git")
                    rel = ""
            elif line.startswith("@@ "):
                lineno = int(line.split()[2][1:].split(",")[0])
            elif rel and lineno and line.startswith("+"):
                for reason in scan_text(rel, line[1:], lineno):
                    findings.append(f"history:{revision}:{reason}")
                lineno += 1
    if log.returncode:
        raise subprocess.CalledProcessError(log.returncode, cmd)
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan FluentLoop for sensitive data.")
    parser.add_argument(
        "--history",
        action="store_true",
        help="also scan added lines across all local git refs",
    )
    args = parser.parse_args()

    findings: list[str] = []
    for path in candidate_files():
        findings.extend(scan_file(path))
    findings.extend(scan_staged())
    findings = list(dict.fromkeys(findings))
    if args.history:
        findings.extend(scan_history())
    if findings:
        print("Potential sensitive data found:", file=sys.stderr)
        for finding in findings:
            print(f"  {finding}", file=sys.stderr)
        return 1
    print("secret-scan: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
