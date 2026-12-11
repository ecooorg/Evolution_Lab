## 4.45 — Record attempt 93: no baseline cache hit yet

- Documentation only. Attempt 93 (`48863778694`, base `5e39670`, 4.44.0) was `test_validated` and reproduced the exact-count E4 on `analysis-source.ts` (0.475, 7/7). The baseline cache missed: the key covers every committed file outside `aether/state` and `aether/memory` (the sandbox tests read docs and sources), so any docs or code commit changes it. A hit needs two attempts on one tree, for example one started by the sleep `workflow_run`. The cache is therefore a steady-state saving, not a saving for attempts that follow a push. Walk-forward scored 10 attempts of the 20 needed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.44 — Record attempts 91 and 92: E4 reproduced

- Documentation only. Attempts 91 (`48858001160`, 4.42.0) and 92 (`48860220216`, 4.43.0) both steered to `analysis-source.ts` and chose `read_file_direct`: ops effect 0.475, 7/7 wins, floor 0, correctness unchanged, three E4 items each, identical to attempt 90, so the exact-count result is deterministic and reproduced (EV-08). Attempt 92 was the first with canonical candidates (all three pre-screen candidates `e4_produced`, style ok) and the first to store a baseline cache entry (a miss, 53 s); the first cache hit is still unverified.
- Finding: the `*/15` cron of the attempt workflow fired once today (04:22 UTC), so attempts start only from pushes and from the sleep `workflow_run`; a cycle takes 5.2 to 5.5 minutes.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.43 — Canonical candidates before the pre-screen; baseline validation cache

- EV-09: `evolution._canonicalize_generations` runs the canonical printer on each candidate text before the E4 pre-screen, so the measurement and the 140-character style check see the form that will land (attempts 88 and 89 rolled back for an overlong line and format drift). The later formatting step is unchanged and idempotent.
- B2/CG-05 (approved task; owner request 2026-12-11 to speed up attempts): the test lane reuses a passing baseline sandbox validation when the key matches. The key is the git tree without `aether/state` and `aether/memory` plus the validation script text (a key on the exact SHA never hits, because every attempt commits state). A pass is reused at most twice and for 24 h; failures are never cached; production never uses it; candidate validation, Critic, T2-03 and remote checks are unchanged. Cached seconds feed the same 2x runtime check. Entry: `baseline_validation_cache` in `test_evolution_trial.json`, `phase_timings.baseline_cache_hit`.
- Tests: `test_baseline_cache.py` (new). Four source-order tests (`test_candidate_gates`, `test_candidate_prescreen`, `test_candidate_generation`, `test_workflow_safety`) matched the literal call `baseline_validation=_validate_sandbox_tree(baseline_root)`; the call is now `_baseline_validation_with_cache(...)`, so their needle changed with the same ordering assertions, and the wrapper test checks that it still delegates to `_validate_sandbox_tree`.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.42 — Record attempt 90: first exact-count E4 evidence

- Documentation only. Attempt 90 (`48855923817`, base `3ae88e5`, 4.41.0) steered to M-05 `analysis-source.ts` after the nightly index admitted it (3 evidence items, robustness 0.964; T2-03 unchanged). The pre-screen chose the deterministic operator `read_file_direct`: 47.5% fewer file-system operations, 7/7 interleaved wins, p 0.0078, noise floor 0, correctness digest unchanged, three E4 items in `details.e4_shadow.ops`. Remote checks passed on test ref `46135bc` (`48857129645`, `48857132981`, `48857137127`, `48857140898`); the ref was deleted and verified.
- Honest limits: test lane and shadow only, nothing merged to `main`; the wall-time metric showed no effect (0.026 below floor 0.077), so the top-level `e4_shadow.status` is `rejected`; fewer operations do not prove a speedup; the production publication gate still fails closed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.41 — Sandbox validation names the files with formatting drift

- Attempt 89 (`48854719616`, 4.40.0, `benchmark-engine.ts`, M-03) was `rolled_back`: all three pre-screen candidates carried a line over 140 characters and the sandbox `format_check` failed, but the kept tail was cut base64 and the file was unknown. `failure_summary` now says `format drift: <files>` (payload dropped). Test added in `test_evolution.py`.
- Finding: wall-time pairs (M-03 targets) currently produce candidates that fail style gates; the 4.39 change moved attempts from validated-but-useless (`analysis-binary.ts`) to rolled back. Both give no E4; the real unlock remains admitting `analysis-source.ts` (nightly index) for the exact-count path.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.40 — Pre-screen ranks candidates with an overlong line last

- Attempt 88 (`48853395746`, 4.39.0) showed the 4.39 path working on GitHub (`exact_ops_dropped`, wall-time pair `benchmark-suite.ts` M-03) and was `rolled_back`: the chosen candidate had a source line over 140 characters and failed the capability size gate after a 48 s sandbox run. `candidate_prescreen` now records `style_ok` per candidate and never prefers one with an overlong line. The size gate itself is unchanged. Test added in `test_candidate_prescreen.py`.
- Attempts 86 and 87 were `test_validated` (10th, 11th) without E4. Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.39 — Drop exact-count pairs that have no editable hot spot

- `experiment._steer_prefilter`: when the baseline attribution completed and no exact-count pair has its operations in the target file (attempts 85 and 86 spent a full cycle on M-04 `analysis-binary.ts`, 5 of 3820 operations), the exact-count pairs are dropped and only the admitted wall-time pairs stay; if none remain the lane returns `proposal_only` / `no_exact_ops_headroom` without a model call. An unavailable attribution still keeps the old pairs. Tests: `test_mutation_operators.py` (steer cases extended; the earlier fall-back assertion changed because the fall-back itself changed, not weakened) and `test_experiment.py`.
- This is a narrowing of the offered choices only; every gate is unchanged. A push under `aether/core` also starts the sleep index, which now sees `tests/analysis-source.test.ts`.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.38 — Dedicated tests for the source inventory analyzer

- New `tests/analysis-source.test.ts` (6 tests on real temporary trees): counts, excluded and hidden directories, comment-aware import extraction and ranking, manifest handling, the size limit, evidence and limitations. `analysis-source.ts` had one consumer test (`research-cycle.test.ts`) and therefore only two graph evidence items; the admission forecast rejected it (robustness 0.834 < 0.90) although it is the only editable M-05 hot spot. The new test is genuine coverage (a second `tested_by` relation) and also pins the behaviour that EV-09 operators must preserve. No gate, threshold or allowlist changed; whether the target is admitted is decided by the unchanged T2-03 computation after the next sleep index.
- Attempt 86 (`48830783746`, base `64b9706`, 4.37.0, M-04) was `test_validated` (10th); all pre-screen candidates were rejected by E4, steering fell back, no E4 yet. Details in NEXT.md; the attempt log 72-85 moved to `archive/NEXT_attempt_log_72-85_arch.md`.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.37 — Record attempt 85 (attribution observed on GitHub)

- Documentation only. Attempt 85 (`48829164031`, base `a8b1ee2`, 4.36.0) was `test_validated`; the operation attribution ran in the real sandbox and the walk-forward calibration scored 3 attempts (not better than base yet). Steering fell back because `analysis-source.ts` is not admitted. Details in NEXT.md.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.36 — Attribution steering, mutation operators, predictor calibration

- Owner instruction: continue with EV-08, EV-09, EV-11, B6 and C3. The branch `debug/process-inspector-format` (one old debug commit of 2026-12-10) is gone from `Aether_Reverse`.
- EV-07 fix: the exact count now also counts `FileHandle` methods (`read`, `readFile`, `stat`, `close`); before, an `open` + `fh.readFile` pair was undercounted, which made a faster edit look slower (404 vs 212 after the fix).
- EV-08: `e4_sandbox.attribute_ops` counts exact operations per source file for the baseline; `experiment.steer_by_attribution` keeps only pairs whose target produces at least 20 and 10% of them (`details.ops_attribution`). Finding: M-04 is 3772 of 3811 operations in `core-util.ts` (hashing, not editable); M-05 `analysis-source.ts` is the editable hot spot but fails admission (2 evidence items, robustness 0.834).
- EV-09: `mutation_operators.py` with two tested operators for `analysis-source.ts`; the candidates join the B3 pre-screen before model alternatives. Emulated sandbox: 404 to 212 operations, 7/7 wins, floor 0, digest unchanged.
- EV-11: `outcome_predictor.walk_forward` (Brier score and fitness error against the previous rates) in `outcome_forecast.calibration`. B6: analysed, no code change. C3: the digest failure (`48752016430`) was a missing `GH_REPO`, added in 4.12.0; still unverified.
- Tests: `test_mutation_operators.py`, more cases in `test_outcome_predictor.py`; fixture `tests/aether/fixtures/analysis-source-baseline.ts.txt`. No test changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.35 — Record attempt 83 (exact operation counts observed on GitHub)

- Documentation only. Attempt 83 (`48824236235`, base `502885e`, 4.34.0) was `test_validated`; the exact operation count worked in the real sandbox (7 pairs, noise floor 0, effect 0.0) and the behaviour-changing candidate ranked last. No E4 evidence yet. Details in NEXT.md.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.34 — Pre-screen never prefers a candidate that changed behaviour

- Attempt 82 (`48822586050`, base `55d7878`, 4.33.0, M-04) was `rolled_back` at candidate validation: all three pre-screen candidates removed the file SHA-256 hashing (operation count -99.9%, wall -97%), the E4 correctness digest rejected them, but the pre-screen still chose one by effect and the capability test "Binary result carries a SHA-256 evidence record" failed in the sandbox. Gates and tests worked as designed; main was not touched.
- `candidate_prescreen`: a candidate whose correctness fingerprint changed ranks last (`correctness_unchanged` in each row). The EV-04 context now tells the model not to drop or change evidence and to prefer fewer repeated reads or larger hash chunks.
- New test `test_attempt_82_candidate_that_changes_behaviour_is_never_preferred`; no test changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.33 — Test lane offers pairs with an exact operation count first

- Attempt 81 (`48820902066`, base `cc6cf32`, 4.32.0) chose M-03 (CLI wall time), which has no exact count, so `ops` was `unavailable`: `e4_shadow` rejected (effect -0.002, floor 0.029). The 88 forecast-admitted pairs included M-03.
- `experiment.exact_ops_pairs`: when any E4-relevant pair uses M-04, M-05 or M-06, only those are offered (`exact_ops_only` in the prefilter report); with only M-03 left, nothing changes. New test in `test_experiment.py`; no test changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.32 — Exact operation-count E4, fitness score, shadow outcome predictor, improved path

- Owner agreed (2026-12-11) to change course: wall-time E4 is bound by a 4-8% noise floor while edits give 1-2%, so the plan now removes noise first (NEXT.md Wave G, EV-07..EV-11).
- EV-07: `e4_sandbox` also counts file-system calls, hash updates and 64 KiB blocks for one call after warm-up (M-04..M-06), in the same 7 interleaved pairs with the same correctness digest. The exact count has noise floor 0; `min_effect`, the 7/7 sign test and the same-code control are unchanged. Result: `details.e4_shadow.ops`. The B3 pre-screen ranks exact evidence first. Local check on an emulated sandbox: counts 3777/3775/3777, so a cached `readPrefix` was seen as a 2-operation effect and correctly rejected by `min_effect`.
- B4: `evolution_fitness.candidate_fitness` (score in [0, 1], 0 when behaviour changed). B5: `outcome_predictor` ranks admitted pairs from archived attempt `features` (shadow, `details.outcome_forecast`); `run_test_evolution.py` now archives `features`, older rows have none.
- EV-10: LeWorldModel (arXiv 2603.19312) reads as a pixel-based control world model, not an LLM replacement; recorded in NEXT.md.
- New tests: `test_outcome_predictor.py` plus ops cases in `test_e4_sandbox.py` and `test_candidate_prescreen.py`. No test was changed, weakened or removed.
- Not changed: `evolution_enabled=false`, allowlist, protected paths, Critic threshold, sandbox limits, remote checks, rollback, the 147 ceiling. Not verified: the ops counters inside the real Docker sandbox on GitHub.

## 4.31 — archive/ files renamed to NAME_arch.EXT and frozen

- Owner instruction (quoted): "Добавь в обоих репо к именам всех файлов в папке archive и вложенных в нее папках суффикс _arch. ... Чтобы не было путаницы из-за файлов с одинаковыми именами. ... В документации необходимо зафиксировать что файлы в архиве не изменяются и не удаляются."
- All 30 files under `archive/` (including `docs/` and `research/`) were renamed with `git mv` (for example `AUDIT.md` became `AUDIT_arch.md`); their content is unchanged. Every pointer outside the archive (`NEXT.md`, `CHANGELOG.md`, `docs/*.md`, `tests/aether/test_docs_budget.py`) now uses the new names.
- Rule recorded in `AGENTS.md` section 1 and `docs/INDEX.md` rule 6: archived files are never edited or deleted; condensing adds a new `_arch` copy.
- Tests: `test_archive_is_documented_...` uses the new names; new `test_every_archive_file_carries_the_arch_suffix_and_the_freeze_rule_is_documented`. No test was disabled, since none became red.
- Also in this release: `docs/EXECUTION_STATE.md` rewritten as a current checkpoint (it described 3.1.71).
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.30 — EV-06: baseline CPU profile in the edit prompt; E4 correctness covers evidence

- Evidence: attempt 78 (`48805399574`) ran the B3 pre-screen on GitHub; all three candidates were within noise. The model had no information on where time is spent.
- EV-06 (`aether/core/e4_sandbox.py`, `evolution.py`): in the test lane, for an E4-measurable metric, the unchanged baseline is built in the sandbox and the same measurement runs once under `node --cpu-prof`; self time is grouped by function (Reverse `dist/` functions by name and file, node built-ins by name and module, everything else lumped). The top 8 shares go to the edit prompt and the B3 alternatives inside an untrusted-data block; the profile is stored as `baseline_profile`. Never raises; no profile means the prompt is as before.
- E4 correctness: the in-process digest now covers findings and evidence (kind, source, sha256, details without ids, timestamps and artifact paths). A candidate that skips hashing or drops evidence changes the digest, so it can never yield E4. Local check: the digest is stable across arms for M-04…M-06.
- Records: G4-FLAKE closed after six consecutive accelerated G3/G4 passes (run ids in NEXT.md).
- Tests: new cases in `tests/aether/test_e4_sandbox.py`. No expectation changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.29 — B3/CG-06: several candidates per hypothesis, chosen by an E4 pre-screen (test lane)

- Evidence: attempts 71-77 produced five `test_validated` cycles, but no candidate was measurably faster (attempt 77, `48803461438`: in-process noise floor 0.060, effect 0.004). One candidate per hypothesis leaves no choice.
- New `aether/core/candidate_prescreen.py`; `evolution.py` calls it only in the test lane, when `grounding.candidate_prescreen_count` (new, 3; missing means 1 = off) is above 1 and the metric is E4-measurable. Up to two alternative edits are generated (each with CG-13 type-check repair; earlier diffs reach the model only as untrusted data), each alternative is written into a copy of the baseline tree and measured with `measure_candidate_e4`, and the best (E4 evidence first, then effect; ties and unmeasured keep the first) continues. Every later gate is unchanged; `generate_candidate_patch` now also returns the updated text for search/replace edits.
- Local end-to-end check (emulated sandbox, M-06): a slower first candidate lost to a faster alternative (effect 0.924, E4).
- Tests: new `tests/aether/test_candidate_prescreen.py`; one new case in `test_candidate_generation.py`. No expectation changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.28 — EV-05: time the analysis functions in-process for M-04…M-06

- Evidence: attempt 76 (`48801520758`) was the fourth `test_validated` cycle; its E4 measurement (M-03 CLI wall time) had noise floor 0.067 and effect 0.001. A whole-process wall time is mostly node start-up and module loading, so edits to an analysis file cannot reach the noise floor.
- Change (`aether/core/e4_sandbox.py`): for M-04, M-05 and M-06 each observation now imports the arm's built `dist/` module in one node process, makes a warm-up call, then times 3 (binary, source) or 10 (dependencies) calls of `analyzeBinary`, `analyzeSource` or `analyzeDependencies` on the same fixed input; the per-call mean is the metric and the digest of the last call's findings is the correctness fingerprint. M-03 still times the CLI process. Metric names became `analyze_*_call_ms`; `measurement_context` describes the new measurements, so planner and edit prompts state them.
- Local emulation (not Docker): same code rejected for all three; a seeded 25 ms per call gives E4 for M-06 (effect 0.95, floor 0.076); M-04/M-05 move in the right direction but stay inside this VM's I/O noise.
- Test change disclosed: `test_faster_candidate_produces_e4_in_shadow` now expects metric name `analyze_binary_call_ms` (was `cli_binary_header_wall_ms`) because the measurement itself changed. New test for the in-process harness.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.27 — EV-04: tell the planner and the editor what the metric measures

- Evidence: attempt 75 (`48799989966`) reached `test_validated` with EV-03's (M-03, `src/benchmark-engine.ts`) and the B1 E4 measurement ran on GitHub (noise floor 0.080, effect -0.014, no E4). The candidate was valid but not measurably faster; the model was never told what M-03 times.
- Change: `e4_sandbox.measurement_context(metric_id)` gives one fixed sentence per sandbox-measurable metric (the exact CLI command whose wall time is measured, 7 interleaved triples, median speedup above the noise floor in all 7 pairs, identical findings). It is appended to the planner prompt when EV-03 pairs are offered, and to the edit prompt (`generate_candidate_patch(context=...)`). Nothing else in either prompt changed.
- Docs: `docs/INDEX.md` now points to `archive/research/skill-investigation_arch.md`, where the owner moved it.
- Tests: new cases in `test_candidate_generation.py` and `test_experiment.py`; one assertion added to `test_test_lane_prefilter_offers_only_admitted_pairs` (no context without E4-relevant pairs). No expectation was weakened.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.26 — EV-03: offer E4-measurable (metric, target) pairs in the test lane

- Evidence: attempts 71 and 73 (`48796095314`, `48798195182`) both reached `test_validated`, both with metric M-01 (build time), which the B1 sandbox cannot measure per run, so `e4_shadow` was `metric_not_sandbox_measurable` and no publication evidence could ever follow.
- Change (`aether/core/experiment.py`): `E4_METRIC_SCOPE` maps M-03 to `src/benchmark-*`, M-04 to `src/analysis-binary*`, M-05 to `src/analysis-source*`, M-06 to `src/analysis-dependencies*`. When the EV-02 prefilter is active and at least one forecast-admitted pair is in that scope, only those pairs go to the planner; otherwise all admitted pairs remain (`e4_relevant_only` records which). Admission, T2-03 and every later gate are unchanged; this only narrows choices.
- Tests: new cases in `tests/aether/test_experiment.py`, including a check that the scope equals the metrics `e4_sandbox` can measure. No existing expectation changed.
- NEXT.md: condensed the four T0-07 attempt 8-11 notes and the old CG list (originals in `archive/NEXT_pre_4.22_arch.md`).
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.25 — First test_validated cycle; CG-13 type-check repair; metric-aware E4 measurement

- Evidence: attempt 71 (`48796095314`, 4.23.0) is the first `test_validated` cycle: the EV-02 prefilter chose a forecast-admitted target, and T2-03, the independent Critic, sandbox validation and all four remote checks passed on a disposable test ref, which was deleted; main was not modified. Run ids are in NEXT.md.
- CG-13 (new): attempt 72 lost a 58.6 s baseline to a candidate that did not compile. `generate_candidate_patch` takes `verify_fn`; `evolution._typecheck_candidate` runs `tsc --noEmit` on the edited target in the disposable worktree (nothing from the candidate is executed; the file and a temporary `node_modules` link are restored). Target diagnostics (at most 5 lines of 200 chars) return to the model inside an untrusted-data block within the existing `MAX_REPAIRS`. Environment failures return None and the sandbox decides as before. The worktree is now created before generation.
- B1: `measure_candidate_e4` takes `metric_id` and runs the matching CLI command on one fixed input for every arm (M-03, M-04, M-05, M-06); the correctness fingerprint now includes a findings digest. Other metrics return `metric_not_sandbox_measurable`. Local emulation: same code rejected for all four; seeded 30 ms faster candidate gives E4 for M-03 and M-06 and no E4 for M-04/M-05 (effect inside the noise floor).
- Tests: new cases in `test_candidate_generation.py` (including a real compiler check) and `test_e4_sandbox.py`. No existing expectation changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## Older releases

Releases before 4.25 were removed from this file (before 4.0 in 4.19, 4.1-4.24 in 4.23-4.37; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18_arch.md`.
