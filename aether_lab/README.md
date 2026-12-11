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

## Automated operation

The GitHub Actions workflow `.github/workflows/lab-automation.yml` runs the laboratory automatically:

- on pushes to `main` that change `aether_lab/**`, `tests/aether_lab/**`, or the automation workflow;
- once daily at 04:17 UTC;
- manually through `workflow_dispatch`, when an ad-hoc run is useful.

Each run executes the offline unittest suite first. Only if all tests pass does it make one bounded Gemini-backed experiment. The run uploads its report, candidate and append-only diagnostics as a uniquely named Actions artifact, including partial diagnostics on failure. The seven Gemini keys are read only from GitHub Actions secrets; values are never written to logs or artifacts.

The workflow has `contents: read` permission. Gemini credentials are exposed only to the proposal step and are removed from the process environment before candidate evaluation. The workflow cannot commit, create branches, edit the source target, or promote a candidate. Candidates remain evidence-only. Each artifact also contains `run-metadata.json` with the repository, exact source SHA, run ID/attempt, trigger, ref and model name (never credentials). The daily schedule is an execution trigger, not proof of readiness or correctness. Production evolution remains disabled and no workflow in this repository writes to `ecooorg/Aether_Reverse`.

## Candidate promotion policy

An `accepted` report means only that a candidate passed this laboratory's current bounded checks. It is not approval for production use.

1. Review the report, diagnostics and exact candidate source.
2. Re-test the candidate with broader edge cases, randomized/property-based inputs and repeated interleaved benchmarks.
3. Review API and behavioral compatibility against the actual Aether/Reverse call sites.
4. If still promising, prepare a separate, explicitly approved change in `ecooorg/Aether_Reverse` and run that repository's required CI on the exact candidate SHA.
5. Promote only after the owner explicitly approves the production change.

There is no automatic cross-repository token, write permission, branch creation, pull request or merge path in this laboratory. The current research target remains `unique_sorted`; adding other target families requires their own baseline, contract, fixtures and safety review.


For the history of experiments, open the repository's Actions tab and inspect artifacts named `aether-evolution-lab-evidence-<run-id>`. GitHub retains each artifact for 90 days.
