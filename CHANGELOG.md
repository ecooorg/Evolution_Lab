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

## 4.16 — Record attempt 63 and the execution-ledger status (documentation only)

- Owner rule (quoted): "в дальнейшем при каждом изменении документации или продуктового кода поднимай версию на одну десятую".
- `NEXT.md`: attempt 63 (`48772436834`) recorded; Execution-order statuses updated from observed evidence (A1, A2, A4, C1, C2 done; A3 in progress; B1 in progress; C3 pending verification). No code, gate or safeguard changed.

## 4.15 — Shadow admission forecast for evolution targets (EV-01)

- Owner instruction (quoted): "Новые алгоритмы приветствуются, если они улучшают качество генерации кандидатов, отбор или измерение доказательств." (relayed in this conversation; shadow by default).
- Attempt 62 (`48771521395`, base `d36058b`): with the 4.14.0 fixture fix the sandbox baseline passed all five steps (54.2 s). The candidate (target chosen by the planner) was then rejected by the T2-03 admission gate: two evidence items, PSI 0.166, confidence 0.956, robustness 0.834 < 0.90; the most influential item `ev_a4b6782fabb0b03bb96ad579` moved the nominal confidence by 0.166 …

## 4.14 — Capability suite fixtures fit the sandbox descriptor limit

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- Attempt 61 (`48770338798`, base `23c8818`): the compact result line from 4.13.0 worked and showed the real baseline failure: the capability suite failed 4 of 192 checks inside the sandbox (`Source — scan is capped at 5000 files…`, `Source — files above the size cap…(AUDIT F-09)`, `Docs — ARCHITECTURE.md…(AUDIT F-15)`, `Docs — every finding and recommendation ID of docs/AUDIT.md…`). Reproduced locally with `ulimit -n 1024` (the sandbox limit): two fixtures created 5100 files with one …

## 4.13 — Sandbox result line fits the output caps

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- Attempt 60 (`48769122582`, base `da9b7ef`) was refused at `baseline_validation` with `steps: {}` although Node tests (233) and Python tests (563) passed. Cause: the in-container script printed one result line containing a 500-character stdout and stderr tail for every step; with the fifth step from 4.12.0 that line (about 9.7 KB in a reproduction) exceeded what is kept (the sandbox output limiter keeps the first 8 KiB, `_run` keeps the last 2500 characters), so the `AETHER_VALIDATION_RESULT=` marker …

## 4.12 — Capability suite inside the evolution sandbox

- Owner instruction (quoted): "делай, проверяй, и вноси правки и новые алгоритмы если считаешь это полезным для проекта."
- Attempt 59 (`48767457755`) was the first full isolated cycle since 54: admission, independent Critic, sandbox baseline and candidate validation passed; the candidate `8e69db9` (one file, `src/benchmark-engine.ts`) was published only to `aether-test-evolution/aa2a1c15…`; remote Aether CI `48767778751`, Structure `48767785156` and Supply chain `48767789246` passed and Capabilities `48767782003` failed; the test ref was deleted and cleanup verified; main untouched. Full …

## 4.11 — Node 24 action pins (WF-02) and diagnosable T2-03 rejections

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- WF-02: runs warned that `actions/setup-python@a26af69…` and `actions/upload-artifact@ea165f8…` target Node 20 (e.g. attempt run `48765468788`). After reviewing the pinned commits (their `action.yml` declares `node20`; the new ones declare `node24`, and every input the workflows use still exists), they are replaced by `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0) and `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9` (v7.0.2, already used by …

## 4.10 — E4 evidence producer in shadow mode (CG-09) and a sandbox-safe WF-01 route test

- Owner instruction (quoted): "делай, проверяй, и вноси правки и новые алгоритмы если считаешь это полезным для проекта."
- New `aether/core/e4_producer.py`: counterbalanced interleaved baseline/candidate/same-code-control schedule, a runner that records every observation (exceptions become failed observations), and a deterministic summary that produces exactly the `measurements` keys `evaluate_publication_gate` reads plus up to three E4 items (`interleaved_paired_effect`, `exact_sign_test`, `same_code_control`). Statistics: median paired relative effect, …

## 4.9 — Correct the WF-01 trigger routing and the sandbox completeness check

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта."
- 4.8.0 did not work: GitHub `paths-ignore` skips a push only when *every* changed file matches, so the 4.8.0 push (`369aa93`, which also changed docs and version files) still started controlled test evolution directly (`48763899951`, attempt 55) and the shared lock again cancelled measurement (`48763899702`). The `workflow_run` route then started a second attempt (`48763989905`).
- Fix (production workflow only; the lab has no `aether_test_evolution.yml`): the workflow-level …

## 4.8 — Stop the shared cognitive lock from cancelling controlled attempts (WF-01) and keep phase timings on failure (CG-11)

- Owner authorization (quoted): "исправляй всё что считаешь полезным в интересах проекта. подтверждаю разрешение на любые твои действия которые не навредят проекту."
- WF-01 diagnosis: `Aether measurement`, `Aether sleep`, `Aether pulse` and `Aether controlled test evolution` share the concurrency group `aether-cognitive-lock` with `cancel-in-progress: false`. GitHub keeps only one pending run per group, so when a push touching the Aether sleep paths queued three of them at once, one pending run was cancelled before any …

## 4.7 — Fixes from controlled attempt 54

- Owner instruction (quoted): "сделай всё что ты предлагаешь чтобы устранить блокировки и двигаться дальше к настоящей эволюции." and "исправляй всё что считаешь полезным в интересах проекта."
- Attempt 54 (run 48759780662) was the first candidate to pass admission, the independent Critic and sandbox validation and to be published to a disposable test ref. Remote Aether CI and Capabilities failed only on the recursive format gate; the ledger update then crashed on the `evolution_ledger.status` CHECK constraint.
- Fixed: test-lane statuses are mapped to allowed ledger statuses (original status kept in …

## 4.6 — Two-stage T2-03 gate, phase timings and rewritten NEXT.md

- Owner instruction (quoted): "Гейт по таблице: допуск PSI 0,30, публикация PSI 0,15 с E4"; "полностью переделай файл NEXT.md"; "сделай всё что ты предлагаешь чтобы устранить блокировки и двигаться дальше к настоящей эволюции."
- T2-03 now has an admission stage before execution (PSI ≤ 0.30, robustness ≥ 0.90, confidence > 0.5, preregistered metric; also used by the independent Critic) and a new post-execution publication gate (`aether/core/publication_gate.py`: E4 evidence, PSI ≤ 0.15, robustness ≥ 0.95, green tests, unchanged correctness metrics, ≥ 7 interleaved runs, effect …

## 4.5 — Record the T2-03 gate finding (documentation only)

- Controlled attempts 50–52 on 4.2.0–4.4.0 passed generation, early application, baseline and preview-commit preparation and were rejected by the T2-03 gate (`stake_or_leave_one_out_gate`). Details and the owner decision are in the NEXT.md section "T2-03 gate reachability". No gate, threshold or safeguard was changed.
- Owner authorization in this conversation (quoted): "я разрешаю тебе делать новые попытки и расходовать лимиты если это в интересах развития проекта". Not CI-verified at the time of writing.

## 4.4 — Lab-aware test skips for production-only workflow assertions

- Add `tests/aether/repo_role.py`: `IS_LAB` is true only when `lab-session-worker.yml` exists and `aether_test_evolution.yml` is absent. Twenty tests that assert the exact text of production-only workflows (15 in `test_workflow_safety.py`, 4 in `test_chat_api_contract.py`, 1 in `test_accelerated_acceptance.py`) carry `@production_workflow_only` and are skipped with an explicit reason only in the lab. In production the condition is false, so all of them still run; `test_repo_role.py` guards this.
- No workflow, threshold, allowlist, protected path or `evolution_enabled` …

## Older releases

Releases before 4.4 were removed from this file (before 4.0 in 4.19, 4.1 in 4.23, 4.2 in 4.24; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18.md`.
