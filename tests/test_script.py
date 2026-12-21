from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from youtube_autopilot.metadata import build_metadata
from youtube_autopilot.script import SYNTHETIC_DISCLOSURE, build_script
from tests.helpers import make_channel, make_settings, make_trend


class ScriptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.settings = make_settings(Path(self.temporary.name))
        self.channel = make_channel()

    def tearDown(self):
        self.temporary.cleanup()

    def test_script_preserves_source_and_disclosures(self):
        trend = make_trend()
        script = build_script(trend, self.channel, self.settings)
        self.assertIn(trend.title, script.narration_text)
        self.assertIn(trend.url, script.description)
        self.assertIn(SYNTHETIC_DISCLOSURE, script.description)
        self.assertIn(self.channel["disclaimer"], script.description)
        self.assertIn("Only source-supplied", script.to_dict()["factual_policy"])

    def test_narration_hash_is_deterministic(self):
        script = build_script(make_trend(), self.channel, self.settings)
        self.assertEqual(script.narration_sha256, build_script(make_trend(), self.channel, self.settings).narration_sha256)
        self.assertNotEqual(script.narration_sha256, build_script(make_trend("Different headline"), self.channel, self.settings).narration_sha256)

    def test_metadata_is_private_and_not_uploaded(self):
        metadata = build_metadata(build_script(make_trend(), self.channel, self.settings), self.settings)
        self.assertEqual(metadata["privacyStatus"], "private")
        self.assertEqual(metadata["upload_status"], "not_uploaded")
        self.assertEqual(metadata["human_approval"], "pending")
        self.assertTrue(metadata["dry_run"])

    def test_long_metadata_title_does_not_truncate_description(self):
        trend = make_trend("A" * 180)
        script = build_script(trend, self.channel, self.settings)
        self.assertLessEqual(len(script.title), 100)
        self.assertIn(trend.title, script.description)


if __name__ == "__main__":
    unittest.main()
