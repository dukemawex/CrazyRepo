from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .config import Settings, dependency_checks, load_channels, validate_generation_count
from .errors import AutopilotError, SafetyError
from .org.runner import OrganizationRunner
from .pipeline import LinearPipeline
from .utils import utc_now, write_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="youtube-autopilot")
    parser.add_argument("--org", action="store_true", help="Use the audited local departmental message bus")
    parser.add_argument("--check", action="store_true", help="Check local configuration and dependencies without generation")
    parser.add_argument("--channel", default="all", help="tech, science, finance, health, motivation, or all")
    parser.add_argument("--count", type=int, help="Videos per channel, from 1 to 5")
    parser.add_argument("--dry-run", action="store_true", help="Render locally without uploading; required for generation")
    parser.add_argument("--output-dir", help="Override the local output directory")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    os.environ.setdefault("DRY_RUN", "true")
    os.environ.setdefault("PUBLISH_PRIVACY", "private")
    os.environ.setdefault("REQUIRE_HUMAN_APPROVAL", "true")
    os.environ.setdefault("MAX_REVISION_ROUNDS", "1")
    if args.output_dir:
        os.environ["OUTPUT_DIR"] = args.output_dir
    run_dir: Path | None = None
    results: list[dict] = []
    try:
        settings = Settings.from_env()
        if args.check:
            checks = dependency_checks(settings, organizational=args.org)
            payload = {
                "status": "pass" if all(item["ok"] for item in checks) else "fail",
                "mode": "org" if args.org else "linear",
                "safety": settings.safety_summary(),
                "checks": checks,
            }
            print(json.dumps(payload, indent=2))
            return 0 if payload["status"] == "pass" else 1
        if not args.dry_run:
            raise SafetyError("Generation requires --dry-run; live operation is disabled")
        channels = load_channels()
        selected = channels if args.channel == "all" else [item for item in channels if item["name"] == args.channel]
        if not selected:
            raise SafetyError(f"Unknown channel: {args.channel}")
        count = args.count if args.count is not None else settings.videos_per_channel
        validate_generation_count(len(selected), count)
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
        run_dir = settings.output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=False)
        manifest = {
            "run_id": run_id,
            "status": "running",
            "mode": "org" if args.org else "linear",
            "created_at": utc_now(),
            "safety": settings.safety_summary(),
            "results": results,
        }
        write_json(run_dir / "run_manifest.json", manifest)
        runner = OrganizationRunner(settings, run_dir, run_id) if args.org else LinearPipeline(settings, run_dir, run_id)
        for channel in selected:
            results.extend(runner.run_channel(channel, count))
            manifest["results"] = results
            write_json(run_dir / "run_manifest.json", manifest)
        manifest["status"] = "dry_run_completed_awaiting_human_review"
        manifest["completed_at"] = utc_now()
        write_json(run_dir / "run_manifest.json", manifest)
        print(json.dumps({
            "status": manifest["status"],
            "run_dir": str(run_dir),
            "results": results,
            "safety": settings.safety_summary(),
            "upload_attempted": False,
        }, indent=2))
        return 0
    except (AutopilotError, OSError, ValueError) as exc:
        if run_dir is not None:
            write_json(run_dir / "run_manifest.json", {
                "run_id": run_dir.name,
                "status": "failed",
                "mode": "org" if args.org else "linear",
                "updated_at": utc_now(),
                "error_type": type(exc).__name__,
                "error": str(exc),
                "results": results,
            })
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
