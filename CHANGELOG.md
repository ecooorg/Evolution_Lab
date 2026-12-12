## 4.62 — Lab: unattended sessions and a status file for AI readers (LAB-P4)

- `.github/workflows/lab-conductor.yml` (trusted code from `main`, never runs candidates): every 3 hours it starts one bounded worker session (6 experiments, 3 h) when none is active. Pauses: repository variable `LAB_CONDUCTOR_DISABLED=true`, `"enabled": false`, a cancelled worker run (manual stop), 3 failed worker runs in a row. Budgets that even `force=true` cannot bypass: 48 worker runs per 24 h, 400 ledger entries. Limits are in `.github/lab-conductor.json`, bounded and validated in `aether_lab/conductor.py`; an invalid file keeps it off.
- It also refreshes after `Aether CI` on main and writes `status.json` (main SHA, CI per workflow, recent worker runs, ledger counts, the decision with its reason) to the branch `lab-status`, written only by this workflow.
- Tests: `test_conductor.py` (20: decisions, bounds, status, workflow rules). Not changed: gates, limits, isolation, `evolution_enabled=false`, production. Not verified on GitHub at the time of writing.

## 4.61 — Lab: proposals are verified independently and become pull requests (LAB-P3)

- `aether_lab/proposals.py`: a proposal (`aether-lab-proposal@1`, ≤5 files, ≤40 KB, evidence run ids) may only add baselines, `test_*.py` files and `docs/proposals/*.md`, or add ≤2 research targets to `targets.py` (checked on the syntax tree: existing entries and the rest of the module unchanged; policies limited to safe calls/methods). Workflows, control, isolation, benchmark, ledger, agent and docs cannot be proposed. Secrets and network/process imports are refused.
- Independent check in a throw-away copy with a stripped environment: registry self-check (baseline equals reference on fixtures and hidden inputs) and the whole lab test suite with the proposal applied.
- `.github/workflows/lab-proposal.yml` (dispatch with a worker run id): verifies with code from `main` and without credentials, then pushes `lab-proposal/<id>` and opens a PR. It never merges; the owner decides.
- Tests: `test_proposals.py` (18). Three tests in `test_research.py` assumed exactly three registry targets; they now derive the set from the registry (assertions otherwise unchanged). Not changed: gates, limits, `evolution_enabled=false`. Not verified on GitHub: the workflow itself (no run yet); nothing generates proposals yet.

## 4.60 — Lab: knowledge reuse from the ledger (LAB-P2)

- Summary `by_target` names `best_candidate_sha256`. The worker fetches those accepted sources (valid hashes only, read-only token) next to the summary; `research.recall` re-checks hash, size and the target's own syntax policy and adds the source to the task as data ("do not return it unchanged"). Anything missing, altered or foreign is ignored. `task-decision.json` records `knowledge`.
- Tests: 4 new in `test_research.py`. Not changed: gates, limits, the isolated execution, `evolution_enabled=false`. Not verified on GitHub yet (4.59 also awaits its first session).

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

## 4.56 — Lab P1: reliable benchmark, Gemini error policy, lab-ledger

- Benchmark (`aether_lab/benchmark.py`): warm-up, baseline/candidate/control interleaved in rotating order, 9 paired rounds on 4 input sets, median ratio, relative spread (MAD), a noise floor from the control, all measurements stored in the report. Accepted only if on every set the median ratio exceeds 1.10 and 3x the noise, the candidate wins at least 90% of rounds and the ratio is stable; outputs must also match on the benchmark inputs. The old 3-sample 5% gate is gone; a candidate equal to the baseline is rejected.
- Gemini (`aether_lab/gemini.py`): 429 moves to the next key and, if all are limited, waits 5 s then 15 s at most; 5xx and network errors retry the same key (1 s, 3 s) and stop; 400/401/403/404, an unusable reply and a missing key stop at once without trying other keys; cap of 12 requests per experiment. `api-usage.json` records requests, statuses, retries, waited seconds, estimated and reported tokens (no prompts, no keys).
- `lab-ledger` (`aether_lab/ledger.py`, `.github/workflows/lab-ledger.yml`): after each worker run the trusted workflow (code from `main`, the only one with `contents: write`) reads the artifact as data, validates it against the entry schema (types, sha256, size, no credential-like text, accepted entries need a matching candidate and a passing benchmark) and appends `entries/<run>.json`, `candidates/<sha>.py` and a rebuilt `summary.json` to the `lab-ledger` branch; existing entries are never rewritten. The worker checkout no longer keeps git credentials.
- Tests changed: `test_gemini.py` fallback test now uses HTTP 429 (a network error no longer walks all keys, by design); the session failure test patches the retry sleep. New: `test_benchmark.py`, `test_ledger.py`, 12 Gemini policy tests.
- Not changed: gates, Critic, protected paths, sandbox limits, rollback, `evolution_enabled=false`. Not verified: the ledger workflow on GitHub, the new benchmark under Actions load.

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


Releases before 4.36 were removed from this file (before 4.0 in 4.19, 4.1-4.35 in 4.23-4.62; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18_arch.md`.
