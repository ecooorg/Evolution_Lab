# Aether Evolution Lab (0.1.0)

This is a deliberately small, isolated research copy of Aether. It retains the essential cognitive/evolution loop:

1. receive a research objective;
2. ask a model for a candidate implementation;
3. validate the candidate contract and compare behavior against a known baseline;
4. measure the baseline and candidate under the same deterministic workload;
5. let a deterministic Critic accept/reject the result;
6. retain the candidate and machine-readable evidence.

## Object of research

The only mutable research target is `aether_lab/target.py`, which implements `unique_sorted(values)`. The initial implementation is intentionally inefficient. The lab does not evolve its own agent, the main Reverse product, or production Aether.

## Run

- Tests: `python -m unittest discover -s tests/aether_lab -v`
- One Gemini-backed cycle: set any of the seven ordered secrets `GEMINI_API_KEY`, `GEMINI_API_KEY_4` through `GEMINI_API_KEY_9`, then run `python -m aether_lab.run`. The adapter retries configured, distinct project keys in order.
- Optional model override: `AETHER_LAB_MODEL` (default `gemini-3.5-flash-lite`).

A run writes `aether-lab-output/candidate.py`, `evolution-report.json`, and append-only `diagnostics.jsonl`. The JSONL diagnostics include a cycle ID, UTC timestamps, stage durations, source hashes and byte counts, per-fixture expected/actual results and input hashes, individual benchmark samples, critic decision, and sanitized exception details if a cycle fails. API credentials and raw prompts are not logged. The workflow uploads the output directory as the `aether-evolution-lab-evidence` artifact even when a run fails. It never edits tracked source, creates branches, pushes commits, or promotes a candidate. Acceptance requires exact output agreement on the fixture set and at least a 5% median runtime improvement. The small fixture suite and timing threshold are research controls, not a claim of general correctness or statistical significance.

The adapter uses only Python's standard library. No credentials or generated candidates are committed.

## Configurable autonomous sessions

Start a session from GitHub: **Actions → Start Aether Lab Session → Run workflow**. To end a session early, use **Actions → Stop Aether Lab Session → Run workflow**.

Only two settings are required:

- `minutes`: 5–300 minutes of waiting after one experiment finishes before starting the next (default 15).
- `duration_hours`: 1–24 hours for the whole session (default 24).

The starter validates the settings, checks for an already queued or running worker, and immediately dispatches the first worker. Session timing is carried through each worker's dispatch inputs; no repository Actions variable or elevated administration permission is required. The configured delay starts after the previous experiment and its evidence upload finish, so start-to-start spacing is the delay plus the experiment's own runtime. Each worker runs the regression suite, downloads the previous cycle's evidence, chooses the next task from the previous report, runs exactly one bounded Gemini experiment, and uploads its report, candidate, task decision and diagnostics. It then waits the configured interval and dispatches the next worker. This avoids permanent scheduled polling, but a hosted runner remains occupied during the wait; a 24-hour session therefore consumes roughly 24 hours of runner time, plus setup and experiment overhead. GitHub-hosted jobs are limited to six hours, so the interval is capped at 300 minutes. A session can be stopped early from **Actions → Stop Aether Lab Session → Run workflow**. The stop workflow cancels the active worker and any queued worker; the worker and stop workflows share a cancellation concurrency group.

The task planner is deliberately bounded to the current `unique_sorted` research target. It chooses among: retry a contract-compliant candidate if no report exists; prioritize correctness after a correctness failure; change optimization strategy after a performance failure; or explore a different implementation after an accepted result. It does not invent arbitrary new targets, modify the baseline, or promote candidates.

Each experiment has a separate Actions run and artifact named `aether-evolution-lab-session-<run-id>`; artifacts are retained for 90 days. Session metadata records the start time, interval, duration, cycle number and exact source SHA. The seven Gemini keys are read only from GitHub Actions secrets, exposed only to proposal generation, and cleared before candidate evaluation. No credentials are written to logs or artifacts.

The workflows use `contents: read` and `actions: write` to download evidence, dispatch the next worker, and cancel workers when stopping. They do not read or write repository Actions variables. They cannot commit, create branches, edit the source target, or write to `ecooorg/Aether_Reverse`. Production evolution remains disabled. The separate `lab-automation.yml` workflow runs regression tests only; experiments run only during an explicitly started session.

## Candidate promotion policy

An `accepted` report means only that a candidate passed this laboratory's current bounded checks. It is not approval for production use.

1. Review the report, diagnostics and exact candidate source.
2. Re-test the candidate with broader edge cases, randomized/property-based inputs and repeated interleaved benchmarks.
3. Review API and behavioral compatibility against the actual Aether/Reverse call sites.
4. If still promising, prepare a separate, explicitly approved change in `ecooorg/Aether_Reverse` and run that repository's required CI on the exact candidate SHA.
5. Promote only after the owner explicitly approves the production change.

There is no automatic cross-repository token, write permission, branch creation, pull request or merge path in this laboratory. The current research target remains `unique_sorted`; adding other target families requires their own baseline, contract, fixtures and safety review.


For the history of experiments, open the repository's Actions tab and inspect artifacts named `aether-evolution-lab-evidence-<run-id>`. GitHub retains each artifact for 90 days.
