# YouTube Autopilot

Local-first, source-linked YouTube Shorts automation for five channels: tech, science, finance, health, and motivation. The project supports a direct linear pipeline and an organizational pipeline with ten local department handlers connected by an audited FIFO message bus.

## Safety state

- `DRY_RUN=true` is mandatory; this build has no live-upload implementation.
- `PUBLISH_PRIVACY=private` is mandatory.
- `REQUIRE_HUMAN_APPROVAL=true` cannot be disabled.
- `MAX_REVISION_ROUNDS=1` is enforced.
- Generation requires the explicit `--dry-run` flag.
- Dry-run publishing writes a local `publication.json` with `upload_attempted: false`; it makes no YouTube request.
- Human review remains pending. Supervisor passage is not public-upload approval.
- The Daily Shorts cron entry is guarded so only manual dispatch can execute jobs until Gate C is approved.

See `VALIDATION.md` for actual local evidence and unresolved limitations. See `docs/RUNBOOK.md` for operating and gate procedures.

## Validation status

Final static validation passed: compilation, **51 unit tests**, linear and organizational CLI checks, credential scanning, 17 static workflow checks, and actionlint 1.7.12. Real Piper narration and FFmpeg H.264/AAC rendering were executed successfully.

All five organizational channels and the linear fallback passed on the earlier implementation. After final edge-case fixes, tech and science passed again; the final finance rerun stopped on Google News RSS HTTP 429, so health, motivation, and linear were not rerun on that exact version. No Firecrawl request, hosted Actions run, scheduled run, human listening review, or YouTube upload is claimed. The exact commands, run IDs, measurements, and remaining steps are recorded in `VALIDATION.md`.

## Requirements

- Python 3.12
- FFmpeg and ffprobe with libx264, AAC, and ASS subtitle support
- DejaVu Sans
- eSpeak NG for the Piper environment
- Piper TTS 1.9.2 and the checksum-pinned LJ Speech medium model for the default voice
- Network access to the selected trend provider; Google News RSS is the no-key fallback

Kokoro is optional and unvalidated in this rebuild. Authorized prerecorded WAV narration requires an exact narration-hash and caption-timing manifest.

## Local setup

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends ffmpeg espeak-ng fonts-dejavu-core
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[piper]'
python scripts/fetch_piper_model.py
```

The model fetcher verifies pinned SHA-256 hashes. Model and dataset provenance is in `assets/ASSETS.md` and `assets/licenses/`.

## Configuration checks

```bash
python -m compileall -q src scripts tests
PYTHONPATH=src python -m unittest discover -s tests -v
python -m youtube_autopilot --check
python -m youtube_autopilot --org --check
python scripts/scan_secrets.py .
python scripts/validate_workflows.py
actionlint .github/workflows/ci.yml .github/workflows/daily.yml
```

## Safe generation

```bash
export DRY_RUN=true
export PUBLISH_PRIVACY=private
export REQUIRE_HUMAN_APPROVAL=true
export MAX_REVISION_ROUNDS=1

python -m youtube_autopilot --org --channel tech --count 1 --dry-run
python -m youtube_autopilot --channel tech --count 1 --dry-run
```

Omit `--org` for the linear fallback. `--channel all --count 5 --dry-run` requests the maximum 25 videos. Counts above five per channel or 25 per run are rejected.

The default script provider is deliberately a source-bound template. It states only the provider-supplied headline, source, publication date, and direct source link; it does not generate unsupported facts. `TREND_PROVIDER=auto` uses Firecrawl when `FIRECRAWL_API_KEY` is present in the environment, then falls back to Google News RSS. Provider failure is a failed run, never fabricated trends.

## Outputs and inspection

Each run is written to `outputs/<run_id>/`. Each video directory includes the MP4, narration WAV, avatar, ASS captions, script, metadata, media probe, QA report, supervisor/human review, dry-run publication receipt, analytics placeholder, and organization context. Organizational runs also include message and result JSONL logs.

```bash
python scripts/inspect_outputs.py outputs/<run_id>
ffprobe -v error -show_streams -show_format -of json outputs/<run_id>/tech/tech-01/video.mp4
```

Generated media, models, caches, state, virtual environments, credential files, and approval files are excluded by `.gitignore`.

## GitHub Actions

- `ci.yml` runs on pushes, pull requests, and manual dispatch.
- `daily.yml` has a tech/science/finance/health/motivation matrix and requests five organizational dry-run videos per channel.
- Daily artifacts include media, metadata, QA, review, organizational message logs, and result logs.
- Firecrawl is referenced only through `${{ secrets.FIRECRAWL_API_KEY }}`. No YouTube credentials are used by these workflows.
- The 05:00 UTC schedule (06:00 Africa/Lagos) is present but job execution is manual-only until Gate C approval.

Repository creation/push (Gate B), schedule enablement (Gate C), and live uploads (Gate D) require separate exact approval.
