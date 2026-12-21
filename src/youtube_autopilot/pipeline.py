from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import DEPARTMENTS, Settings
from .errors import QAError
from .org.handlers import METHOD_NAMES, DepartmentHandlers, create_context
from .utils import utc_now, write_json


class LinearPipeline:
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
            context = create_context(self.run_id, video_id, channel["name"], "linear", self.settings, video_dir)
            write_json(video_dir / "org_context.json", context["org_context"])
            results.append(self._run(context, handlers))
        return results

    def _run(self, context: dict[str, Any], handlers: DepartmentHandlers) -> dict[str, Any]:
        index = 0
        try:
            while index < len(DEPARTMENTS):
                department = DEPARTMENTS[index]
                result = getattr(handlers, METHOD_NAMES[department])(context)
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
        return {
            "run_id": context["run_id"],
            "video_id": context["video_id"],
            "channel": context["channel"],
            "video_dir": str(context["video_dir"]),
            "status": context["org_context"]["status"],
            "trend_id": context["org_context"].get("trend_id"),
            "qa_status": context["_qa"]["status"],
            "human_approval": "pending",
            "upload_attempted": False,
        }
