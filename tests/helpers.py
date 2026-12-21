from __future__ import annotations

import math
import os
import struct
import wave
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from youtube_autopilot.config import Settings
from youtube_autopilot.models import Trend


def make_settings(root: Path, **overrides) -> Settings:
    environment = {
        "DRY_RUN": "true",
        "PUBLISH_PRIVACY": "private",
        "REQUIRE_HUMAN_APPROVAL": "true",
        "MAX_REVISION_ROUNDS": "1",
        "CACHE_DIR": str(root / "cache"),
        "OUTPUT_DIR": str(root / "outputs"),
        "STATE_DIR": str(root / "state"),
    }
    with patch.dict(os.environ, environment, clear=False):
        settings = Settings.from_env()
    return replace(settings, **overrides)


def make_trend(title: str = "A source-linked test headline") -> Trend:
    return Trend(
        title=title,
        url="https://example.com/articles/source-linked-test",
        source="Example Source",
        source_url="https://example.com/",
        published_at="2026-01-02T03:04:05+00:00",
        provider="google_news_rss",
        query="test query",
    )


def make_channel(name: str = "tech") -> dict:
    return {
        "name": name,
        "display_name": name.title(),
        "query": "technology",
        "firecrawl_query": "technology news",
        "disclaimer": "Verify claims with the linked source.",
        "background": "#101D42",
        "accent": "#55D6BE",
    }


def write_tone(path: Path, seconds: float = 1.0, sample_rate: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        frames = bytearray()
        for index in range(int(seconds * sample_rate)):
            value = int(8000 * math.sin(2 * math.pi * 440 * index / sample_rate))
            frames.extend(struct.pack("<h", value))
        handle.writeframes(frames)
