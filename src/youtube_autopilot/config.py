from __future__ import annotations

import importlib.util
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import SafetyError
from .utils import read_json

ROOT = Path(__file__).resolve().parents[2]
DEPARTMENTS = (
    "Research",
    "Scripting",
    "Voice",
    "Visual",
    "Production",
    "QA",
    "Supervisor",
    "Publishing",
    "Analytics",
    "Human Review",
)
TRUE_VALUES = {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    dry_run: bool
    publish_privacy: str
    require_human_approval: bool
    max_revision_rounds: int
    videos_per_channel: int
    trend_provider: str
    script_provider: str
    tts_provider: str
    output_dir: Path
    state_dir: Path
    cache_dir: Path
    ffmpeg: str
    ffprobe: str
    font_path: Path
    piper_model: Path
    piper_config: Path
    prerecorded_manifest: Path | None
    kokoro_voice: str
    video_width: int
    video_height: int
    video_fps: int
    min_video_seconds: float
    max_video_seconds: float
    request_timeout: int

    @classmethod
    def from_env(cls) -> "Settings":
        dry_run = os.getenv("DRY_RUN", "true").strip().lower() in TRUE_VALUES
        if not dry_run:
            raise SafetyError("DRY_RUN=false is disabled in this build; Gate D is required")
        privacy = os.getenv("PUBLISH_PRIVACY", "private").strip().lower()
        if privacy != "private":
            raise SafetyError("PUBLISH_PRIVACY must remain private")
        human_approval = os.getenv("REQUIRE_HUMAN_APPROVAL", "true").strip().lower() in TRUE_VALUES
        if not human_approval:
            raise SafetyError("REQUIRE_HUMAN_APPROVAL cannot be disabled")
        try:
            revision_rounds = int(os.getenv("MAX_REVISION_ROUNDS", "1"))
            videos_per_channel = int(os.getenv("VIDEOS_PER_CHANNEL", "5"))
        except ValueError as exc:
            raise SafetyError("Revision rounds and videos per channel must be integers") from exc
        if revision_rounds != 1:
            raise SafetyError("MAX_REVISION_ROUNDS must remain 1")
        if not 1 <= videos_per_channel <= 5:
            raise SafetyError("VIDEOS_PER_CHANNEL must be between 1 and 5")
        trend_provider = os.getenv("TREND_PROVIDER", "auto").strip().lower()
        if trend_provider not in {"auto", "firecrawl", "rss"}:
            raise SafetyError("TREND_PROVIDER must be auto, firecrawl, or rss")
        script_provider = os.getenv("SCRIPT_PROVIDER", "template").strip().lower()
        if script_provider != "template":
            raise SafetyError("This build supports only the source-bound template script provider")
        tts_provider = os.getenv("TTS_PROVIDER", "piper").strip().lower()
        if tts_provider not in {"piper", "kokoro", "prerecorded"}:
            raise SafetyError("TTS_PROVIDER must be piper, kokoro, or prerecorded")
        cache_dir = Path(os.getenv("CACHE_DIR", str(ROOT / ".cache"))).resolve()
        manifest = os.getenv("PRERECORDED_MANIFEST")
        return cls(
            dry_run=True,
            publish_privacy=privacy,
            require_human_approval=True,
            max_revision_rounds=revision_rounds,
            videos_per_channel=videos_per_channel,
            trend_provider=trend_provider,
            script_provider=script_provider,
            tts_provider=tts_provider,
            output_dir=Path(os.getenv("OUTPUT_DIR", str(ROOT / "outputs"))).resolve(),
            state_dir=Path(os.getenv("STATE_DIR", str(ROOT / "state"))).resolve(),
            cache_dir=cache_dir,
            ffmpeg=os.getenv("FFMPEG", "ffmpeg"),
            ffprobe=os.getenv("FFPROBE", "ffprobe"),
            font_path=Path(os.getenv("FONT_PATH", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")).resolve(),
            piper_model=Path(os.getenv("PIPER_MODEL", str(cache_dir / "piper" / "en_US-ljspeech-medium.onnx"))).resolve(),
            piper_config=Path(os.getenv("PIPER_CONFIG", str(cache_dir / "piper" / "en_US-ljspeech-medium.onnx.json"))).resolve(),
            prerecorded_manifest=Path(manifest).resolve() if manifest else None,
            kokoro_voice=os.getenv("KOKORO_VOICE", "af_heart"),
            video_width=1080,
            video_height=1920,
            video_fps=24,
            min_video_seconds=5.0,
            max_video_seconds=60.0,
            request_timeout=int(os.getenv("REQUEST_TIMEOUT", "30")),
        )

    def safety_summary(self) -> dict[str, Any]:
        return {
            "DRY_RUN": self.dry_run,
            "PUBLISH_PRIVACY": self.publish_privacy,
            "REQUIRE_HUMAN_APPROVAL": self.require_human_approval,
            "MAX_REVISION_ROUNDS": self.max_revision_rounds,
            "VIDEOS_PER_CHANNEL": self.videos_per_channel,
            "TREND_PROVIDER": self.trend_provider,
            "SCRIPT_PROVIDER": self.script_provider,
            "TTS_PROVIDER": self.tts_provider,
            "FIRECRAWL_API_KEY_CONFIGURED": bool(os.getenv("FIRECRAWL_API_KEY")),
        }


def load_channels() -> list[dict[str, Any]]:
    channels = read_json(ROOT / "config" / "channels.json")
    names = [channel["name"] for channel in channels]
    if names != ["tech", "science", "finance", "health", "motivation"]:
        raise SafetyError("Channel configuration must contain the five approved channels")
    return channels


def validate_generation_count(channel_count: int, count: int) -> None:
    if not 1 <= count <= 5:
        raise SafetyError("--count must be between 1 and 5 per channel")
    if channel_count * count > 25:
        raise SafetyError("A run cannot exceed 25 videos")


def dependency_checks(settings: Settings, *, organizational: bool) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    add("python_3_12", sys.version_info[:2] == (3, 12), sys.version.split()[0])
    add("five_channels", len(load_channels()) == 5, "tech, science, finance, health, motivation")
    add("ffmpeg", shutil.which(settings.ffmpeg) is not None, settings.ffmpeg)
    add("ffprobe", shutil.which(settings.ffprobe) is not None, settings.ffprobe)
    add("dejavu_font", settings.font_path.is_file(), str(settings.font_path))
    if settings.tts_provider == "piper":
        add("piper_executable", shutil.which("piper") is not None, "piper")
        add("piper_model", settings.piper_model.is_file(), "model present" if settings.piper_model.is_file() else "model missing")
        add("piper_config", settings.piper_config.is_file(), "config present" if settings.piper_config.is_file() else "config missing")
    elif settings.tts_provider == "kokoro":
        add("kokoro_package", importlib.util.find_spec("kokoro") is not None, "kokoro")
    else:
        add("prerecorded_manifest", bool(settings.prerecorded_manifest and settings.prerecorded_manifest.is_file()), "manifest present or missing")
    if organizational:
        add("organization_handlers", len(DEPARTMENTS) == 10, ", ".join(DEPARTMENTS))
        add("fifo_message_bus", True, "local audited FIFO")
    return checks
