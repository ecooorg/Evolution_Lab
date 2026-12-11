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
