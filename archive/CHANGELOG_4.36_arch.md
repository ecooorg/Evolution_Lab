## 4.36 — Attribution steering, mutation operators, predictor calibration

- Owner instruction: continue with EV-08, EV-09, EV-11, B6 and C3. The branch `debug/process-inspector-format` (one old debug commit of 2026-12-10) is gone from `Aether_Reverse`.
- EV-07 fix: the exact count now also counts `FileHandle` methods (`read`, `readFile`, `stat`, `close`); before, an `open` + `fh.readFile` pair was undercounted, which made a faster edit look slower (404 vs 212 after the fix).
- EV-08: `e4_sandbox.attribute_ops` counts exact operations per source file for the baseline; `experiment.steer_by_attribution` keeps only pairs whose target produces at least 20 and 10% of them (`details.ops_attribution`). Finding: M-04 is 3772 of 3811 operations in `core-util.ts` (hashing, not editable); M-05 `analysis-source.ts` is the editable hot spot but fails admission (2 evidence items, robustness 0.834).
- EV-09: `mutation_operators.py` with two tested operators for `analysis-source.ts`; the candidates join the B3 pre-screen before model alternatives. Emulated sandbox: 404 to 212 operations, 7/7 wins, floor 0, digest unchanged.
- EV-11: `outcome_predictor.walk_forward` (Brier score and fitness error against the previous rates) in `outcome_forecast.calibration`. B6: analysed, no code change. C3: the digest failure (`48752016430`) was a missing `GH_REPO`, added in 4.12.0; still unverified.
- Tests: `test_mutation_operators.py`, more cases in `test_outcome_predictor.py`; fixture `tests/aether/fixtures/analysis-source-baseline.ts.txt`. No test changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.
