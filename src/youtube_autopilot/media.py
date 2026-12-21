from __future__ import annotations

import json
import re
import textwrap
from pathlib import Path
from typing import Any

from .config import Settings
from .models import VoiceResult
from .utils import run_command, write_json


def _ass_time(seconds: float) -> str:
    centiseconds = max(0, round(seconds * 100))
    hours, remainder = divmod(centiseconds, 360000)
    minutes, remainder = divmod(remainder, 6000)
    secs, hundredths = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{hundredths:02d}"


def write_captions(path: Path, voice: VoiceResult) -> None:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,DejaVu Sans,50,&H00FFFFFF,&H000000FF,&H00101010,&H96000000,0,0,0,0,100,100,0,0,3,2,0,2,70,70,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for caption in voice.captions:
        cleaned = caption["text"].replace("{", "").replace("}", "")
        wrapped = textwrap.fill(cleaned, width=30, break_long_words=False, break_on_hyphens=False)
        ass_text = wrapped.replace("\n", r"\N")
        events.append(
            f"Dialogue: 0,{_ass_time(caption['start'])},{_ass_time(caption['end'])},Caption,,0,0,0,,{ass_text}"
        )
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def render_video(avatar: Path, voice: VoiceResult, captions: Path, output: Path, settings: Settings) -> dict[str, Any]:
    caption_filter = str(captions).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    run_command([
        settings.ffmpeg,
        "-y",
        "-loop", "1",
        "-framerate", str(settings.video_fps),
        "-i", str(avatar),
        "-i", str(voice.wav_path),
        "-vf", f"subtitles='{caption_filter}'",
        "-t", f"{voice.duration_seconds:.3f}",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-r", str(settings.video_fps),
        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(output),
    ], timeout=300)
    evidence = {
        "ffprobe": probe_media(output, settings),
        "audio_levels": measure_audio(output, settings),
        "captions_filter_applied": True,
        "video_path": str(output),
    }
    write_json(output.parent / "media.json", evidence)
    return evidence


def probe_media(path: Path, settings: Settings) -> dict[str, Any]:
    result = run_command([
        settings.ffprobe,
        "-v", "error",
        "-show_streams",
        "-show_format",
        "-of", "json",
        str(path),
    ])
    return json.loads(result.stdout)


def measure_audio(path: Path, settings: Settings) -> dict[str, float | str]:
    result = run_command([
        settings.ffmpeg,
        "-hide_banner",
        "-i", str(path),
        "-af", "volumedetect",
        "-f", "null",
        "-",
    ])
    output = result.stderr
    mean = re.search(r"mean_volume:\s*(-?[\d.]+|-inf) dB", output)
    maximum = re.search(r"max_volume:\s*(-?[\d.]+|-inf) dB", output)
    if not mean or not maximum:
        raise ValueError("FFmpeg did not report audio levels")
    return {"mean_volume_db": mean.group(1), "max_volume_db": maximum.group(1)}
