from __future__ import annotations

import shutil
import wave
from pathlib import Path
from typing import Any

from .config import Settings
from .errors import MediaError, ProviderError
from .models import Script, VoiceResult
from .utils import read_json, run_command, write_json


class VoiceSynthesizer:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._kokoro: Any = None

    def synthesize(self, script: Script, output_dir: Path) -> VoiceResult:
        output_dir.mkdir(parents=True, exist_ok=True)
        if self.settings.tts_provider == "prerecorded":
            result = self._prerecorded(script, output_dir)
        else:
            result = self._synthetic(script, output_dir)
        if not self.settings.min_video_seconds <= result.duration_seconds <= self.settings.max_video_seconds:
            raise MediaError(
                f"Narration duration {result.duration_seconds:.2f}s is outside the supported range "
                f"{self.settings.min_video_seconds}-{self.settings.max_video_seconds}s"
            )
        write_json(output_dir / "voice.json", result.to_dict())
        return result

    def _synthetic(self, script: Script, output_dir: Path) -> VoiceResult:
        parts_dir = output_dir / "voice_parts"
        parts_dir.mkdir(parents=True, exist_ok=True)
        paths = []
        for index, segment in enumerate(script.segments):
            path = parts_dir / f"part_{index:03d}.wav"
            if self.settings.tts_provider == "piper":
                self._piper(segment, path)
            else:
                self._kokoro_synthesize(segment, path)
            paths.append(path)
        return self._combine(parts_dir, paths, script.segments, output_dir, self.settings.tts_provider)

    def _piper(self, text: str, output: Path) -> None:
        executable = shutil.which("piper")
        if not executable:
            raise MediaError("Piper executable is unavailable")
        if not self.settings.piper_model.is_file() or not self.settings.piper_config.is_file():
            raise MediaError("Piper model or configuration is missing")
        run_command([
            executable,
            "--model", str(self.settings.piper_model),
            "--config", str(self.settings.piper_config),
            "--output_file", str(output),
            "--sentence-silence", "0.05",
        ], input_text=text, timeout=180)

    def _kokoro_synthesize(self, text: str, output: Path) -> None:
        try:
            import soundfile as sf
            from kokoro import KPipeline
        except ImportError as exc:
            raise MediaError("Kokoro and soundfile are required for TTS_PROVIDER=kokoro") from exc
        if self._kokoro is None:
            self._kokoro = KPipeline(lang_code="a")
        chunks = []
        sample_rate = 24000
        for result in self._kokoro(text, voice=self.settings.kokoro_voice, speed=1.0):
            chunks.append(result.audio)
            sample_rate = result.sample_rate
        if not chunks:
            raise MediaError("Kokoro returned no audio")
        import numpy as np
        sf.write(output, np.concatenate(chunks), sample_rate)

    def _combine(
        self,
        parts_dir: Path,
        paths: list[Path],
        segments: list[str],
        output_dir: Path,
        provider: str,
    ) -> VoiceResult:
        captions = []
        output = output_dir / "narration.wav"
        current = 0.0
        parameters = None
        with wave.open(str(output), "wb") as target:
            for index, (path, text) in enumerate(zip(paths, segments, strict=True)):
                with wave.open(str(path), "rb") as source:
                    source_format = (source.getnchannels(), source.getsampwidth(), source.getframerate(), source.getcomptype())
                    if parameters is None:
                        parameters = source.getparams()
                        target.setparams(parameters)
                    elif source_format != (parameters.nchannels, parameters.sampwidth, parameters.framerate, parameters.comptype):
                        raise MediaError("Voice parts have inconsistent WAV formats")
                    frames = source.readframes(source.getnframes())
                    duration = source.getnframes() / source.getframerate()
                    target.writeframes(frames)
                captions.append({
                    "text": text,
                    "start": round(current, 3),
                    "end": round(current + duration, 3),
                    "part": str(path.relative_to(output_dir)),
                })
                current += duration
                if index < len(paths) - 1:
                    silence = b"\x00" * int(parameters.framerate * 0.2 * parameters.nchannels * parameters.sampwidth)
                    target.writeframes(silence)
                    current += 0.2
        assert parameters is not None
        return VoiceResult(
            wav_path=output,
            provider=provider,
            duration_seconds=round(current, 3),
            sample_rate=parameters.framerate,
            channels=parameters.nchannels,
            captions=captions,
        )

    def _prerecorded(self, script: Script, output_dir: Path) -> VoiceResult:
        manifest_path = self.settings.prerecorded_manifest
        if not manifest_path or not manifest_path.is_file():
            raise ProviderError("PRERECORDED_MANIFEST is required for prerecorded narration")
        manifest = read_json(manifest_path)
        if manifest.get("narration_sha256") != script.narration_sha256:
            raise ProviderError("Prerecorded WAV does not match the approved narration hash")
        if not manifest.get("authorization"):
            raise ProviderError("Prerecorded WAV lacks an authorization reference")
        source = Path(manifest["wav"])
        if not source.is_absolute():
            source = (manifest_path.parent / source).resolve()
        if not source.is_file():
            raise MediaError("Authorized prerecorded WAV is missing")
        output = output_dir / "narration.wav"
        shutil.copyfile(source, output)
        with wave.open(str(output), "rb") as handle:
            duration = handle.getnframes() / handle.getframerate()
            sample_rate = handle.getframerate()
            channels = handle.getnchannels()
        captions = manifest.get("captions", [])
        if not isinstance(captions, list) or any(not isinstance(item, dict) for item in captions):
            raise ProviderError("Prerecorded caption timings do not match the approved script")
        if [item.get("text") for item in captions] != script.segments:
            raise ProviderError("Prerecorded caption timings do not match the approved script")
        normalized = []
        previous_end = 0.0
        try:
            for item in captions:
                start = float(item["start"])
                end = float(item["end"])
                if start < previous_end or end <= start or end > duration + 0.01:
                    raise ProviderError("Prerecorded caption timings are overlapping or outside the WAV duration")
                normalized.append({"text": item["text"], "start": start, "end": end})
                previous_end = end
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderError("Prerecorded caption timings are invalid") from exc
        return VoiceResult(output, "prerecorded", round(duration, 3), sample_rate, channels, normalized)
