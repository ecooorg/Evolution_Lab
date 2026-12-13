## 4.92 — Hourly health check with e-mail alert

- Owner request 2026-12-13. `health-check.yml` and `scripts/health_check.py` (the same engine as in Evolution_Lab, Aether_Reverse and Cognitive_Lab; rules in `.github/health-check.json`) confirm every hour that the tools work and write every value to the job summary: no red workflow on `main`, the experiment loop has recent successful runs, data branches are fresh (the log archive is started when stale), the other repositories' checks ran. The conductor starts the check when the last run is older than 50 minutes, because the cron rarely fires. A problem opens one issue labelled `health` that mentions the owner, so GitHub sends an e-mail; it repeats at most every 12 hours and closes itself on recovery. Tests: `tests/aether/test_health_check.py`. Unchanged: acceptance rules, limits, `evolution_enabled=false`, D-6.

## 4.91 — Documentation size limits are kept by a script

- Owner request 2026-12-13. The size limits of CHANGELOG.md and docs/ROADMAP.md stay (documents stay readable in one pass), but moving old text by hand after every version bump is replaced by `python scripts/archive_overflow.py`: the oldest CHANGELOG entries go unchanged to a new `archive/CHANGELOG_<old>_to_<new>_arch.md`, the oldest ROADMAP rows are appended to `archive/ROADMAP_STATUS_HISTORY_arch.md`, the newest 5 of each stay and about 1500 bytes of headroom are left. Nothing is deleted. The budget test names the script when a limit is exceeded. Tested in `tests/aether/test_archive_overflow.py`.

## 4.90 — Ledger recovery without gaps; documentation corrected

- Audit findings (2026-12-13). `lab-ledger.yml` read only the first page of 100 worker runs and recorded at most 25 per pass, and a failed download of an artifact was written to `skipped.txt` as if the artifact were absent. Now the run list is read with `--paginate` over a 7-day window; the artifact list of each run is read first (three tries with a pause), an absent or expired artifact is `no-artifact`, while a failed read or download is a temporary error: it is counted in `retries.json` on the ledger branch, retried by the next pass, and after 12 passes written as `retry-exhausted`. A recorded run clears its counter. `LIMIT` is 40 per pass and the number left over is printed; the ledger entries plus `skipped.txt` and `retries.json` are the whole state, so any interrupted pass is continued by the next one. Job timeout 20 minutes. Tested in `tests/aether_lab/test_reconcile.py`.
- Documentation: `aether_lab/README.md` described a planner bounded to `unique_sorted` and three targets; it now describes the nine-target registry and the scoring terms. `docs/INDEX.md` said 4.18.0; `test_review_versions_match_package_version` keeps `AGENTS.md` and `docs/INDEX.md` equal to `package.json`. README explains that the lab's 4.xx line and the research package 0.1.0 are separate from the production release number. Unchanged: acceptance rule, limits, isolation, `evolution_enabled=false`, D-6.

## 4.89 — The ledger no longer loses runs to concurrency

- Audit finding P1 (owner): runs 49076886702, 49076881475 and 49076871262 of `Aether Lab Ledger` were cancelled. Cause: GitHub keeps one pending run per concurrency group, so a burst of dispatches cancels the queued ones even with `cancel-in-progress: false` (here my own six manual re-dispatches within 12 seconds; the normal chain dispatches one run per ~2.5 minutes, but any overlap would lose one). The experiments themselves were not lost (artifacts are kept 90 days) and were re-recorded.
- Fix: a lost dispatch must not matter. `lab-ledger.yml` now records the run it was given AND every earlier completed worker run on main that has no entry, oldest first (`aether_lab/reconcile.py`, at most 25 per pass, 72-hour window), downloading each artifact as data with `gh run download`; `skipped.txt` on the ledger branch lists runs without artifact or refused by validation so they are not retried. The commit step runs even when a run was refused, so valid entries are kept. Tests `tests/aether_lab/test_reconcile.py`.

## 4.88 — Lab ledger fixed (regression of 4.87)

- 4.87 replaced `${{ inputs.run_id }}` by `$RUN_ID` in the commit step of `lab-ledger.yml`, but that step had no `env: RUN_ID`, so every `Aether Lab Ledger` run from 06:15 to 06:25 UTC failed with "unbound variable" and recorded nothing (five experiments). Found from the owner's question. The step now defines `RUN_ID`; test `test_every_step_that_reads_a_shell_variable_defines_it` pins it. The five missed experiments are recorded again from their stored artifacts.
- Cause of my miss: the workflow was not executed before the push; the unit tests read the file only for text.

## 4.87 — Workflow hygiene found by the audit

- Owner request 2026-12-13: fix what the audit found. `lab-ledger.yml` no longer interpolates `inputs.run_id` into the commit command (it uses the validated `RUN_ID` variable); dispatch-only workflows (`aether_api_deploy`, `aether_dispatch_probe`, `aether_gemini_smoke`, `aether_remote_dispatch_test`, `aether_rollback`, `aether_rollback_guard_test`) get a `concurrency` group without cancelling; `aether_pages.yml` gets a 10-minute timeout. Push-triggered workflows are not given concurrency groups, because a pending run would be dropped and an exact-SHA verification lost.
- Unchanged: lab logic, limits, acceptance rule. Nothing deleted or shortened (owner 2026-12-13).

## 4.86 — Lab watchdog: the 48-hour trial recovers by itself

- Owner request 2026-12-13: make the 48-hour trial continue without failures. Two stops had needed a manual restart: three failed worker runs in a row (a test of mine, 4.83) left the conductor skipping until `force=true`, and GitHub runs the conductor's cron late or not at all. New `lab-watchdog.yml` (dispatch-only, trusted `main` code, `contents: read`, one at a time) waits 20 minutes, asks the conductor to decide with `recover=true`, then arms its own next run; the conductor also arms one whenever none is waiting. After a failure streak `recover` allows ONE probe session per 20-minute cooldown (`RECOVER_STREAK_CAP` 12, then it gives up and waits for `force=true`); a manual stop, `LAB_CONDUCTOR_DISABLED`, `enabled:false` and the budgets are never overridden, and the watchdog stops re-arming in those cases.
- Limits raised (owner: any limit that helps the project): `max_worker_runs_per_24h` 300→700 (bound 1000; the lab runs about 24 experiments an hour, so 300 would have paused session starts after about 12 hours), `max_ledger_entries` 1500→2000 (about 1400 entries are expected after 48 hours).
- Unchanged: acceptance rule, AST policy, isolation, targets, proposals. Tests in `tests/aether_lab/test_conductor.py` (recovery, cap, manual stop, budgets, rearm rules, watchdog workflow).

## 4.85 — Lab: archive of stepping stones and proposer meta-evolution

- Owner request 2026-12-13, quoted: "добавляй оба этих механизма". `aether_lab/archive.py` (MAP-Elites): every correct candidate is kept with an AST niche; parents and up to two inspirations come from the elites. `aether_lab/strategy.py`: the proposer strategy (style, parent mode, inspirations) is selected by Thompson sampling on accepted per attempt, with one-gene mutation; `legacy` (the old prompt) stays as the control. Wired into `research.decide`, `ledger.build_entry` and `summary.json` (`archive`, `strategies`).
- Test change disclosed: a correct rejected candidate now keeps its source (`test_a_correct_rejected_run_keeps_its_source_for_the_archive` replaces the old no-file test); the knowledge-reuse test pins `legacy`. New `tests/aether_lab/test_archive_strategy.py`.
- Unchanged: acceptance rule, AST policy, isolation, budgets, targets, proposals. The running unattended trial continues on this code from the next experiment; `legacy` is its in-population control. Details: `aether_lab/README.md`, NEXT.md LAB-ARCH/LAB-META.

## 4.84 — Archiver test moved to tests/aether

- 4.83 put `test_archive_workflow_logs.py` in `tests/aether_lab/`, which runs under `unittest` without pytest: Lab Regression Tests run 49050749562 and Aether Evolution Lab 49050749656 failed on `b3ae3d8`, and proposal verification in a clean copy would have failed too. The test now lives in `tests/aether/` (pytest, Aether CI). No behaviour change.

## 4.83 — Workflow logs kept without a time limit (branch workflow-logs)

- Owner request 2026-12-13, quoted: "нам необходимо хранить логи в репозитории без ограничения срока. необходимо создать в каждом репо папку и в ней вложенные папки по каждому workflows". New `archive_workflow_logs.yml` (hourly, manual; `contents: write`, `actions: read`) runs `.github/scripts/archive_workflow_logs.py` from `main`: each completed run attempt's full log goes to branch `workflow-logs` as `workflow-logs/<workflow>/<YYYY-MM-DD>/<run_id>-a<attempt>-<conclusion>.log.gz`, with a daily index and a cursor. A separate branch keeps `main` small and triggers nothing. First pass backfills 90 days; at most 200 downloads per pass. Same mechanism in Aether_Reverse and Cognitive_Lab. Tests `tests/aether/test_archive_workflow_logs.py`; `docs/GITHUB.md` section added.

## 4.82 — Lab: proposal workflow no longer fails when docs/proposals is absent

- `Aether Lab Proposal` failed on every accepted proposal since 21:52 UTC 2026-12-12 (runs on `f136073` and `0847d2f`, last 49042496183): `git add -A -- aether_lab tests/aether_lab docs/proposals` exits 128 with "pathspec 'docs/proposals' did not match any files" because the directory does not exist on main, so no `lab-proposal/*` branch or pull request was created. The step now runs `mkdir -p docs/proposals` first; staged paths and verification rules are unchanged. Test `test_staging_survives_an_absent_proposals_directory`.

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

