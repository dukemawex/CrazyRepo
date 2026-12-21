from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from youtube_autopilot.metadata import build_metadata
from youtube_autopilot.models import VoiceResult
from youtube_autopilot.qa import run_qa
from youtube_autopilot.script import build_script
from youtube_autopilot.utils import write_json
from tests.helpers import make_channel, make_settings, make_trend


class QATests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.settings = make_settings(self.root)
        self.script = build_script(make_trend(), make_channel(), self.settings)
        self.metadata = build_metadata(self.script, self.settings)
        captions = [{"text": text, "start": index * 1.2, "end": index * 1.2 + 1.0} for index, text in enumerate(self.script.segments)]
        self.voice = VoiceResult(self.root / "narration.wav", "piper", 10.0, 22050, 1, captions)
        for name in ("video.mp4", "narration.wav", "captions.ass", "metadata.json", "script.json", "voice.json"):
            (self.root / name).write_bytes(b"test")
        self.media = {
            "ffprobe": {
                "streams": [
                    {"codec_type": "video", "codec_name": "h264", "width": 1080, "height": 1920},
                    {"codec_type": "audio", "codec_name": "aac"},
                ],
                "format": {"duration": "10.0"},
            },
            "audio_levels": {"mean_volume_db": "-20", "max_volume_db": "-1"},
            "captions_filter_applied": True,
        }
        write_json(self.root / "media.json", self.media)

    def tearDown(self):
        self.temporary.cleanup()

    def test_valid_evidence_passes_qa(self):
        report = run_qa(self.root, self.script, self.metadata, self.voice, self.settings)
        self.assertEqual(report["status"], "pass", report["checks"])
        self.assertFalse(report["qa_disabled"])

    def test_silent_audio_and_wrong_dimensions_fail(self):
        self.media["audio_levels"] = {"mean_volume_db": "-91", "max_volume_db": "-91"}
        self.media["ffprobe"]["streams"][0]["width"] = 720
        write_json(self.root / "media.json", self.media)
        report = run_qa(self.root, self.script, self.metadata, self.voice, self.settings)
        self.assertEqual(report["status"], "fail")
        failed = {item["name"] for item in report["checks"] if not item["passed"]}
        self.assertIn("audible_narration", failed)
        self.assertIn("vertical_h264", failed)

    def test_missing_source_in_description_fails(self):
        self.metadata["description"] = "No source link"
        report = run_qa(self.root, self.script, self.metadata, self.voice, self.settings)
        self.assertEqual(report["status"], "fail")

    def test_empty_captions_fail_without_crashing(self):
        voice = VoiceResult(self.root / "narration.wav", "piper", 10.0, 22050, 1, [])
        report = run_qa(self.root, self.script, self.metadata, voice, self.settings)
        self.assertEqual(report["status"], "fail")
        failed = {item["name"] for item in report["checks"] if not item["passed"]}
        self.assertIn("caption_script_match", failed)
        self.assertIn("caption_timing", failed)


if __name__ == "__main__":
    unittest.main()
