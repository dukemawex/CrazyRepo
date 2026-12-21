from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
        cls.daily = (ROOT / ".github" / "workflows" / "daily.yml").read_text()

    def test_ci_triggers_and_validation_commands(self):
        self.assertIn("push:", self.ci)
        self.assertIn("pull_request:", self.ci)
        self.assertIn("python -m compileall -q src scripts tests", self.ci)
        self.assertIn("PYTHONPATH=src python -m unittest discover -s tests -v", self.ci)
        self.assertIn("python -m youtube_autopilot --org --check", self.ci)

    def test_daily_matrix_and_count(self):
        for channel in ("tech", "science", "finance", "health", "motivation"):
            self.assertIn(f"- {channel}", self.daily)
        self.assertIn("--count 5", self.daily)
        self.assertIn("--org", self.daily)
        self.assertIn("fail-fast: false", self.daily)

    def test_daily_safety_and_secret_references(self):
        self.assertIn('DRY_RUN: "true"', self.daily)
        self.assertIn("PUBLISH_PRIVACY: private", self.daily)
        self.assertIn('REQUIRE_HUMAN_APPROVAL: "true"', self.daily)
        self.assertIn("secrets.FIRECRAWL_API_KEY", self.daily)
        self.assertNotIn("YT_REFRESH_TOKEN", self.daily)
        self.assertNotIn("YT_CLIENT_SECRET", self.daily)

    def test_schedule_is_guarded_and_audit_artifacts_are_required(self):
        self.assertIn('cron: "0 5 * * *"', self.daily)
        self.assertIn("github.event_name == 'workflow_dispatch'", self.daily)
        self.assertIn("organizational_messages.jsonl", self.daily)
        self.assertIn("organizational_results.jsonl", self.daily)
        self.assertIn("actions/upload-artifact@v4", self.daily)


if __name__ == "__main__":
    unittest.main()
