from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from youtube_autopilot.errors import QAError
from youtube_autopilot.org.handlers import DepartmentHandlers, create_context
from youtube_autopilot.org.runner import OrganizationRunner
from youtube_autopilot.utils import read_json
from tests.helpers import make_channel, make_settings


class OrganizationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.settings = make_settings(self.root)
        self.channel = make_channel()
        self.handlers = DepartmentHandlers(self.settings, self.channel, self.root, "run")
        self.context = create_context("run", "tech-01", "tech", "org", self.settings, self.root / "video")

    def tearDown(self):
        self.temporary.cleanup()

    def test_dry_run_publishing_never_uploads(self):
        self.context["_review"] = {"supervisor": {"decision": "pass"}}
        result = self.handlers.publishing(self.context)
        receipt = read_json(self.root / "video" / "publication.json")
        self.assertFalse(result["upload_attempted"])
        self.assertFalse(receipt["upload_attempted"])
        self.assertEqual(receipt["status"], "dry_run_not_uploaded")

    def test_human_review_remains_pending(self):
        self.context["_review"] = {"supervisor": {"decision": "pass"}}
        result = self.handlers.human_review(self.context)
        review = read_json(self.root / "video" / "review.json")
        self.assertEqual(result["status"], "pending")
        self.assertFalse(review["human_review"]["approved"])
        self.assertFalse(review["human_review"]["public_upload_approved"])

    def test_revision_cap_stops_failed_qa(self):
        class FakeBus:
            def __init__(self):
                self.calls = []
            def send(self, department, context):
                self.calls.append(department)
                if department == "Supervisor":
                    return {"status": "changes_requested"}
                return {"status": "success"}
        bus = FakeBus()
        runner = OrganizationRunner(self.settings, self.root, "run")
        with self.assertRaises(QAError):
            runner._dispatch(self.context, bus)
        self.assertEqual(self.context["revision_round"], 1)
        self.assertEqual(bus.calls.count("Scripting"), 2)
        self.assertEqual(bus.calls.count("Supervisor"), 2)


if __name__ == "__main__":
    unittest.main()
