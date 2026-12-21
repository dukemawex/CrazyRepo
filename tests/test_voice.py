from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from youtube_autopilot.errors import MediaError, ProviderError
from youtube_autopilot.script import build_script
from youtube_autopilot.utils import write_json
from youtube_autopilot.voice import VoiceSynthesizer
from tests.helpers import make_channel, make_settings, make_trend, write_tone


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.settings = make_settings(self.root)
        self.script = build_script(make_trend(), make_channel(), self.settings)

    def tearDown(self):
        self.temporary.cleanup()

    def test_wav_combination_preserves_segment_timing(self):
        first = self.root / "parts" / "first.wav"
        second = self.root / "parts" / "second.wav"
        write_tone(first, 1.0)
        write_tone(second, 0.5)
        synthesizer = VoiceSynthesizer(self.settings)
        result = synthesizer._combine(self.root / "parts", [first, second], ["first", "second"], self.root, "piper")
        self.assertAlmostEqual(result.duration_seconds, 1.7, places=2)
        self.assertEqual(result.captions[0]["start"], 0)
        self.assertAlmostEqual(result.captions[1]["start"], 1.2, places=2)
        self.assertEqual(result.sample_rate, 22050)

    def test_prerecorded_hash_mismatch_is_rejected(self):
        manifest = self.root / "manifest.json"
        write_json(manifest, {"narration_sha256": "wrong", "authorization": "test", "wav": "voice.wav"})
        settings = replace(self.settings, tts_provider="prerecorded", prerecorded_manifest=manifest)
        with self.assertRaises(ProviderError):
            VoiceSynthesizer(settings).synthesize(self.script, self.root / "out")

    def test_prerecorded_requires_authorization(self):
        wav = self.root / "voice.wav"
        write_tone(wav, 6.0)
        manifest = self.root / "manifest.json"
        write_json(manifest, {"narration_sha256": self.script.narration_sha256, "wav": "voice.wav", "captions": []})
        settings = replace(self.settings, tts_provider="prerecorded", prerecorded_manifest=manifest)
        with self.assertRaises(ProviderError):
            VoiceSynthesizer(settings).synthesize(self.script, self.root / "out")

    def test_authorized_prerecorded_wav_and_timings_are_used(self):
        wav = self.root / "voice.wav"
        write_tone(wav, 6.0)
        captions = [{"text": text, "start": index * 0.9, "end": index * 0.9 + 0.8} for index, text in enumerate(self.script.segments)]
        manifest = self.root / "manifest.json"
        write_json(manifest, {
            "narration_sha256": self.script.narration_sha256,
            "authorization": "test-only-authorization",
            "wav": "voice.wav",
            "captions": captions,
        })
        settings = replace(self.settings, tts_provider="prerecorded", prerecorded_manifest=manifest)
        result = VoiceSynthesizer(settings).synthesize(self.script, self.root / "out")
        self.assertEqual(result.provider, "prerecorded")
        self.assertEqual(result.captions, captions)
        self.assertTrue((self.root / "out" / "narration.wav").is_file())

    def test_overlapping_prerecorded_captions_are_rejected(self):
        wav = self.root / "voice.wav"
        write_tone(wav, 6.0)
        captions = [{"text": text, "start": 0.0, "end": 5.5} for text in self.script.segments]
        manifest = self.root / "manifest.json"
        write_json(manifest, {
            "narration_sha256": self.script.narration_sha256,
            "authorization": "test-only-authorization",
            "wav": "voice.wav",
            "captions": captions,
        })
        settings = replace(self.settings, tts_provider="prerecorded", prerecorded_manifest=manifest)
        with self.assertRaises(ProviderError):
            VoiceSynthesizer(settings).synthesize(self.script, self.root / "out")

    def test_out_of_range_narration_is_rejected(self):
        wav = self.root / "voice.wav"
        write_tone(wav, 1.0)
        captions = [{"text": text, "start": index * 0.1, "end": index * 0.1 + 0.09} for index, text in enumerate(self.script.segments)]
        manifest = self.root / "manifest.json"
        write_json(manifest, {
            "narration_sha256": self.script.narration_sha256,
            "authorization": "test-only-authorization",
            "wav": "voice.wav",
            "captions": captions,
        })
        settings = replace(self.settings, tts_provider="prerecorded", prerecorded_manifest=manifest)
        with self.assertRaises(MediaError):
            VoiceSynthesizer(settings).synthesize(self.script, self.root / "out")


if __name__ == "__main__":
    unittest.main()
