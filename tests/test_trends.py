from __future__ import annotations

import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from youtube_autopilot.errors import ProviderError
from youtube_autopilot.models import Trend
from youtube_autopilot.trends import TrendFetcher
from tests.helpers import make_channel, make_settings, make_trend


RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss><channel>
<item><title>Example headline - Example Source</title><link>https://example.com/story</link><pubDate>Fri, 02 Jan 2026 03:04:05 GMT</pubDate><source url="https://example.com/">Example Source</source></item>
<item><title></title><link>not-a-url</link></item>
</channel></rss>"""


class TrendTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.settings = make_settings(self.root)
        self.fetcher = TrendFetcher(self.settings, make_channel())

    def tearDown(self):
        self.temporary.cleanup()

    def test_rss_parser_extracts_real_source_fields(self):
        with patch.object(self.fetcher, "_request", return_value=RSS):
            trends = self.fetcher._google_news_rss()
        self.assertEqual(len(trends), 1)
        self.assertEqual(trends[0].title, "Example headline")
        self.assertEqual(trends[0].source, "Example Source")
        self.assertEqual(trends[0].url, "https://example.com/story")
        self.assertEqual(trends[0].published_at, "2026-01-02T03:04:05+00:00")

    def test_auto_falls_back_to_rss_after_firecrawl_error(self):
        expected = make_trend()
        with patch.dict(os.environ, {"FIRECRAWL_API_KEY": "test-placeholder"}):
            with patch.object(self.fetcher, "_firecrawl", side_effect=ProviderError("unavailable")):
                with patch.object(self.fetcher, "_google_news_rss", return_value=[expected]):
                    with patch.object(self.fetcher, "_write_cache"):
                        trends = self.fetcher.fetch()
        self.assertEqual(trends, [expected])
        self.assertIn("Firecrawl failed", " ".join(self.fetcher.diagnostics))
        self.assertNotIn("test-placeholder", " ".join(self.fetcher.diagnostics))

    def test_network_failure_never_fabricates_trends(self):
        fetcher = TrendFetcher(replace(self.settings, trend_provider="rss"), make_channel())
        with patch.object(fetcher, "_google_news_rss", side_effect=OSError("offline")):
            with self.assertRaises(ProviderError):
                fetcher.fetch()

    def test_explicit_firecrawl_requires_key(self):
        with patch.dict(os.environ, {"TREND_PROVIDER": "firecrawl"}, clear=True):
            settings = make_settings(self.root)
            fetcher = TrendFetcher(settings, make_channel())
            with self.assertRaises(ProviderError):
                fetcher.fetch()

    def test_stale_cache_is_not_used(self):
        trend = make_trend()
        path = self.fetcher._cache_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"fetched_at":"2000-01-01T00:00:00Z","query":"technology","trends":[' + __import__("json").dumps(trend.to_dict()) + ']}', encoding="utf-8")
        self.assertEqual(self.fetcher._read_cache(), [])

    def test_fresh_cache_is_provider_specific(self):
        trend = make_trend()
        self.fetcher._write_cache([trend])
        self.assertEqual(self.fetcher._read_cache(), [trend])
        other_provider = TrendFetcher(replace(self.settings, trend_provider="firecrawl"), make_channel())
        self.assertEqual(other_provider._read_cache(), [])

    def test_trend_rejects_non_http_source(self):
        with self.assertRaises(ProviderError):
            Trend(title="Bad source", url="file:///tmp/story", source="Local", provider="test", query="test")


if __name__ == "__main__":
    unittest.main()
