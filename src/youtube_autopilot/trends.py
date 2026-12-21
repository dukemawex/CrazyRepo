from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from .config import Settings
from .errors import ProviderError
from .models import Trend
from .utils import read_json, utc_now, write_json


class TrendFetcher:
    def __init__(self, settings: Settings, channel: dict[str, Any]):
        self.settings = settings
        self.channel = channel
        self.diagnostics: list[str] = []

    def fetch(self, limit: int = 20) -> list[Trend]:
        cached = self._read_cache()
        if cached:
            return cached[:limit]
        errors: list[str] = []
        if self.settings.trend_provider in {"auto", "firecrawl"} and os.getenv("FIRECRAWL_API_KEY"):
            try:
                trends = self._firecrawl()
                if trends:
                    self._write_cache(trends)
                    return trends[:limit]
                errors.append("Firecrawl returned no usable source-linked items")
            except Exception as exc:
                errors.append(f"Firecrawl failed: {exc}")
        elif self.settings.trend_provider == "firecrawl":
            raise ProviderError("TREND_PROVIDER=firecrawl requires FIRECRAWL_API_KEY")
        try:
            trends = self._google_news_rss()
            if not trends:
                raise ProviderError("Google News RSS returned no usable source-linked items")
            self._write_cache(trends)
            self.diagnostics.extend(errors)
            return trends[:limit]
        except Exception as exc:
            errors.append(f"Google News RSS failed: {exc}")
        self.diagnostics.extend(errors)
        raise ProviderError("No real trends available; " + " | ".join(errors))

    def _request(self, request: Request) -> bytes:
        with urlopen(request, timeout=self.settings.request_timeout) as response:
            return response.read()

    def _firecrawl(self) -> list[Trend]:
        api_key = os.environ["FIRECRAWL_API_KEY"]
        payload = json.dumps({
            "query": self.channel["firecrawl_query"],
            "limit": 20,
            "scrapeOptions": {"formats": ["markdown"]},
        }).encode()
        request = Request(
            "https://api.firecrawl.dev/v1/search",
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "YouTubeAutopilot/0.1",
            },
        )
        data = json.loads(self._request(request))
        container = data.get("data", [])
        if isinstance(container, dict):
            items = container.get("web") or container.get("results") or []
        else:
            items = container
        trends = []
        for item in items:
            if not isinstance(item, dict):
                continue
            url = item.get("url") or item.get("link")
            title = item.get("title")
            if not url or not title:
                continue
            try:
                trends.append(Trend(
                    title=str(title),
                    url=str(url),
                    source=str(item.get("source") or urlparse(str(url)).netloc),
                    source_url=item.get("source_url"),
                    published_at=item.get("publishedDate") or item.get("published_at"),
                    provider="firecrawl",
                    query=self.channel["firecrawl_query"],
                ))
            except ProviderError:
                continue
        return self._deduplicate(trends)

    def _google_news_rss(self) -> list[Trend]:
        query = quote(self.channel["query"])
        url = f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
        request = Request(url, headers={"User-Agent": "YouTubeAutopilot/0.1"})
        root = ElementTree.fromstring(self._request(request))
        trends = []
        for item in root.findall(".//item"):
            title = item.findtext("title", default="").strip()
            link = item.findtext("link", default="").strip()
            source_element = item.find("source")
            source = source_element.text.strip() if source_element is not None and source_element.text else urlparse(link).netloc
            suffix = f" - {source}"
            if source and title.endswith(suffix):
                title = title[:-len(suffix)]
            published = item.findtext("pubDate")
            published_at = None
            if published:
                try:
                    parsed = parsedate_to_datetime(published)
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
                    published_at = parsed.astimezone(timezone.utc).isoformat()
                except (TypeError, ValueError):
                    published_at = None
            try:
                trends.append(Trend(
                    title=title,
                    url=link,
                    source=source or "Google News",
                    source_url=source_element.attrib.get("url") if source_element is not None else None,
                    published_at=published_at,
                    provider="google_news_rss",
                    query=self.channel["query"],
                ))
            except ProviderError:
                continue
        return self._deduplicate(trends)

    @staticmethod
    def _deduplicate(trends: list[Trend]) -> list[Trend]:
        unique: dict[str, Trend] = {}
        for trend in trends:
            if len(trend.title) <= 180:
                unique.setdefault(trend.trend_id, trend)
        return list(unique.values())

    @property
    def _cache_path(self):
        return self.settings.cache_dir / "trends" / f"{self.channel['name']}.json"

    def _read_cache(self) -> list[Trend]:
        path = self._cache_path
        if not path.is_file():
            return []
        try:
            data = read_json(path)
            fetched = datetime.fromisoformat(data["fetched_at"].replace("Z", "+00:00"))
            age = datetime.now(timezone.utc) - fetched
            if (
                age.total_seconds() > 21600
                or data.get("query") != self.channel["query"]
                or data.get("provider_mode") != self.settings.trend_provider
            ):
                return []
            return [Trend(**item) for item in data.get("trends", [])]
        except (OSError, ValueError, KeyError, TypeError):
            return []

    def _write_cache(self, trends: list[Trend]) -> None:
        write_json(self._cache_path, {
            "fetched_at": utc_now(),
            "query": self.channel["query"],
            "provider_mode": self.settings.trend_provider,
            "trends": [trend.to_dict() for trend in trends],
        })
