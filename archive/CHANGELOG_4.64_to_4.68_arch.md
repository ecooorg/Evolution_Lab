# Changelog entries 4.64 to 4.68 (moved from CHANGELOG.md, text unchanged)

## 4.68 — Lab: proposal every 6 entries, worker budget 192

- Owner decisions 2026-12-12 (chat answers to the launch-plan questions): "Yes, both" (proposal turn every 6 ledger entries instead of 12; conductor worker budget 192 runs per 24 h, the existing hard bound, instead of 120) and "You, after the verifier" (the assistant may merge a `lab-proposal/*` pull request after the independent verifier and CI are green; workflows still never merge by code).
- `aether_lab/propose.py`: `PROPOSE_EVERY` 12 → 6. `.github/lab-conductor.json` and `conductor.DEFAULTS`: `max_worker_runs_per_24h` 120 → 192; the budget test now fills the configured budget instead of a literal 120 (assertion unchanged). New test `test_proposal_turn_every_six_entries`. Not changed: saturation rule (2 of 3 targets), one open proposal PR, verifier, isolation, gates, 400 ledger entries, `evolution_enabled=false`.
- Supply chain `48987065872` on `9e11296e` failed only on an npm registry attestation of `@babel/generator@8.0.10` (the same lockfile passed in `48985913553`); failed job re-run, no check changed.

## 4.67 — Launch plan pointer

- Documentation only: `NEXT.md` points to the single launch plan in production (`docs/EVOLUTION_LAUNCH_PLAN.md`), ceiling text corrected to 300, first observed conductor session recorded in 4.62.

## 4.66 — Owner report format rule

- Documentation only. `AGENTS.md` section 13 records the owner rule of 2026-12-12: replies are extremely short; if all stage tasks were done without remarks, only that is said.

## 4.65 — Lab: daily worker budget 120

- Owner permission to raise lab limits. The daily worker-run budget of the conductor goes from 48 to 120 (hard bound in `conductor.py` from 96 to 192) because 97 runs of earlier manual chains kept it skipping ("budget limit reached even though forced", dispatch `48978363416`). Unchanged: 400 ledger entries, failure streak 3, one active session, gates, isolation, `evolution_enabled=false`.
- Test changed: the bad-configuration test now refuses 193 instead of 97 (the old upper bound); the budget test uses 120 runs.

## 4.64 — Lab: second model as a separate quota pool

- `gemini.complete()`: when every key is rate limited (HTTP 429) on the configured model, the same keys are tried once on `gemini-3.1-flash-lite` (a separate quota) before the bounded waits begin; other errors do not switch models. Counted as `fallback_model` in the usage. Owner request: 7 keys per project, models 3.5 and 3.1 everywhere; the code already rotated the seven key names.
- Tests changed: the two tests of the wait policy now pin one model (`AETHER_LAB_MODEL` set to the fallback) so they still check the policy within a model; 3 new tests cover the fallback. Not changed: gates, limits, isolation, `evolution_enabled=false`.
