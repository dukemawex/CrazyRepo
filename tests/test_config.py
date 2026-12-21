from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from youtube_autopilot.config import Settings, validate_generation_count
from youtube_autopilot.errors import SafetyError


class SettingsTests(unittest.TestCase):
    def test_safe_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings.from_env()
        self.assertTrue(settings.dry_run)
        self.assertEqual(settings.publish_privacy, "private")
        self.assertTrue(settings.require_human_approval)
        self.assertEqual(settings.max_revision_rounds, 1)
        self.assertEqual(settings.videos_per_channel, 5)

    def test_dry_run_false_is_rejected(self):
        with patch.dict(os.environ, {"DRY_RUN": "false"}, clear=True):
            with self.assertRaises(SafetyError):
                Settings.from_env()

    def test_public_privacy_is_rejected(self):
        with patch.dict(os.environ, {"PUBLISH_PRIVACY": "public"}, clear=True):
            with self.assertRaises(SafetyError):
                Settings.from_env()

    def test_human_approval_cannot_be_disabled(self):
        with patch.dict(os.environ, {"REQUIRE_HUMAN_APPROVAL": "false"}, clear=True):
            with self.assertRaises(SafetyError):
                Settings.from_env()

    def test_revision_rounds_must_be_one(self):
        with patch.dict(os.environ, {"MAX_REVISION_ROUNDS": "2"}, clear=True):
            with self.assertRaises(SafetyError):
                Settings.from_env()

    def test_non_template_script_provider_is_rejected(self):
        with patch.dict(os.environ, {"SCRIPT_PROVIDER": "unsupported"}, clear=True):
            with self.assertRaises(SafetyError):
                Settings.from_env()

    def test_maximum_run_is_25(self):
        validate_generation_count(5, 5)
        with self.assertRaises(SafetyError):
            validate_generation_count(6, 5)

    def test_per_channel_count_is_capped(self):
        with self.assertRaises(SafetyError):
            validate_generation_count(1, 6)
        with self.assertRaises(SafetyError):
            validate_generation_count(1, 0)


if __name__ == "__main__":
    unittest.main()
