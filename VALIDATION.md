# Validation

Validation date: 2026-12-21 UTC. The initial `/workspace` was empty and had no Git metadata, so the project was rebuilt after the explicit `rebuild` instruction. No pre-existing implementation was available to preserve.

## Current conclusion

The final code passes compilation, 51 unit tests, both CLI configuration checks, credential scanning, static workflow checks, and actionlint. Real Piper synthesis and FFmpeg rendering worked. All five organizational channels and the linear fallback passed on the earlier implementation. After final edge-case fixes, tech and science passed again, but the final finance rerun was blocked by Google News RSS HTTP 429. The chained final command stopped there, so health, motivation, and linear were not rerun on the final code. This is not an unqualified all-channel final-version pass.

No GitHub repository was created or pushed, no Actions workflow was dispatched, no schedule was enabled, and no YouTube upload was attempted.

## Environment setup actually executed

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends ffmpeg espeak-ng fonts-dejavu-core
python3.12 -m venv /workspace/.venv
/workspace/.venv/bin/python -m pip install 'piper-tts==1.9.2' 'Pillow>=11,<13'
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[piper]'
python scripts/fetch_piper_model.py
```

Observed versions and results:

- Python 3.12.14.
- Piper 1.9.2.
- FFmpeg/ffprobe 7.1.6-0+deb13u1.
- eSpeak NG 1.52.0.
- DejaVu Sans found at `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`.
- Pillow 12.3.0.
- Piper model and configuration matched the pinned SHA-256 hashes in `scripts/fetch_piper_model.py`.
- The LJ Speech model card reports a public-domain dataset; provenance is preserved in `assets/`.

A real Piper smoke synthesis was executed with the safe environment set. ffprobe reported 22,050 Hz mono PCM and 2.101406 seconds; FFmpeg `volumedetect` reported mean volume -17.4 dB and max volume -0.0 dB. This was a real local WAV, not a mock.

## Final static validation actually executed

The following commands were run after the final code edits:

```bash
source .venv/bin/activate
export DRY_RUN=true
export PUBLISH_PRIVACY=private
export REQUIRE_HUMAN_APPROVAL=true
export MAX_REVISION_ROUNDS=1

python -m pip install -e '.[piper]'
python -m compileall -q src scripts tests
PYTHONPATH=src python -m unittest discover -s tests -v
python -m youtube_autopilot --check
python -m youtube_autopilot --org --check
python scripts/scan_secrets.py .
python scripts/validate_workflows.py
/tmp/yta-actionlint/actionlint .github/workflows/ci.yml .github/workflows/daily.yml
```

Results:

- Editable install: pass.
- Compile: pass.
- Unittest: **51 tests passed**.
- Linear CLI check: pass, 8 dependency/configuration checks.
- Organizational CLI check: pass, 10 dependency/configuration checks.
- Credential scan: pass, no findings. The scanner reports paths and rule names only.
- Static workflow validation: pass, all 17 checks.
- Actionlint 1.7.12: pass for both workflows. The release archive matched the publisher's checksum file. Actionlint validates syntax/statically; it does not execute GitHub Actions.

Earlier validation found three voice errors in the first 48-test run. Fixes covered WAV format comparison and prerecorded output-directory creation. Two credential-shaped test literals were then removed without weakening scanner rules. Final edge-case fixes added provider-specific caches, clean QA failure for empty captions, and prerecorded timestamp validation, with regression tests.

## Real generation commands and earlier successful evidence

Every generation command used:

```bash
export DRY_RUN=true
export PUBLISH_PRIVACY=private
export REQUIRE_HUMAN_APPROVAL=true
export MAX_REVISION_ROUNDS=1
```

The following commands completed successfully on the earlier implementation:

```bash
python -m youtube_autopilot --org --channel tech --count 1 --dry-run
python -m youtube_autopilot --org --channel science --count 1 --dry-run
python -m youtube_autopilot --org --channel finance --count 1 --dry-run
python -m youtube_autopilot --org --channel health --count 1 --dry-run
python -m youtube_autopilot --org --channel motivation --count 1 --dry-run
python -m youtube_autopilot --channel tech --count 1 --dry-run
```

| Mode | Channel | Run directory under `outputs/` | Duration | QA |
|---|---|---|---:|---|
| org | tech | `20261221T130240Z-4139e9f5` | 32.958 s | pass |
| org | science | `20261221T130407Z-20e19a57` | 30.272 s | pass |
| org | finance | `20261221T130421Z-1fea028b` | 31.456 s | pass |
| org | health | `20261221T130434Z-8e9e4362` | 33.750 s | pass |
| org | motivation | `20261221T130448Z-c3e53e9e` | 32.490 s | pass |
| linear | tech | `20261221T130515Z-74a5c2aa` | 32.954 s | pass |

These runs used real Google News RSS items because no Firecrawl credential was configured. All five selected source URLs returned HTTP 200 when checked with `curl -L`. This verifies reachability, not independent editorial verification of each publisher's claims.

`python scripts/inspect_outputs.py outputs/<run_id>` passed for these runs. Inspection covered metadata/context/review consistency, QA, pending human review, publication receipts, ffprobe streams, and department flow. Every organizational run showed this exact sequence:

`Research → Scripting → Voice → Visual → Production → QA → Supervisor → Publishing → Analytics → Human Review`.

All inspected MP4s had one 1080x1920 H.264 video stream and one 48 kHz AAC audio stream. FFmpeg measured non-silent audio; mean levels in the five organizational runs ranged from -18.8 to -18.1 dB. Narration was real Piper output. No human listening review has occurred.

The tech ASS file contained six segment-timed caption events matching the six synthesized WAV parts. Frames extracted at 8 and 20 seconds were visually inspected; captions, channel branding, avatar, and synthetic-media labeling were readable and unobstructed. Caption synchronization is segment-level, not word-level.

A recursive receipt scan found no `"upload_attempted": true` value. Every publication receipt said `dry_run_not_uploaded`.

## Final-code generation rerun and blocker

After provider-cache, QA, and prerecorded-manifest edge-case fixes, this chained command was executed:

```bash
python -m youtube_autopilot --org --channel tech --count 1 --dry-run && \
python -m youtube_autopilot --org --channel science --count 1 --dry-run && \
python -m youtube_autopilot --org --channel finance --count 1 --dry-run && \
python -m youtube_autopilot --org --channel health --count 1 --dry-run && \
python -m youtube_autopilot --org --channel motivation --count 1 --dry-run && \
python -m youtube_autopilot --channel tech --count 1 --dry-run
```

| Mode | Channel | Result | Run directory under `outputs/` |
|---|---|---|---|
| org | tech | pass; 33.117 s; H.264/AAC; QA pass | `20261221T130637Z-dae3ef74` |
| org | science | pass; 30.125 s; H.264/AAC; QA pass | `20261221T130650Z-7b1fc91f` |
| org | finance | **failed before generation: Google News RSS HTTP 429** | `20261221T130703Z-c5900a95` |
| org | health | not attempted because the chain stopped | none |
| org | motivation | not attempted because the chain stopped | none |
| linear | tech | not attempted because the chain stopped | none |

The exact recorded finance error is:

`ProviderError: No real trends available; Google News RSS failed: HTTP Error 429: Too Many Requests`

The failed run manifest is `outputs/20261221T130703Z-c5900a95/run_manifest.json`. No trend was fabricated and no repeated retry loop was used. The earlier finance/health/motivation/linear successes remain valid evidence for that earlier code, but are not represented as final-code reruns.

## Workflow audit

- `ci.yml` contains push, pull request, and manual triggers and runs compile, all unit tests, both CLI checks, secret scanning, and workflow validation.
- `daily.yml` contains manual and 05:00 UTC schedule triggers. A job-level guard permits only `workflow_dispatch`, so scheduled execution is presently prevented.
- The daily matrix covers tech, science, finance, health, and motivation, with `fail-fast: false`.
- Every matrix job requests five videos using `--org --count 5 --dry-run`, for a maximum of 25 across the matrix.
- artifact verification requires five MP4s, QA reports, reviews, message logs, and result logs per channel. `actions/upload-artifact` uploads the complete local `outputs/` tree with seven-day retention.
- Firecrawl is referenced as `${{ secrets.FIRECRAWL_API_KEY }}`. No YouTube credential is present in the workflows.
- Static checks and actionlint passed. No hosted Actions job has run.

## Remaining limitations

1. **Current blocker:** Google News RSS rate-limited the final finance rerun with HTTP 429. Wait for the provider limit to reset or configure an authorized Firecrawl provider through an approved secret manager, then rerun all final-code channels and linear.
2. Firecrawl has unit-level fallback coverage only; no real Firecrawl request was made.
3. Kokoro is optional, not installed, and not validated.
4. Prerecorded WAV logic was tested with generated test tones and manifests, not an authorized human narration asset.
5. Audio was measured as non-silent, but no human listening review occurred. All human reviews remain pending.
6. Captions are synchronized per synthesized segment, not per word. Visual frame inspection sampled the earlier tech video; other videos received programmatic QA.
7. Only count-one videos were generated locally. Five-per-channel and 25-video limits are enforced and tested, but a full batch has not run.
8. Dry-run deduplication is per run. Fresh trend caching is six hours and provider-specific; persistent cross-run duplicate-prevention state is not configured or verified.
9. GitHub Actions, hosted matrix behavior, artifact upload, billing, and provider quotas have not been exercised.
10. Live publishing is not implemented. Gate D would require a separately reviewed implementation and independent channel OAuth verification.

## Current safety and gate states

| Control | State |
|---|---|
| `DRY_RUN` | `true`; false is rejected |
| `PUBLISH_PRIVACY` | `private`; other values are rejected |
| `REQUIRE_HUMAN_APPROVAL` | `true`; false is rejected |
| Human review | pending for every generated video |
| `MAX_REVISION_ROUNDS` | `1` |
| Schedule | 05:00 UTC cron present, but manual-only job guard prevents scheduled execution |
| Gate B | not approved; no repository created or pushed |
| Gate C | not approved; scheduled operation disabled by guard |
| Gate D | not approved; live upload disabled and unimplemented |
| YouTube upload | none attempted |

## Exact remaining steps

1. Resolve the RSS 429 blocker without fabricating trends, then rerun the complete final-code validation and one dry-run per channel plus linear.
2. Create a private `youtube-autopilot` repository manually under the intended GitHub owner. This session cannot create GitHub repositories. Provide the exact `owner/repository` and separate explicit Gate B approval before any push.
3. After Gate B, push only source, tests, documentation, workflows, and license/provenance files. Keep `.venv`, `.cache`, `outputs`, state, credentials, generated media, and approval files excluded.
4. Confirm repository variables through GitHub's UI: `DRY_RUN=true`, `PUBLISH_PRIVACY=private`, `VIDEOS_PER_CHANNEL=5`, `TREND_PROVIDER=auto`, `SCRIPT_PROVIDER=template`, `REQUIRE_HUMAN_APPROVAL=true`, `MAX_REVISION_ROUNDS=1`, and `TTS_PROVIDER=piper`.
5. If Firecrawl is selected, enter `FIRECRAWL_API_KEY` directly in GitHub Secrets. Do not add YouTube secrets unless Gate D is separately approved.
6. Run CI on the pushed commit and inspect its logs. Then manually dispatch Daily Shorts and inspect all five matrix jobs and all 25 artifact sets while dry-run remains enabled.
7. Obtain separate exact Gate C approval before removing the manual-only schedule guard. First document official YouTube quota, Actions billing, Firecrawl limits, voice licensing, persistent deduplication, caches, retention, concurrency, and audit persistence.
8. Obtain separate exact Gate D approval before designing or performing any live upload. Public uploads would additionally require deliberate human approval for each exact video and QA timestamp.
