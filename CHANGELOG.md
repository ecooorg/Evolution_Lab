## 4.81 — Lab: every proposal states its hypothesis; VGG counts manual runs

- Owner approval 2026-12-12 (specification "Evolutionary Autonomous Improvement", sections 3.2 and 6; audit 6 block D). A target proposal must carry `hypothesis` {claim, control, metric, falsified_if, stop_if}; the verifier refuses one without it, and the pull request body shows it. `propose.hypothesis()` fills it from the acceptance rule (speed ratio >= 1.10 on every set, digest equal) and the research stagnation limit. Verification rules otherwise unchanged.
- `python -m aether_lab.vgg --runs-json <saved /actions/runs pages>` adds `interventions`: runs started by a person per UTC day and per workflow. Measurement only, never a gate. Tests added.

## 4.80 — Lab: the chain survives a session stop; clearer syntax contract; futility penalty

- Found while triaging the owner's list (2026-12-12): the unattended chain had stopped at 17:27. Session `49003281668` ended after two experiments with `repeated_same_failure` (two candidates for the new targets refused by policy), 4.75 handed back to the conductor only on `max_experiments_reached`, and the 30-minute cron never fired. Now every stop that does not need the owner (`notify_owner` false) hands back to the conductor; its budget, failure streak and manual-stop rules still decide. Test updated.
- `duplicates_sorted` and `first_repeat` had one experiment each, both refused as "syntax outside the lab's safe subset". The refusal now names the node types, and each target's contract prompt lists the allowed syntax (only `not in`; if/else; no `in`, `==`, `<`, and/or, arithmetic, comprehensions).
- `count_distinct`: 2 accepted, then about 20 rejections, all "dense_duplicates: median ratio 1.00 below 1.10" (with few distinct values the list baseline is already fast, so that input set has no headroom). Research adds `futility_penalty` -0.8 once a target with accepts has 6 or more entries since its last accept; it is still tried, less often. The acceptance rule (every input set above 1.10) is unchanged; whether a set without headroom should count is an owner question in the launch plan. Test `test_a_target_that_keeps_failing_after_early_accepts_is_deprioritised`.

## 4.79 — Lab: conductor cron every 30 minutes

- Owner decision 2026-12-12 (48-hour data plan, "делай всё что ты предложил"): `lab-conductor.yml` cron `23 */3 * * *` → `7,37 * * * *`, so a chain stopped by a limit or an error is picked up within minutes instead of hours (the 3-hour cron rarely fired). The conductor starts nothing while a session is active; all limits unchanged. Test updated.

## 4.78 — Lab: ledger entry ceiling 1500

- Owner command 2026-12-12, quoted: "Подними потолок леджера до 1500". Conductor `max_ledger_entries` 400 → 1500 (configuration and default; hard bound stays 2000). The ledger-budget test now uses the configured ceiling instead of a literal 400 (assertions unchanged). Reason: at up to 300 worker runs per day, 400 entries would stop the lab before the 48-hour A4 window ends. Unchanged: gates, isolation, `evolution_enabled=false`.

## 4.77 — Lab: daily worker budget 300

- Owner command 2026-12-12, quoted: "подними дневной лимит до 300". Conductor `max_worker_runs_per_24h` 192 → 300 (configuration, default and hard bound; the bad-configuration test now refuses 301). Unchanged: 400 ledger entries, failure streak 3, one active session, gates, isolation, `evolution_enabled=false`.

## 4.76 — Docs budget fix

- 4.75 left `docs/ROADMAP.md` 71 bytes over its 53000-byte budget (`test_docs_budget.py`). Version-index rows 4.7-4.21 are merged into one row. Documentation only.

## 4.75 — Unattended conductor chain, five new targets, VGG v0, analysis on request

- Owner decisions 2026-12-12 (audit 5 follow-up, answer "Да. внеси 1-5"). Owner rule, quoted: "Испытания должны проходить автономно, а ты должен анализировать результаты только после моего запроса." `AGENTS.md` 14.5: assistants record run ids and end their pass; no polling, analysis only on request; one look at the required checks after their own push.
- `lab-session-worker.yml`: a session that ends normally (`max_experiments_reached`, or the session deadline passed) dispatches `lab-conductor.yml` with `force=false`; the conductor's budget (192 runs/24 h), failure streak and manual-stop rules decide. Reason: today no session started from the 3-hour cron; every one was dispatched by hand. Test `test_a_normally_ended_session_hands_back_to_the_conductor_without_force`.
- A3: five targets written by the assistant, all membership-family with quadratic baselines and an independent reference: `duplicates_sorted`, `first_repeat`, `singles_sorted`, `count_repeated`, `repeated_in_order` (registry 3 → 8; the registry report has no problems). Test `test_targets_membership.py` (baseline = reference on visible and hidden inputs, policies, a set-based candidate is expressible). With 8 targets, proposals wait until two thirds are saturated.
- `aether_lab/vgg.py`: Verified Generalization Growth v0, read-only over `lab-ledger` (at 75 entries: 3 of 3 targets solved, accepted rate 0.65 then 0.53, 777 tokens per accepted entry). Test `test_vgg.py`.
- CHANGELOG entries 4.41-4.45 removed (size budget; git history keeps them). Not changed: gates, verifier, isolation, one open proposal PR, `evolution_enabled=false`.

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

Releases before 4.52 were removed from this file (before 4.0 in 4.19, 4.1-4.40 in 4.23-4.67, 4.41-4.51 in 4.75-4.80; this lab has no 4.3 entry). Use `git log -- CHANGELOG.md` to read them. Do not re-add them.

Full text of every release up to 4.18, including those before 4.0, is in `archive/CHANGELOG_to_4.18_arch.md`.
