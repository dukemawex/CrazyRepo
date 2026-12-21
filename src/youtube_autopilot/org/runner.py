from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import DEPARTMENTS, Settings
from ..errors import QAError
from ..utils import append_jsonl, read_json, utc_now, write_json
from .bus import FIFOMessageBus
from .handlers import METHOD_NAMES, DepartmentHandlers, create_context


class OrganizationRunner:
    def __init__(self, settings: Settings, run_dir: Path, run_id: str):
        self.settings = settings
        self.run_dir = run_dir
        self.run_id = run_id

    def run_channel(self, channel: dict[str, Any], count: int) -> list[dict[str, Any]]:
        handlers = DepartmentHandlers(self.settings, channel, self.run_dir, self.run_id)
        results = []
        for index in range(1, count + 1):
            video_id = f"{channel['name']}-{index:02d}"
            video_dir = self.run_dir / channel["name"] / video_id
            context = create_context(self.run_id, video_id, channel["name"], "org", self.settings, video_dir)
            write_json(video_dir / "org_context.json", context["org_context"])
            bus = FIFOMessageBus(video_dir / "organizational_messages.jsonl", video_dir / "organizational_results.jsonl")
            for department in DEPARTMENTS:
                bus.register(department, getattr(handlers, METHOD_NAMES[department]))
            result = self._dispatch(context, bus)
            self._append_aggregate_logs(video_dir)
            results.append(result)
        return results

    def _dispatch(self, context: dict[str, Any], bus: FIFOMessageBus) -> dict[str, Any]:
        index = 0
        try:
            while index < len(DEPARTMENTS):
                department = DEPARTMENTS[index]
                result = bus.send(department, context)
                if department == "Supervisor" and result["status"] == "changes_requested":
                    if context["revision_round"] >= self.settings.max_revision_rounds:
                        raise QAError("QA failed after the approved revision round")
                    context["revision_round"] += 1
                    index = DEPARTMENTS.index("Scripting")
                    continue
                index += 1
        except Exception:
            context["org_context"]["status"] = "failed"
            context["org_context"]["updated_at"] = utc_now()
            write_json(context["video_dir"] / "org_context.json", context["org_context"])
            raise
        public = context["org_context"]
        return {
            "run_id": context["run_id"],
            "video_id": context["video_id"],
            "channel": context["channel"],
            "video_dir": str(context["video_dir"]),
            "status": public["status"],
            "trend_id": public.get("trend_id"),
            "qa_status": context["_qa"]["status"],
            "human_approval": "pending",
            "upload_attempted": False,
        }

    def _append_aggregate_logs(self, video_dir: Path) -> None:
        for name in ("organizational_messages.jsonl", "organizational_results.jsonl"):
            source = video_dir / name
            if not source.is_file():
                continue
            for line in source.read_text(encoding="utf-8").splitlines():
                record = read_json_line(line)
                append_jsonl(self.run_dir / name, record)


def read_json_line(line: str) -> dict[str, Any]:
    import json
    return json.loads(line)
