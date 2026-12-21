# Operating runbook

## Current gates

Gate B (repository creation/push), Gate C (scheduled operation), and Gate D (live upload configuration or execution) require separate exact approval. The current build is local and dry-run only.

## Manual local run

Activate the virtual environment, export the four safety settings shown in `README.md`, then run one channel with `--org --count 1 --dry-run`. Inspect the run with `python scripts/inspect_outputs.py outputs/<run_id>`. Do not treat a supervisor pass as human approval.

## Manual Actions dispatch

After Gate B and a successful pushed CI run, use Actions → Daily Shorts → Run workflow. The job guard currently permits manual dispatch only. Each matrix job must produce five MP4s, five QA reports, five review files, and both organizational logs. Review every artifact before considering any schedule change.

## Video review and approval/resume

Review the exact MP4, source link, metadata, disclosures, captions, `qa.json`, and `review.json`. Human approval remains pending in this build. No approval/resume command for live publishing is enabled. A future Gate D design must bind approval to the exact video hash and QA timestamp; `approval.json` must never be manufactured.

## Troubleshooting

- Missing trends: check provider diagnostics in `research.json`; the run fails rather than inventing topics.
- Firecrawl errors: `TREND_PROVIDER=auto` falls back to Google News RSS. Explicit `firecrawl` mode fails if its key or response is unavailable.
- Piper errors: run `python scripts/fetch_piper_model.py` and `python -m youtube_autopilot --check`.
- FFmpeg errors: inspect `media.json` when present and the failed job log; do not mark QA as passed.
- Matrix failure: `fail-fast` is disabled so other channel results remain visible. Open the failed channel artifact and its organizational result log.

## Pausing and rollback

Scheduled jobs are currently blocked by the manual-only guard. After any future Gate C enablement, pause by disabling the Daily Shorts workflow in Actions or restoring the manual-only job guard through an approved change. Roll back by reverting the last validated commit and dispatching CI; do not force-push or overwrite unrelated history.

## Secrets and rotation

Use GitHub Secrets or an approved secret manager only. Never place credentials in source, chat, artifacts, or logs. After any future authorized rotation, revoke the old provider credential, update the secret through the provider's UI, and run a dry-run check. YouTube credentials are not part of the current workflows.

## Production prerequisites

Before Gate C or Gate D, document current official YouTube quota, GitHub Actions billing, Firecrawl limits, and voice-model licensing. Verify duplicate-prevention persistence, cache behavior, artifact retention, concurrency, and audit-log retention. Subscriber growth, revenue, and monetization are not guaranteed.
