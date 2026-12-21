# Asset provenance

## Avatars and visuals

All avatars are original geometric images generated at runtime by `src/youtube_autopilot/visuals.py` using Pillow. They do not depict a real person, use a real person's likeness, or incorporate third-party footage, music, or images. Generated avatars and videos are written only to the ignored `outputs/` directory.

## Piper voice

- Provider: local Piper TTS 1.9.2.
- Model: `en_US-ljspeech-medium` from `rhasspy/piper-voices` on Hugging Face.
- Model URL: https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx
- Configuration URL: https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx.json
- Model card: `assets/licenses/piper-ljspeech-medium.MODEL_CARD`.
- Dataset: LJ Speech, https://keithito.com/LJ-Speech-Dataset/.
- Dataset license stated by the model card: public domain.
- Model SHA-256: `6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22`.
- Configuration SHA-256: `141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860`.

The model is a pretrained generic text-to-speech model, not a newly cloned voice. Its model card and dataset permission are preserved for review. No voice cloning or likeness permission is asserted beyond that documented provenance.

## Prerecorded narration

Prerecorded WAV use requires a local manifest containing an authorization reference, the exact approved narration SHA-256, and segment caption timings. The implementation refuses a hash mismatch. No prerecorded asset is included in this rebuild.

## Kokoro

Kokoro is an optional provider and has not been installed or validated in this rebuild. Its model and selected voice licenses must be reviewed from official sources before it is selected for generation.
