from __future__ import annotations

from typing import Any

from .config import Settings
from .models import Script


def build_metadata(script: Script, settings: Settings) -> dict[str, Any]:
    return {
        "title": script.title,
        "description": script.description,
        "tags": [script.channel, "Shorts", "source-linked", "synthetic-media"],
        "privacyStatus": settings.publish_privacy,
        "channel": script.channel,
        "source": script.trend.to_dict(),
        "synthetic_media_disclosure": script.disclosure,
        "channel_disclaimer": script.disclaimer,
        "upload_status": "not_uploaded",
        "human_approval": "pending",
        "dry_run": settings.dry_run,
    }
