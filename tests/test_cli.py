from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from youtube_autopilot.cli import main


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.environment = {
            "DRY_RUN": "true",
            "PUBLISH_PRIVACY": "private",
            "REQUIRE_HUMAN_APPROVAL": "true",
            "MAX_REVISION_ROUNDS": "1",
            "OUTPUT_DIR": str(self.root / "outputs"),
            "CACHE_DIR": str(self.root / "cache"),
        }

    def tearDown(self):
        self.temporary.cleanup()

    def test_linear_check(self):
        with patch.dict(os.environ, self.environment):
            with patch("youtube_autopilot.cli.dependency_checks", return_value=[]):
                output = io.StringIO()
                with redirect_stdout(output):
                    status = main(["--check"])
        self.assertEqual(status, 0)
        self.assertIn('"status": "pass"', output.getvalue())

    def test_org_check_requests_org_dependencies(self):
        with patch.dict(os.environ, self.environment):
            with patch("youtube_autopilot.cli.dependency_checks", return_value=[]) as checks:
                with redirect_stdout(io.StringIO()):
                    status = main(["--org", "--check"])
        self.assertEqual(status, 0)
        self.assertTrue(checks.call_args.kwargs["organizational"])

    def test_generation_requires_dry_run_flag(self):
        with patch.dict(os.environ, self.environment):
            with redirect_stderr(io.StringIO()):
                status = main(["--channel", "tech", "--count", "1"])
        self.assertEqual(status, 1)

    def test_unknown_channel_fails_before_generation(self):
        with patch.dict(os.environ, self.environment):
            with redirect_stderr(io.StringIO()):
                status = main(["--channel", "unknown", "--count", "1", "--dry-run"])
        self.assertEqual(status, 1)

    def test_excess_count_fails_before_generation(self):
        with patch.dict(os.environ, self.environment):
            with redirect_stderr(io.StringIO()):
                status = main(["--channel", "tech", "--count", "6", "--dry-run"])
        self.assertEqual(status, 1)


if __name__ == "__main__":
    unittest.main()
