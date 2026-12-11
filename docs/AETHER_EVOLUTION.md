# Aether evolution protocol

Production repository: [`ecooorg/Aether_Reverse`](https://github.com/ecooorg/Aether_Reverse). Isolated research and model-backed experiment repository: [`ecooorg/Evolution_Lab`](https://github.com/ecooorg/Evolution_Lab). The lab is not a production deployment path and cannot authorize production source mutation. The controlled test-evolution ceiling is 147 cumulative attempts, with per-pulse ceilings of 98 API calls and 84,000 tokens. Production evolution remains disabled; trials use disposable refs and the existing safety gates.

## Current release safety posture

Autonomous source mutation remains disabled (`evolution_enabled: false`). Proposal-only hypothesis generation is available, but the commit path is not approved for production activation.

The isolated Docker sandbox and exact-SHA dispatch/wait gates have passed live GitHub Actions acceptance. The actual rollback workflow has also been dispatched and verified to reject a non-evolution commit without changing main; the revert script passes local bare-remote integration tests, including concurrent updates and conflicts. A successful GitHub remote revert after a deliberately failed evolution check and a real model-generated candidate trial remain outstanding. Therefore production source mutation remains disabled.

## Motivation is not evolution authorization

The approved R&A 3.0 design is specified in [AETHER_MOTIVATION.md](AETHER_MOTIVATION.md). Aether may eventually generate and rank long-term Research Goals from evidence gaps, information value, prediction error and expected growth. Those goals are proposals; any bounded read-only research action requires its own policy and budget.

**No motivation score, Research Goal, reflection, model output or perceived need can authorize source mutation.** The motivation subsystem cannot change `evolution_enabled`, protected paths, allowlists, Critic thresholds, autonomy levels, ELG criteria, rollback policy or resource budgets. Source evolution remains a separate TRACE process, with every launch gate and fresh explicit owner authorization required. This documentation decision does not change the current disabled posture.

## Required gates before enabling evolution

- Candidate is limited to one allowlisted source file.
- ConsciousHypothesis includes target, intervention, expected effect and risks.
- Critic score is at least 0.70.
- Baseline and candidate tests run in a detached worktree, with all candidate commands executed in the networkless Docker sandbox.
- `npm ci --ignore-scripts`, `npm run build`, `npm test` and relevant capability gates pass.
- No protected path or workflow is modified.
- Remote rollback is verified before enabling commits; both local bare-remote tests and a disposable GitHub failure drill must pass.


## Proposal-only experiment command

The owner may issue /experiment followed by a goal. When Gemini is configured, Aether asks the deep model for one low-dimensional ConsciousHypothesis (target, intervention, expected effect and risks), then runs the Critic's explicit path allowlist and historical-risk simulation. The result is proposal-only even when the Critic approves it. No file is edited or committed.

This provides the hypothesis and review stage; R-21 remains open until a real model-generated candidate trial, exact-SHA remote checks and a verified GitHub rollback drill pass.


## Isolated evolution pipeline (implemented, disabled)

When evolution_enabled is deliberately enabled, Aether can request a one-file unified diff for the Critic-approved allowlisted target. The response ingester normalizes the documented JSON patch field and Gemini content-part wrapper, raw/fenced unified diffs and target-bound hunk-only diffs. It rejects malformed hunk counts, ambiguous wrappers, file creation/deletion, rename, binary/mode changes, path traversal, multiple files and paths that do not resolve to the prevalidated target. The patch file is placed inside the detached Git worktree (the sandbox-visible mount), checked before application, and removed afterward; failed application restores the authorized target. T2-03 also rejects duplicate, malformed, oversized or unregistered evidence IDs.

Baseline and candidate both run npm build, npm test and the Aether/reverse pytest suite inside the disposable Docker sandbox. The source is mounted read-only, copied into a bounded writable tmpfs, and executed with no network, no host secrets or Git metadata, 2 GiB memory, 2 CPUs, 128 processes, a hard timeout and bounded output. Candidate validation runtime is compared with baseline.

A successful candidate is committed as a direct child of the inspected main SHA and pushed to main only if origin/main has not moved; no branch or PR is created. After the push, Aether explicitly dispatches Aether CI, Capabilities, Structure and Supply chain and waits for runs matching the exact commit SHA. Missing, failed or timed-out checks trigger a narrowly scoped manual rollback request; workflow_run also observes failed required workflows. Aether reports a candidate as applied only after remote checks succeed, as rolled back only after the revert is observed, and otherwise as applied_unverified.

The feature remains disabled in aether/config/settings.yaml. It has not been exercised with evolution_enabled=true or a real model-generated candidate. Branch protection or missing write permissions cause publication/rollback to fail closed; an ambiguous push is never mislabeled as a local rollback.


## Git safety test coverage

Aether tests construct temporary local bare remotes and verify direct fast-forward publication, stale-main rejection, rollback to the baseline tree, preservation of unrelated concurrent updates, refusal of conflicting concurrent updates, and refusal to revert non-evolution commits. Dispatch logic is tested with a fake GitHub CLI for all-four-workflow success, failed-check handling and non-evolution rollback refusal. Aether CI builds and exercises the actual Docker sandbox, including read-only input, no network, no secrets, output cap and hard timeout. A separate live token probe dispatches a child workflow and observes its exact SHA. A full exact-SHA dispatch acceptance run and a disposable-GitHub failed-check/revert drill remain outstanding; R-21 is not closed.


## Readiness audit — 2026-12-07

The commit boundary now independently enforces a numeric Critic approval score of at least `security.critic_min_score` (default 0.70), even if a caller passes `approved: true`. Missing, malformed, out-of-range or below-threshold scores fail closed. The hypothesis must also contain a non-empty target, intervention and expected effect. Regression tests cover the below-threshold and missing-score cases. Candidate diffs are capped at 100 KB and symlink targets are rejected. If bookkeeping fails after a successful remote push, the result is now reported as `applied_unlogged` with the published commit SHA—not falsely labelled `rolled_back`; this status still requires manual inspection because it does not perform a remote rollback.

### Release blockers (do not enable autonomous source mutation)

1. **Execution isolation — verified in CI.** Aether CI builds the Node 22 / Python 3.12 image and passes the actual sandbox smoke test: no network or secrets, read-only source mount, writable bounded tmpfs, resource limits, output cap and hard timeout. The sandbox gate is closed for the tested runner environment.
2. **Remote CI dispatch — verified end-to-end.** The dedicated non-mutating acceptance workflow dispatched Aether CI, Capabilities, Structure and Supply chain using the real GitHub token, observed all four runs with the exact main SHA and received four successful conclusions. Missing, failed or timed-out runs remain fail-closed.
3. **Rollback mechanics — local remote integration verified; GitHub failure drill pending.** The exact rollback script used by the Actions workflow passes tests against disposable bare remotes, including tree restoration, unrelated concurrent updates, conflicting updates and rejection of non-evolution commits. It retries main movement and never force-pushes. A deliberately failed GitHub Actions check followed by the real remote revert workflow has not yet been run in a disposable GitHub repository.
4. **No end-to-end candidate trial has passed.** There is no recorded trial using a real model-generated patch, complete baseline/candidate validation, production-equivalent isolation, remote checks and verified remote rollback.

### Required acceptance gates

- Obtain a passing Aether CI Docker image build and sandbox smoke test, including active read-only mount, no-network, no-secret, resource-limit and timeout checks.
- Keep candidate execution in the disposable, credential-free sandbox; do not expose GitHub/Gemini secrets or checkout credentials.
- Verify patch path, file identity, diff size, syntax and policy before execution; re-check the exact candidate commit and diff immediately before publication.
- Require independent baseline and candidate test results, capability checks and measured regression limits; preserve machine-readable logs and provenance.
- Publish only through an identity proven to dispatch and observe every required remote workflow; wait for the exact candidate SHA and fail closed on missing, skipped or timed-out checks.
- Demonstrate the GitHub workflow_run/manual-dispatch rollback path in a disposable GitHub repository, including a deliberately failing required check and concurrent main update; verify the resulting main tree and commit ancestry.
- Keep `evolution_enabled: false` until all gates above have passing evidence and an owner-approved trial record.

**Current decision: NOT READY for autonomous source mutation.** Proposal-only hypothesis generation and ordinary Aether operation remain available. The 2.0.44 CI results validate the existing repository baseline; they do not satisfy the evolution-specific acceptance gates above.


## Controlled-readiness implementation — 2026-12-07

### Gate 1 — disposable execution sandbox

Candidate validation no longer executes directly on the Aether runner. The trusted workflow builds `aether-evolution-sandbox:node22-python312` from a deliberately minimal Docker build context containing only the lockfile, package manifest, Python requirements and sandbox Dockerfile. The image uses Node 22 and Python 3.12.

Each baseline/candidate command runs in a fresh container with:
- `--pull=never`: execution cannot fetch an unreviewed image;
- `--network=none`, no inherited host environment or API credentials;
- read-only source bind mount at `/input`;
- a 1 GiB bounded writable `/workspace` tmpfs and 512 MiB `/tmp`;
- read-only container root, all Linux capabilities dropped, no-new-privileges;
- 2 GiB memory, 2 CPUs, 128 processes, bounded file descriptors and command timeout;
- no checkout `.git` metadata, Docker socket, host home or credential mounts.

The candidate is copied from the read-only input into the disposable tmpfs before commands execute. Docker absence or image absence fails closed. Aether CI builds the image and runs a sandbox smoke test for runtime versions, no-network behavior, no-secret environment, read-only input and bounded writable workspace. This tests the actual container invocation, not merely its command construction.

### Gate 2 — explicit remote CI dispatch and wait

After a candidate commit is pushed, Aether explicitly dispatches `aether_ci.yml`, `capabilities.yml`, `structure.yml` and `supply-chain.yml` against `main` using the workflow token. Capabilities and Structure are dispatched for Ubuntu only; the remaining workflows use their normal workflow-dispatch settings. Aether waits for runs whose head SHA exactly matches the published candidate. Missing runs, failed runs and timeouts are failures, not implicit passes.

The pulse/sleep workflow tokens now request `actions: write` in addition to contents write. The rollback workflow also accepts a narrowly scoped manual dispatch carrying the exact candidate SHA. If dispatch or any remote gate fails, Aether requests rollback and waits for a successful rollback run plus the corresponding revert commit in main history. A candidate is reported as `applied_verified` only after every remote gate succeeds; otherwise it is reported as `rolled_back` only when the remote revert is independently observed, and as `applied_unverified` when recovery cannot be proven.

### Gate 3 — remote rollback mechanics and tests

The reusable `scripts/aether-rollback-evolution.sh` script is used by the GitHub Actions rollback workflow. It verifies the full commit SHA, `evo(reverse):` subject, single parent, exactly one changed file and the source allowlist. It uses a normal revert commit (never a force push), retries if main advances, and refuses conflicts or branch-rule rejections.

Aether tests run this exact script against a disposable local bare Git remote: they publish a synthetic evolution commit, invoke rollback, verify that the remote tree returns to the baseline tree and check the revert marker in remote history. A negative test confirms that ordinary commits are refused. Additional tests exercise remote-check dispatch outcomes with a fake GitHub CLI, including the failed-check-to-rollback path. These are deterministic integration/unit tests; they do not claim that a real production main-branch rollback has been triggered.

### Remaining acceptance gap

The production setting remains `evolution_enabled: false`. Before enabling it, the new Aether CI run must pass the actual Docker build/sandbox smoke test and all regression tests. The workflow-token dispatch protocol must then be observed in a real GitHub run with the exact candidate SHA. A deliberately failing candidate must be exercised only in a disposable GitHub repository or an isolated test branch with an independently verified revert; it must not be injected into production `main`. No such real GitHub failure/rollback drill is claimed yet.


### 2.0.45 implementation status

The sandbox, workflow dispatch/wait protocol, rollback workflow/script and their regression tests have now been implemented. Aether CI additionally builds and executes the real sandbox and proves the GitHub token can start and observe a child workflow. The rollback script itself is exercised against a temporary bare remote. These checks are pending the current 2.0.45 Actions run; a production-equivalent GitHub failure drill remains deliberately outstanding. The production evolution flag remains false.


## 2.0.45 verification record

On commit `1a3acd8748eabea4c348378dbbde85ebb2aaa4f5`:
- Aether CI **47871161040** — success; sandbox image build and smoke test passed; **60 Aether/Reverse tests passed**; real workflow token dispatched and observed a child run.
- Capabilities **47871161008** — success (Linux push job; package/full cross-platform matrix is not implied).
- Structure **47871160977** — success.
- Supply chain **47871160911** — success.
- Workflow dispatch child probe **47871433766** — success.

The exact four-workflow dispatch acceptance passed on commit `8cb0bb7ee192d02dfb825f7a5d6a626ac5efd3d9`: Aether CI run 47872128813, Capabilities 47872135169, Structure 47872141040 and Supply chain 47872146525 all completed successfully. A production-equivalent deliberately failed check followed by the GitHub remote-revert workflow, and a model-generated candidate trial, remain unproven. Production `evolution_enabled` remains false. The real GitHub rollback workflow guard was also exercised on non-evolution commit `681846053c35d2b0b01dc536bf16226c89ead516`: Aether CI 47873925900 and wrapper acceptance 47874202217 succeeded; the child rollback run 47874232136 failed at the intended refusal step, and the wrapper verified that `main` did not change. This proves the manual workflow's rejection path, not a successful production remote revert.


## Offline launch-manifest validation (3.1.57; Aether CI PASS on f72f1a139d85d835338e88add10555ce1)

The static ELG-1…ELG-9 manifest validator verifies canonical evidence-payload SHA-256 digests and binds each payload to its run ID and exact base/candidate SHA, then checks owner-authorization presence, base/candidate-SHA format and binding to evidence/rollback, evidence digest and freshness, duplicate run IDs, independent Critic identity, rollback proof, protected-ring paths, rate-limit bounds, incident downgrade and emergency-off state. It is a schema/contract validator only: it performs no drills, grants no execution authority and never changes the global evolution-off setting. Global `evolution_enabled=false` remains in force and G5 remains shadow.

## Candidate generation and early applicability check (assistant patch, pending CI verification)

The controlled lane asks the model for bounded SEARCH/REPLACE edits (`aether/core/candidate_generation.py`) instead of a hand-written unified diff. Each search text must occur exactly once; the diff is built locally with `difflib` and validated by `extract_candidate_patch`. Up to two repairs may follow, each receiving only a fixed error category. The patch is applied to a disposable worktree before the baseline sandbox build and tests, so an unusable patch no longer costs a full baseline run. All downstream gates (path policy, single target, Critic, sandbox, rollback) are unchanged, and global `evolution_enabled=false` remains in force.

## E4 evidence producer (CG-09, shadow; 4.10.0)

`aether/core/e4_producer.py` turns repeated measurements of an executed candidate into the `measurements` dictionary and E4 evidence items that `aether/core/publication_gate.py` reads. It is deterministic and dependency-free:

- `interleaved_schedule(n)` runs baseline (A), candidate (B) and a same-code control (A') in counterbalanced blocks (A B A' then A' B A), so warm-up and drift do not favour one arm.
- `run_interleaved(measure, pairs=7)` calls a caller-supplied measurement function in that order and records every observation; an exception becomes a failed observation, never a dropped one.
- `summarize_measurements(...)` computes paired relative effects (candidate versus baseline, in the preregistered direction), the median effect, a noise floor (90th-percentile absolute A versus A' difference), an exact one-sided sign test (with 7 pairs only 7/7 wins reach p ≤ 0.05) and a two-sided sign test plus median-bias check on the control. E4 items are emitted only when the effect exceeds both the minimum and the noise floor with all tests green and identical correctness fingerprints, the sign test passes and the control shows no systematic direction.

B1 (4.24): in the test lane only, after candidate validation, `aether/core/e4_sandbox.py` builds the baseline and candidate trees in one sandbox, measures the hypothesis metric on the same input 7×3 times in interleaved order (M-03: benchmark CLI; M-04…M-06: in-process calls) and records `details.e4_shadow`; others are `metric_not_sandbox_measurable`.

EV-08/09/11 (4.36, 4.39): the lane keeps pairs whose target itself produces the baseline's exact operations (`details.ops_attribution`) and drops exact-count pairs when none does; `mutation_operators` adds deterministic B3 candidates behind every unchanged gate; `outcome_predictor.walk_forward` scores the shadow one.

EV-07/B4/B5 (4.32): the E4 sandbox script also counts operations exactly (file-system calls, hash updates, 64 KiB blocks, one call after warm-up) for M-04..M-06; `details.e4_shadow.ops` holds the same E4 summary with noise floor 0, and the B3 pre-screen ranks exact evidence first. `evolution_fitness.candidate_fitness` scores an attempt in [0, 1] (0 if behaviour changed). `outcome_predictor` shrinks per-pair statistics from archived `features` toward per-target and global rates (`details.outcome_forecast`, shadow only).

EV-06 (4.30): the test lane CPU-profiles the baseline for the hypothesis metric in the sandbox and gives the top self-time entries to the edit prompt as untrusted data; the correctness digest covers evidence.

B3 (4.29): with `grounding.candidate_prescreen_count` above 1 and an E4-measurable metric, the test lane keeps the candidate the E4 harness measures best; every later gate is unchanged.

CG-13 (4.25): before any sandbox run the edited TypeScript target is type-checked on the host (`tsc --noEmit`, nothing executed); diagnostics go back to the model as untrusted data within the repair budget. Production publication still calls `evaluate_publication_gate(None, None)` and fails closed.

EV-02 (4.23): with `grounding.admission_prefilter: test_lane` the test-lane planner sees only (metric, target) pairs that `admission_forecast.forecast_admitted_pairs` predicts the T2-03 admission gate will admit; the gate itself still runs on every candidate. EV-03 (4.26): when any admitted pair has an E4-measurable metric (M-03…M-06) and a target that metric exercises, only those pairs are offered.
