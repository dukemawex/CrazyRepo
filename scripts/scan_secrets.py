from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

EXCLUDED_DIRECTORIES = {".git", ".venv", ".cache", ".tools", "outputs", "state", "__pycache__"}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".mobileprovision"}
CONTENT_RULES = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "oauth_refresh_token": re.compile(r"\"refresh_token\"\s*:\s*\"[^\"]+\""),
    "oauth_client_secret": re.compile(r"\"client_secret\"\s*:\s*\"[^\"]+\""),
    "google_api_key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "google_oauth_access_token": re.compile(r"\bya29\.[0-9A-Za-z_-]+"),
}


def scan(root: Path) -> list[dict[str, str]]:
    findings = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in EXCLUDED_DIRECTORIES for part in path.relative_to(root).parts):
            continue
        relative = path.relative_to(root)
        lower = path.name.lower()
        if path.suffix.lower() in SENSITIVE_SUFFIXES:
            findings.append({"path": str(relative), "rule": "sensitive_file_extension"})
            continue
        if lower == ".env" or (lower.startswith(".env.") and not lower.endswith(".example")):
            findings.append({"path": str(relative), "rule": "environment_file"})
            continue
        if path.suffix.lower() == ".json" and any(marker in lower for marker in ("client_secret", "refresh_token", "oauth_client")):
            findings.append({"path": str(relative), "rule": "credential_filename"})
            continue
        if path.suffix.lower() not in {".py", ".json", ".toml", ".yaml", ".yml", ".txt", ".md", ".xml"}:
            continue
        if path.name == "scan_secrets.py":
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for rule, pattern in CONTENT_RULES.items():
            if pattern.search(content):
                findings.append({"path": str(relative), "rule": rule})
    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    findings = scan(root)
    print(json.dumps({
        "status": "fail" if findings else "pass",
        "findings": findings,
        "note": "Only paths and rule names are reported; sensitive content is never printed.",
    }, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
