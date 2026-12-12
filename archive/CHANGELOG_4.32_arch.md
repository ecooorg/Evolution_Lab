# Changelog entry 4.32 (verbatim, moved in 4.59)

## 4.32 — Exact operation-count E4, fitness score, shadow outcome predictor, improved path

- Owner agreed (2026-12-11) to change course: wall-time E4 is bound by a 4-8% noise floor while edits give 1-2%, so the plan now removes noise first (NEXT.md Wave G, EV-07..EV-11).
- EV-07: `e4_sandbox` also counts file-system calls, hash updates and 64 KiB blocks for one call after warm-up (M-04..M-06), in the same 7 interleaved pairs with the same correctness digest. The exact count has noise floor 0; `min_effect`, the 7/7 sign test and the same-code control are unchanged. Result: `details.e4_shadow.ops`. The B3 pre-screen ranks exact evidence first. Local check on an emulated sandbox: counts 3777/3775/3777, so a cached `readPrefix` was seen as a 2-operation effect and correctly rejected by `min_effect`.
- B4: `evolution_fitness.candidate_fitness` (score in [0, 1], 0 when behaviour changed). B5: `outcome_predictor` ranks admitted pairs from archived attempt `features` (shadow, `details.outcome_forecast`); `run_test_evolution.py` now archives `features`, older rows have none.
- EV-10: LeWorldModel (arXiv 2603.19312) reads as a pixel-based control world model, not an LLM replacement; recorded in NEXT.md.
- New tests: `test_outcome_predictor.py` plus ops cases in `test_e4_sandbox.py` and `test_candidate_prescreen.py`. No test was changed, weakened or removed.
- Not changed: `evolution_enabled=false`, allowlist, protected paths, Critic threshold, sandbox limits, remote checks, rollback, the 147 ceiling. Not verified: the ops counters inside the real Docker sandbox on GitHub.

