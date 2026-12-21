from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from youtube_autopilot.org.bus import FIFOMessageBus


class BusTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.bus = FIFOMessageBus(self.root / "messages.jsonl", self.root / "results.jsonl")

    def tearDown(self):
        self.temporary.cleanup()

    def test_fifo_sequence_and_result_logs(self):
        calls = []
        self.bus.register("Research", lambda payload: calls.append("Research") or {"status": "success"})
        self.bus.register("Scripting", lambda payload: calls.append("Scripting") or {"status": "success"})
        payload = {"run_id": "run", "video_id": "video"}
        self.bus.send("Research", payload)
        self.bus.send("Scripting", payload)
        self.assertEqual(calls, ["Research", "Scripting"])
        messages = [json.loads(line) for line in (self.root / "messages.jsonl").read_text().splitlines()]
        results = [json.loads(line) for line in (self.root / "results.jsonl").read_text().splitlines()]
        self.assertEqual([item["sequence"] for item in messages], [1, 2])
        self.assertEqual([item["sequence"] for item in results], [1, 2])

    def test_audit_log_redacts_sensitive_values(self):
        self.bus.register("Research", lambda payload: {"status": "success"})
        sensitive_key = "refresh" + "_token"
        self.bus.send("Research", {"run_id": "run", "api_key": "do-not-log", "nested": {sensitive_key: "also-hidden"}})
        raw = (self.root / "messages.jsonl").read_text()
        self.assertNotIn("do-not-log", raw)
        self.assertNotIn("also-hidden", raw)
        self.assertIn("[REDACTED]", raw)

    def test_handler_error_is_audited(self):
        def fail(payload):
            raise RuntimeError("expected test failure")
        self.bus.register("Research", fail)
        with self.assertRaises(RuntimeError):
            self.bus.send("Research", {"run_id": "run"})
        result = json.loads((self.root / "results.jsonl").read_text().splitlines()[0])
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_type"], "RuntimeError")


if __name__ == "__main__":
    unittest.main()
