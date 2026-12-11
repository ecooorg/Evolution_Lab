# NEXT.md section "Evolution lane 4.23–4.27" as it stood in 4.31 (frozen copy)

Added in 4.32 when NEXT.md was condensed; never edited or deleted.

## Evolution lane 4.23–4.27 (EV-02…EV-04, CG-13, B1)

- [x] EV-02 (4.23) — test lane offers only forecast-admitted (metric, target) pairs (`grounding.admission_prefilter: test_lane`). Forecast vs T2-03: true negatives 7/7 (attempts 64–70), true positives 3/3 (71, 73, 75). A T2-03 rejection of a forecast-admitted pair is a false positive and must be recorded here.
- [x] A5/P6-10 — first `test_validated`: attempt 71 (`48796095314`, base `778a157`, `src/analysis-binary.ts`, M-01); remote checks `48796638079`, `48796642189`, `48796646063`, `48796649592` success; ref deleted; main unchanged. D-5 cost sample: cycle 217 s (remote 110 s), one model call.
- Attempt 72 (`48796800546`): candidate did not compile → CG-13. 73 (`48798195182`, M-01): `test_validated`. 74 (`48799381525`): validated, refused `origin/main moved` (concurrent push; correct). 75 (`48799989966`, M-03, `src/benchmark-engine.ts`): `test_validated`.
- [x] G4-FLAKE (4.23) — seeded control takes a 3-run median per sample and names its verdict; accelerated G3/G4 passed six times in a row: `48796790312`, `48798068907`, `48799601206`, `48801449149`, `48803376415`, `48805210770`.
- [x] B1/CG-09 (4.24–4.25) — `e4_sandbox.measure_candidate_e4` measures the hypothesis metric (M-03…M-06; same input every arm; findings digest) in the test lane, shadow. Observed on GitHub in attempt 75: 21 runs in 2.9 s, noise floor 0.080, effect −0.014 → no E4.
- [x] CG-13 (4.25) — host `tsc --noEmit` of the edited target before the sandbox; diagnostics return as untrusted data within `MAX_REPAIRS`. A sandbox compile failure after 4.25 is a CG-13 defect.
- [x] EV-03 (4.26) — when possible, only E4-measurable pairs (`E4_METRIC_SCOPE`) are offered.
- [x] EV-04 (4.27) — planner and edit prompts state what the metric times and what E4 needs. Evidence contract: record the first attempt with `e4_shadow.status=e4_produced`.
- Attempt 76 (`48801520758`, base `2fefb30`, 4.27.0, EV-04 context): `test_validated` (4th); (M-03, `src/benchmark-engine.ts`); floor 0.067, effect 0.001, no E4.
- [x] EV-05 (4.28) — M-04…M-06 are timed in-process (warm-up call, then 3/3/10 calls of `analyzeBinary`/`analyzeSource`/`analyzeDependencies` from the arm's `dist/`), findings digest unchanged as correctness. M-03 keeps the CLI measurement.
- Attempt 77 (`48803461438`, base `4ede8db`, 4.28.0): `test_validated` (5th); (M-04, `src/analysis-binary.ts`); floor 0.060, effect 0.004, no E4.
- [x] B3/CG-06 (4.29) — with `grounding.candidate_prescreen_count: 3` and an E4-measurable metric, the test lane generates up to two alternative edits (earlier diffs shown as untrusted data), measures every candidate against the baseline with the E4 harness and continues with the best (E4 first, then effect; ties keep the first). All later gates unchanged. Attempts record `candidate_prescreen` and `candidate_prescreen_seconds`.
- Attempt 79 (`48807888943`, base `2ba4cac`, 4.30.0, EV-06): `test_validated` (7th); (M-04, `src/analysis-binary.ts`); E4 rejected, effect 0.011, floor 0.051; pre-screen effects −0.023, 0.019, −0.014; baseline profile: 45% in crypto hash `update`, 28% idle. The first exact-count (EV-07) attempt is the next one after 4.32.
- Attempt 78 (`48805399574`, base `ac38d92`, 4.29.0): `test_validated` (6th); B3: 3 candidates measured (effects 0.021, −0.007, −0.007), final E4 rejected. Cycle 393 s.
- [x] EV-06 (4.30) — in the test lane the baseline is CPU-profiled in the sandbox for the hypothesis metric, and the top 8 self-time entries go to the edit and alternative prompts as untrusted data (`details.baseline_profile`, `baseline_profile_seconds`). The E4 correctness digest also covers evidence, so dropping evidence is never a speedup.

