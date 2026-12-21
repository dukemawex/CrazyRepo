from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("scan_secrets", ROOT / "scripts" / "scan_secrets.py")
SCANNER = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(SCANNER)


class SecretScanTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_clean_tree_passes(self):
        (self.root / "README.md").write_text("ordinary documentation")
        self.assertEqual(SCANNER.scan(self.root), [])

    def test_environment_file_is_reported_without_content(self):
        (self.root / ".env").write_text("TOKEN=do-not-print-this")
        findings = SCANNER.scan(self.root)
        self.assertEqual(findings[0]["rule"], "environment_file")
        self.assertNotIn("do-not-print-this", json.dumps(findings))

    def test_private_key_content_is_reported_by_rule_only(self):
        marker = "-----BEGIN " + "PRIVATE KEY-----"
        (self.root / "example.txt").write_text(marker + "\nhidden\n-----END PRIVATE KEY-----")
        findings = SCANNER.scan(self.root)
        self.assertIn("private_key", {item["rule"] for item in findings})
        self.assertNotIn("hidden", json.dumps(findings))

    def test_credential_filename_is_detected(self):
        (self.root / "client_secret.json").write_text("{}")
        findings = SCANNER.scan(self.root)
        self.assertEqual(findings[0]["rule"], "credential_filename")


if __name__ == "__main__":
    unittest.main()
