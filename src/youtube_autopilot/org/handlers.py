from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import DEPARTMENTS, Settings
from ..errors import ProviderError, QAError, SafetyError
from ..media import render_video, write_captions
from ..metadata import build_metadata
from ..models import Script, Trend, VoiceResult
from ..qa import run_qa
from ..script import build_script
from ..trends import TrendFetcher
from ..utils import read_json, sha256_file, utc_now, write_json
from ..voice import VoiceSynthesizer
from ..visuals import generate_avatar

METHOD_NAMES = {
    "Research": "research",
    "Scripting": "scripting",
    "Voice": "voice",
    "Visual": "visual",
    "Production": "production",
    "QA": "qa",
    "Supervisor": "supervisor",
    "Publishing": "publishing",
    "Analytics": "analytics",
    "Human Review": "human_review",
}


def create_context(run_id: str, video_id: str, channel: str, mode: str, settings: Settings, video_dir: Path) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "video_id": video_id,
        "channel": channel,
        "mode": mode,
        "video_dir": video_dir,
        "revision_round": 0,
        "org_context": {
            "run_id": run_id,
            "video_id": video_id,
            "channel": channel,
            "mode": mode,
            "status": "running",
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "safety": settings.safety_summary(),
            "revision_round": 0,
            "current_department": None,
            "departments": {name: {"status": "pending"} for name in DEPARTMENTS},
            "artifacts": {},
        },
    }


class DepartmentHandlers:
    def __init__(self, settings: Settings, channel: dict[str, Any], run_dir: Path, run_id: str):
        self.settings = settings
        self.channel = channel
        self.run_dir = run_dir
        self.run_id = run_id
        self.fetcher = TrendFetcher(settings, channel)
        self.voice_synthesizer = VoiceSynthesizer(settings)
        self._trends: list[Trend] | None = None
        self._used_trend_ids: set[str] = set()

    def _mark(self, context: dict[str, Any], department: str, status: str, **artifacts: str) -> None:
        public = context["org_context"]
        public["current_department"] = department
        public["updated_at"] = utc_now()
        public["revision_round"] = context["revision_round"]
        public["departments"][department] = {"status": status, "timestamp": utc_now()}
        public["artifacts"].update(artifacts)
        if "_trend" in context:
            public["trend_id"] = context["_trend"].trend_id
        write_json(context["video_dir"] / "org_context.json", public)

    def research(self, context: dict[str, Any]) -> dict[str, Any]:
        if self._trends is None:
            self._trends = self.fetcher.fetch(limit=20)
        trend = next((item for item in self._trends if item.trend_id not in self._used_trend_ids), None)
        if trend is None:
            raise ProviderError("Not enough unused real trends for the requested count")
        self._used_trend_ids.add(trend.trend_id)
        context["_trend"] = trend
        video_dir = context["video_dir"]
        video_dir.mkdir(parents=True, exist_ok=True)
        write_json(video_dir / "research.json", {
            "selected": trend.to_dict(),
            "available_real_trends": len(self._trends),
            "provider_diagnostics": self.fetcher.diagnostics,
            "fetched_at": utc_now(),
        })
        write_json(self.run_dir / f"{self.channel['name']}-used-trends.json", {
            "run_id": self.run_id,
            "dry_run": True,
            "trend_ids": sorted(self._used_trend_ids),
        })
        self._mark(context, "Research", "success", research="research.json")
        return {"status": "success", "department": "Research", "trend_id": trend.trend_id, "provider": trend.provider}

    def scripting(self, context: dict[str, Any]) -> dict[str, Any]:
        script = build_script(context["_trend"], self.channel, self.settings)
        metadata = build_metadata(script, self.settings)
        context["_script"] = script
        context["_metadata"] = metadata
        write_json(context["video_dir"] / "script.json", script.to_dict())
        write_json(context["video_dir"] / "metadata.json", metadata)
        self._mark(context, "Scripting", "success", script="script.json", metadata="metadata.json")
        return {"status": "success", "department": "Scripting", "narration_sha256": script.narration_sha256}

    def voice(self, context: dict[str, Any]) -> dict[str, Any]:
        voice = self.voice_synthesizer.synthesize(context["_script"], context["video_dir"])
        context["_voice"] = voice
        self._mark(context, "Voice", "success", narration="narration.wav", voice="voice.json")
        return {"status": "success", "department": "Voice", "duration_seconds": voice.duration_seconds, "provider": voice.provider}

    def visual(self, context: dict[str, Any]) -> dict[str, Any]:
        evidence = generate_avatar(self.channel, context["video_dir"] / "avatar.png", self.settings)
        context["_visual"] = evidence
        write_json(context["video_dir"] / "visual.json", evidence)
        self._mark(context, "Visual", "success", avatar="avatar.png", visual="visual.json")
        return {"status": "success", "department": "Visual", "asset_type": evidence["type"]}

    def production(self, context: dict[str, Any]) -> dict[str, Any]:
        captions = context["video_dir"] / "captions.ass"
        write_captions(captions, context["_voice"])
        media = render_video(
            context["video_dir"] / "avatar.png",
            context["_voice"],
            captions,
            context["video_dir"] / "video.mp4",
            self.settings,
        )
        context["_media"] = media
        self._mark(context, "Production", "success", video="video.mp4", captions="captions.ass", media="media.json")
        return {"status": "success", "department": "Production", "video": "video.mp4"}

    def qa(self, context: dict[str, Any]) -> dict[str, Any]:
        report = run_qa(context["video_dir"], context["_script"], context["_metadata"], context["_voice"], self.settings)
        context["_qa"] = report
        self._mark(context, "QA", report["status"], qa="qa.json")
        return {"status": report["status"], "department": "QA", "checks": len(report["checks"])}

    def supervisor(self, context: dict[str, Any]) -> dict[str, Any]:
        report = context["_qa"]
        decision = "pass" if report["status"] == "pass" else "changes_requested"
        review = {
            "run_id": context["run_id"],
            "video_id": context["video_id"],
            "channel": context["channel"],
            "trend_id": context["_trend"].trend_id,
            "qa_status": report["status"],
            "qa_sha256": sha256_file(context["video_dir"] / "qa.json"),
            "revision_round": context["revision_round"],
            "supervisor": {
                "decision": decision,
                "timestamp": utc_now(),
                "public_auto_approval": False,
            },
            "human_review": {
                "status": "pending",
                "approved": False,
                "approval_json": None,
            },
        }
        context["_review"] = review
        write_json(context["video_dir"] / "review.json", review)
        self._mark(context, "Supervisor", decision, review="review.json")
        return {"status": decision, "department": "Supervisor", "revision_round": context["revision_round"]}

    def publishing(self, context: dict[str, Any]) -> dict[str, Any]:
        if not self.settings.dry_run:
            raise SafetyError("Live publishing requires Gate D and is disabled")
        review = context["_review"]
        blocked = review["supervisor"]["decision"] != "pass"
        receipt = {
            "run_id": context["run_id"],
            "video_id": context["video_id"],
            "status": "blocked_by_qa" if blocked else "dry_run_not_uploaded",
            "upload_attempted": False,
            "upload_succeeded": False,
            "privacy": "private",
            "human_approval": "pending",
            "timestamp": utc_now(),
        }
        context["_publication"] = receipt
        write_json(context["video_dir"] / "publication.json", receipt)
        self._mark(context, "Publishing", receipt["status"], publication="publication.json")
        return {"status": receipt["status"], "department": "Publishing", "upload_attempted": False}

    def analytics(self, context: dict[str, Any]) -> dict[str, Any]:
        analytics = {
            "run_id": context["run_id"],
            "video_id": context["video_id"],
            "status": "dry_run_no_metrics",
            "views": None,
            "likes": None,
            "comments": None,
            "note": "No analytics are collected or fabricated during dry-run.",
            "timestamp": utc_now(),
        }
        write_json(context["video_dir"] / "analytics.json", analytics)
        self._mark(context, "Analytics", "success", analytics="analytics.json")
        return {"status": "success", "department": "Analytics", "metrics_collected": False}

    def human_review(self, context: dict[str, Any]) -> dict[str, Any]:
        review = context["_review"]
        review["human_review"] = {
            "status": "pending",
            "approved": False,
            "approval_json": None,
            "public_upload_approved": False,
            "note": "A human must review the exact video and QA timestamp before any later approval workflow.",
        }
        write_json(context["video_dir"] / "review.json", review)
        status = "awaiting_human_review" if review["supervisor"]["decision"] == "pass" else "changes_requested"
        context["org_context"]["status"] = status
        self._mark(context, "Human Review", "pending", review="review.json")
        return {"status": "pending", "department": "Human Review", "approved": False}
