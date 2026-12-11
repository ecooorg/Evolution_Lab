## 4.18 — Model availability corrected; 4.17.0 model choice reverted (CG-10)

- Owner statement (quoted): "Для всех ключей которые есть в обоих репозиториях доступны только вот эти модели: MODEL_CASCADE_LIGHT=\"gemini-3.5-flash-lite,gemini-3.1-flash-lite\" MODEL_CASCADE_STRONG=\"gemini-3.5-flash-lite,gemini-3.1-flash-lite\" Исправь и зафиксируй это в документации и коде."
- Correction of 4.17.0: it introduced `gemini-3.8-flash` and `gemini-4-argon`, which the keys cannot use. The 4.17.0 claim that the Critic lane already ran those models successfully was an unverified inference from the hard-coded workflow value and is withdrawn; the stronger-model change is not possible with the available keys, so CG-10 is closed as not feasible, not as done. `deep_model` is again `gemini-3.5-flash-lite`.
- Code: `aether_test_evolution.yml` (production) no longer hard-codes `MODEL_CASCADE_LIGHT: gemini-3.8-flash,gemini-4-argon` (a pre-existing value that every attempt before this change would have had to fall through) and uses `vars.MODEL_CASCADE_LIGHT || 'gemini-3.5-flash-lite,gemini-3.1-flash-lite'`; its strong default is the same pair. In the lab, the smoke and positive-test defaults that named `gemini-3.8-flash` use the same pair.
- Documentation: `aether/AETHER.md` states the available models and no longer suggests `gemini-3.8-flash` or `gemini-3.1-pro`. `NEXT.md`: CG-10 status corrected.
- Tests: the two 4.17.0 model tests are replaced by `test_only_the_models_available_to_the_owner_keys_are_configured`, which fails if any default in settings or any workflow cascade names another model. Not changed: Critic threshold, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.
- Consequence: candidate quality cannot be raised by model choice; remaining levers are prompt/context quality and target selection (EV-02, CG-06, CG-07).

## 4.17 — Stronger `deep_model` for candidate generation (CG-10)

- Owner decision (quoted, answer to the registered CG-10 question): "Включаем более сильную deep_model для генерации кандидатов (CG-10) — да".
- Evidence: candidate generation calls `generate(..., deep=True)`, which reads `MODEL_CASCADE_STRONG`; the controlled-evolution workflow defaulted it to `gemini-3.5-flash-lite,gemini-3.1-flash-lite`, the weakest tier, while the Critic lane there already runs `gemini-3.8-flash,gemini-4-argon` successfully (attempts 58-64 reached and passed the Critic). Attempts 59 and 63 produced candidates that regressed the capability suite, i.e. a candidate-quality problem rather than a pipeline defect.
- Change: `aether/config/settings.yaml` `deep_model` is now `gemini-3.8-flash`; in production the controlled-evolution workflow default for `MODEL_CASCADE_STRONG` is `gemini-3.8-flash,gemini-4-argon,gemini-3.5-flash-lite` (the previous model stays as last fallback). A repository variable `MODEL_CASCADE_STRONG`, if the owner has set one, still takes precedence; it could not be read from this session (Actions variables API is not reachable through the proxy).
- Not changed: Critic threshold, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, `max_changed_files`, the 147 ceiling. Pulse and Sleep cascades are untouched.
- Not verified: the Gemini model names were not called from this session (no API key available); the order `gemini-3.8-flash` before `gemini-4-argon` mirrors the owner's own light-lane list and is not a measured ranking. The next controlled attempt shows whether generation works; if a name is rejected the cascade falls through to the next one. New tests `test_deep_model_is_stronger_than_the_light_fallback_and_candidate_lane_uses_it` and `test_test_evolution_strong_cascade_leads_with_models_already_used_by_the_light_lane`; no expectation changed or removed.

## 4.16 — Record attempt 63 and the execution-ledger status (documentation only)

- Owner rule (quoted): "в дальнейшем при каждом изменении документации или продуктового кода поднимай версию на одну десятую".
- `NEXT.md`: attempt 63 (`48772436834`) recorded; Execution-order statuses updated from observed evidence (A1, A2, A4, C1, C2 done; A3 in progress; B1 in progress; C3 pending verification). No code, gate or safeguard changed.

## 4.15 — Shadow admission forecast for evolution targets (EV-01)

- Owner instruction (quoted): "Новые алгоритмы приветствуются, если они улучшают качество генерации кандидатов, отбор или измерение доказательств." (relayed in this conversation; shadow by default).
- Attempt 62 (`48771521395`, base `d36058b`): with the 4.14.0 fixture fix the sandbox baseline passed all five steps (54.2 s). The candidate (target chosen by the planner) was then rejected by the T2-03 admission gate: two evidence items, PSI 0.166, confidence 0.956, robustness 0.834 < 0.90; the most influential item `ev_a4b6782fabb0b03bb96ad579` moved the nominal confidence by 0.166 when left out. Attempt 58 was rejected the same way. These are legitimate gate decisions; nothing was loosened.
- New `aether/core/admission_forecast.py`: computes, before any candidate exists, the admission verdict the gate will reach for the chosen evidence and for every eligible target with the chosen metric (same `evaluate_critic_trace_gate(..., gate="admission")` the gate uses; evidence assembled like Critic v2: target graph evidence plus fresh metric-baseline evidence). `experiment.propose_hypothesis` records it as `admission_forecast` in the attempt result. Shadow only: it does not change the planner prompt, the chosen target or any gate; failures are recorded as an error field and never affect the attempt.
- Activation criterion for a later, separate change: forecasts agree with the real admission decision on observed attempts; then the planner may be offered only forecast-admitted targets. New tests `tests/aether/test_admission_forecast.py`. Not CI-verified at the time of writing.

## 4.14 — Capability suite fixtures fit the sandbox descriptor limit

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- Attempt 61 (`48770338798`, base `23c8818`): the compact result line from 4.13.0 worked and showed the real baseline failure: the capability suite failed 4 of 192 checks inside the sandbox (`Source — scan is capped at 5000 files…`, `Source — files above the size cap…(AUDIT F-09)`, `Docs — ARCHITECTURE.md…(AUDIT F-15)`, `Docs — every finding and recommendation ID of docs/AUDIT.md…`). Reproduced locally with `ulimit -n 1024` (the sandbox limit): two fixtures created 5100 files with one `Promise.all`, hit `EMFILE`, and the in-flight writes then starved the next two checks of descriptors. CI runners have a much higher limit, so the remote checks never saw it.
- Fix (test code only; no product code, assertion or sandbox limit changed): `writeManyFiles` in `tests/capabilities-suite.ts` writes fixtures in batches of 200. Verified: under `ulimit -n 1024` with a `noexec` temp dir the suite passes 192/192 and the whole in-container validation script passes all five steps.
- `AGENTS.md` section 10 now lists the sandbox limits that every test must respect (noexec `/tmp`, 1024 descriptors, 128 processes, 2 GiB, 300 s, compact result line). Not CI-verified at the time of writing.

## 4.13 — Sandbox result line fits the output caps

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- Attempt 60 (`48769122582`, base `da9b7ef`) was refused at `baseline_validation` with `steps: {}` although Node tests (233) and Python tests (563) passed. Cause: the in-container script printed one result line containing a 500-character stdout and stderr tail for every step; with the fifth step from 4.12.0 that line (about 9.7 KB in a reproduction) exceeded what is kept (the sandbox output limiter keeps the first 8 KiB, `_run` keeps the last 2500 characters), so the `AETHER_VALIDATION_RESULT=` marker was cut off and parsing failed closed.
- Fix: the script now emits a compact line (status, exit code, seconds, at most three 120-character failure lines, a 200-character tail only for failed steps) and sheds detail in a fixed order until the line is at most 2000 characters. The output caps, the timeout and the fail-closed parsing are unchanged. The script moved to the module constant `_SANDBOX_VALIDATION_SCRIPT` so tests can execute it. Measured on a stripped tree copy: all five steps passed and the whole output was 456 bytes.
- New test `test_sandbox_result_line_survives_the_output_caps_even_when_every_step_fails` executes the real script in-process with verbose stubbed commands and applies both caps (passing, all failing, capability-only failing). Not CI-verified at the time of writing.

## 4.12 — Capability suite inside the evolution sandbox

- Owner instruction (quoted): "делай, проверяй, и вноси правки и новые алгоритмы если считаешь это полезным для проекта."
- Attempt 59 (`48767457755`) was the first full isolated cycle since 54: admission, independent Critic, sandbox baseline and candidate validation passed; the candidate `8e69db9` (one file, `src/benchmark-engine.ts`) was published only to `aether-test-evolution/aa2a1c15…`; remote Aether CI `48767778751`, Structure `48767785156` and Supply chain `48767789246` passed and Capabilities `48767782003` failed; the test ref was deleted and cleanup verified; main untouched. Full cycle 162 s (remote checks 112 s).
- Cause of the Capabilities failure: the candidate ran benchmark repetitions concurrently and removed the stop-after-failure `break`; capability check "a timeout kills the command, flags the run and stops further repetitions" failed. Reproduced locally: `npm test` passes with the candidate, the capability suite fails 1 of 192. The gate worked as intended.
- Change (stricter, not looser): the sandbox now also runs `dist-tests/capabilities.check.js` (`capability_check`, after `node_tests` builds it), so such candidates are refused before a remote check is spent. `SANDBOX_VALIDATION_STEPS` now has five steps; a missing or failing step fails validation. The in-container script was run on a stripped tree copy with a `noexec` temp dir and `HOME` under it: all five steps passed in 65 s (capability suite 30.7 s), inside the unchanged 300 s sandbox limit. No limit, threshold, allowlist or `evolution_enabled` changed.
- Test changes: the sandbox-result fixture in `test_sandbox_build_and_both_test_suites_share_one_container` gains `capability_check`; `test_sandbox_validation_completeness_matches_the_commands_it_runs` also rejects a result without it; new `test_sandbox_runs_the_capability_suite_after_node_tests_build_it`. Not CI-verified at the time of writing.

## 4.11 — Node 24 action pins (WF-02) and diagnosable T2-03 rejections

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- WF-02: runs warned that `actions/setup-python@a26af69…` and `actions/upload-artifact@ea165f8…` target Node 20 (e.g. attempt run `48765468788`). After reviewing the pinned commits (their `action.yml` declares `node20`; the new ones declare `node24`, and every input the workflows use still exists), they are replaced by `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0) and `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9` (v7.0.2, already used by 13 other steps). In the lab, the two lab-only workflows also used mutable tags (`checkout@v4`, `setup-python@v5`, `upload-artifact@v4`, `download-artifact@v4`); they are pinned to the same reviewed SHAs as production (`checkout` v7.0.1, `download-artifact` v8.0.2). Permissions, triggers and inputs are unchanged. New test `test_workflows_do_not_pin_reviewed_node20_action_releases` also requires a full commit SHA for these two actions.
- EV-01 diagnosis aid: attempt 58 (`48766506327`) passed baseline validation and was rejected by the T2-03 admission gate, but the ledger kept only the reason. A rejection now also records a numeric summary (`psi`, `confidence`, `robustness`, `evidence_count`, most influential evidence ID and its leave-one-out delta). The gate itself is unchanged. New test in `test_candidate_gates.py`. Not CI-verified at the time of writing.

## 4.10 — E4 evidence producer in shadow mode (CG-09) and a sandbox-safe WF-01 route test

- Owner instruction (quoted): "делай, проверяй, и вноси правки и новые алгоритмы если считаешь это полезным для проекта."
- New `aether/core/e4_producer.py`: counterbalanced interleaved baseline/candidate/same-code-control schedule, a runner that records every observation (exceptions become failed observations), and a deterministic summary that produces exactly the `measurements` keys `evaluate_publication_gate` reads plus up to three E4 items (`interleaved_paired_effect`, `exact_sign_test`, `same_code_control`). Statistics: median paired relative effect, noise floor from the A versus A' control (nearest-rank 90th percentile), exact one-sided sign test for the candidate, two-sided sign test and median-bias check for the control. Any failed test, changed correctness fingerprint, incomplete or duplicate pair, non-finite metric or fewer than 7 pairs yields no evidence.
- Shadow only: not imported by `evolution.py`; production publication still fails closed (`evaluate_publication_gate(None,None)`), and a test enforces that. No gate threshold, allowlist, protected path or `evolution_enabled` changed; no dependency added.
- Sandbox fix: attempt 57 (`48765468788`) was refused at `baseline_validation` because the 4.9.0 route test wrote an executable `gh` stub into `/tmp`, which the evolution sandbox mounts `noexec`. The test now runs the embedded route script in-process with `subprocess.run` stubbed (same assertions, no executable file), and the route script treats an `OSError` from `gh` as an unknown file list (skip, fail closed) instead of crashing.
- New tests `tests/aether/test_e4_producer.py` (12), including a strong synthetic improvement that passes the real publication gate and rejections for no effect, failing tests, a biased control, changed correctness, wrong direction and malformed input. Documented in `docs/AETHER_EVOLUTION.md`. Not CI-verified at the time of writing.

## 4.9 — Correct the WF-01 trigger routing and the sandbox completeness check

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- 4.8.0 did not work: GitHub `paths-ignore` skips a push only when *every* changed file matches, so the 4.8.0 push (`369aa93`, which also changed docs and version files) still started controlled test evolution directly (`48763899951`, attempt 55) and the shared lock again cancelled measurement (`48763899702`). The `workflow_run` route then started a second attempt (`48763989905`).
- Fix (production workflow only; the lab has no `aether_test_evolution.yml`): the workflow-level `paths-ignore` is replaced by a small `route` job (read-only `contents` permission) that lists the pushed files through the compare API and skips the attempt when any of them matches the push `paths` of `aether_sleep.yml` (read from that file, so the two cannot drift) or when the file list is unknown. The `aether-cognitive-lock` group moved from workflow level to the attempt job, so a skipped attempt never enters the lock. Unchanged: lock group and `cancel-in-progress: false`, `ecooorg` actor check, 147 ceiling, main-branch condition.
- Sandbox defect from 4.7.0 (critical, blocks every attempt): 4.7.0 added `format_check` to the in-container validation script but `_validate_sandbox_tree` still required exactly the three old step names, so a run whose four steps all passed was reported `ok=false`. Attempt 56 (`48763989905`) was refused at `baseline_validation` this way (build, format check, 233 Node tests and 546 Python tests passed). The completeness check now uses `SANDBOX_VALIDATION_STEPS` (all four steps); a missing step or a failing step still fails. Test change: `test_sandbox_build_and_both_test_suites_share_one_container` (fixture) now includes `format_check`; the old three-step expectation encoded the defect. New test `test_sandbox_validation_completeness_matches_the_commands_it_runs` ties the constant to the script and fails on 4.8.0.
- Tests: the 4.8.0 WF-01 test is replaced by two tests that execute the embedded route script with a stub `gh` (push with and without sleep paths, unknown file list, new-branch push, workflow_run/schedule/dispatch) and check the job-level lock. Both fail against the 4.8.0 workflow. Not CI-verified at the time of writing.

## 4.8 — Stop the shared cognitive lock from cancelling controlled attempts (WF-01) and keep phase timings on failure (CG-11)

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта. подтверждаю разрешение на любые твои действия которые не навредят проекту."
- WF-01 diagnosis: `Aether measurement`, `Aether sleep`, `Aether pulse` and `Aether controlled test evolution` share the concurrency group `aether-cognitive-lock` with `cancel-in-progress: false`. GitHub keeps only one pending run per group, so when a push touching the Aether sleep paths queued three of them at once, one pending run was cancelled before any job started: measurement on `819739b` (`48754026700`) and `e7e3928` (`48759780481`), and controlled test evolution on `392395d` (`48762392787`). Scheduled triggers fire only a few times a day here, so a push-triggered cancellation silently skipped an attempt.
- Fix (production workflow; the lab has no `aether_test_evolution.yml`): for pushes on the sleep paths the controlled test evolution is now started by `workflow_run` after `Aether sleep` completes (only when that run came from a push); other pushes still start it directly (`paths-ignore` equals the sleep `paths` list, enforced by a new test). The lock group, `cancel-in-progress: false`, the `ecooorg` actor check, the 147 ceiling and the main-branch condition are unchanged.
- CG-11: attempt 54 ended on an exception after publication and recorded `phase_timings: null`. Every post-publication failure path in `evolution.py` now carries `phase_timings` and `last_completed_phase`, and `last_completed_phase` names the last timed phase (it previously could name a counter such as `candidate_generation_attempts`).
- 4.7.0 exact-SHA results observed: Aether CI `48762392634`, Capabilities `48762392641`, Structure `48762392607`, Supply chain `48762392565` PASS on `392395d`; lab Aether CI `48762398804`, Capabilities `48762398848`, Structure `48762398761`, Supply chain `48762398682` PASS on `1517111`.
- Test change: `test_trial_state_records_phase_timings_and_current_authorization` now looks for the `_phase_details(phase_timings)` helper instead of the inline dict literal; it still requires the timings. New tests in `test_workflow_safety.py` and `test_candidate_gates.py`. No safeguard was loosened; `evolution_enabled=false` unchanged. Not CI-verified at the time of writing.

## 4.7 — Fixes from controlled attempt 54

- Owner instruction (quoted): "сделай всё что ты предлагаешь чтобы устранить блокировки и двигаться дальше к настоящей эволюции." and "исправляй всё что считаешь полезным в интересах проекта."
- Attempt 54 (run 48759780662) was the first candidate to pass admission, the independent Critic and sandbox validation and to be published to a disposable test ref. Remote Aether CI and Capabilities failed only on the recursive format gate; the ledger update then crashed on the `evolution_ledger.status` CHECK constraint.
- Fixed: test-lane statuses are mapped to allowed ledger statuses (original status kept in details); candidates get canonical TypeScript formatting before the baseline and the sandbox now runs `tests/format-check.mjs`; failed or timed-out remote checks on a test ref now delete that ref instead of dispatching the main-branch rollback (main behaviour unchanged).
- No safeguard was loosened: Critic threshold, allowlist, protected paths, remote required checks and `evolution_enabled=false` are unchanged. New tests in `test_candidate_gates.py`. Not CI-verified at the time of writing.

## 4.6 — Two-stage T2-03 gate, phase timings and rewritten NEXT.md

- Owner instruction (quoted): "Гейт по таблице: допуск PSI 0,30, публикация PSI 0,15 с E4"; "полностью переделай файл NEXT.md"; "сделай всё что ты предлагаешь чтобы устранить блокировки и двигаться дальше к настоящей эволюции."
- T2-03 now has an admission stage before execution (PSI ≤ 0.30, robustness ≥ 0.90, confidence > 0.5, preregistered metric; also used by the independent Critic) and a new post-execution publication gate (`aether/core/publication_gate.py`: E4 evidence, PSI ≤ 0.15, robustness ≥ 0.95, green tests, unchanged correctness metrics, ≥ 7 interleaved runs, effect above minimum and noise, passing control). Production publication fails closed until an E4 producer exists (CG-09). The S0–S4 table, evidence weights, Critic threshold, allowlist, protected paths, remote checks, rollback and `evolution_enabled=false` are unchanged.
- Controlled-trial state now records `phase_timings` and `last_completed_phase`; its authorization basis names the 2026-12-11 standing authorization.
- `NEXT.md` rewritten: ordered execution waves, Package 4 reconciled, Package 5 mapped to Package 6, stale 21/21 wording replaced.
- Test change: `test_trace_critic.py` expects the new admission reason name for the same still-rejected weak-evidence fixture. New tests: `test_candidate_gates.py`. Not CI-verified at the time of writing.

## 4.5 — Record the T2-03 gate finding (documentation only)

- Controlled attempts 50–52 on 4.2.0–4.4.0 passed generation, early application, baseline and preview-commit preparation and were rejected by the T2-03 gate (`stake_or_leave_one_out_gate`). Details and the owner decision are in the NEXT.md section "T2-03 gate reachability". No gate, threshold or safeguard was changed.
- Owner authorization in this conversation (quoted): "я разрешаю тебе делать новые попытки и расходовать лимиты если это в интересах развития проекта". Not CI-verified at the time of writing.

## 4.4 — Lab-aware test skips for production-only workflow assertions

- Add `tests/aether/repo_role.py`: `IS_LAB` is true only when `lab-session-worker.yml` exists and `aether_test_evolution.yml` is absent. Twenty tests that assert the exact text of production-only workflows (15 in `test_workflow_safety.py`, 4 in `test_chat_api_contract.py`, 1 in `test_accelerated_acceptance.py`) carry `@production_workflow_only` and are skipped with an explicit reason only in the lab. In production the condition is false, so all of them still run; `test_repo_role.py` guards this.
- No workflow, threshold, allowlist, protected path or `evolution_enabled` changed. Applied here in Evolution_Lab; the same files are used in both repositories.
- Owner instruction (quoted): "сделай всё так как ты рекомендуешь". Not CI-verified at the time of writing.

## 4.2 — Fix state-size test in the evolution sandbox

- Production controlled attempt 49 (ecooorg/Aether_Reverse, run `48750087075`, base `37395c2d5cf8d69166a5bcb6de6bda45cb08c463`, version 4.1) was rolled back at the sandbox baseline: `tests/aether/test_state_size_budget.py` required `aether/memory/memory.db`, which the sandbox copy omits by design. No candidate was produced and main was not modified by it.
- The test now skips with an explicit reason when the committed state files are absent (sandbox copy only) and still enforces the budget in every real checkout and CI. Nothing else was weakened; the sandbox exclusion of `aether/memory` and `aether/state` is unchanged.
- Version raised to 4.2 under the owner per-change version rule recorded in AGENTS.md section 4. Not CI-verified at the time of writing.

## 4.1 — Candidate-generation hardening and per-change version policy

Owner instruction in this conversation (quoted): "подключись к ecooorg/Evolution_Lab и внеси аналогичные или соответствующие изменения которые необходимы в лаборатории для того чтобы работать совместно с основным репозиторием дальше." (port of the production change in ecooorg/Aether_Reverse commit b8dd70a) No safeguard, threshold, allowlist, protected path, sandbox limit, remote gate or rollback was loosened; `evolution_enabled` stays `false`; version raised to 4.1 (`4.1.0`) on owner instruction, quoted in AGENTS.md section 4: from now on every documentation or product-code change on `main` bumps the version by one decimal step.

- Add `aether/core/candidate_generation.py`: the model returns SEARCH/REPLACE edits, the unified diff is built locally with `difflib` and still passes `extract_candidate_patch`; a bounded repair loop (at most 2 repairs, 3 generation calls) returns fixed error categories; a unified-diff response is still accepted as a fallback. Motivation: in the recorded `evolution_log`, 26 of 40 rollbacks were hunk-count or clean-apply failures.
- `aether/core/evolution.py`: generate through the new module; apply the candidate to the disposable worktree before the expensive baseline sandbox run; the path-policy and single-target checks now report their real cause instead of a misleading `approved: True`.
- `aether/core/prediction.py`: add the deterministic, unwired `expected_information_gain` helper (shadow ranking input only).
- Docs: correct the per-pulse budget to 98 requests / 84,000 tokens in `docs/CAPABILITIES.md` and `docs/AETHER_ARCHITECTURE.md`; add a guard test so docs follow `settings.yaml`.
- Tests: add `test_candidate_generation.py`, `test_expected_information_gain.py`, `test_state_size_budget.py`, `test_budget_docs_sync.py`. Not verified in CI: only a local offline run was made.

## 4.0 — Decimal release baseline, repository identity and expanded Gemini capacity

- Establish the 4.0 release line; future product releases advance only by decimal minor versions (4.1, 4.2, …), represented as SemVer `4.1.0`, `4.2.0`, … in npm metadata.
- Record `ecooorg/Aether_Reverse` as the production repository and `ecooorg/Evolution_Lab` as the isolated evolution research repository; update repository links and the controlled-evolution workflow guard.
- Retain the seven configured Google Cloud project keys in the ordered Gemini carousel and raise per-pulse ceilings sevenfold to 98 API requests and 84,000 tokens.
- Extend the bounded controlled test-evolution attempt ceiling from 21 to 147; keep production evolution disabled and all candidate safety gates unchanged.

## 3.1.71 — Freeze Reverse feature development

- Owner decision (2026-12-11): Reverse enters maintenance-only mode. Only critical security, data-integrity, supported-behavior regression and CI/release-blocking fixes remain authorized; all other product and compatibility work is deferred while evolution research moves to `ecooorg/reverse-evolution-test`.
- Runtime evolution settings are unchanged; this policy does not authorize production evolution.

## 3.1.71 — Record exact-SHA Package 6 regression verification

- Exact-SHA Aether CI `48649505477`, Capabilities `48649505501` (Linux / Node 22), Structure `48649505561`, Supply chain `48649505563` and controlled-test evolution `48649505542` passed on `4bca52e97a05d77f264f03e799538fc1a38abb7d`.
- The M–P golden suite passed in Aether CI (test 142); all 233 Node tests and 473 repository preflight tests passed.
- Controlled-test evolution consumed no additional attempt; the cumulative attempt count remains 21.
- Manual Nightly Full Verification, full Capabilities `os: all`, Aether Sleep dispatch, real platform oracles and owner/maintainer acceptance remain open.

## 3.1.70 — Fix M–P golden-suite fixture resolution and canonical formatting

- Resolve the golden JSON fixture relative to the compiled `dist-tests` directory.
- Apply the repository's canonical TypeScript printer output to the new test.
- Record and correct the exact-SHA failures observed on 3.1.69; no test or safety gate is weakened.

## 3.1.69 — Add M–P cross-platform reference-trial golden acceptance

- Add one deterministic golden-result suite covering the Windows, Linux, classic Mac and Android reference-trial families (M–P), with explicit L0/oracle limitations retained.
- Wire the suite into the manual Nightly Full Verification golden job and the normal unit-test matrix.
- Re-check the official MCP 2026-07-28 specification; keep the implemented stateless stdio slice explicit and fail closed for unsupported Tasks, subscriptions and completions methods.
- Keep full cross-platform protocol conformance, owner/maintainer acceptance, real platform oracles and empirical GROUND/TRACE evidence open in Package 6.

## 3.1.68 — Record Package 5 exact-SHA verification

- Record the passing Aether CI, Linux/Node 22 Capabilities, Structure, Supply chain and no-attempt controlled-test workflow results on the Package 5 implementation SHA.
- Keep full Capabilities os:all, Aether Sleep dispatch, real GROUND/TRACE evidence and owner-only acceptance gates open and transferred to Package 6.

## 3.1.67 — Fix dashboard version row after six-package queue update

- Keep the ROADMAP product-version row synchronized with the package version; this is asserted by the capability consistency test.

## 3.1.66 — Align workflow safety contract with six-package queue

- Update the append-only package-queue regression assertion from five to six packages after the owner-directed Package 6 transfer. The test still asserts ordered, authoritative package headings.

## 3.1.65 — Reconcile current product version in roadmap dashboard

- Update the ROADMAP status dashboard version row to the shipped version so the capability consistency assertion matches the version heading.

## 3.1.64 — Remove unreachable MCP dispatch statement

- Remove an unreachable return left after the modern prompts/list response branch; preserve both modern and legacy response behavior.

## 3.1.63 — Apply canonical MCP protocol formatting

- Apply the exact TypeScript 5.9.3 printer output to the MCP server and end-to-end protocol tests; preserve all protocol assertions and behavior.

## 3.1.62 — Expose canonical TypeScript printer output on formatting failures

- Make recursive TypeScript formatting drift actionable by printing the exact normalized formatter output as base64 for each failing file. This is emitted only when the format gate fails; it does not alter formatting or bypass the gate.

## 3.1.61 — Keep MCP discovery instructions within source-line limits

- Shorten the modern MCP discovery instructions to satisfy the recursive 140-character line gate without changing the advertised safety behavior.

## 3.1.60 — Tighten MCP discovery description line budget

- Keep the MCP 2026-07-28 discovery instructions concise so the recursive 140-character source-line gate remains satisfied; no behavior or safety boundary changes.

## 3.1.59 — Add MCP 2026 stateless stdio core

- Add MCP 2026-07-28 stateless stdio discovery through `server/discover`, per-request protocol metadata, server identity metadata and conservative private/no-cache hints.
- Preserve legacy initialize-based protocol revisions through 2025-11-25; modern requests do not use the legacy initialize handshake.
- Add end-to-end protocol regression coverage for discovery, tool/prompt/resource listing, metadata and legacy coexistence.
- Explicitly retain limits: no Streamable HTTP transport, MRTR, Tasks extension, subscriptions, pagination or full modern protocol acceptance is claimed. Package 5 empirical and owner-only evidence gates remain open and are transferred to Package 6.

## 3.1.58 — Harden Reverse compatibility inputs and provenance

- Wrap MCP resource reads and prompt target facts as explicitly untrusted JSON data; bound untrusted strings, object keys, nesting, collection width and total response size.
- Add deterministic hostile-input property coverage for the implemented O/P/Q parser and metadata paths; bound Info.plist extraction, newer-generation entry-name/header walks and Linux package metadata reads.
- Require authorization and exact source SHA provenance for newer-generation inventory; bind capture records to canonical scenario and record digests, verify replay provenance and reject comparisons missing either authorization.
- Fail closed when unified compatibility claims lack source evidence or carry invalid confidence; add a machine-readable support inventory distinguishing available/unavailable/unprobed providers, observed/unverified/unsupported host platforms and static/presence-only/not-implemented hardening flags.
- Validate compatibility knowledge source/license metadata, real retrieval dates, scope, confidence, 365-day staleness and explicit contradiction references; no external dataset or legal approval is implied.
- Preserve READ_ONLY defaults, operator-declared authorization limits and all existing platform/provider boundaries. Exact-SHA CI and the owner-triggered full Capabilities matrix are pending.

## 3.1.57 — Harden offline TRACE candidate pipeline

- Add documented Gemini response-wrapper and diff-path normalization, strict single-target/hunk validation, and in-worktree atomic patch application with rollback on failure.
- Add a sanitized patch-format compatibility corpus covering wrappers, hunk-only input, path prefixes, context drift, malformed hunk counts, multi-file/duplicate paths, traversal, binary and rename rejection.
- Strengthen T2-03 to require unique, bounded, actually registered evidence IDs; extend deterministic positive/negative candidate-contract tests.
- Add a static ELG-1…ELG-9 manifest validator binding authorization, evidence freshness/digests/base SHA, independent Critic identity, rollback proof, protected ring, rate limits, incident downgrade and emergency-off. It grants no execution or evolution authority.
- Exact-SHA Aether CI \`48613480497\` PASS on \`f72f1a139d85d835338e88add10555ce1ad08477\`; repository preflight: 473 passed. Credential-free sandbox, isolated candidate sandbox, Structure, Capabilities, Supply chain and Measurement checks passed.
- Keep \`evolution_enabled=false\` and G5 shadow. No live Gemini call, controlled-evolution attempt, or candidate publication was made.

## Execution checkpoint — owner-directed Package 1/2 carryover (2026-12-10; no version change)

- Record the owner's instruction to transfer Package 1/2 work not completed in this session into Package 3, preserving original task IDs and evidence gates.
- Do not claim Packages 1/2 technically complete: GROUND signed scenario evidence, G7 real recovery evidence, signer artifacts/Critic runs, full workflow-dispatch acceptance, a successful T0-07 candidate cycle, T1/T2 verification cycles and ELG manifests remain outstanding.
- Confirm exact-SHA push results on `fd22fbf92b000346162dc8a19a39b32bac6d2d9c`: Aether CI `48594961915`, Capabilities `48594961902`, Structure `48594962115` and Supply chain `48594961966` passed. These do not substitute for owner-triggered Sleep dispatch or full `os: all` matrix acceptance.
- Preserve controlled-evolution safety: attempt history remains 21/21 exhausted; no new attempt authorized; `evolution_enabled=false`, G5 shadow, no candidate publication and no autonomy promotion.

## 3.1.56 — Record final bounded-trial outcome

- Record the final authorized attempt 21/21: seven M-03 baselines and sandbox validation passed, Gemini returned patch content, but patch application failed cleanly; no candidate SHA/branch and no mainline modification by candidate.
- Mark the renewed 15–21 tranche exhausted without resetting history. Further attempts require fresh explicit owner authorization.
- Record exact-SHA Aether CI, Capabilities, Structure and Supply chain PASS on the 3.1.55 source SHA. Seven-key failover is covered by ordered-key, all-six-fallback and two-model budget tests.

## 3.1.55 — Match canonical TypeScript printer whitespace

- Remove blank lines between top-level tests in `tests/process-inspector.test.ts` to match the exact TypeScript 5.9.3 printer output; no test semantics changed.
- Record attempt 20/21: sandbox validation passed and Gemini generation returned patch content, but patch application rejected it as not cleanly applicable; no candidate or branch was created.

## 3.1.54 — Correct canonical process-inspector import formatting

- Use the canonical single-line TypeScript printer form for the new process ownership test import; preserve multiline object assertions.
- Record attempt 19/21: sandbox validation passed and Gemini generation returned patch content, but patch application rejected it as not cleanly applicable; no candidate or branch was created.

## 3.1.53 — Match the canonical TypeScript import printer

- Apply the exact TypeScript printer formatting to the process-inspector ownership test import, resolving the recursive source-format gate without changing test behavior.
- Record attempt 18/21: sandbox validation passed and Gemini generation returned a patch, but patch application rejected it as not cleanly applicable; no candidate or branch was created.

## 3.1.52 — Format ownership tests and record Gemini generation reachability

- Format the new process-ownership comparison test to satisfy the recursive TypeScript format gate.
- Record attempt 17/21: sandbox validation passed and Gemini generation returned a patch, but the patch did not apply cleanly; no candidate or branch was created.
- Preserve the fail-closed ownership comparison and the bounded seven-key credential carousel.

## 3.1.51 — Make process-ownership acceptance namespace-aware

- Preserve the verified-ownership gate while making its live foreign-process integration assertion conditional on a genuinely different UID being visible in the current PID namespace.
- Add a pure UID comparison contract test for owned, foreign and unknown ownership states; this preserves deterministic coverage when an isolated sandbox runs PID 1 as the same unprivileged UID.
- Record attempt 16/21 rollback: seven M-03 baselines passed; sandbox test 195 exposed the PID-namespace assumption; Gemini generation was not reached and no candidate was created.

## 3.1.50 — Wire Gemini failover through runtime workflows

- Inject the primary Gemini credential and all six ordered fallbacks into owner pulse and sleep workflows, in addition to smoke and isolated test evolution.
- Strengthen the credential-free sandbox probe to assert that none of the seven Gemini secrets is present inside the container.
- Extend workflow-contract tests to cover all four credential-consuming workflows and sandbox secret isolation.

## 3.1.49 — Improve sandbox baseline failure diagnostics

- Preserve concise Node test failure names and a bounded stderr/stdout excerpt in isolated sandbox validation results, without relaxing any acceptance gate.
- Add a regression contract for failure-summary capture so future sandbox baseline failures are diagnosable before consuming further controlled-trial attempts.
- Record attempt 15/21: seven M-03 baselines passed; sandbox Node suite reported 207/208 and Python suite passed; candidate generation was not reached and no candidate or branch was created.

## 3.1.48 — Restore explicit first-tranche exhaustion evidence

- Keep the TRACE roadmap's historical assertion that the first 14/14 controlled-trial tranche is exhausted while separately recording the owner-authorized attempts 15–21 tranche.
- Update the current roadmap dashboard and architecture records for the seven-key Gemini failover delivered in 3.1.47.
- Record exact-SHA verification: the 3.1.47 Aether CI run passed 431 tests but failed one stale roadmap assertion; Capabilities, Structure, Supply chain, Sleep push and Aether measurement passed. The corrected exact-SHA Aether CI rerun remains required.

## 3.1.47 — Add seven-key Gemini failover carousel

- Use the primary `GEMINI_API_KEY` first, then `GEMINI_API_KEY_4` through `GEMINI_API_KEY_9` in deterministic order, deduplicating repeated values.
- Retry the configured model cascade on each key before moving to the next project; preserve sanitized diagnostics and never log secret values.
- Raise the bounded per-pulse API-call ceiling from 8 to 14 so all seven keys can each try both configured models; keep the 12,000-token ceiling unchanged.
- Wire all seven Actions secrets into Gemini smoke and isolated test-evolution workflows. Owner authorized a fresh bounded trial tranche, extending cumulative attempts from 14 to 21 while keeping global evolution disabled.
- Add unit and workflow-contract coverage for ordered key selection, full six-key fallback, two-model traversal, budget accounting and secret injection.

## 3.1.46 — Record bounded evolution budget exhaustion

- Record attempt 14/14 as unavailable after Gemini HTTP 503 across both configured keys and both model fallbacks; preserve the trial artifact and do not retry under the exhausted authorization.
- Synchronize the TRACE stage roadmap and execution checkpoint: T2-04+ decomposition is complete, while behavior tests, three probation cycles and T0-07 full-cycle cost remain open.
- Keep evolution globally disabled and require fresh owner authorization for any new bounded test-evolution tranche.

## 3.1.45 — Reconcile the roadmap version contract

- Synchronize the status-dashboard version row with package metadata (3.1.45), fixing the sole Capabilities failure on 3.1.44.
- Add a regression test binding the published roadmap version and T2-04+ scenario-decomposition status to the repository contract.
- Record exact-SHA 3.1.44 verification: Aether CI passed; Capabilities failed only the stale roadmap row; Structure, Supply chain, Aether measurement and Sleep push passed. Owner-dispatched full matrix and Sleep acceptance remain open.

## 3.1.44 — Register the remaining TRACE T2 safety envelope

- Remove the three unused test imports found by Aether CI 48577269884 on 3.1.43.
- Make the experiment preregistration-order test supply a deterministic Git HEAD SHA; the sandbox intentionally excludes .git metadata.
- Add a read-only T2-04+ registry covering probation duration, correctness/performance rollback, acceptance, pace limits, taint propagation, probation visibility, ring guard, incident downgrade and owner-off dependencies. Scenario behavior remains unimplemented/unaccepted; no iterations are estimated before T0-07/D-5 evidence.
- Attempt 13 (48577269883) completed seven M-03 baselines but rolled back on the remaining experiment test's implicit Git metadata dependency; no candidate or mainline modification.

## 3.1.43 — Make candidate sandbox tests independent of host CI metadata

- Reject missing T2-03 preregistration before reading Git HEAD, so the negative gate is testable in the source-only sandbox.
- Mock the GitHub CLI boundary directly in remote-gate and rollback unit tests; do not execute helper binaries from the sandbox's noexec /tmp.
- Give artifact-signer tests an explicit deterministic workflow-run ID rather than inheriting host GitHub environment state.
- Attempt 12 (48575874399) remains rolled back with no candidate; these fixes address its baseline-test failures and do not claim a successful candidate cycle.

## 3.1.42 — Correct controlled-evolution workflow contract

- Align the baseline-corpus workflow safety assertion with the explicit `python -B` invocation; bytecode suppression remains enabled and workflow behavior is unchanged.
- Record stale assertion found by Aether CI run 48569278991 (423 passed, 1 failed); exact-SHA reruns remain required.

## 3.1.41 — Preserve build outputs across sandbox validation stages

- Run baseline and candidate build, Node tests and Python tests sequentially inside one disposable sandbox container, so build artifacts remain available to the following test commands.
- Capture per-stage exit codes, durations and bounded output in a deterministic validation report.
- Fix the three test-fixture issues found by the 3.1.40 Aether CI run: test-mode flags, generated-bytecode status lines, and graph-target mocking.

## 3.1.40 — Keep generated Python bytecode out of candidate worktree checks

- Set PYTHONDONTWRITEBYTECODE=1 and use python -B in the controlled baseline/corpus steps.
- Treat only __pycache__ and .pyc files as disposable generated artifacts in the worktree guard; source and all other unapproved modifications remain blocking.
- Attempt 10 (48567293774) completed seven real M-03 baseline observations, passed the fresh-baseline/critic/preregistration path, then stopped at the worktree guard because those Python imports created untracked bytecode. No candidate was generated or applied; the next bounded attempt will re-use the persisted baseline ledger.

## 3.1.39 — Establish real TRACE baselines and bind candidate targets to graph evidence

- Before the controlled test-evolution proposal, build the Reverse CLI/corpus and collect seven independent real G4 M-03 baseline observations on the exact source fingerprint; persist the measurement ledger with the trial evidence.
- Restrict model-proposed targets to existing, allowlisted, size-bounded files already represented in the evidence graph; never accept invented or unindexed paths.
- Add a seven-scenario T2-03 registry bound to real unit-test functions, including altered-intent and missing-evidence negative controls. This is unit-level coverage only; full exact-SHA candidate acceptance remains open.
- Pin pytest directly in the credential-free sandbox image, avoiding an absent nested build-context file.

## 3.1.38 — Complete the isolated evolution sandbox test environment

- Install `aether/requirements-dev.txt` in the credential-free Docker sandbox and include it in the Docker build context, so baseline validation can actually run `pytest`.
- Add a workflow-safety regression test binding the Dockerfile, dev lock and build context.
- The eighth controlled attempt failed during baseline validation because the sandbox image omitted pytest; no candidate was generated. The next attempt remains within the existing cumulative 14-attempt limit.

## 3.1.37 — TRACE T0 decisions, scorecard baseline and launch-gate manifests

- Record D-1…D-6 safe defaults without inventing an owner decision; D-5 remains pending until a measured full T0-07 cycle and explicit owner budget decision.
- Add a deterministic read-only `trace-scorecard` CLI and frozen T-K1…T-K9 target/sample registry; every metric is explicitly `not_measured`.
- Register positive/negative scenario manifests and evidence contracts for ELG-1…ELG-9; registry validation grants no execution authority.
- Include bounded build/Node/Python sandbox failure diagnostics in the isolated candidate ledger to make baseline-validation failures actionable.

## 3.1.36 — Bind headerless candidate hunks and resume bounded trial

- Safely bind a headerless unified diff hunk to the already prevalidated single target path; reject malformed/headerless patches when no trusted target is supplied or when Git metadata is ambiguous.
- Fix the bounded trial guard to use the remaining cumulative 14-attempt budget, rather than treating the previous tranche's `complete=true` marker as a permanent stop; all prior attempt records remain preserved.
- Restore the existing evolution test fixtures and add focused parser tests without rewriting their embedded shell/JSON newline semantics.

## 3.1.35 — Repair Sleep workflow YAML block scalar

- Correct the Sleep step's YAML block scalar: the previous edit emitted literal backslash-n characters, which caused Knip's workflow parser to reject the file before Aether CI and Capabilities tests could run.
- Keep `pipefail` enabled so the Python Sleep failure cannot be masked by `tee`.

## 3.1.34 — Acceptance failure accounting and regression fixture correction

- Apply exact-SHA `workflow_dispatch` filtering to both nightly G5 failure-accounting passes, excluding cancelled push/schedule runs without suppressing failed dispatches.
- Add regression assertions for both failure-accounting queries and `pipefail` propagation.
- Correct parser regression fixtures to use actual unified-diff line boundaries, ensuring the accepted one-file diff path is genuinely exercised.

## 3.1.33 — Sleep persistence repair and controlled TRACE trial continuation

- Fix measurement-ledger compaction so historical measurement runs referenced by TRACE prediction records are retained, preserving foreign-key integrity.
- Make the Sleep command propagate Python failures through its output-capture pipeline instead of allowing `tee` to mask them.
- Restrict cross-run nightly failure accounting to failed/timed-out `workflow_dispatch` runs on the exact SHA; cancelled push/schedule runs are not dispatch acceptance failures.
- Require exactly one complete unified-diff file header before an isolated evolution candidate can proceed; reject empty/headerless model patches with an explicit reason.
- Extend the existing bounded controlled test-evolution history from 7 to 14 total attempts without resetting or deleting prior attempts; global evolution remains disabled and candidate publication remains isolated.

## 3.1.32 — Documentation acceptance parity and CI contract repair

- Align README, Architecture, Security, Capabilities, Audit, Roadmap and operations documentation with owner-confirmed installed-PWA PASS and owner-reported Ed25519 key configuration.
- Record the latest accelerated G3/G4 acceptance `48553814596`: seven independent G3 evaluations, all eight G4 metric calibrations and same-code no-change control passed; long-term baselines and signed scenario evidence remain open.
- Correct the two documentation-contract assertions exposed by Aether CI `48554487856`; retain the exact workflow-dispatch and scenario-artifact requirements.
- Keep all Ruff, Python, and acceptance checks enabled; `evolution_enabled=false` and G5 shadow remain unchanged.

## 3.1.31 — Aether CI lint repair

- Remove the unused `verify_prediction_ancestor` import from the isolated evolution path; preserve all Ruff/Pyflakes checks.
- Record Aether CI `48553814542` failure on SHA `bf132f20c07c59ef2486976263a288c099123e95` and the exact lint diagnostic as a previous-session defect; rerun the affected workflow on this increment.
- Keep `evolution_enabled=false`, G5 shadow and the existing isolated test-evolution boundary.

## 3.1.30 — Package 1 documentation parity and stale CI assertion repair

- Reconcile owner-confirmed installed-PWA acceptance and owner-reported Ed25519 key configuration across the roadmap, execution checkpoint, operations guide and iteration plan.
- Record the exact previous-session Aether CI failure (`48526083532`, two stale assertions on `b5b9cd04b6af29a0f28f30cbdda6683eb14357ca`) and distinguish corrected tests from the still-pending current-SHA rerun.
- Record completion of the remaining English translations for the GROUND/TRACE specifications and roadmaps and `docs/research/consciousness_opinion_2.md`; retain the line-by-line stale-claim audit as open.
- Add regression coverage preventing documentation from reintroducing stale PWA-blocker and signing-workflow claims.
- Keep `evolution_enabled=false`, G5 shadow and all signature/evidence acceptance requirements unchanged.

## Unreleased — English documentation and atomic package execution protocol

- Add the mandatory atomic package completion protocol to `AGENTS.md` and `NEXT.md`, including task-by-task verification, blocker isolation, and the explicit package exit status.
- Set English as the language for all project documentation; remove the former Russian-language exception for GROUND/TRACE planning documents.
- Translate `docs/AETHER_TRACE_DECISIONS.md`, `docs/AETHER_MOTIVATION.md`, `aether/AETHER.md`, `docs/research/AETHER_STATE_ASSESSMENT_2026-12-09_v2.md`, and the four historical Aether research documents under `docs/research/` into English, preserving technical identifiers, evidence, dates and historical status.
- Refresh `docs/EXECUTION_STATE.md` with the owner's confirmed PWA/key acceptance, the controlled test-evolution seven-attempt outcome, and the remaining documentation/evidence/CI work.

## Unreleased — Stable private chat polling, pinned G4 runner and Package 1 checkpoint

- Replace five-second full chat-list redraws with ID/signature-based incremental DOM reconciliation, sequential polling and scroll-position preservation; add a new-message jump affordance and session-expiry login action.
- Deploy the private chat Worker and Pages redirect on final UI SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`: Worker run `48511531099` and Pages run `48511531273` both succeeded; the Worker deployment job completed its secret/configuration step.
- Record the remaining owner OAuth/send/reply acceptance and Package 1 GROUND evidence as open; no manual acceptance is inferred.
- Pin accelerated G3/G4 acceptance to `ubuntu-24.04`; exact-SHA run `48518198484` passed G3 7/7 and all eight G4 calibrations/same-code controls without changing `max_cv=0.10`.
- Keep `evolution_enabled=false`, G5 in shadow and all existing authority boundaries.

## 3.1.29 — Private Aether chat transport and Worker security

- Serve the Owner Console static assets and runtime API configuration before session authorization; protect only API routes.
- Remove the public GitHub Issues fallback from chat loading and message sending. Missing API configuration now fails closed and leaves the composer disabled.
- Require explicit same-origin headers for cookie-authenticated mutations.
- Harden the runner webhook with fail-closed secret validation, constant-time comparison, bounded payload parsing and idempotent reply correlation.
- Bump the PWA service-worker cache so deployed clients receive the fixed application.
- Keep all private owner messages out of public Issues.

## 3.1.28 — Package 1 integrity and storage-recovery hardening

- Verify G3/G5/G7 iteration records with Ed25519 against the pinned Actions public-key variable; bind signatures to scenario, run ID, source SHA, evidence digest and Critic result.
- Fail closed when the trusted key is missing, a signature is invalid, a scenario is duplicated or evidence IDs are reused.
- Add a G7 corrupt-SQLite regression proving read-only storage telemetry reports corruption without modifying the database.
- Replace the stale execution checkpoint and record the latest failed G4 rerun without relaxing noise limits.
- Correct stale evidence-integrity documentation; retain open GROUND/TRACE scenarios and owner acceptance as pending.
- Keep `evolution_enabled=false` and G5 in shadow.

## 3.1.27 — Package execution protocol and four-package queue

- Make `NEXT.md` the authoritative append-only four-package execution queue.
- Require assistants to complete all executable product tasks and the maximum feasible verification iterations in the active package before closing it; exact-SHA CI must be green.
- Require direct-to-main product delivery; branches are limited to isolated tests and experiments.
- Add repository-structure regression checks for the package queue and mandatory assistant protocol.
- Reconcile mainline CI evidence: Aether CI, Capabilities, Structure and Supply chain passed on the recorded SHA; accelerated G3/G4 acceptance failure remains an open Package 1 task.
- Add launch-readiness count/authority regression assertions, exact-run G5 finalizer assertions, G7 read-only snapshot non-mutation test and G6 public-dashboard privacy/accessibility checks.
- Exact-SHA acceptance on `53d00bc2390b3817f4ae461289bbc090ce0c7f8d`: Aether CI (373 tests), full platform matrix, Structure, Supply chain, Aether measurement, accelerated G3/G4 and Aether Sleep dispatch all passed. G4 is provisionally accepted pending long-term baselines and scenario evidence.
- Preserve `evolution_enabled=false`, G5 shadow mode and all existing owner authorization and protected-path safeguards.
- Record accelerated G4 failure evidence: M-04 CV 0.167779 and M-06 CV 0.137678 exceed the unchanged 0.10 limit; G3 passed 7/7 and seeded M-03 correctly detected regression.

## 3.1.26 — Mainline reliability and iteration plan

- Fix launch-readiness pending-task aggregation to dereference gate records rather than gate IDs.
- Make unavailable G5 comparison-span telemetry explicit as null instead of raising or fabricating a value.
- Align G7 storage telemetry regression coverage with the current iteration-report contract.
- Align G5 workflow-safety coverage with same-source-SHA pipeline failure tracking.
- Skip G5 nightly finalization on push events, where persistent sleep execution is intentionally skipped.
- Add a dependency-aware product and verification iteration plan spanning Reverse Patch Q, GROUND and TRACE.
- Preserve `evolution_enabled=false`, G5 shadow mode, owner authorization and candidate isolation.

## 3.1.25 — Evidence-based iteration readiness

- Replace G3/G5/G7 time-based acceptance criteria with unique scenario-iteration manifests.
- Add fail-closed verification iteration validation for exact source SHA, evidence digest, independent Critic and signed integrity proof.
- Require logical-time simulation for retention expiry logic and real infrastructure evidence for storage/restart/crash/backup scenarios.
- Remove baseline freshness windows and planner repeat-count date windows; use source/runner scope and bounded evidence records.
- Change G5 activation to require a passed iteration manifest plus separate verifiable owner authorization.
- Add remaining-task/remaining-iteration readiness reporting and assistant instructions; keep evolution disabled.

## Aether safety and readiness — 2026-12-09 (3.1.24)

- Integrate TRACE T2-03 into the isolated candidate pipeline: canonical pre-registration intent hash before generation, exact prepared candidate SHA, immutable prediction-chain and metric checks, S3 PSI gate and independent deterministic Critic before sandbox validation.
- Record candidate lifecycle transitions and exact patch/tree evidence in the Safety Ledger; recheck the prepared commit tree before any permitted publication.
- Add T0-07 phase timing persistence and `--mode verification-cost` reporting. No full-cycle measurement is claimed until a real candidate cycle is observed.
- Add read-only `--mode launch-gates` aggregation for GROUND/TRACE evidence, with explicit manual/owner/iteration-based pending states.
- Aggregate sourced Windows/Linux/Mac/Android compatibility tables and explicit structured claims; expose the in-tree KB through `compatibility-knowledge`.
- Add domain-separated Merkle roots and Ed25519 evidence signing/verification alongside HMAC; add independent candidate Critic and a public-data-only Evolution Readiness PWA page.
- Keep `evolution_enabled=false`; end-to-end launch gates, iteration acceptance, owner approval, key lifecycle and full Compatibility KB/oracle coverage remain open.

## Patch Q — environment registry and unified preservation — 2026-12-09 (3.1.23)

- Add a read-only Environment Registry snapshot across installed Windows/Linux/Mac/Android compatibility adapters; hash binary paths and image references instead of disclosing them.
- Add a unified preservation report whose L0–L3 level is the weakest family level; any missing family or unavailable oracle caps the aggregate at L0.
- Add CLI commands `environment-registry` and `unified-preservation --input FILE`, plus API exports and regression tests.
- This is a foundation, not Patch Q closure: persistent environment lifecycle, content-addressed images, full KB coverage and real family-specific oracle trials remain open.

## TRACE research tooling — 2026-12-09 (3.1.22)

- Add a bounded read-only Git-history adapter for `/why <path>` and `--mode retrodict`, with chronological commit inventory and explicitly labelled change-size proxy priors for Bayesian bisect.
- Keep attribution `undetermined` until registered benchmark outcomes exist; no benchmark execution, worktree mutation or evolution authority is introduced.
- Add path-traversal, history-ordering, bounds and owner-command regression tests.

## Acceptance — 2026-12-09

- Full exact-SHA Linux/Windows/macOS Node 22/24 matrix passed on code SHA `092e37706768454603fedd1609ba0d404baabcc4`; Aether CI, Capabilities, Structure, Supply chain and remote dispatch acceptance passed.
- Rollback guard negative test refused a non-evolution SHA (expected); no rollback was applied.
- Exact-SHA sleep acceptance completed G3/G5/G7 shadow evidence and persisted state-only commits; G5 activation remained blocked because required scenario-iteration manifests and separate owner authorization were incomplete. `evolution_enabled=false`.

## Reverse compatibility — 2026-12-09

- Add advisory structured contradiction analysis for explicit same-scope exclusive compatibility claims; never infer contradictions from prose or auto-select a winner.
- Correct Patch Q documentation: A–P complete, Q remains partial; current in-tree knowledge facts remain prose-only and full consistency coverage is still open.

## Verification — 2026-12-09

- Accept preparatory TRACE T4-03 Bayesian-bisect shadow evaluator on exact SHA `aa16df2f006c4f745a5d0359aee94ed988e53f08`; Aether CI 48373259249 passed, including Python tests and full Ruff `F`/Pyflakes preflight.
- T4 remains not started as a phase; the evaluator is recommendation-only and has no measurement or evolution authority.

## Research tooling — 2026-12-09

- Add a shadow-only TRACE Bayesian bisect evaluator with culprit/h0 posterior updates, three prior families, PSI, non-monotonic-noise handling and EIG/cost probe ranking; add regression tests. No measurements are executed and no candidate authority is granted.

## Verification — 2026-12-09

- Accept preparatory TRACE T4-01 toy-world engine on exact SHA `2e8a576e593ebb83ae3935eaf9c7b52e0965ac15`: Aether CI 48371910949, Capabilities 48371911163, Structure 48371911051 and Supply chain 48371910987 passed; workflow-dispatch probe 48372303434 passed.
- Record a preliminary T0-07 Linux remote-gate baseline of 280 runner-seconds / 4.67 runner-minutes. Full candidate verification cost remains open; keep the 2/week conservative cap.

## Research tooling — 2026-12-09

- Add deterministic SIMULATED TRACE toy histories (1–12 binary effects), exact posterior enumeration, entropy and MAP reconstruction summaries; label the DI proxy uncalibrated and keep the helper isolated from production state.
- Add input-bound, provenance, normalization and reproducibility tests. T4 remains a preparatory workstream, not a phase acceptance claim.

## CI maintenance — 2026-12-09

- Run the full Ruff `F` rule family in preflight and trigger Aether CI for preflight and Reverse evidence-integrity source/test changes.

## Maintenance — 2026-12-09

- Harden optional evidence HMAC verification by binding the declared terminal hash to the recomputed chain head, validating algorithm/encoding and refusing to sign invalid chains; add regression coverage.
- Preserve the R-14 non-claim: this is not Merkle/Ed25519 detached export or third-party bundle verification.

## Documentation maintenance — 2026-12-09

- Reconcile the TRACE T0-05 ADR with the runner-cost measurement already recorded in 3.1.19; keep T0-07…T0-09 and full T0 acceptance open.
- Align the AGENTS.md reviewed version and README product-status wording with 3.1.21 and the authoritative roadmap.
- Record the documentation-only reconciliation in Audit 79; no runtime behavior, product version or evolution safety setting changed.

## 3.1.21 — TRACE T2-03 preregistered candidate gate foundation

- Add a read-only prediction-record loader for the immutable T2-02 hash-chained preregistration ledger.
- Add a fail-closed T2-03 candidate gate requiring a verified prediction chain, currently registered metric definitions and directions, preregistration ancestry of the candidate commit, and the S3 PSI/robustness gate.
- Add regression tests for successful shadow evaluation, missing/invalid preregistration, unregistered metrics, ancestry failures and PSI/undetermined rejection.
- The helper reports gate readiness only; it does not apply candidates, grant execution authority, or enable evolution. Integration into the future candidate-application pipeline remains open.

## 3.1.20 — GROUND G2-06 CLI acceptance and TRACE evidence reconciliation

- Add an end-to-end CLI dispatch regression test for owner `/graph`, including bounded query/limit and confidence, origin, evidence references and shadow uncertainty metadata.
- Close G2-06: `--mode index [--full]` and owner `/graph` are covered by the explicit dispatch regression; exact-SHA Aether CI 48361501860, Capabilities 48361501532, Structure 48361501626 and Supply chain 48361501508 passed on `919cca3cc1dea905410edc7e74a5dc4785559e6a`.
- Reconcile TRACE T0-05 status with the recorded exact-enumeration runner artifact; T0-07 and later T0 tasks remain open.
- Record package-one exact-SHA verification, while explicitly retaining the cancelled macOS jobs as pending; no all-platform acceptance claim is made.
- Record accelerated exact-SHA G3/G4 acceptance run 48361501728: G3 7/7 real-graph checks, zero invariant violations; G4 28 controlled repetitions, all M-01…M-08 calibrated, seeded regression and same-code control passed. Full acceptance still awaits scenario-iteration evidence and long-term baselines.
- G5 remains shadow and autonomous evolution remains disabled.

## 3.1.19 — Measured TRACE T0-05 runner cost

- Record the Actions measurement for 200 deterministic seeded toy histories (12 binary variables, 4,096 states/history): 2.633295 s total, 13.1185 ms median, 13.5712 ms p95.
- Record the 1,000-history linear projection with 25% reserve as 0.2743 runner-minutes; explicitly distinguish wall-clock estimate from billed Actions minutes and from the future production retrodiction pipeline.
- Mark T0-05 delivered while leaving T0-07 verification-cycle cost, T0-08/09 and all later TRACE gates open.
- Rename the probe's projection field to runner-minutes and test the 12-variable bound.
- Keep G5 in shadow and autonomous evolution disabled.

## 3.1.18 — Roadmap version consistency

- Align the roadmap's version row with the package, lockfile, server manifest and core version after the capability suite caught the stale status-row value.

## 3.1.17 — T0 runner-cost probe and delivery verification

- Remove an unused import found by the first CI preflight run; keep the exact-enumeration probe Ruff-clean.
- Add a deterministic, dependency-free exact-enumeration probe for 200 seeded toy histories (up to 12 binary variables) and publish runner timing, p95, digest and a reserved 1,000-trial projection as a CI artifact.
- Add regression tests proving Git ancestry verification fails closed when `git fetch` or `FETCH_HEAD` resolution fails.
- Run repository preflight and exact-SHA remote acceptance from Aether CI; add a one-time full Linux/macOS/Windows, Node 22/24 capability matrix acceptance trigger.
- Require the Aether preflight and focused last-green recovery procedure in AGENTS.md.
- Reconcile the roadmap's Patch Q row with the signed residual register: Q remains partial; no capability is promoted by documentation.
- G5 remains shadowed and autonomous evolution remains disabled.

## 3.1.15 — G5/G6/G7 and TRACE T1/T2 foundations

- Fix TRACE T1 duplicate-run fixture and keep conflicting same-ID evidence fail-closed.
- Bound G5 novelty text/history and anomaly ledger windows.
- Extend the Owner Console with TRACE PSI, undetermined-claim and A3 coverage diagnostics; keep activation authority separate.
- Aggregate read-only G7 storage snapshots into database/graph growth trends and nightly summaries.
- Implement TRACE T2 immutable SHA-256 prediction preregistration, registered-metric validation and strict PR-2 ancestor checks.
- Add regression tests for malformed evidence, storage trends, owner reporting and preregistration. Evolution remains disabled; iteration/manual acceptance gates remain open.

## 3.1.14 — TRACE T1 cycle-based development readiness

- Add a shadow-only readiness evaluator requiring seven unique completed run IDs, zero provenance violations and nominal agreement with GROUND.
- Deduplicate repeated run IDs and fail closed on conflicting or malformed cycle evidence.
- Separate development readiness from scenario-iteration evidence; iteration evidence remains operational monitoring and active mode stays disabled.
- Add regression tests for duplicate/conflicting IDs, provenance violations, nominal drift and malformed records. Exact-SHA verification pending.

## 3.1.13 — Aether audit v2 follow-up

- Move G5 mode and owner authorization out of protected settings into the state journal; require a verifiable GitHub owner-comment permalink and preserve legacy rollback.
- Add bounded telemetry retention with daily aggregates, SHA-256 reflection content indexing, schema v11 insert-time hash enforcement, and removal of obsolete indexer evidence only after it is no longer referenced by the current graph.
- Add transitive `exercised_by` graph coverage, evolution allowlist coverage reporting, deterministic STI values and variance-aware planner weights.
- Add repository preflight (format, structure, Python compilation, Ruff, pytest and size), split runtime/development requirements, pin direct Python dependencies, and fail closed on unsuccessful Git fetches.
- Reorganize the roadmap dashboard and non-normative research notes. G5 iteration acceptance, exact-SHA Actions verification and T0-05 runner-cost measurement remain open; autonomous evolution remains disabled.

## 3.1.12 — Aether assessment remediation

- Isolate Aether tests from checked-in SQLite, graph and cognitive state; verify state-tree hashes after pytest and add an independent CI diff guard.
- Upgrade the structural indexer to map compiled test imports to source, index real MCP registry definitions, and persist evidence-derived verification timestamps. Add live repository assertions for MCP count and tested_by coverage.
- Add SQLite schema v9 migration to deduplicate historical duplicate reflections and enforce unique outcome/content pairs.
- Guard push-triggered sleep/measurement non-persistence and remove private repository access from the six-hour status digest.
- Record TRACE T0-02…T0-04 decisions, archive non-normative research notes, remove obsolete test documentation, and reconcile README/architecture/capability status.
- Evolution remains disabled; T0-05 runner-cost measurement and exact-SHA workflow verification remain open.

## 3.1.11 — G7 storage telemetry and G6 coverage UI foundations

- Add a read-only, privacy-preserving storage snapshot for SQLite/WAL/SHM sizes, aggregate table counts and knowledge-graph counts; bound graph parsing and cover missing/corrupt files.
- Add the Owner Console coverage/trust card parser for structured private /coverage reports, separating measured, derived and hypothesis categories and surfacing stale items, contradictions and blind modules.
- Document the owner-approved parallel development model: tests run continuously and gate component integration, not unrelated implementation.
- Align the TRACE roadmap with the same broad parallel-planning and test-gated integration policy.
- G7 telemetry exact-SHA Aether CI, Capabilities, Structure and Supply chain passed in PR #30; G6 UI exact-SHA Capabilities, Structure and Supply chain passed in PR #31. The UI awaits the matching /coverage response envelope from the G6 command workstream.

## 3.1.10 — Align M-01 calibration fixture with 21-sample contract

- Fix the calibration-window regression fixture to supply 28 ordered observations: seven intentionally noisy historical samples followed by 21 stable current samples.
- Assert the 21-sample M-01 baseline window. No runtime behavior, noise threshold or quality-gate policy changed.
- Exact-SHA Aether CI, Capabilities, Structure, Supply chain and accelerated G3/G4 acceptance pending.

## 3.1.9 — G4 M-01 noise-aware sampling window

- Increase M-01 calibration from the default seven observations to 21 real observations; retain the unchanged `max_cv=0.10` noise threshold.
- Increase the M-01 same-code negative-control arms from 10+10 to 14+14 real observations. The accelerated acceptance runner derives the controlled repetition count from the registry and records the actual arm sizes.
- Add tests for the configurable same-code window and the M-01 registry contract. No threshold relaxation, synthetic samples, or iteration-based-soak waiver.
- Exact-SHA Aether CI, Capabilities, Structure, Supply chain and accelerated G3/G4 acceptance pending.

## 3.1.8 — structured Reflexion and race-free exact-SHA acceptance

- Add `reflexion@1` records containing prediction, observed result, cause hypothesis/uncertainty, lesson, applicability, E1+ evidence references, outcome and expiry.
- Critic reuses only active, unexpired, exact-target/metric, evidence-backed lessons with uncertainty ≤0.5; open graph contradictions hard-block approval.
- Harden remote acceptance: dispatch required workflows on a temporary immutable branch at the exact commit SHA, then delete the branch. Parent workflow identifies the remote run by its unique run name, not a racy `headSha` lookup on `main`.
- Add tests for Reflexion storage/retrieval, evidence quality, uncertainty, applicability, Critic integration, immutable-ref dispatch and exact-SHA filtering. Exact-SHA CI pending.

## 3.1.7 — hierarchical goal registry

- Add schema v4 `goal_records` and typed Owner/System/Development/Research goal APIs.
- Enforce strict priority hierarchy and parent requirements; Owner/System creation requires owner authorization.
- Research Goals remain proposals; owner approval changes status to accepted but never grants execution authority.
- Require rationale, expected value, uncertainty, bounded budget, safe method and stop condition; rank deterministically with hierarchy before score.
- Add tests for parent validation, authorization, proposal-only behavior and deterministic ranking. Exact-SHA verification pending.

## 3.1.6 — pre-registered predictions and novelty decay

- Add schema v3 `prediction_records` and persist M-05 duration forecasts before measurement execution.
- Estimate prediction sigma from same-host/repository/code-fingerprint MAD when at least seven samples exist; otherwise use the metric registry noise floor.
- Resolve normalized, noise-aware Prediction Error after measurement; preserve evidence references and keep prediction fields immutable.
- Add geometric novelty decay to planner scoring, with a 0.05 floor; repeated measurements do not earn perpetual novelty.
- Add tests for pre-registration, prediction resolution, noise floors, normalized error, novelty decay and schema migration. Exact-SHA verification pending.

## 3.1.5 — explicit owner-command precedence fix

- Fix command dispatch so explicit slash commands take precedence over the default `--mode status`; authenticated `/ledger resolve` now reaches the owner authorization check.
- Fix-forward for two CLI routing tests that exposed the default-mode shadowing in the 3.1.4 run. Other 3.1.4 Aether tests passed (187 passed, 2 failed); exact-SHA verification pending.

## 3.1.4 — complete G2/G3/G4 implementation slices

- Add `--mode index [--full]` and an evidence-aware `/graph` report with confidence, origin, status, content hash and evidence references.
- Add owner-authorized `/ledger resolve <id> <reason>` for manual contradiction closure.
- Expand E0–E4 confidence, freshness, aging, deduplication, E0 cap, staleness, contradiction and graph-invariant tests.
- Require E3 performance evidence to meet the registered metric minimum (M-03: seven observations) on the same host, repository SHA and code fingerprint, with CV inside the registry threshold.
- Add SQLite schema v2 and idempotent 90-day observation compaction into daily summaries; preserve evidence-linked observations and digests; report the 8 MiB database size guard.
- Exact-SHA Aether CI, Capabilities, Structure and Supply chain verification pending; scheduled G3 soak remains 0/3 and evolution remains disabled.

## 3.1.3 — correct transitive dependency versions in lockfile

- Correct the package-lock entries for @inquirer/external-editor and jsesc, preserving their 3.1.0 tarball versions while the root product version advances to 3.1.3.
- Keep root package, lockfile root, server manifest and core version synchronized at 3.1.3.
- Fix forward the repeated 3.1.2 Supply chain ETARGET failure; exact-SHA verification is pending.

## 3.1.2 — preserve dependency lock versions during product semver bump

- Correct the 3.1.1 package-lock update: only the root package and root package entry may follow product semver; dependency package versions remain unchanged.
- Fix the Supply chain ETARGET failure caused by accidentally rewriting the transitive jsesc 3.1.0 package entry to a non-existent 3.1.1.
- Keep the 3.1.x capability-contract and G5-10 documentation updates. Exact-SHA verification for this fix-forward is pending.

## 3.1.1 — version contract and G5-10 verification follow-up

- Record the owner-directed product semver move to 3.1.x while Patch Q remains partial; preserve historical patch closure versions and GROUND/TRACE milestone numbering.
- Update the capability suite to enforce the new product version contract instead of the former 2.0.x assumption.
- Synchronize the roadmap, execution checkpoint, GROUND/Motivation specifications and capability notes with the 3.1.0 shadow motivation foundation.
- Fix forward the initial 3.1.0 capability-suite failure; exact-SHA verification for this commit is pending.

## 3.1.0 — G5-10 evidence-gated motivation foundation

- Add a typed, provenance-backed motivation signal contract and deterministic provisional score for nine motivation dimensions.
- Reject stale, noisy, future-dated, malformed, hypothesis-only and E0-only signals; preserve evidence references and source provenance.
- Add deterministic shadow ranking without changing the live attention winner selection or granting action authority.
- Keep allowlist_mastery separate from reverse_mastery as an operational competence measure.
- Add focused unit tests. No active-mode switch and no evolution permission change.

## Documentation maintenance — R&A 3.0 motivation architecture (2026-12-08)

- Record the owner's approval of functional self-motivation and long-term Research Goals as a cross-stage design inside GROUND G5–G7 and TRACE T0–T8.
- Add `docs/AETHER_MOTIVATION.md` with the nine-source synthesis, driver/goal model, Reflexion cycle, Goodhart protections, shadow-to-active progression and acceptance criteria.
- Align GROUND/TRACE roadmaps and specifications: G5-10…G5-12 motivation signals/prediction/goals, G6-09 Reflexion, G7-09 shadow soak, and TRACE T0–T8 integration; retain the previous opinion as a superseded historical note.
- Clarify the planned/non-implemented status in `docs/AETHER_ARCHITECTURE.md` and explicitly separate motivation from source-evolution authorization in `docs/AETHER_EVOLUTION.md`.
- R&A 3.0 is a strategic/documentation baseline, not product semver. Product remains 2.0.110; no runtime behavior, safety gate or evolution permission changed. `evolution_enabled` remains false.

## 2.0.110 — G5-01 budgeted measurement planner

- Add deterministic graph-driven measurement planning with weighted priority and stable tie-breaks.
- Persist `planned_json` and queue entries under run/time budgets.
- Add `python -m aether.main --mode measure --plan`; execute only read-only source inventory profiles, with preview-only `--dry-run`.
- No source mutation or evolution enablement.

## 2.0.109 — Separate G4 negative-control sample floor

- Add `control_min_runs` to the metrics registry, defaulting to `min_runs`.
- Set M-04/M-06 same-code negative-control floor to 10 per arm while retaining 21-sample baseline calibration and live candidate comparison requirements.
- Preserve `max_cv=0.10` and all noise/regression thresholds; add regression tests for the separation.
- G4 accelerated run `48138960773` passed: all 8 baselines calibrated, 10+10 same-code control passed, seeded 20+20 regression detected; full long-term acceptance remains provisional.

## 2.0.108 — Noise-aware M-04/M-06 calibration

- Bump the metrics registry to `metrics@2`.
- Increase `min_runs` to 21 only for M-04 and M-06 after the 20-sample no-change run exposed a noisy 7-sample window.
- Keep `max_cv=0.10`, all noise thresholds and seeded regression controls unchanged.
- Add a test for the latest 21-sample calibration window. G4 accelerated rerun pending.

## 2.0.107 — Accelerated G3/G5 readiness and G4 controls

- Replace the blocking iteration-based G3/G5 shadow gate with seven independent graph-verification scenario iterations; keep the rolling iteration monitor running non-blocking.
- Exclude push/manual runs from scenario-iteration evidence accounting and expose a read-only G3 readiness summary.
- Expand G4 same-code no-change evidence to 20 real observations split 10+10; preserve the 20+20 seeded positive control and all noise/CV thresholds.
- Preserve G7 G7 retention scenario iterations, TRACE T3 scenario-iterations and ELG-6 scenario-iterations. Exact-SHA verification pending.

## 2.0.106 — Critic v2 shadow foundation

- Add an explicit registered `metric_id` to experiment hypotheses.
- Add shadow Critic v2 checks for fresh non-noisy baselines, structural graph risk, structured prior failures, score components and evidence references.
- Keep the legacy Critic authoritative by default (`grounding.critic_mode: shadow`); source evolution remains disabled.
- Exact-SHA verification pending.

## Documentation maintenance — TRACE T0-01/T0-06 acceptance checkpoint (2026-12-08)

- Marked TRACE navigation (T0-01) accepted after exact-SHA Structure, Capabilities and Supply chain checks passed.
- Recorded the shared path-policy corpus/parity work (T0-06) as delivered early under G1-12/T2-07, with prior CI and rollback evidence.
- Updated the roadmap and execution checkpoint. No runtime behavior, iteration-based/retention scenario-iteration iteration gate, threshold or evolution permission changed.

## Documentation maintenance — TRACE navigation and T0 initiation (2026-12-08)

- Added direct TRACE concept/specification/roadmap navigation from the architecture and project roadmap.
- Started TRACE T0-01; exact-SHA link/structure checks are pending. No runtime behavior or safety gate changed.

## 2.0.105 — G4 measurement correctness and accelerated diagnostics (2026-12-08)

- Added a fixed source-inventory fixture and normalized M-08 semantic digest so per-run UUIDs, timestamps, hostnames and evidence artifact paths do not masquerade as semantic drift. Tests assert that volatile metadata is ignored while changed findings still alter the digest.
- Changed baseline calibration to use the latest predeclared minimum-size sample window, allowing new measurements to replace an earlier noisy window without changing the registered CV threshold.
- Added an accelerated G3/G4 runner and isolated workflow ledger. G3 passed 7/7 independent real-graph shadow evaluations with zero invariant findings in run **48101695721**.
- The same G4 run completed 14 controlled-suite repetitions and detected the seeded 20+20 M-03 regression. Seven metrics calibrated; M-04 remained noisy and correctly blocked the gate. Inspection found that measured duration included setup and the separate Node-version probe; the timer is now scoped to the bounded analyzer process and awaits exact-SHA rerun.
- Aether CI before the final timer correction: **151 Python tests** and **193 Node tests** passed; Capabilities, Structure, Supply chain and nightly sleep workflows passed on SHA `93bb4c951c9b7eb3ac0bf98aed8e5639ab6ca88b`.
- Accelerated exact-SHA run **48108610623** passed: G3 7/7 (162/162 E1-backed structural nodes, 390 evidence-backed edges, coherence 1.0, zero invariant findings); G4 all eight baselines calibrated, all eight same-code controls stable, and seeded M-03 20+20 detected a +30.2% regression without noise. Artifact **16189332646**. Exact-SHA Aether CI **48108610626** passed **153 Python + 193 Node tests**; Capabilities **48108610755**, Structure **48108610573**, Supply chain **48108610532**, measurement **48108610641**, sleep **48108610656** all passed.
- Accelerated acceptance remains provisional: iteration-based acceptance, long-term baselines and separate evolution/launch authorization are still required.
- iteration-based soak is not waived, all noise thresholds are unchanged, and `evolution_enabled` remains false.

## 2.0.104 — G4 seeded regression real-run result (2026-12-08)

- Real controlled runner **48088689459** executed 20 interleaved baseline + 20 candidate repetitions.
- M-03 median: **23.93 ms → 31.65 ms (+32.3%)**; CV 3.74% / 5.06%; detector returned `regression`, `noisy=false`.
- Artifact **16180466575**. Quality gate remains `insufficient_data` for all metrics and keeps evolution blocked pending repeated baselines and false-positive validation.

## 2.0.104 — G2/G3/G4 integration follow-up (2026-12-08)

- Attach E1 provenance to structural-indexer nodes and hyperedges; add content-hash rotation and deterministic no-op indexing.
- Connect structural indexing and shadow evidence evaluation to the nightly graph cycle; publish I-1…I-7 and confidence-delta summaries.
- Extend G4 to daily M-01…M-08 measurement collection, host/source-fingerprint baseline calibration, and a real 20+20 interleaved seeded-regression harness.
- Exact-SHA checkpoint `174b0dd577bd4bccae1fbfe818a7f1432529a1c0`: Aether CI 48087436775, sleep 48087436701, measurement 48087436811 — all success. First shadow report: 162/162 structural E1 nodes, 390 evidence-backed edges, zero invariant findings and zero confidence discrepancies >0.2. G3/G4 remain open pending multi-day evidence and the real seeded run.

## 2.0.104 — Fix controlled G4 runner acceptance

- Serialize the runner host class from the validated host mapping; keep Observation host schema validation intact.
- Synchronize the main Roadmap and package metadata to 2.0.104 after Capabilities caught a stale status version.
- No sandbox restrictions were relaxed. Exact-SHA acceptance on `5f6b301ab4c032b8c449f9d8bd97f80fd138de72`: Aether CI 48078138704 (143 tests passed; Docker benchmark/validate and isolated candidate sandbox passed), Capabilities 48078138666, Structure 48078138507, Supply chain 48078138613 — all success.

## 2.0.103 — Controlled G4 benchmark and golden-validation runner

- Route fixed `bench_cli` and `validate_golden` profiles through the credential-free, networkless Docker sandbox.
- Persist provenance-bound Observations and M-03/M-07 samples; deduplicate E2 evidence by repo/target/profile hash.
- Create E3 M-03 evidence and a SHA/host baseline only after the required repeated runs meet the registered CV ceiling.
- Add weekly/manual measurement workflow with 30-day artifact retention and ledger persistence; no arbitrary command or target input is accepted.

## 2.0.102 — Fix G3/G4 test-contract regressions

- Update legacy graph fixtures to mark externally verified edges as measured; keep hypothesis confidence capped at 0.30 and excluded from activation by default.
- Test high-confidence contradictions from an existing measured edge instead of allowing a hypothesis API to manufacture trust.
- Add missing pytest imports in the new Evidence and Metrics test modules.
- No safety invariant was relaxed. Exact-SHA acceptance on `158ce7661c66e88d2755cfe731121fe97a1e5551`: Aether CI 48075548740 (139 Aether/Reverse tests passed; Docker benchmark/validate and isolated sandbox passed), Capabilities 48075548676, Structure 48075548903, Supply chain 48075548712 — all success.

## 2.0.101 — GROUND G3/G4 evidence and measurement foundations

- Add shadow-only E0–E4 evidence scoring, deterministic confidence aggregation, freshness/coverage decay and the E0 confidence ceiling.
- Add stale-node remeasurement queueing, contradiction records, coherence scoring, invariant checks and hypothesis-edge activation safeguards.
- Add M-01…M-08 registry, robust statistics, A/B interleaving checks, regression detection, quality gate and baseline/sample persistence.
- Add regression tests; exact-SHA acceptance pending. G2-04, Docker runner, scheduled calibration and real-run acceptance remain open; evolution stays disabled.

## 2.0.100 — Accept GROUND structural indexer (G2-03)

- Record exact-SHA acceptance for Aether CI, Capabilities, Structure and Supply chain.
- Close G2-03 and make G2-04 E1 evidence plus incremental no-op indexing the next task.
- Keep indexing explicit, shadow-only and outside the pulse path; autonomous evolution remains disabled.

## 2.0.99 — Fix GROUND version consistency and pending acceptance status

- Correct the main Roadmap product-version answer to match package metadata.
- Keep G2-03 unaccepted until all four exact-SHA workflows pass.
- No runtime or indexing behaviour changed.

## 2.0.98 — Implement deterministic GROUND structural indexing (G2-03)

- Add recursive, symlink-safe TypeScript indexing with content hashes, exported names, static relative imports and test relationships.
- Materialize structural module/test/MCP/CLI nodes and deterministic graph relationships without model calls or command execution.
- Preserve non-structural graph knowledge; keep indexing explicit and evolution disabled.
- Add nested-path, duplicate-basename, index.ts resolution, symlink and graph-preservation tests. Exact-SHA CI acceptance is pending.

## 2.0.97 — GROUND G2-02 graph migration and atomic persistence

- Upgrade v1 graph documents to the v2 envelope in memory; persist v2 only on the first write.
- Normalize legacy nodes and hyperedges with conservative hypothesis provenance and deterministic edge IDs.
- Atomically replace the graph file, fsync the write, and reject documents larger than 2 MiB before touching the existing file.
- Add regression coverage for empty v1, populated v1, idempotence, malformed versions, failed atomic replacement, size rejection and add_fact persistence.

## 2.0.96 — GROUND G2-01 graph contracts

- Extend graph node contracts with `test`, `mcp_tool`, `cli_command` and `measurement` types and bounded provenance/status fields.
- Add the graph hyperedge relation contract, including `tested_by`, `exposes`, `measured_as` and `regressed_by`.
- Preserve validation of legacy v1 nodes with conservative provenance defaults; no graph migration or runtime indexing is enabled in this increment.

## 2.0.95 — Restore the exact dependency lock and preserve product semver policy

- Restore `package-lock.json` from the last valid dependency graph; update only the root package version, preserving all transitive package versions.
- Keep product semver in 2.0.x while Q remains partial; record GROUND milestone 2.1.0 separately.
- Correct the ROADMAP's A–P complete / Q partial status wording.

## 2.0.94 — Close GROUND G1 milestone 2.1.0

- Close G1-12 after exact-SHA nightly acceptance, post-persistence ledger verification, documentation sync and the owner-authorized T2-07 rollback drill.
- Record required run IDs and observation IDs in the ROADMAP status dashboard and GROUND phase journal.
- Add a regression test proving measurement and ledger handlers are not called from the pulse path.
- Preserve the repository's product-version invariant: package semver stays in 2.0.x while product patch Q is partial; GROUND milestone 2.1.0 is a phase milestone.
- Start G2-01 as the next task; production autonomous evolution remains disabled.

## 2.1.0 — Close GROUND G1

- Close G1-12 after exact-SHA nightly acceptance, post-persistence ledger verification, documentation sync and the owner-authorized T2-07 rollback drill.
- Record all required run IDs and observation IDs in the ROADMAP status dashboard and GROUND phase journal.
- Add a regression test proving measurement and ledger handlers are not called from the pulse path.
- Start G2-01 as the next task; production autonomous evolution remains disabled.

## 2.0.93 — Synchronize GROUND and TRACE execution records

- Close the G1-11 acceptance record with exact-SHA sleep, four-workflow and post-persistence ledger evidence.
- Record the owner-authorized T2-07 pull-forward and successful real rollback drill.
- Correct the D-07 shadow default, nested-tooling guidance, README status pointer and the stale architecture/capability summaries.
- Replace the duplicated execution checkpoint and remove any claim of advance authorization for live evolution.
- Record D-1, D-4, provisional D-5 and D-6's fresh point-of-gate instruction requirement.

## 2.0.92 — Verify the persisted GROUND ledger in nightly acceptance

- Remove the stray shell terminator that caused the post-persistence acceptance step to fail after all three observations had completed.
- Read the bounded ledger after state persistence and require the three expected profiles/targets, unique observation IDs and a stable GitHub runner class.
- Keep persistence ahead of the final acceptance gate so an incomplete measurement run still preserves evidence.

## 2.0.91 — Verify remote rollback by exact commit ancestry

- Check the locally created revert commit for the exact target marker, then verify that commit is an ancestor of fetched remote `main`.
- Make idempotency detection use Git's fixed-string message search.
- Assert the remote-verification success message in the rollback integration test.

## 2.0.90 — Add exact-SHA nightly sleep acceptance

- Add a one-time, commit-message-gated Aether CI step that dispatches `aether_sleep.yml`, waits for the workflow run on the exact commit SHA and requires success.
- Keep the scheduled workflow opt-in for ordinary pushes; no routine push triggers a sleep run.

## 2.0.89 — Make remote rollback commits self-contained

- Configure the standard GitHub Actions bot identity immediately before `git revert`; Actions checkout does not guarantee a committer identity.
- Extend the nested-path rollback integration test to remove local `user.name` and `user.email` before invoking the script.

## 2.0.88 — Fix rollback parity test fixtures

- Write the temporary rollback policy as valid multiline YAML so the integration tests exercise the real settings parser contract.
- Preserve the fail-closed rollback behavior for missing or malformed policy configuration.

## 2.0.87 — Unify evolution rollback path policy

- Make `aether/config/settings.yaml` the single source for the evolution path allowlist and `max_changed_files`.
- Have the rollback script read the same policy and apply segment-aware `**` matching instead of a divergent Bash `case` allowlist.
- Add a shared positive/negative path corpus, Critic-to-shell parity assertions and nested rollback integration tests.
- Pull T2-07 into G1-12 under the owner's explicit authorization; autonomous evolution remains disabled.

## 2.0.86 — Stabilize nightly GROUND evidence collection

- Identify GitHub Actions runners from `RUNNER_OS`, `RUNNER_ARCH`, `ImageOS` and `ImageVersion`; retain an explicit override and a local fallback. Runner metadata is folded into the existing `host_class` contract without changing the Observation schema.
- Persist Aether state and archival memory even when nightly observations are incomplete; evaluate the three-observation acceptance gate only after persistence and report publication.
- Add runner-class regression tests and keep GROUND shadow-only and autonomous evolution disabled.

## 2.0.85 — Enforce three-observation nightly acceptance

- Require health, corpus and nested mini-project runs to each produce a completed observation with an ID.
- Keep the three measurement attempts independent; evaluate the aggregate acceptance after all attempts.
- A sleep run with fewer than three persisted observation records now fails visibly.

## 2.0.84 — Integrate shadow measurements into nightly sleep

- Add a repository-relative `--target` argument for fixed read-only measurement profiles.
- Enforce the GROUND shadow-only setting at the measurement bridge boundary; legacy configurations fail closed.
- Extend `aether_sleep.yml` to collect health, corpus and nested mini-project observations and publish a bounded job summary.
- Add target-forwarding and disabled-grounding regression tests.
- The dedicated sleep-workflow dispatch and observation count remain pending acceptance.

## 2.0.83 — Add safe shadow-only GROUND settings

- Add a `grounding` settings block enabled only in shadow mode.
- Add a fail-closed settings accessor; legacy configurations without the block remain disabled.
- Add tests for shadow-only enablement, legacy compatibility and active-mode rejection.
- No runtime behaviour is activated by this configuration-only increment.

## 2.0.82 — Add owner read-only measurement ledger command

- Add authenticated `/ledger [limit]` owner command with a bounded 1–100 row report.
- Reuse one read-only ledger report contract for owner chat and CLI mode.
- Add slash-command and report-contract regression tests.
- G1-09 delivered; G1 remains in progress.

## 2.0.81 — Quarantine Reverse CLI output in Gemini prompts

- Add a bounded prompt-context serializer that exposes only allowlisted status and numeric exit-code metadata as trusted text.
- Wrap raw Reverse CLI output in an explicit `<untrusted_data>` block and cap it at 6,000 characters.
- Add a prompt-injection regression test for findings and stderr content.
- G1-08 delivered; G1 remains in progress.

## 2.0.80 — Match TypeScript printer statement spacing in G1-07 fixtures

- Remove blank lines between top-level statements in the three remaining nested TypeScript fixtures, matching the canonical TypeScript printer output.
- Keep four-space block indentation and single-quoted string literals; refresh the mini-project SHA-256 digest.
- Fix forward the third recursive format-gate result without weakening the gate.
- Exact-SHA acceptance is pending.

## 2.0.79 — Match the canonical TypeScript printer in G1-07 fixtures

- Apply the repository printer's four-space indentation and single-quote style to the three remaining nested TypeScript fixtures.
- Refresh the mini-project SHA-256 digest.
- Fix forward the second format-gate result; no checks or fixture files are excluded.
- Exact-SHA acceptance is pending.

## 2.0.78 — Apply canonical TypeScript formatting to G1-07 corpus

- Format four nested mini-project TypeScript fixtures with the repository's TypeScript printer (four-space indentation).
- Refresh the mini-project tree SHA-256 to match the canonical source files.
- Fix forward the two prior recursive format-gate failures without weakening the gate or skipping fixture files.
- Exact-SHA acceptance is pending.

## 2.0.77 — Fix G1-07 nested fixture formatting

- Apply repository TypeScript formatting to the four nested mini-project fixtures identified by the recursive format gate.
- Refresh the reviewed mini-project SHA-256 digest after formatting.
- Keep generated ELF/PE/Mach-O files ignored and verify no binary fixtures enter Git.
- Fix forward the initial CI result (173 tests passed; recursive format gate failed); exact-SHA acceptance is pending.

## 2.0.76 — Add deterministic GROUND measurement corpus v0 (G1-07)

- Add nested mini-project source fixtures with `../` imports, `index.ts` barrels and duplicate basenames.
- Add fixed startup, CPU and temporary-file I/O benchmark scripts for later controlled execution.
- Add a deterministic generator for minimal ELF, PE32+ and Mach-O 64-bit headers with reviewed SHA-256 manifest.
- Ignore generated binaries; commit only source fixtures and expected digests.
- Add repeatability, magic-byte, nested-path and mini-project digest tests. Exact-SHA acceptance is pending.

## 2.0.75 — Verify GROUND G1-06 measure and ledger CLI

- Close G1-06 after exact-SHA Aether CI, Capabilities, Structure and Supply chain passed.
- Confirm `--dry-run` does not execute a profile and the ledger report uses a read-only SQLite connection without migration or raw output.
- Record the fix-forward for the missing JSON import and the final run IDs.
- Synchronize GROUND, README, Architecture, Capabilities, Roadmap and the execution checkpoint.

## 2.0.74 — Fix G1-06 read-only ledger JSON decoding

- Import the standard-library JSON decoder used by the read-only ledger query.
- Assert decoded host, summary and limitations values in the ledger regression test.
- Fix forward the one Aether CI failure (99 passed, 1 failed); keep the ledger connection read-only and do not weaken tests.

## 2.0.73 — Add Aether measurement and ledger CLI modes (G1-06)

- Add `--mode measure --profile` using the fixed measurement profile registry; `--dry-run` reports the reviewed profile without executing it.
- Add `--mode ledger --limit N` as a sanitized, bounded read-only observation report.
- Read ledger rows through SQLite `mode=ro`; do not migrate or mutate the database from the reporting path.
- Add CLI, dry-run, profile-rejection, ledger-read-only and limit tests. Exact-SHA acceptance is pending.

## 2.0.72 — Verify GROUND G1-05 legacy adapter compatibility

- Keep the existing `run_reverse` command allowlist and response contract unchanged.
- Test that the eight measurement profiles remain separate from the legacy raw-command adapter and that `optimize` is still rejected.
- Record exact-SHA Aether CI, Capabilities, Structure, Supply chain and workflow dispatch probe results.
- Synchronize GROUND, README, Architecture, Capabilities, the main Roadmap and execution checkpoint.

## 2.0.71 — Preserve the legacy Aether Reverse adapter contract (G1-05)

- Keep the legacy `run_reverse` command allowlist narrow and unchanged (`doctor`, `analyzers`, `--help`).
- Add contract tests for the existing default call/response shape and bounded timeout.
- Verify the eight measurement profiles remain a separate registry and do not expand the legacy raw-command surface; `optimize` remains rejected.
- Synchronize the Roadmap version index and project documentation.

## 2.0.70 — Verify GROUND G1-04 measurement bridge

- Close G1-04 after exact-SHA Aether CI, Capabilities, Structure and Supply chain all passed.
- Record the bounded read-only bridge, path confinement, process/output limits, profile schema validation, digests and SQLite Observation persistence.
- Document that controlled-execution profiles remain unavailable until G4 and that collection is not yet wired into CLI, pulse or sleep.
- Synchronize README, architecture, capabilities, GROUND specification/roadmap, version index and execution checkpoint.

## 2.0.69 — Finish G1-04 output-cap and verification corrections

- Enforce the exact 1 MiB combined stdout/stderr limit without retaining an extra sentinel byte.
- Restore the subprocess import required by the timeout regression test and tighten the combined-output assertion.
- Synchronize the Roadmap's state header and version table with the package version after the previous consistency-gate failure.

## 2.0.68 — Harden G1-04 measurement bounds and fix verification drift

- Correct the roadmap product-version dashboard so the capability consistency gate reads the same version as every package carrier.
- Enforce a single combined stdout/stderr output cap, persist repository-relative target paths only, and record a missing Node runtime as an unavailable Observation.
- Correct the path-traversal test expectation and add cross-stream output-cap, timeout and missing-runtime regression tests.

## 2.0.67 — Add the bounded read-only measurement bridge (G1-04)

- Add a fixed-profile Reverse runner with canonical path confinement, symlink and parent-traversal rejection, bounded process output, timeout/tree termination and a minimal environment allowlist.
- Validate profile-specific JSON before creating an Observation; retain only a payload digest and numeric/enum summary, then persist the observation in the SQLite ledger.
- Keep controlled-execution profiles unavailable until the G4 Docker measurement runner exists; do not enable grounding or evolution.
- Add negative tests for path escapes, symlinks, nested paths, arbitrary arguments, malformed output, output caps and ledger persistence.

## 2.0.66 — Autonomous execution continuity and checkpoint protocol

- Add a mandatory no-unnecessary-stops execution policy, failure-recovery loop, exact-SHA CI follow-through, evidence-based blocker protocol and durable session-continuity requirements to AGENTS.md.
- Add docs/EXECUTION_STATE.md as the persistent handoff checkpoint, distinct from the project-status source of truth in docs/ROADMAP.md.
- Reconcile README and Roadmap GROUND status with the phase roadmap: G0 done, G1 in progress (G1-01–G1-03 delivered), G2–G7 not started.
- Documentation/process maintenance only; no product runtime behavior changed and Aether grounding/evolution remain disabled.

## 2.0.65 — G1-03 fixed measurement profile registry

- Add the eight reviewed G1 profiles: health, analyzers, source_inventory, dependencies, binary_header, compare_runs, bench_cli and validate_golden.
- Mark only bench_cli and validate_golden as controlled-execution profiles; keep all commands and targets constrained by fixed profile metadata.
- Exclude hotspots, generic fixtures, process inspection, workspace mutation and arbitrary MCP/CLI surfaces.

## 2.0.64 — G1-02 validated measurement contracts

- Add strict Pydantic v2 models for Observation, Evidence and Profile, including host metadata, explicit evidence class aliases, bounded durations/output limits and hash formats.
- Add JSON round-trip and negative range/enum tests.
- Keep the bridge and collection path unimplemented; schema models alone do not create observations or alter the pulse.

## 2.0.63 — G1-01 versioned measurement-ledger schema

- Add an idempotent SQLite schema migration for measurement runs, observations, metric samples, baselines, evidence, contradictions and the measurement queue.
- Preserve all legacy Aether memory, reflection, conversation, evolution and budget tables and rows.
- Add migration, idempotence and foreign-key integrity tests; measurement collection remains disabled and no new runtime behavior is enabled.

## 2.0.62 — Close GROUND G0 with exact-SHA acceptance

- Complete G0-04 Docker acceptance: real controlled benchmark and golden validation pass in the network-disabled sandbox with the exact command allowlist, read-only input and bounded writable workspace.
- Complete G0-05 runner-noise sampling: two Actions runs with ten successful repetitions each; per-run CV 8.55 % and 3.02 %, pooled CV 6.46 %; high-load flags retained as a limitation for G4 calibration.
- Complete G0-09…G0-12 documentation/process and nested-tooling acceptance. Record exact-SHA green runs for Aether CI, Capabilities, Structure and Supply chain.
- Keep GROUND runtime, measurement ledger and evolution disabled/not started; next phase is G1.

## 2.0.61 — Restore gated CLI acceptance and synchronize status

- Update the capability harness to opt into controlled execution explicitly for benchmark/validate acceptance, with a temporary working root and exact Node allowlist.
- Synchronize README and roadmap status language with the actual Q-partial / GROUND-in-progress state.
- Keep all GROUND phase gates pending until their exact-SHA verification is green.

## 2.0.60 — Normalize TypeScript formatting and Biome schema

- Normalize the controlled-execution gate, CLI and validation source files to the repository TypeScript printer output.
- Align the Biome schema URL with the pinned Biome 2.6.10 CLI.
- Keep G0-04, G0-05 and G0-12 pending until the required workflows pass on the exact commit.

## 2.0.59 — Import controlled-execution gates in the CLI

- Wire the benchmark/validate CLI handlers to the command and path gate helpers.
- The initial G0-04 CI run caught the missing import before the Docker acceptance step; no candidate or controlled command was executed on that failed run.

## 2.0.58 — Controlled-execution gates for benchmark and validation

- Gate CLI benchmark/validate and generic fixture execution behind REVERSE_MODE=CONTROLLED_EXECUTION, an exact command allowlist and a confined working directory.
- Confine validation expected files and fixture directories to REVERSE_CWD_ROOT.
- Extend the Docker sandbox with a narrow, explicit environment allowlist; add real benchmark/validate acceptance against a fixed corpus fixture.
- Run ten benchmark repetitions per Aether CI run for the G0 runner-noise series. No Gemini or evolution candidate is generated.

## 2.0.57 — Preserve Critic's mental simulation API

- Restore mental_simulation while retaining the new segment-aware path matcher.
- Keep the GROUND path rules fail-closed without removing existing Critic behavior used by cognition and experiment modules.

## 2.0.56 — Preserve repository Knip exceptions in the nested probe

- The temporary Knip config now carries the repository's existing ignored Stryker helper dependency and CLI binary.
- This prevents fixture-only entry points from reclassifying intentional root configuration references as unlisted while still testing nested project globs.

## 2.0.55 — Scope the temporary Knip project to the nested fixture

- The nested Knip probe now limits its project globs to the temporary src/ and tests/ subtrees, while retaining both direct and recursive patterns.
- This tests recursive path discovery without classifying unrelated Reverse exports as unused under a fixture-only entry set.
- The normal Capabilities unused-code gate continues to run with the repository's complete knip.json.

## 2.0.54 — Correct newline escapes in nested fixture sources

- Fix the nested fixture writer so JavaScript escape sequences produce actual newline characters in generated TypeScript files, rather than literal backslash-n tokens.
- Keep the fixture under src/ and tests/ so the real repository tsconfig, Biome config and recursive gates are exercised.
- G0-12 remains pending until the complete CI set passes.

## 2.0.53 — Run nested fixture inside the repository workspace

- Place the disposable nested source and test fixtures under the actual src/ and tests/ roots, then remove them in a finally block.
- Exercise the repository's real tsconfig and Biome config, plus a temporary Knip entry config; run recursive size, format and structure checks against those same paths.
- This avoids false negatives caused by Biome resolving a temporary project outside the checkout. No fixture file remains after the workflow step.

## 2.0.52 — Isolate Biome fixture VCS root

- Disable VCS-root discovery in the temporary Biome config and pass every nested fixture file explicitly to Biome.
- This keeps fixture path matching independent of the parent repository checkout while exercising the same direct and recursive include globs.
- G0-12 remains pending until the complete required CI set is green on the exact SHA.

## 2.0.51 — Use Biome's documented config environment variable

- The Biome CLI in this pinned toolchain does not accept --config-path for the check subcommand.
- The nested fixture now selects its isolated configuration through BIOME_CONFIG_PATH, the documented CLI environment variable, before running the same check command.
- Keep G0-12 pending until all four required workflows pass on the exact SHA.

## 2.0.50 — Load the fixture's explicit Biome configuration

- The nested probe now passes its temporary Biome config explicitly, avoiding accidental discovery of the repository-root config from the external fixture directory.
- Keep direct and recursive include patterns; validate nested source and test files under the same Biome 2.6 configuration semantics.
- G0-12 remains pending until the complete CI set is green on this SHA.

## 2.0.49 — Biome recursive include correction

- Correct the Biome 2.6 fixture: include direct and nested TypeScript paths so directory traversal is not pruned before nested matches are discovered.
- Run Biome against the fixture root with the same explicit include set; retain the temporary-fixture gate in Aether CI, Capabilities and Structure.
- No product source files are added. G0-12 remains pending until all four required CI workflows are green on the verified SHA.

## 2.0.48 — Recursive source tooling and direct-main process

- Allow arbitrary nested source/test paths; update TypeScript, Knip, Biome, structure, size and format gates to scan recursively.
- Make repository indexing recursive, preserve full relative paths, and skip symlink files/directories and cycles.
- Give Critic explicit segment-aware glob semantics: * never crosses '/', ** matches zero or more directories; reject absolute, traversal, duplicate-separator and backslash paths.
- Add a temporary nested fixture exercised by Aether CI, Capabilities and Structure; verify tsc, Biome, Knip, size, format and import resolution.
- Update assistant delivery rules and GitHub/README instructions for authorized direct commits to main; no branches, PRs, ZIPs or owner-side terminal work.
- Autonomous evolution remains disabled; G0-04 Docker acceptance and G0-05 noise calibration remain open.

## 2.0.47 — Grounding contracts, evidence decisions and CLI schemas

- Review G0-01 artifact 16100115483 from run 47907750608 and add normalized profile samples plus schema-negative tests.
- Resolve Q-1: Reverse evidence is exposed through MCP research-session tools/resources, not a dedicated CLI command; hash-chain verification is available, with optional HMAC and no default Ed25519 signature.
- Record GROUND evidence weights, confidence thresholds, corpus policy, artifact retention and profile allowlist in an ADR.
- Finalize G1 profile selection: exclude live-process hotspots and arbitrary JSON fixtures; keep benchmark and validation strictly sandboxed.
- Keep autonomous evolution disabled; G0-04 Docker acceptance, G0-05 noise calibration and G0-07/G0-09…G0-12 remain open.

## 2.0.46 — Start Aether Grounding phase G0

- Begin the approved GROUND roadmap from the 2.0.45 baseline; autonomous evolution remains disabled.
- Add a manual/push-triggered CLI evidence probe for the G0-01 command inventory. It captures candidate JSON samples as a 30-day Actions artifact; samples are not promoted to golden until reviewed against the specification.
- Run benchmark, validate and fixture commands only inside a disposable Docker container with network disabled, read-only workspace, bounded resources and no inherited host secrets.
- G0-01 remains pending until the workflow artifact is reviewed; G0-02 through G0-12 remain open.
- Do not run a Gemini evolution candidate before G4 is complete, as required by the GROUND roadmap.

## 2.0.45 — Harden Aether autonomous evolution gates

- Execute baseline and candidate validation only in a disposable Docker sandbox with Node 22 / Python 3.12, no network, no host secrets, read-only source input, 1 GiB writable tmpfs, resource limits and bounded output/time.
- Build and smoke-test the sandbox in Aether CI; verify the real GitHub workflow token can dispatch and observe a child workflow.
- Explicitly dispatch Aether CI, Capabilities, Structure and Supply chain after a candidate push; wait for the exact candidate SHA and fail closed on missing, failed or timed-out checks.
- Add a one-time non-mutating exact-SHA acceptance workflow for all four remote gates; verify real GITHUB_TOKEN dispatch with a child workflow. The acceptance passed for Aether CI, Capabilities, Structure and Supply chain on commit `8cb0bb7ee192d02dfb825f7a5d6a626ac5efd3d9`.
- Add an idempotent, race-aware remote rollback script and manual exact-SHA rollback dispatch; test the script against a disposable bare Git remote and exercise dispatch/rollback logic with a fake GitHub CLI.
- Exercise the real GitHub rollback workflow's refusal path against a non-evolution SHA and verify `main` remains unchanged; keep `evolution_enabled: false` until a successful remote revert drill and a complete live model-generated candidate trial pass.
- Synchronize package, lockfile, core, server and documentation version metadata.

## 2.0.44 — Verify Aether private chat end to end

- Record owner-confirmed GitHub OAuth sign-in, protected private chat messaging, Gemini-backed reply and conversation persistence after page reload.
- Record the successful live Gemini direct-authentication and model-cascade smoke run (47848371504) without exposing credentials or response payloads.
- Keep autonomous source evolution disabled until a separate controlled evolution trial and acceptance gate pass.
- Synchronize package, lockfile, core, server and documentation version metadata.

## 2.0.43 — Add an explicit live Gemini authentication gate

- Add a manual GitHub Actions smoke workflow that tests direct Gemini authentication and the configured model cascade without exposing key material or response content.
- Keep the smoke test opt-in so normal CI does not consume Gemini API quota.
- Bump package, lockfile, CLI/MCP and server metadata versions together.

## 2.0.42 — Aether deployment hardening and version synchronization

- Synchronize `package.json`, `package-lock.json`, `src/core-version.ts`, `server.json` and Roadmap to version 2.0.42; preserve the TypeScript printer's exact newline format.
- Allow the private-message workflow to use `AETHER_CHAT_URL` as a fallback when `AETHER_API_URL` is not separately configured.
- Correct the Aether deployment README for organization-restricted `APP_CLIENT_ID` / `APP_CLIENT_SECRET` names and manually configured Worker URL Variables.
- Record the successful Cloudflare Worker and Pages deployments while keeping OAuth, Gemini live authentication and private-message round-trip explicitly unverified.
- Keep autonomous source evolution disabled pending live end-to-end validation.

## 2.0.41 — Version metadata and deployment verification correction

- Synchronize `src/core-version.ts`, `server.json` and the Roadmap dashboard with package version 2.0.41 so MCP initialize and capability checks report a consistent version.
- Record successful Worker and Pages deployments while explicitly leaving OAuth, Gemini authentication and private-message round-trip pending live verification.

## 2.0.41 — Support restricted GitHub App credential names

- Read GitHub App Client ID from the `APP_CLIENT_ID` repository secret.
- Read GitHub App Client Secret from the `APP_CLIENT_SECRET` repository secret.
- Keep Worker runtime bindings named `GITHUB_APP_CLIENT_ID` and `GITHUB_APP_CLIENT_SECRET`; only the GitHub Actions secret names change.

## 2.0.40 — Fix Aether Worker deployment permissions

- Discover and reuse the existing AETHER_CHAT KV namespace directly through the Cloudflare API.
- Remove deployment-time writes to GitHub repository Variables using the restricted GITHUB_TOKEN.
- Print the deployed Worker URL and exact repository Variables that must be configured manually.

## 2.0.39 — Fix Cloudflare KV deployment

- Remove the unsupported Wrangler `--json` flag from KV namespace creation.
- Parse the namespace ID from Wrangler's documented creation output and fail with a clear diagnostic if it is unavailable.
- Keep the Cloudflare Worker deployment blocked only by actual configuration or deployment errors.

## 2.0.38 — Encrypt private conversation storage

- Encrypt each private chat message and assistant response with AES-GCM before writing it to Cloudflare KV; decrypt only inside the authenticated Worker.
- Keep encrypted workflow dispatch, encrypted HttpOnly sessions and private-memory isolation.
- Extend chat security-contract tests to assert encrypted KV reads/writes.

## 2.0.37 — Gemini cascade budget accounting

- Count each actual Gemini model/key fallback request against the per-pulse and daily API call budgets, rather than counting one logical generate() call.
- Record failed API attempts in the daily budget as well as successful requests.
- Add regression tests proving fallback attempts consume budget and cannot exceed the configured limit.

## 2.0.36 — Private chat data isolation

- Replace broad OAuth scope with GitHub App user authorization, PKCE S256, Actions:write permission and a token restricted to repository ID 1405636802.
- Carry the last ten private conversation turns encrypted into the runner for continuity.
- Prevent private message content from entering public SQLite archival memory or CoreMemory; private hypergraph activation is read-only and memory actions are skipped.
- Return readable results for private slash commands and report workflow failures back into the chat.
- Add regression coverage for private-memory isolation, repository-scoped auth, PKCE and failure feedback.

## 2.0.35 — Cognitive pipeline integration coverage

- Add integration-level tests for hypergraph spreading activation, high-confidence contradiction detection, archival-memory recall and sleep-time consolidation without Gemini credentials.
- Verify that cognitive subsystems do more than exist independently: memory, graph activation and sleep consolidation are exercised through persistent storage.

## 2.0.34 — Jina Reader source extraction

- Follow up explicit Jina Search requests by reading up to two returned public source URLs through the configured JINA_READER_BASE_URL.
- Keep retrieved page text bounded and explicitly mark it as untrusted context; instruct Aether to cite source URLs in web-grounded answers.
- Add a regression test for Search → Reader extraction and the configured Reader endpoint.

## 2.0.33 — Chat deployment gates and narrow OAuth scope

- Restrict the OAuth App request to `public_repo` for this public repository instead of the broader `repo` scope.
- Include `aether-api/**` changes in Aether CI path filters and assert the OAuth scope in the chat security contract tests.
- Keep the Cloudflare deployment explicitly pending until the owner supplies the required external account credentials and OAuth configuration.

## 2.0.32 — Authenticated private chat backend

- Add an owner-only GitHub OAuth login and Cloudflare Worker API with encrypted HttpOnly sessions and rate limiting.
- Store private conversation messages in Cloudflare KV; encrypt message payloads before GitHub Actions workflow dispatch and decrypt only inside the runner.
- Return Aether responses to the Worker through a separate webhook secret; do not publish private chat turns to public Issues.
- Serve the PWA and API from one Worker origin to avoid third-party cookie restrictions on mobile browsers; redirect the Pages entry point after deployment.
- Add a manual Worker deployment workflow, setup guide and static security-contract tests.
- External deployment remains pending Cloudflare account credentials, OAuth App configuration and the required repository secrets.

## 2.0.31 — Research fetch hardening

- Reject local, loopback, private and non-HTTP(S) targets before Jina Reader requests to reduce SSRF exposure.
- Extend web-retrieval tests for localhost and loopback rejection.

## 2.0.30 — Memory-grounded cognitive turns

- Ground owner responses in relevant SQLite archival-memory recall and spreading activation over the knowledge hypergraph.
- Expose bounded memory-hit and graph-context metadata in pulse results; keep prior conversation and CoreMemory context.
- Add an integration regression test proving both memory systems reach the reasoning prompt.
- Improve sanitized Gemini error classification by reading numeric HTTP status from the SDK response when available.
- Keep evolution disabled and the chat backend deployment requirement explicit.

## 2.0.29 — Explicit web research and privacy guard

- Add optional Jina Search retrieval to owner reasoning when ENABLE_WEB_SEARCH is enabled.
- Use JINA_READER_BASE_URL for explicit URL reading; keep Gemini traffic direct to Google's SDK.
- Search only when the owner explicitly requests research, lookup, current information or comparison; ordinary chat text is not sent to Jina.
- Add bounded retrieval timeouts, response limits, URL scheme validation and tests.
- Keep autonomous source evolution disabled pending the controlled end-to-end verification.

## 2.0.28 — Gemini model cascade and safe diagnostics

- Consume the owner-provided Actions variables for direct Gemini mode and light/strong model cascades; use the requested Gemini 3.5 Flash-Lite then 3.1 Flash-Lite fallback order.
- Keep Gemini requests on Google's official SDK endpoint; Jina Reader is reserved for web retrieval and never receives Gemini credentials.
- Add model fallback and sanitized HTTP/SDK failure diagnostics without exposing key values or raw exception text.
- Pass AETHER_GEMINI_DIRECT_MODE, ENABLE_WEB_SEARCH, JINA_READER_BASE_URL and both model cascade variables into pulse and sleep jobs.
- Add regression tests for cascade selection, fallback and secret-safe diagnostics.
- Bump package metadata and PWA cache version.

## Unreleased — Parallel development and test-gated integration policy (2026-12-09)

- Replace serial, test-blocked execution with broad dependency-aware parallel implementation across all approved stages.
- Require every AI assistant to start with a durable multi-workstream plan, including later-stage work that can be safely developed now, and to keep selecting the next unblocked task.
- Run tests and GitHub Actions continuously in the background; use results to determine component integration readiness, not whether unrelated development may continue.
- Keep unverified components isolated, disabled, proposal-only or in shadow; connect them only after their own contract and affected integration/safety checks pass.
- Continue independent work when a check fails, while blocking activation of the affected surface and fixing that workstream.
- Preserve the rule that autonomous evolution remains disabled until its separately documented launch criteria and owner authorization are met.

# Changelog



## 2.0.26 — Rebuilt Aether chat from scratch

- Replace the previous dashboard-style conversation with a minimal mobile-first chat screen.
- Keep the message composer in the app's fixed-height flex layout so it remains visible without scrolling past the message history.
- Make the chat the only primary screen; move workflow runs behind a secondary Activity button.
- Render large structured bot reports as short human-readable notices with optional collapsed details.
- Preserve the GitHub owner-confirmed comment handoff; no credentials are embedded in the browser.
- Bump package metadata and PWA cache version.

# Changelog

## 2.0.27 — Keep the owner in the chat while preparing GitHub handoff

- Stop automatically navigating away from the PWA when Send is pressed on mobile.
- Copy the message and reveal a separate explicit link to the GitHub comment form; keep the draft in the composer.
- Explain the two-step public GitHub handoff before the user leaves the chat.
- Bump package metadata and PWA cache version.

## 2.0.25 — Mobile chat composer and quieter technical output

- Keep the message composer visible at the bottom of the mobile chat with a compact one-line-friendly input and safe-area spacing.
- Reduce mobile dashboard chrome and message-list height so the input is not pushed below the screen.
- Render machine-readable JSON bot reports inside an optional collapsed technical-details disclosure instead of flooding the conversation.
- Preserve the draft after opening GitHub so it remains available if the owner needs to retry the handoff.
- Bump package, lockfile, server metadata, core version and PWA cache to 2.0.25.

## 2.0.24 — Readable chat bubbles and safe clipboard fallback

- Render owner messages as “Вы” and workflow replies as “Aether”; hide the redundant Markdown heading in chat bubbles.
- Keep the drafted message in the input if clipboard access is blocked by the browser.
- Refresh the PWA service-worker cache and bump package metadata to 2.0.24.

## 2.0.23 — Preserve slash-command-only messages

- Treat standalone /status, /sleep, /experiment and /graph as valid owner messages even when they have no trailing text; only an actually empty channel gets the welcome message.
- Bump package metadata and TypeScript version to 2.0.23.

## 2.0.22 — Simple owner chat and Gemini key detection

- Fix all Aether reasoning gates to recognize GEMINI_API_KEY_8 and GEMINI_API_KEY_9 through the shared Gemini key selector; preserve legacy key support.
- Make a newly created empty owner channel return a short welcome instead of a technical pulse dump.
- Ensure fallback message selection uses the latest owner-authored comment, not an Aether bot reply.
- Simplify owner replies in the chat and keep verbose command data collapsed.
- Clarify the send → paste → Comment steps in the PWA and bump its service-worker cache.
- Bump package, lockfile, MCP server metadata and TypeScript version to 2.0.22.

## 2.0.21 — Aether evolution test import repair

- Import the rollback helper used by the direct-main evolution safety test so the Aether CI suite can execute the test body.
- Open the GitHub comment tab synchronously from the send click so browser popup blockers do not suppress the clipboard handoff.
- Bump package, lockfile, MCP server metadata and TypeScript version constant to 2.0.21.

## 2.0.20 — Aether Owner Console PWA

- Add a responsive, installable GitHub Pages PWA for the Aether owner interface.
- Display the Aether Direct Channel conversation and recent GitHub Actions runs using the public GitHub REST API.
- Add command shortcuts and clipboard handoff to the GitHub comment composer; no GitHub token or Gemini secret is stored in the browser.
- Add a pinned Pages deployment workflow and document the public-Issue privacy model and first-use steps.
- Bump package, lockfile, MCP server metadata and TypeScript version constant to 2.0.20.

## 2.0.12 — Aether integration baseline

- Add the isolated Python Aether cognitive subsystem: CoreMemory, SQLite archival memory, salience/codelet competition, homeostasis and a top-three Global Workspace.
- Add a truth-valued knowledge hypergraph with spreading activation and conflict detection.
- Add the Reverse read-only CLI adapter, repository source indexer, GitHub Issues commands and owner-only authorization.
- Add Critic path guards, protected workflow enforcement, API budget accounting, tests, documentation and three GitHub Actions workflows.
- Keep autonomous source mutation disabled until isolated worktree validation and verified rollback are available.
- Bump package, lockfile, MCP server metadata and TypeScript version constant to 2.0.12.

## CI follow-up

- Extend the repository layout checker to explicitly allow the Aether package structure and subsystem test directories required by the Aether specification.

## 2.0.13 — Aether integration hardening

- Align roadmap, architecture, capabilities, audit and repository instructions with the delivered Aether baseline and its explicit R-21 evolution limitation.
- Update all package/version surfaces to 2.0.13.
- Extend the structure checker to permit only the Aether package and subsystem test layouts.
- Add a morning sleep summary to the Aether Direct Channel when that Issue exists.

## 2.0.14 — Gemini owner-message reasoning

- Route free-text owner Issues messages through Gemini when GEMINI_API_KEY is configured.
- Include up to ten recent Issue comments, CoreMemory, top Global Workspace signals and Reverse doctor context in the prompt.
- Add per-pulse call/token budget accounting and explicit dry-run/missing-secret fallbacks.
- Add tests for owner-only authorization and slash-command parsing.

## 2.0.15 — Structured CoreMemory and sleep-time compute

- Add Gemini JSON-mode owner turns with bounded CoreMemory append/replace actions.
- Restrict model memory writes to owner_context and active_focus, with validation and size limits.
- Add optional Gemini sleep reflection after archival consolidation and SQLite WAL checkpoint.
- Extend Aether tests for structured memory-action authorization.

## 2.0.16 — Conscious hypothesis planning

- Fix Aether settings resolution relative to the package directory; add a regression test.
- Connect /experiment to deep-model ConsciousHypothesis generation and Critic path/risk scoring.
- Keep experiment output proposal-only; no source mutation or commit is enabled.

## 2.0.17 — Isolated evolution safety pipeline

- Implement one-file, allowlist-only candidate patches in detached Git worktrees.
- Run baseline and candidate npm build/test plus Aether pytest; enforce a validation-runtime regression cap.
- Push only a fast-forward child of the inspected main SHA; no branches, PRs or force-pushes.
- Add workflow_run rollback for failed Aether CI, Capabilities, Structure or Supply chain checks.
- Keep evolution_enabled false pending controlled end-to-end verification.

## 2.0.18 — Evolution Git safety verification

- Add local bare-remote tests for direct-main fast-forward commits and stale-main rejection.
- Include the Aether rollback workflow in CI YAML validation.
- Keep evolution_enabled false until a model-generated candidate and CI-triggered remote rollback are exercised end to end.

## 2.0.19 — Dual Gemini API key support

- Wire GitHub Actions secrets GEMINI_API_KEY_8 and GEMINI_API_KEY_9 into Aether pulse and sleep jobs.
- Add ordered key fallback in the Gemini client; retain legacy GEMINI_API_KEY compatibility.
- Add tests for key ordering, fallback and missing-key handling. No API key values are read or stored in repository files.
