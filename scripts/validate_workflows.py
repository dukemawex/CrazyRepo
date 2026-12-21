from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    daily = (ROOT / ".github" / "workflows" / "daily.yml").read_text(encoding="utf-8")
    checks = {
        "ci_push": "push:" in ci,
        "ci_pull_request": "pull_request:" in ci,
        "ci_compile": "python -m compileall -q src scripts tests" in ci,
        "ci_tests": "python -m unittest discover -s tests -v" in ci,
        "ci_linear_check": "python -m youtube_autopilot --check" in ci,
        "ci_org_check": "python -m youtube_autopilot --org --check" in ci,
        "daily_manual": "workflow_dispatch:" in daily,
        "daily_schedule": 'cron: "0 5 * * *"' in daily,
        "schedule_guarded": "github.event_name == 'workflow_dispatch'" in daily,
        "daily_matrix": all(f"- {channel}" in daily for channel in ("tech", "science", "finance", "health", "motivation")),
        "five_per_channel": "--count 5" in daily,
        "organizational": "--org" in daily,
        "message_artifacts": "organizational_messages.jsonl" in daily,
        "result_artifacts": "organizational_results.jsonl" in daily,
        "secret_reference": "secrets.FIRECRAWL_API_KEY" in daily,
        "dry_run": 'DRY_RUN: "true"' in daily,
        "private": "PUBLISH_PRIVACY: private" in daily,
        "human_approval": 'REQUIRE_HUMAN_APPROVAL: "true"' in daily,
    }
    print(json.dumps({"status": "pass" if all(checks.values()) else "fail", "checks": checks}, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
