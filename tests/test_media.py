from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from youtube_autopilot.media import measure_audio, render_video, write_captions
from youtube_autopilot.models import VoiceResult
from tests.helpers import make_settings


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.settings = make_settings(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def test_ass_captions_have_timings_and_wrapping(self):
        voice = VoiceResult(self.root / "narration.wav", "piper", 2.0, 22050, 1, [{"text": "A caption that wraps across lines", "start": 0, "end": 1.5}])
        path = self.root / "captions.ass"
        write_captions(path, voice)
        content = path.read_text()
        self.assertIn("PlayResX: 1080", content)
        self.assertIn("PlayResY: 1920", content)
        self.assertIn("0:00:00.00", content)
        self.assertIn("0:00:01.50", content)
        self.assertIn(r"\N", content)

    def test_audio_levels_are_parsed(self):
        completed = subprocess.CompletedProcess([], 0, "", "mean_volume: -20.5 dB\nmax_volume: -1.2 dB")
        with patch("youtube_autopilot.media.run_command", return_value=completed):
            levels = measure_audio(self.root / "video.mp4", self.settings)
        self.assertEqual(levels["mean_volume_db"], "-20.5")
        self.assertEqual(levels["max_volume_db"], "-1.2")

    def test_render_command_uses_required_codecs_and_captions(self):
        voice = VoiceResult(self.root / "narration.wav", "piper", 6.0, 22050, 1, [])
        with patch("youtube_autopilot.media.run_command") as command:
            with patch("youtube_autopilot.media.probe_media", return_value={"format": {"duration": "6.0"}}):
                with patch("youtube_autopilot.media.measure_audio", return_value={"mean_volume_db": "-20", "max_volume_db": "-1"}):
                    render_video(self.root / "avatar.png", voice, self.root / "captions.ass", self.root / "video.mp4", self.settings)
        arguments = command.call_args.args[0]
        self.assertEqual(arguments[arguments.index("-c:v") + 1], "libx264")
        self.assertEqual(arguments[arguments.index("-c:a") + 1], "aac")
        self.assertIn("subtitles=", arguments[arguments.index("-vf") + 1])
        self.assertEqual(arguments[arguments.index("-r") + 1], "24")


if __name__ == "__main__":
    unittest.main()
