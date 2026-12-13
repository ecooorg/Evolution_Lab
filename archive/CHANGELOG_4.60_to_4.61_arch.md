## 4.61 — Lab: proposals are verified independently and become pull requests (LAB-P3)

- `aether_lab/proposals.py`: a proposal (`aether-lab-proposal@1`, ≤5 files, ≤40 KB, evidence run ids) may only add baselines, `test_*.py` files and `docs/proposals/*.md`, or add ≤2 research targets to `targets.py` (checked on the syntax tree: existing entries and the rest of the module unchanged; policies limited to safe calls/methods). Workflows, control, isolation, benchmark, ledger, agent and docs cannot be proposed. Secrets and network/process imports are refused.
- Independent check in a throw-away copy with a stripped environment: registry self-check (baseline equals reference on fixtures and hidden inputs) and the whole lab test suite with the proposal applied.
- `.github/workflows/lab-proposal.yml` (dispatch with a worker run id): verifies with code from `main` and without credentials, then pushes `lab-proposal/<id>` and opens a PR. It never merges; the owner decides.
- Tests: `test_proposals.py` (18). Three tests in `test_research.py` assumed exactly three registry targets; they now derive the set from the registry (assertions otherwise unchanged). Not changed: gates, limits, `evolution_enabled=false`. Not verified on GitHub: the workflow itself (no run yet); nothing generates proposals yet.

## 4.60 — Lab: knowledge reuse from the ledger (LAB-P2)

- Summary `by_target` names `best_candidate_sha256`. The worker fetches those accepted sources (valid hashes only, read-only token) next to the summary; `research.recall` re-checks hash, size and the target's own syntax policy and adds the source to the task as data ("do not return it unchanged"). Anything missing, altered or foreign is ignored. `task-decision.json` records `knowledge`.
- Tests: 4 new in `test_research.py`. Not changed: gates, limits, the isolated execution, `evolution_enabled=false`. Not verified on GitHub yet (4.59 also awaits its first session).

