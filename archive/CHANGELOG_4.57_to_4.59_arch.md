## 4.59 — Lab: Research Target Registry, ledger-based target choice, 11-step cycle (LAB-P2)

- Observed on GitHub before this change (4.58 session, runs `48952789284`, `48952827682`, `48952877733`, ledger runs `48952825732`, `48952876080`): isolation ran, three entries in `lab-ledger`, summary 6 entries (4 accepted, 2 rejected).
- `aether_lab/targets.py`: registry with `unique_sorted`, `dedupe_stable`, `count_distinct`; per target baseline, function, independent reference, fixtures, syntax policy, hints. `agent.py`, `isolation.py`, `sandbox_child.py`, `gemini.py` take the target; policies are per target (a solution for another contract is refused).
- `aether_lab/research.py`: from `summary.json` (`by_target`, new in `ledger.py`) and the previous report it scores targets (exploration, unproven, headroom, repeat/stagnation/saturation penalties), forms a hypothesis from hints, plans the experiment, and writes `research-cycle.json` (11 steps) and the likely next target. The worker reads the summary from branch `lab-ledger` with a read-only token in a separate step; the experiment step has no GitHub token.
- Tests: `test_research.py` (23), workflow wiring tests; existing tests unchanged. Not changed: gates, Critic, limits, `evolution_enabled=false`. Not verified on GitHub yet.

## 4.58 — Lab: candidates run in an isolated child process (LAB-P1)

- `aether_lab/isolation.py`, `sandbox_child.py`: the parent only checks size (8 KiB, 200 lines, no NUL) and the AST allowlist; the candidate is executed in a child with a stripped environment (no credentials), scratch cwd, limits on memory (768 MiB), CPU, open files, file size 0, processes and a 120 s wall timeout; the answer is capped at 4 MiB.
- Independent verification: the parent recomputes the expected outputs with its own reference (`sorted(set(x))`) on the visible fixtures, the benchmark inputs and 28 seeded hidden inputs, and applies `benchmark.evaluate` to the raw measurements itself. A child failure or mismatch is a rejected report (`isolation` key), not a system error.
- Tests: `tests/aether_lab/test_isolation.py` (15: limits, credential stripping, no file writes, lying child, hidden-input-only bug, parent never runs the candidate). Existing tests unchanged. Not changed: gates, Critic, `evolution_enabled=false`. Not verified on GitHub yet.

## 4.57 — Lab: the ledger is started by the worker, not by workflow_run

- Observed on GitHub (session of 5 worker runs `48947463380`..`48947582884` on `67ce77a`): the worker, benchmark and Gemini accounting ran; `lab-ledger.yml` never started because `workflow_run` does not fire for runs that were dispatched with `GITHUB_TOKEN`. The ledger workflow now takes `workflow_dispatch` with `run_id`, first checks that the run is a worker run on `main`, and the worker dispatches it after storing the artifact (`continue-on-error`, so a ledger problem never stops experiments).
- Tests: ledger workflow assertions changed from `workflow_run` to dispatch; new tests for the run-id check and the worker step.
- Not changed: gates, Critic, limits, `evolution_enabled=false`. Not verified yet: the ledger branch on GitHub.
