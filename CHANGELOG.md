## 4.74 — Lab: wider reference contract, five draft attempts

- Observed at 66 entries (worker `48999758770`): forms refused for `values.count`-style attributes, `next`, and a description over 120 characters.
- The reference expression may use `values.count`, `values.index`, `enumerate`, `zip` and `next` (side-effect free; the reference only defines expected results). A reference that raises on a fixture is a refusal. Up to 5 model calls per turn (was 3). Refusal texts name the rule ("description must be one line of 5-120 characters"). Baseline syntax, policy limits, verifier and one open PR are unchanged. Tests extended.

## 4.73 — Lab: annotation builtins join the drafted policy; task shapes in the prompt

- Observed at 60 entries (worker `48997997064`): the registry precheck now returned "baseline failed (ValueError: candidate references a name outside the lab's safe subset)" to the model. Cause: drafting let the baseline use `list`/`int` (annotations) without listing them, but the policy built from the form did not include them, so the lab's own validator refused the baseline. Two other forms used arithmetic and `<`.
- Drafting adds `list`/`int` to the policy names when the baseline uses them (all existing targets list them). The prompt names task shapes that fit the membership-only baseline syntax. New test `test_annotation_builtins_used_by_the_baseline_join_the_policy` (fails without the change).

## 4.72 — Lab: clearer reference contract for proposal forms

- Observed at 54 entries (worker `48996398593`): all three forms were refused on the reference expression ("reference uses In", "only dict.fromkeys", "the name range").
- The reference allowlist accepts `in` / `not in` comparisons and `range` (harmless on the small fixtures; the baseline syntax, the policy limits and the verifier are unchanged). The prompt now states that method calls such as `values.count` are not allowed and gives allowed and refused examples. New test `test_membership_and_range_are_allowed_in_a_reference`.

## 4.71 — Lab: the proposal turn tolerates a summary that lags by one entry

- Observed: workers `48994504826` and `48994724534` both read 47 entries (the ledger write of the previous experiment landed after the next worker read the summary), so the turn at 48 could be skipped.
- `propose.ready`: a turn is a multiple of `PROPOSE_EVERY` or the entry right after it. A double turn costs at most 3 model calls and is stopped at the PR stage by the one-open-proposal rule. Tests updated (37 is now a turn, 26, 38 and 8 are not).

## 4.70 — Lab: the drafting step runs the verifier's registry check before writing a proposal

- A1 observation: at 42 entries (worker `48992712047`) the third model form passed drafting (`running_maximum`), and the independent verifier (`lab-proposal.yml` run `48992926787`) refused it: "running_maximum: baseline failed (ValueError)" (a name outside the policy at run time) and the lab tests failed in the copy; no PR was opened. The refusal came too late to reach the model.
- `propose.precheck`: after the static checks, drafting runs `aether_lab.proposals registry-report` on a throw-away copy (no credentials, as the verifier does); its problems are a refusal that the retry loop of 4.69 returns to the model. The verifier is unchanged and still decides; `registry_report` now adds the exception message to "baseline failed". Test changed: the wrong-baseline test builds the proposal with `check=False` to show the verifier catches it, and asserts that drafting now refuses it too.

## 4.69 — Lab: a refused proposal form is sent back with the reason

- A1 observation: session `48988972753` (dispatch) ran 6 experiments; the drafting step reached its first proposal turn at 36 entries (worker `48989774545`), Gemini filled the form, and the validator refused it ("reference attributes: only dict.fromkeys"); no PR. Ledger now 39 entries.
- `aether_lab/propose.generate`: up to `DRAFT_ATTEMPTS` = 3 model calls per turn; after a refusal the same prompt is sent again with the validator's reason. The validator, the verifier, the turn rule and one open PR are unchanged. New test `test_a_refused_form_is_sent_back_with_the_reason_at_most_three_times`.

## 4.68 — Lab: proposal every 6 entries, worker budget 192

- Owner decisions 2026-12-12 (chat answers to the launch-plan questions): "Да, оба" (proposal turn every 6 ledger entries instead of 12; conductor worker budget 192 runs per 24 h, the existing hard bound, instead of 120) and "Ты, после верификатора" (the assistant may merge a `lab-proposal/*` pull request after the independent verifier and CI are green; workflows still never merge by code).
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

## 4.63 — Lab: the lab drafts proposals for new research targets (LAB-P5)

- `aether_lab/propose.py`: on every 12th ledger entry, when at least two thirds of the targets are saturated, one Gemini call fills a JSON form (id, reference expression, slow baseline, syntax policy, hints). The lab validates each field (reference expression on an AST allowlist, baseline inside the lab syntax subset, names listed, safe calls and methods), builds the registry entry from a fixed template and writes `proposal.json`. The model never writes files.
- Worker: a no-token step drafts after the experiment; after the upload a step dispatches `lab-proposal.yml`, which now allows one open proposal pull request at a time. `gemini.complete()` is the shared bounded model call (`propose_source` uses it; behaviour unchanged).
- Tests: `test_propose.py` (12, including model form → verifier, a wrong baseline caught by the verifier, workflow wiring). Not changed: gates, limits, isolation, `evolution_enabled=false`. Not verified on GitHub: the drafting step and the pull request (no saturated proposal turn has happened yet).

## 4.62 — Lab: unattended sessions and a status file for AI readers (LAB-P4)

- `.github/workflows/lab-conductor.yml` (trusted code from `main`, never runs candidates): every 3 hours it starts one bounded worker session (6 experiments, 3 h) when none is active. Pauses: repository variable `LAB_CONDUCTOR_DISABLED=true`, `"enabled": false`, a cancelled worker run (manual stop), 3 failed worker runs in a row. Budgets that even `force=true` cannot bypass: 48 worker runs per 24 h, 400 ledger entries. Limits are in `.github/lab-conductor.json`, bounded and validated in `aether_lab/conductor.py`; an invalid file keeps it off.
- It also refreshes after `Aether CI` on main and writes `status.json` (main SHA, CI per workflow, recent worker runs, ledger counts, the decision with its reason) to the branch `lab-status`, written only by this workflow.
- Tests: `test_conductor.py` (20: decisions, bounds, status, workflow rules). Not changed: gates, limits, isolation, `evolution_enabled=false`, production. Observed on GitHub: manual dispatch `48958948354` succeeded and wrote `status.json`; it skipped (24 h budget: 100 worker runs). A forced dispatch after 4.65 started the first session `48981056455` (6 of 6 experiments ok).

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


Releases before 4.41 were removed from this file (before 4.0 in 4.19, 4.1-4.40 in 4.23-4.67; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18_arch.md`.
