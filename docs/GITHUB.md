# GitHub delivery and verification

Canonical production repository: `ecooorg/Aether_Reverse`. The separate isolated evolution research repository is `ecooorg/Evolution_Lab`; do not treat lab commits as production releases.

## Branches, pull requests and direct delivery

- The default branch is main. When the owner authorizes repository work and the connected GitHub integration has write access, the assistant commits directly to main.
- Delivery is by small, atomic, fast-forward commits guarded by the expected current SHA. No branches, pull requests, ZIP archives, manual file uploads or extra confirmation steps.
- Never force-push or rewrite history. If the main SHA changes during work, fetch the new head and retry against that exact SHA.
- Each code, configuration, test and documentation change is recorded in CHANGELOG.md. Product version metadata is kept in sync on every delivered increment.
- If an Actions check fails, stop stacking changes on the red commit. Diagnose the first failure, fix forward or revert, then verify the new main SHA.
- Do not ask the owner to run local commands. All acceptance checks belong in tests and workflows.

## Required CI

Every delivered main increment must be checked on its exact commit SHA by:
- Aether CI — Aether/Reverse integration, Python tests, sandbox build/smoke and workflow probes.
- Capabilities — Reverse build, unit tests, CLI/MCP capability suite and quality gates.
- Structure — nested source/import and Markdown-link integrity.
- Supply chain — production dependency audit, npm signatures and SBOM.

Record each run ID in docs/ROADMAP.md and the relevant phase journal. A green run on another SHA is not evidence for the current commit.

Capabilities push runs use the Linux Node 22 job to keep routine verification inexpensive. The manual workflow_dispatch matrix can run os: all for Linux, macOS and Windows on Node 22/24 when cross-platform coverage is needed. Structure also supports a manual OS matrix. Do not infer Windows/macOS results from Linux-only runs.

## Owner environment

The owner does not need a local terminal. Do not ask for npm ci, npm test, shell commands, ZIP uploads or manual file edits. Use Actions artifacts and run IDs to report evidence. Never place secrets, private binaries, sensitive target paths or user data in the repository or CI logs.

## Saving GitHub Actions minutes

- Pushes to `main` run the required Linux checks. Pull-request checks run on the proposed head SHA before integration; changed workflows also need their own dispatch/acceptance run.
- Documentation-only paths may skip Capabilities only where its path filters explicitly allow it; Structure remains responsible for Markdown links and repository layout.
- actions/setup-node caches npm and jobs use npm ci --ignore-scripts to avoid duplicate builds.
- Jobs have explicit timeouts. Concurrency must not cancel a required acceptance run for a newer push.
- Use manual cross-platform matrices only when platform coverage is required; never claim a matrix passed unless its run is recorded.

## Workflow log archive

GitHub deletes run logs and artifacts after their retention period. `archive_workflow_logs.yml` (hourly cron, manual) runs `.github/scripts/archive_workflow_logs.py` from `main` and copies the full log of every completed run attempt to the branch `workflow-logs`: `workflow-logs/<workflow>/<YYYY-MM-DD>/<run_id>-a<attempt>-<conclusion>.log.gz`, plus `_index/<day>.tsv` and a `_state.json` cursor. Nothing there is deleted. The branch has no workflows, so its commits start nothing; at most 500 downloads per pass (4.97, was 200: the lab produced logs faster than 200 an hour) keep the token's API budget for the lab. Read a log with `zcat` or Python `gzip`.

## Diagnostics in the workflows

The established workflows (`Capabilities`, `Structure`, `Supply chain` and `Mutation testing`) publish downloadable diagnostics on success or failure. Their final artifact is named `<workflow>-<run id>` and contains `AI-DEBUG-SUMMARY.md`, `RUN-INFO.json` and `detailed-logs.zip`. `Mutation testing` also carries the score table and Stryker JSON report (`mutation-report.json`). `Nightly Full Verification` is the deliberate exception: it publishes separate per-OS/Node logs and status tables, an AI debugging summary per matrix cell, and a separate Stryker report when mutation testing is enabled. The Patch N Linux golden expectations remain exercised inside the combined reference-trial suite. The standalone artifacts below describe the established workflow content:

- **`<workflow>-detailed-logs` / merged workflow log artifact** — GitHub stores the uploaded artifact as a ZIP download. It contains captured command output, per-step exit markers, job summaries, and workflow-specific reports where available. Retention is 14 days.
- **`<workflow>-ai-debug-summary`** — a standalone `AI-DEBUG-SUMMARY.md` artifact. It records the workflow/run/commit/runner identity, the step log inventory, recorded failures and matching error-like lines, plus instructions for an AI assistant to identify the earliest failure and request only a specific missing log if needed. It can be pasted directly into a chat without uploading the full archive.

`tests/ci-ai-summary.mjs` creates the standalone summary from `ci-logs/`; run it locally with `npm run ci:summary` after producing CI-style logs. Run `npm run ci:summary:test` to execute the deterministic regression suite; each workflow runs that test in a separate always-run step before generating the report, so a regression-test failure does not suppress the diagnostic artifact. The report distinguishes explicit exit code 0, recorded non-zero exits, invalid markers and missing exit markers (which may mean success or a skipped step; they are not silently treated as confirmed successes). Classification gives concrete TypeScript/runtime/assertion/TAP evidence precedence over incidental words such as “formatting” in a test description. Failed TAP test names, commands, file/line references, stack frames, capability JSON failures/drift and JUnit failures are included when present. When multiple sources describe the same failure, use the exact check/test names and details to correlate them rather than treating every annotation or report row as a separate root cause. Common token/secret patterns are redacted; empty logs and unfamiliar error formats are handled safely. The summary is a diagnostic evidence digest, not a substitute for raw logs or actual test results. Do not put secrets or target data in CI output.


- Every capability job writes a **job summary** (stored in that artifact, not shown on the run page) (runner facts, totals, failed checks, the ten slowest checks, limitations and drift of that platform), emits an annotation for each failed check and for any check slower than 60 s, and keeps the capability JSON plus the JUnit XML (per-check durations) inside the single per-workflow artifact. A single check that hangs is reported by name after 240 s instead of ending the job at its timeout.
- `structure.yml` keeps the checker output in the single per-workflow artifact and in the job summary, and prints warnings (never failures) for CRLF files, tracked build output, archives, possible secret files and path/symlink violations; nested source and test folders are permitted. A manual run can choose one OS or all three.
- Actions are pinned to full commit SHAs in `capabilities.yml` and `structure.yml`; two references in `supply-chain.yml` are still tags (F-75, open; the capability check *GitHub Actions are pinned to full commit SHAs* shows 🚧 until they are pinned); the version in the trailing comment of each `uses:` line (for example `actions/checkout` v7.0.1, `actions/setup-node` v7.1.0, `actions/upload-artifact` v7.0.1) names the release the SHA belongs to. The Node 20 deprecation warning seen in older logs came from `checkout@v4`. Update a pin together with its comment, and let Dependabot propose the change.

- **Quiet console and downloadable diagnostics.** Command output is captured under `ci-logs/`; per-workflow upload steps run with `if: always()` so failures still produce diagnostics. `Capabilities`, `Structure`, `Mutation testing` and `Nightly Full Verification` merge job parts into one detailed-log artifact; `Supply chain` uploads its detailed logs directly. Each also publishes `AI-DEBUG-SUMMARY.md` as a separate artifact. The artifact download is a ZIP; the summary is a plain Markdown file. Re-run `node tests/ci-quiet.mjs .github/workflows/*.yml` after adding a step to an unwrapped workflow and ensure it is captured.


## Manual deep verification

`Nightly Full Verification` replaces the former Patch N-only golden workflow. It is intentionally
triggered only by `workflow_dispatch`: there is no `schedule`, `push` or `pull_request` trigger.
Start it from Actions → Nightly Full Verification → Run workflow. Choose `all` for Ubuntu,
Windows and macOS on Node 22 and 24; the unit-test and coverage jobs run on Linux, while the
capability suite and cross-platform reference checks run in every matrix cell. The separate
security/package job audits production dependencies, verifies npm signatures, creates a
CycloneDX SBOM and smoke-tests the packed CLI. The optional mutation job runs Stryker on Linux.
Each matrix cell publishes a status table and downloadable logs; a check that could not start is
shown as `skipped`/`NOT RUN`, not as a pass. This workflow is a manually launched deep check,
not a nightly schedule and not a per-patch gate.
