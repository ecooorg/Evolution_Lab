# Aether Evolution Lab (research package 0.1.0; the repository's own version line, 4.xx, is in the root README and is not this number)

This is a deliberately small, isolated research copy of Aether. It retains the essential cognitive/evolution loop:

1. receive a research objective;
2. ask a model for a candidate implementation;
3. validate the candidate contract and compare behavior against a known baseline;
4. measure the baseline and candidate under the same deterministic workload;
5. let a deterministic Critic accept/reject the result;
6. retain the candidate and machine-readable evidence.

## Object of research

The research targets are the functions of the registry in `aether_lab/targets.py` (nine since 4.80: `unique_sorted`, `dedupe_stable`, `count_distinct`, `duplicates_sorted`, `first_repeat`, `singles_sorted`, `count_repeated`, `repeated_in_order`, `uniques_in_order`), each with a deliberately inefficient baseline in `aether_lab/baselines/`. `aether_lab/target.py` is the original single target (`unique_sorted`) and is kept as the first baseline. The lab does not evolve its own agent, the main Reverse product, or production Aether.

## Run

- Tests: `python -m unittest discover -s tests/aether_lab -v`
- One Gemini-backed cycle: set any of the seven ordered secrets `GEMINI_API_KEY`, `GEMINI_API_KEY_4` through `GEMINI_API_KEY_9`, then run `python -m aether_lab.run`. The adapter retries configured, distinct project keys in order.
- Optional model override: `AETHER_LAB_MODEL` (default `gemini-3.5-flash-lite`).

A run writes `aether-lab-output/candidate.py`, `evolution-report.json`, and append-only `diagnostics.jsonl`. The JSONL diagnostics include a cycle ID, UTC timestamps, stage durations, source hashes and byte counts, per-fixture expected/actual results and input hashes, individual benchmark samples, critic decision, and sanitized exception details if a cycle fails. API credentials and raw prompts are not logged. The workflow uploads the output directory as the `aether-evolution-lab-evidence` artifact even when a run fails. It never edits tracked source, creates branches, pushes commits, or promotes a candidate. Acceptance requires exact output agreement on the fixture set and at least a 5% median runtime improvement. The small fixture suite and timing threshold are research controls, not a claim of general correctness or statistical significance.

The adapter uses only Python's standard library. No credentials or generated candidates are committed.

## Owner authorization and limits (2026-12-12)

Source: `archive/OWNER_LAB_INSTRUCTIONS_2026-12-12_arch.md`. The lab may form hypotheses, choose the next experiment from earlier results, change experimental code inside the lab's allowed directories, add tests and benchmarks, keep experience, and propose improvements by Pull Request, within the compute and API budget. It may not change `Aether_Reverse`, merge into protected branches, disable or change its own safety limits, raise its limits, or change GitHub permissions, secrets or trusted workflows. Three levels stay separate: Research, Verification, Approval; approval stays with the owner. `evolution_enabled` stays `false` in production.

## Event-driven sessions (P0)

Start: **Actions → Start Aether Lab Session** with `max_experiments` (1 to 200) and `duration_hours` (1 to 24). Stop: **Actions → Stop Aether Lab Session**.

One workflow run is one bounded experiment (timeout 25 minutes) and no runner ever waits: the run restores `session-state.json` from the previous run's artifact, runs the regression tests and one experiment, then `python -m aether_lab.control` classifies the result and updates the counters. The next run is dispatched only when that decision says continue and the evidence artifact was stored.

- Errors: HTTP 429, 5xx and network errors are temporary; 400, 401, 403, 404, a missing key and failed regression tests are critical and stop the session at once (401/403 also raise an owner error annotation); a candidate rejected by the AST policy is an experimental result, not a system error.
- Three consecutive system or temporary errors stop the session. An identical failure (same class and message, or the same rejected candidate) twice in a row stops it; a retry happens only after a different or temporary cause.
- A run that expected previous state but could not restore it stops (counters and budget cannot be trusted).
- Budget: `max_experiments` and the deadline are checked after every run.
- Evidence per run: `diagnostics.jsonl`, `evolution-report.json`, `experiment-error.json` on failure, `session-state.json`, `decision.json`, artifact `aether-evolution-lab-session-<run-id>` for 90 days. Artifacts are diagnostics; durable knowledge moves to the `lab-ledger` branch (P1).

The target of each run is chosen by the registry planner described under *Research targets* (since 4.59); `session.py` keeps `unique_sorted` text templates only as the fallback task.

## Benchmark, Gemini policy and ledger (P1)

- Acceptance needs a reproducible gain above the measured noise on every input set (`benchmark.py`, `benchmark_evaluation` in `evolution-report.json`, every paired round kept).
- Gemini errors: 429 other key then bounded delay; 5xx and network bounded backoff on the same key; 400/401/403/404 stop; 12 requests per experiment at most; usage in `api-usage.json`.
- Memory: branch `lab-ledger` (entries, accepted candidates, summary), written only by `lab-ledger.yml` from trusted `main` code, started by the worker with the run id (`workflow_run` does not fire for token-dispatched runs). A past run can be recorded by starting Lab Ledger by hand with its run id while its artifact is within 90 days. Since 4.89 every Ledger run also records every earlier completed worker run without an entry (7-day window, every page of the run list); since 4.90 a temporary error (the artifact list or the download) is retried and counted in `retries.json` instead of skipping the run, and only an artifact that is really absent or a refused one goes to `skipped.txt`. Artifacts stay temporary diagnostics. The branch appears after the first worker run on `main` with this workflow.

## Isolation (4.58)

`isolation.py` runs every candidate in a child process (`sandbox_child.py`) with no credentials, a scratch directory and limits on memory, CPU, files and wall time. The parent never executes candidate code: it checks size and the AST allowlist, then recomputes the expected outputs itself on visible, benchmark and hidden inputs and applies the benchmark rule to the raw measurements. A child failure is a rejected report with an `isolation` section.

## Research targets (4.59, scoring 4.80)

`targets.py` is the registry (nine targets, see above). `research.py::opportunities` scores every target from the ledger summary and the previous report and takes the highest score (ties go to registry order); every term is written to `task-decision.json` for audit: `exploration` 3/(1+entries), `unproven` +1 when nothing was accepted yet (else +0.3), `headroom` +0.5 for an accepted target whose best minimum speed ratio is below 2, and penalties: `repeat_penalty` -1 for the target of the previous cycle, `stagnation_penalty` -0.8 after 3 attempts without acceptance, `futility_penalty` -0.8 after 6 rejections since the last acceptance, `saturation_penalty` -1 after 3 acceptances with a ratio of at least 10. The hypothesis is the target's hint selected by the attempt count, the experiment kind (`first`, `explore`, `correctness`, `performance`) comes from the previous report of the same target, and the prompt strategy and parent come from the archive (next sections). With no ledger the choice falls back to registry order. Add a target by adding an entry, a baseline file and tests.

## Unattended operation and VGG (4.75)

A watchdog (`lab-watchdog.yml`, 4.86) re-dispatches the conductor every ~20 minutes with `recover=true` and re-arms itself, so the lab restarts after a stop without the cron; after a failure streak it allows one probe session per cooldown and gives up at 12 failures in a row (the owner then dispatches the conductor with `force=true`). A session that ends normally hands the next decision back to the conductor (`lab-conductor.yml`, `force=false`), so the lab keeps running without the rarely firing cron; every conductor limit still applies. Assistants do not poll runs; they analyse only when the owner asks (AGENTS.md 14.5). On request: `python -m aether_lab.vgg --ledger-dir <checkout of lab-ledger>` prints Verified Generalization Growth v0 (targets solved, tries to the first accepted entry per target, accepted rate by ledger half, tokens per accepted entry); it is a measurement, not a gate.

## Health check (4.92)

`health-check.yml` runs hourly (and whenever the conductor sees the last run older than 50 minutes), checks the tools of the experiments (no red workflow, recent successful worker, ledger, conductor and watchdog runs, fresh `lab-ledger`, no unrecorded worker run) and shows each value in the job summary. A problem opens one `health` issue that mentions the owner, which GitHub sends by e-mail. Rules: `.github/health-check.json`.

## Archive of stepping stones and proposer meta-evolution (4.85)

Owner request 2026-12-13 ("add both of these mechanisms"): accepting only the single best candidate is greedy and stalls, and the way the lab asks the model was fixed by hand.

- `archive.py` (MAP-Elites): every correct candidate, accepted or rejected, is stored in `lab-ledger/candidates/` with a niche read from its syntax tree (called builtins and methods, loop count, size). `summary.json` keeps the best candidate per niche (`archive`) and how many children each source had. A parent is chosen from the archive (`best`, `curious` towards good elites with few children, `random_niche`, or `none`), plus up to two inspirations from other niches; sources are re-validated and shown as data. Incorrect candidates are never stored.
- `strategy.py`: the proposer strategy (prompt `style`, `parent` mode, number of `inspirations`) is a genome under selection. Fitness is accepted candidates per attempt (runs without a report are not counted). Thompson sampling picks the strategy; with probability 0.25 the best one is mutated in one gene (population at most 12). `legacy` reproduces the pre-4.85 prompt exactly and stays as the control. Results are in `summary.json` → `strategies`.
- Unchanged: acceptance rule, AST policy, isolation, budgets, target registry, proposal rules. Choices are deterministic for a given ledger state and previous cycle and are recorded in `task-decision.json` and each ledger entry (`strategy`, `parent_sha256`, `niche`).
- Measure on request only (AGENTS.md 14.5): accepted per attempt of the selected strategies against `legacy`, and archive size per target.
