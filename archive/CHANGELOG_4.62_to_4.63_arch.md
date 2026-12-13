# Changelog entries 4.62 to 4.63 (moved from CHANGELOG.md, text unchanged)

## 4.63 — Lab: the lab drafts proposals for new research targets (LAB-P5)

- `aether_lab/propose.py`: on every 12th ledger entry, when at least two thirds of the targets are saturated, one Gemini call fills a JSON form (id, reference expression, slow baseline, syntax policy, hints). The lab validates each field (reference expression on an AST allowlist, baseline inside the lab syntax subset, names listed, safe calls and methods), builds the registry entry from a fixed template and writes `proposal.json`. The model never writes files.
- Worker: a no-token step drafts after the experiment; after the upload a step dispatches `lab-proposal.yml`, which now allows one open proposal pull request at a time. `gemini.complete()` is the shared bounded model call (`propose_source` uses it; behaviour unchanged).
- Tests: `test_propose.py` (12, including model form → verifier, a wrong baseline caught by the verifier, workflow wiring). Not changed: gates, limits, isolation, `evolution_enabled=false`. Not verified on GitHub: the drafting step and the pull request (no saturated proposal turn has happened yet).

## 4.62 — Lab: unattended sessions and a status file for AI readers (LAB-P4)

- `.github/workflows/lab-conductor.yml` (trusted code from `main`, never runs candidates): every 3 hours it starts one bounded worker session (6 experiments, 3 h) when none is active. Pauses: repository variable `LAB_CONDUCTOR_DISABLED=true`, `"enabled": false`, a cancelled worker run (manual stop), 3 failed worker runs in a row. Budgets that even `force=true` cannot bypass: 48 worker runs per 24 h, 400 ledger entries. Limits are in `.github/lab-conductor.json`, bounded and validated in `aether_lab/conductor.py`; an invalid file keeps it off.
- It also refreshes after `Aether CI` on main and writes `status.json` (main SHA, CI per workflow, recent worker runs, ledger counts, the decision with its reason) to the branch `lab-status`, written only by this workflow.
- Tests: `test_conductor.py` (20: decisions, bounds, status, workflow rules). Not changed: gates, limits, isolation, `evolution_enabled=false`, production. Observed on GitHub: manual dispatch `48958948354` succeeded and wrote `status.json`; it skipped (24 h budget: 100 worker runs). A forced dispatch after 4.65 started the first session `48981056455` (6 of 6 experiments ok).
