from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .errors import ProviderError


@dataclass(frozen=True)
class Trend:
    title: str
    url: str
    source: str
    provider: str
    query: str
    published_at: str | None = None
    source_url: str | None = None
    trend_id: str = ""

    def __post_init__(self) -> None:
        title = " ".join(self.title.split())
        parsed = urlparse(self.url)
        if not title or len(title) > 240:
            raise ProviderError("Trend title is empty or exceeds 240 characters")
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ProviderError("Trend source must be a valid HTTP(S) URL")
        if not self.source.strip():
            raise ProviderError("Trend source name is required")
        object.__setattr__(self, "title", title)
        digest = sha256(f"{self.url}\n{title}".encode()).hexdigest()
        object.__setattr__(self, "trend_id", self.trend_id or digest)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trend_id": self.trend_id,
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "source_url": self.source_url,
            "published_at": self.published_at,
            "provider": self.provider,
            "query": self.query,
        }


@dataclass(frozen=True)
class Script:
    channel: str
    channel_display: str
    trend: Trend
    segments: list[str]
    title: str
    description: str
    disclaimer: str
    disclosure: str
    provider: str = "template"

    @property
    def narration_text(self) -> str:
        return " ".join(self.segments)

    @property
    def narration_sha256(self) -> str:
        return sha256(self.narration_text.encode()).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        return {
            "channel": self.channel,
            "channel_display": self.channel_display,
            "provider": self.provider,
            "title": self.title,
            "description": self.description,
            "segments": self.segments,
            "narration_text": self.narration_text,
            "narration_sha256": self.narration_sha256,
            "disclaimer": self.disclaimer,
            "disclosure": self.disclosure,
            "source": self.trend.to_dict(),
            "factual_policy": "Only source-supplied headline and metadata are stated as facts.",
        }


@dataclass(frozen=True)
class VoiceResult:
    wav_path: Path
    provider: str
    duration_seconds: float
    sample_rate: int
    channels: int
    captions: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "wav_path": str(self.wav_path),
            "provider": self.provider,
            "duration_seconds": self.duration_seconds,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "captions": self.captions,
        }
