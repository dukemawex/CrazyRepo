from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .config import Settings
from .models import Script, VoiceResult
from .utils import read_json, utc_now, write_json


def run_qa(
    video_dir: Path,
    script: Script,
    metadata: dict[str, Any],
    voice: VoiceResult,
    settings: Settings,
) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    required = ["video.mp4", "narration.wav", "captions.ass", "metadata.json", "script.json", "voice.json"]
    check("required_artifacts", all((video_dir / name).is_file() for name in required), ", ".join(required))
    parsed = urlparse(script.trend.url)
    check("real_source_url", parsed.scheme in {"http", "https"} and bool(parsed.netloc), script.trend.url)
    check("source_in_description", script.trend.url in metadata["description"] and script.trend.title in metadata["description"], "headline and article URL")
    check("synthetic_disclosure", metadata["synthetic_media_disclosure"] == script.disclosure and script.disclosure in metadata["description"], "preserved")
    check("channel_disclaimer", metadata["channel_disclaimer"] == script.disclaimer and script.disclaimer in metadata["description"], "preserved")
    check("private_dry_run", settings.dry_run and metadata["privacyStatus"] == "private" and metadata["upload_status"] == "not_uploaded", "private and not uploaded")
    captions_match = [item.get("text") if isinstance(item, dict) else None for item in voice.captions] == script.segments
    try:
        timed = bool(voice.captions) and all(
            0 <= float(item["start"]) < float(item["end"]) for item in voice.captions
        )
        ordered = all(
            float(left["start"]) >= float(right["end"])
            for left, right in zip(voice.captions[1:], voice.captions, strict=False)
        )
        within_duration = bool(voice.captions) and float(voice.captions[-1]["end"]) <= voice.duration_seconds + 0.01
    except (KeyError, TypeError, ValueError):
        timed = ordered = within_duration = False
    check("caption_script_match", captions_match, f"{len(voice.captions)} segments")
    check("caption_timing", timed and ordered and within_duration, "segment-level synchronized timings")
    media_path = video_dir / "media.json"
    media = read_json(media_path) if media_path.is_file() else {}
    probe = media.get("ffprobe", {})
    streams = probe.get("streams", [])
    video_streams = [stream for stream in streams if stream.get("codec_type") == "video"]
    audio_streams = [stream for stream in streams if stream.get("codec_type") == "audio"]
    video_ok = len(video_streams) == 1 and video_streams[0].get("codec_name") == "h264" and video_streams[0].get("width") == 1080 and video_streams[0].get("height") == 1920
    audio_ok = len(audio_streams) == 1 and audio_streams[0].get("codec_name") == "aac"
    check("vertical_h264", video_ok, "1080x1920 H.264" if video_ok else "invalid video stream")
    check("aac_audio", audio_ok, "AAC audio" if audio_ok else "invalid audio stream")
    try:
        duration = float(probe.get("format", {}).get("duration", 0))
    except ValueError:
        duration = 0
    check("supported_duration", settings.min_video_seconds <= duration <= settings.max_video_seconds + 1, f"{duration:.3f}s")
    levels = media.get("audio_levels", {})
    try:
        audible = float(levels.get("max_volume_db", "-inf")) > -50 and float(levels.get("mean_volume_db", "-inf")) > -60
    except ValueError:
        audible = False
    check("audible_narration", audible, str(levels))
    check("caption_filter_applied", media.get("captions_filter_applied") is True, "ASS subtitles burned into video")
    report = {
        "status": "pass" if all(item["passed"] for item in checks) else "fail",
        "timestamp": utc_now(),
        "channel": script.channel,
        "trend_id": script.trend.trend_id,
        "checks": checks,
        "duration_seconds": duration,
        "qa_disabled": False,
    }
    write_json(video_dir / "qa.json", report)
    return report
