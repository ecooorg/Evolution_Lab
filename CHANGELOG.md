## 4.55 — Lab: owner-approved limits and P0 event-driven sessions

- Owner decision 2026-12-12 (quoted: "все твои рекомендации я принимаю и утверждаю. примени их прямо сейчас"), lab only: attempt ceiling 400; `src/core-util.ts` added to `allowed_evolution_paths` and `max_changed_files` 1 to 2 (an explicit list in `aether/config/settings.yaml`; the system cannot change it); D-5 has no lab cap. Production 4.55 changes synced (`verification_cost.py`, decisions document, tests).
- P0 of the owner lab instructions (archived verbatim in `archive/OWNER_LAB_INSTRUCTIONS_2026-12-12_arch.md`): `lab-session-worker.yml` no longer sleeps (timeout 25 min, one experiment per run); new `aether_lab/control.py` classifies the real experiment outcome (temporary / critical / experimental / system), keeps `session-state.json`, stops after three consecutive system errors, on a repeated identical failure, on a missing previous state, on a failed artifact upload, at the experiment budget or the deadline. `session.py` writes `experiment-error.json` and fails the run on error. Start workflow takes `max_experiments` instead of minutes.
- Tests changed: `tests/aether/test_workflow_safety.py` and `test_verification_cost.py` as in production 4.55 (ceiling and D-5 values). New: `test_control.py`, `test_workflows.py`, failure evidence test in `test_session.py`.
- Not changed: gates, thresholds, Critic, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`. Not verified: a real Actions run of the new worker.

## 4.54 — C3/WF-03 confirmed on GitHub

- Documentation only. After 4.52 the digest ran three times from `workflow_run` (03:00-03:02 UTC on 2026-12-12): `48922575352` collected the status and updated tracking issue 63, and the next two (`48922753841`, `48922778166`) skipped as fresh, so the guard works. The scheduled trigger itself is still unreliable on GitHub.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.53 — Production 4.52-4.53 synced

- Synced: audit 2 archived (`archive/AUDIT2_MOTIVATION_AND_SELF_IMPROVEMENT_arch.md`) with decisions in `docs/AETHER_MOTIVATION.md` section 13 and NEXT.md AD-1 to AD-3; production digest workflow refresh (no lab workflow); EV-11 reached 20 scored attempts in production (`better_than_base` true, shadow).
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.51 — One task ledger (synced from production)

- `docs/INDEX.md` rule 2 and `test_task_ids_have_one_ledger_in_next_md`: NEXT.md is the only task ledger; other documents cite ids without a status. See production 4.51.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.50 — Audit fixes synced from production

- Same changes as production 4.50: chat Worker context fitted to the 65535-character dispatch limit (`fitContext`), stale versions removed from NEXT.md and ARCHITECTURE.md, status words in `docs/INDEX.md`, new version-consistency test. Test expectation in `test_private_messages_are_encrypted_before_workflow_dispatch` changed with the code.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.49 — Production attempts 97-100 recorded

- Documentation only. In production, one push run chained attempts 97-100 in one job and the baseline cache hit on GitHub (`baseline_cache_hit=1`); calibration scored 14 of 20. Details: production CHANGELOG 4.49.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.48 — Attempts chain inside the job (production workflow)

- Production-only: the self-`workflow_run` design of 4.47 was rejected by GitHub and replaced by a job step running `scripts/aether-chain-attempts.sh`. The lab copy of `test_workflow_safety.py` is synced (its workflow tests are skipped here).
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.47 — Attempts chain without a push (production workflow)

- Production-only change (`aether_test_evolution.yml` chains a finished attempt into the next via `workflow_run`, success only, budget and streak guards); this lab has no such workflow. The lab copy of `test_workflow_safety.py` is synced (its workflow tests are skipped here).
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.46 — Trim CHANGELOG to its size budget

- Documentation only. The lab CHANGELOG reached 24667 bytes (limit 24000) with 4.45 and the lab docs-budget test failed on `06479cd`; the entries 4.25-4.27 were removed from both repos (see `git log -- CHANGELOG.md`). The test was not changed. Lesson: the push of 4.45 in the lab was not gated on the preflight result; every push is now gated on it.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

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

Releases before 4.29 were removed from this file (before 4.0 in 4.19, 4.1-4.27 in 4.23-4.48; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18_arch.md`.
