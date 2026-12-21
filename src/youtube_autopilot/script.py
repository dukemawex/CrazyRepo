from __future__ import annotations

from typing import Any

from .config import Settings
from .errors import ProviderError
from .models import Script, Trend

SYNTHETIC_DISCLOSURE = "Synthetic media: this video uses synthetic narration and original programmatically generated visuals."


def build_script(trend: Trend, channel: dict[str, Any], settings: Settings) -> Script:
    if settings.script_provider != "template":
        raise ProviderError("Only the source-bound template provider is allowed")
    display = channel["display_name"]
    disclaimer = channel["disclaimer"]
    published = trend.published_at or "not supplied by the provider"
    segments = [
        f"{display} news briefing.",
        f"The selected headline is: {trend.title}",
        f"The source is {trend.source}. The publication date is {published}.",
        "Read the full report at the source link in the description.",
        "This video uses synthetic narration and original generated visuals.",
        disclaimer,
    ]
    description = "\n".join([
        f"Source headline: {trend.title}",
        f"Source: {trend.source}",
        f"Published: {published}",
        f"Article: {trend.url}",
        f"Trend provider: {trend.provider}",
        "",
        SYNTHETIC_DISCLOSURE,
        f"Channel disclaimer: {disclaimer}",
        "This source-linked short does not independently verify the headline.",
    ])
    full_title = f"{display}: {trend.title}"
    title = full_title if len(full_title) <= 100 else full_title[:97] + "..."
    return Script(
        channel=channel["name"],
        channel_display=display,
        trend=trend,
        segments=segments,
        title=title,
        description=description,
        disclaimer=disclaimer,
        disclosure=SYNTHETIC_DISCLOSURE,
    )
