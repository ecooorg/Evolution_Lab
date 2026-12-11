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
- Docs: `docs/INDEX.md` now points to `archive/research/skill-investigation.md`, where the owner moved it.
- Tests: new cases in `test_candidate_generation.py` and `test_experiment.py`; one assertion added to `test_test_lane_prefilter_offers_only_admitted_pairs` (no context without E4-relevant pairs). No expectation was weakened.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.26 — EV-03: offer E4-measurable (metric, target) pairs in the test lane

- Evidence: attempts 71 and 73 (`48796095314`, `48798195182`) both reached `test_validated`, both with metric M-01 (build time), which the B1 sandbox cannot measure per run, so `e4_shadow` was `metric_not_sandbox_measurable` and no publication evidence could ever follow.
- Change (`aether/core/experiment.py`): `E4_METRIC_SCOPE` maps M-03 to `src/benchmark-*`, M-04 to `src/analysis-binary*`, M-05 to `src/analysis-source*`, M-06 to `src/analysis-dependencies*`. When the EV-02 prefilter is active and at least one forecast-admitted pair is in that scope, only those pairs go to the planner; otherwise all admitted pairs remain (`e4_relevant_only` records which). Admission, T2-03 and every later gate are unchanged; this only narrows choices.
- Tests: new cases in `tests/aether/test_experiment.py`, including a check that the scope equals the metrics `e4_sandbox` can measure. No existing expectation changed.
- NEXT.md: condensed the four T0-07 attempt 8-11 notes and the old CG list (originals in `archive/NEXT_pre_4.22.md`).
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.25 — First test_validated cycle; CG-13 type-check repair; metric-aware E4 measurement

- Evidence: attempt 71 (`48796095314`, 4.23.0) is the first `test_validated` cycle: the EV-02 prefilter chose a forecast-admitted target, and T2-03, the independent Critic, sandbox validation and all four remote checks passed on a disposable test ref, which was deleted; main was not modified. Run ids are in NEXT.md.
- CG-13 (new): attempt 72 lost a 58.6 s baseline to a candidate that did not compile. `generate_candidate_patch` takes `verify_fn`; `evolution._typecheck_candidate` runs `tsc --noEmit` on the edited target in the disposable worktree (nothing from the candidate is executed; the file and a temporary `node_modules` link are restored). Target diagnostics (at most 5 lines of 200 chars) return to the model inside an untrusted-data block within the existing `MAX_REPAIRS`. Environment failures return None and the sandbox decides as before. The worktree is now created before generation.
- B1: `measure_candidate_e4` takes `metric_id` and runs the matching CLI command on one fixed input for every arm (M-03, M-04, M-05, M-06); the correctness fingerprint now includes a findings digest. Other metrics return `metric_not_sandbox_measurable`. Local emulation: same code rejected for all four; seeded 30 ms faster candidate gives E4 for M-03 and M-06 and no E4 for M-04/M-05 (effect inside the noise floor).
- Tests: new cases in `test_candidate_generation.py` (including a real compiler check) and `test_e4_sandbox.py`. No existing expectation changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.24 — B1: E4 producer measures real sandbox trees in the test lane (shadow)

- Owner queue item (quoted): "B1: подключить E4-производитель к реальным запускам песочницы в shadow-режиме (измерение, не публикация)."
- New `aether/core/e4_sandbox.py`: after a test-lane candidate passes sandbox validation, the baseline and candidate trees are copied side by side into one networkless sandbox container (same `_run` limits), both are built once, and `reverse benchmark` on the fixed grounding corpus runs in the counterbalanced baseline/candidate/control order (7 pairs, 21 runs). Wall time is the metric (`cli_bench_wall_ms`); exit code and CLI status are the correctness fingerprint. `e4_producer.summarize_measurements` produces the publication-gate measurements; the result is stored as `details.e4_shadow` with `e4_shadow_seconds` in the phase timings.
- Shadow: no decision reads `e4_shadow`; the production publication gate still fails closed; every failure returns `status=unavailable` with a reason instead of raising.
- Local verification (emulated sandbox, not Docker): same code -> `rejected`; baseline with a seeded 30 ms startup delay versus normal candidate -> `e4_produced` (effect 0.295, noise floor 0.118, 7/7 wins); reverse order -> `rejected` (effect -0.346). Not yet observed on GitHub: needs an attempt that passes T2-03 and candidate validation.
- Tests: new `tests/aether/test_e4_sandbox.py`. No existing test expectation changed.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.23 — EV-02 admission prefilter in the test lane; G4 seeded-control noise (G4-FLAKE)

- Owner instruction (quoted): "EV-02: когда набрано достаточно совпадений прогноза и гейта, предложить планировщику только цели, допущенные прогнозом".
- Cause: attempts 64-70 all chose `src/analysis-source.ts`; the shadow forecast said "not admitted" each time and T2-03 rejected each one for `admission_psi_or_robustness_gate`, while 6 targets were forecast admitted. Forecast and gate agreed on every observed attempt.
- EV-02: `forecast_admitted_pairs` (cached baselines and graph context) returns metric -> admitted targets. In the isolated test lane only, with the new `grounding.admission_prefilter: test_lane`, the planner prompt and metric enum list only admitted pairs; no admitted pair returns `proposal_only/no_forecast_admitted_target` without a model call; a chosen pair the forecast rejects returns `proposal_only/forecast_rejected_chosen_pair` before the sandbox. Missing or unknown setting, or production evolution, keeps shadow. The real T2-03 gate still runs on every candidate; nothing was loosened.
- G4-FLAKE: accelerated G3/G4 run `48789295549` failed `seeded_regression_detector_did_not_flag_regression` with no detail. Each seeded 20+20 sample is now the median of 3 back-to-back runs (thresholds, max_cv and sample counts unchanged); the error names the verdict (`:noisy`, `:stable`) or an evidence-write failure, and the RuntimeError prints arm n/median/cv.
- Test change disclosed: `test_experiment_records_the_forecast_without_using_it` became `..._and_only_the_test_lane_prefilter_acts`; it now allows exactly one return, guarded by `if prefilter is not None:`. New tests in `test_experiment.py`, `test_admission_forecast.py`, `test_controlled_measurement.py`.
- Not changed: `evolution_enabled=false`, allowlist, protected paths, Critic threshold, sandbox limits, remote checks, rollback, the 147 ceiling. Lab: same code as production; the 4.1 entry was removed here (full text in `archive/CHANGELOG_to_4.18.md`).

## 4.22 — ROADMAP and NEXT condensed again

- Owner instruction (quoted): "теперь ужимай ROADMAP и NEXT с правкой связанных тестов."
- `docs/ROADMAP.md` 88K to 49K: the version index keeps 4.x rows only (older releases are in the archive), Patches A-D and the 0.2 section shrink to a paragraph, backlog and debt rows are clipped to their id, title and status. `NEXT.md` 60K to 36K: Package 6 lines lost their repeated blocker text (the shared blocker is stated once), the per-attempt notes of attempts 1-52 and the 4.7-4.16 attempt sections became a short outcome log; open tasks, owner decisions, test-bound phrases and all task ids are kept. Frozen copies: `archive/docs/ROADMAP_pre_4.22.md` and `archive/NEXT_pre_4.22.md`.
- Tests: none had to change. Every ROADMAP and NEXT assertion (patch table A-Q, A-D checkbox rule, 0.2/0.3 markers, audit id rows, package headings, phrases and task ids) still passes as written, so no expectation was altered or weakened. Document size limits in `tests/aether/test_docs_budget.py` were lowered to the new sizes.
- Not changed: code, workflows, gates, thresholds, safety mechanisms, `evolution_enabled=false`.

## 4.21 — Evidence commit no longer rewrites memory.db after every attempt

- Owner decision (quoted): "делай вариант 1" (answer to: commit only the state JSON after every attempt and `memory.db` less often).
- Cause: `chore(aether): retain controlled test-evolution evidence` ran `git add -A aether/state aether/memory` after every attempt, so the ~4 MB binary `memory.db` was stored as a new Git object each time (26 such commits by attempt 68).
- Change (production workflow `aether_test_evolution.yml`): `aether/state` is still committed after every attempt, so the attempt counter, ceiling and history are unchanged. `aether/memory` is committed only on every 10th attempt or when the remote checks passed; otherwise its working-tree change is discarded before the rebase. `memory.db` is still uploaded as a 90-day artifact on every run. The lab has no such workflow; only its version and notes changed.
- Verification: new test `test_evidence_commit_keeps_state_every_attempt_but_the_database_only_sometimes`; the step logic was run locally on a scratch repository (attempt 69 staged only the state JSON, attempt 70 staged both). Not verified on GitHub until the next attempt runs.
- Not changed: gates, thresholds, allowlist, protected paths, sandbox limits, remote checks, rollback, `evolution_enabled=false`, the 147 ceiling.

## 4.20 — Maximum documentation condensation; originals in archive/

- Owner instruction (quoted): "все большие документы нужно максимально сжать для того чтобы ускорить разработку и чтобы ии ассистенты не тратили время на прочтение всего большого документа. если в документе много исторических данных которые сейчас не нужны Но удалять их нельзя, то создай в репозитории папку archive и положим туда оригиналы этих документов а в работе будем использовать их сжатые версии."
- New `archive/`: frozen originals of every condensed document (`archive/README.md` explains when to read them: almost never), the full changelog to 4.18 and the text removed in 4.19.
- Condensed (bytes before to after): `docs/AUDIT.md` 183K to 41K (recent audits, one-line finding register for all 128 F/G/R/H ids, titles of older audits); `docs/ROADMAP.md` 171K to 88K; `docs/CAPABILITIES.md` 73K to 33K; `docs/ARCHITECTURE.md` 68K to 32K; GROUND and TRACE specifications and roadmaps 200K to 100K; `NEXT.md` 85K to 60K. Each condensed section ends with a pointer to its archive original. Whole-repo documentation under `docs/` went from about 1.3 MB to about 0.5 MB.
- Test-bound content was kept: the six NEXT.md package headings and every phrase and task id the tests assert, the ROADMAP patch table A-Q, sections A-D with their checkbox rules, the 0.2 and 0.3 sections and the audit backlog id rows, the AUDIT finding ids and the F-18/F-24/F-29 status lines, the CAPABILITIES provider and Linux support facts. No test expectation was changed or weakened.
- One check was adjusted on purpose: `tests/check-structure.mjs` now skips `archive/` when it verifies Markdown links, because frozen originals keep their old relative links. Everything else it verifies is unchanged.
- Not changed: code, workflows, gates, thresholds, safety mechanisms, `evolution_enabled=false`.

## 4.19 — Documentation optimization for AI readers

- Owner instruction (quoted): "проведи аудит документации и подумай как её можно оптимизировать так чтобы она не разрасталась и чтобы устаревшие документы не вводили в заблуждение разработчиков. ... документы должны быть понятны исключительно искусственному интеллекту ... Прямо сейчас проанализируй и оптимизируй документацию."
- Audit result: 43 Markdown files, 1.3 MB. Largest: `docs/ROADMAP.md` 244 KB, `docs/AUDIT.md` 183 KB, `CHANGELOG.md` 135 KB. Duplicate status text in ROADMAP, README, NEXT and CHANGELOG; a "previous:" chain in the ROADMAP version row that grew with every release; dead research notes; stale status snapshots.
- Removed (history stays in git): `docs/research/*` except `skill-investigation.md` (7 files, philosophical and old assessment notes), `docs/AETHER_STATE_ASSESSMENT.md`, `docs/ROADMAP_STATUS_HISTORY.md`; CHANGELOG entries before 4.0; ROADMAP closed-patch working plans for N, O, P, Q (a short closure record with the facts the tests require remains); ROADMAP status paragraphs that restated NEXT.md; long cells of the status table now end in "Details: NEXT.md". `docs/PRODUCT_AND_ITERATION_PLAN.md` and `docs/ITERATION_READINESS.md` are now short pointers to `NEXT.md` and `AGENTS.md`.
- Added: `docs/INDEX.md` (one authoritative document per topic, five documentation rules) and `tests/aether/test_docs_budget.py` (size limit per document, every `docs/*.md` registered in the index, CHANGELOG 4.x only, one entry per version of at most 2500 characters). `AGENTS.md` section 1 points to the index.
- Not changed: no code, workflow, gate, threshold or safety mechanism. No test expectation was weakened; the NEXT.md invariants and the ROADMAP phrases read by tests are intact. `docs/AUDIT.md`, `docs/CAPABILITIES.md`, `docs/ARCHITECTURE.md` and `NEXT.md` were left as they are because capability tests and the package-queue tests read them; condensing them is a separate, riskier step.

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

## Older releases

Releases before 4.17 were removed from this file (before 4.0 in 4.19, 4.1-4.16 in 4.23-4.30; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18.md`.
