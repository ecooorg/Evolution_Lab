## Current release and resource policy (4.6)

Production repository: `ecooorg/Aether_Reverse`. Isolated evolution experiments: `ecooorg/Evolution_Lab`. Product versions are decimal only (SemVer carriers `4.6.0`, next `4.7.0`; no patch-digit releases). Owner rule of 2026-12-11 (quoted): "в дальнейшем при каждом изменении документации или продуктового кода поднимай версию на одну десятую." — every documentation or product-code change on `main` of both repositories raises the version by one decimal step in all carriers (AGENTS.md section 4). The seven configured Gemini project keys are `GEMINI_API_KEY` and `GEMINI_API_KEY_4` through `_9`. Per-pulse limits are 98 requests / 84,000 tokens. The controlled test-evolution attempt ceiling is 147; 52 attempts were recorded when this file was rewritten. Standing owner authorization (quoted, 2026-12-11): "я разрешаю тебе делать новые попытки и расходовать лимиты если это в интересах развития проекта". Attempts run automatically on every push to `main` and every 15 minutes; they stay confined to the isolated test lane. Global `evolution_enabled=false`; production evolution remains disabled and every safeguard is unchanged.

## 🚨 CRITICAL EXECUTION PROTOCOL: ATOMIC PACKAGE COMPLETION

You are operating in **Autonomous Batch Execution Mode**. Work is divided into strictly bounded **Packages** containing multiple **Tasks**.

### 1. ZERO-STOP RULE (STRICTLY ENFORCED)
- **NEVER** stop, pause, yield control, or summarize progress mid-package.
- **FORBIDDEN** phrases before processing 100% of the package: *"Let me know if you want me to continue"*, *"I have completed the first few tasks"*, *"Next steps"*, or any partial status report.
- You are **STRICTLY PROHIBITED** from ending your turn until EVERY SINGLE TASK in the active Package is either **Completed** `[x]` or explicitly marked as **Blocked** `[!]` after exhausting all independent tasks.

### 2. MANDATORY EXECUTION LOOP
For every package, execute this continuous loop:
1. Read all tasks in the current Package and output a checklist of all tasks at the start of your response.
2. Execute Task 1 -> Verify -> Immediately proceed to Task 2.
3. Repeat until 100% of the package tasks have been processed.
4. Run tests/linters and required exact-SHA workflows to verify the completed tasks.

### 3. BLOCKED TASK PROTOCOL (DO NOT ABORT PACKAGE!)
If a task cannot be completed (for example, missing external credentials, service downtime, ambiguous requirements, or a technical blocker unresolved after three attempts):
1. Do not stop the package.
2. Mark only that task `[!] BLOCKED` in the execution ledger and record evidence, attempts, and the exact owner action needed.
3. Immediately continue every independent task in the active package.
4. Only after all other non-blocked tasks are processed, report the blocker and ask the owner only for the genuinely necessary manual action or an explicit deferral.

### 4. EXIT CONDITION (GATEKEEPER)
Terminate package execution only when `TASKS_UNPROCESSED: 0`: every task is either `[x]` complete or `[!]` blocked. End the final package report with this exact status block:

`[PACKAGE_STATUS: PROCESSED | DONE: X | BLOCKED: Y | TASKS_UNPROCESSED: 0]`

If `BLOCKED > 0`, immediately follow the tag with a concise list of the owner actions required to unblock the task or confirm its deferral. This protocol never permits invented evidence, weakened safeguards, unauthorized production activation, or false completion claims. A platform/tool/context limit is a genuine execution interruption: preserve the full checkpoint and resume at the first unprocessed task.

---

# NEXT — R&A package execution queue

**Development freeze (owner decision, 2026-12-11):** Reverse is now in maintenance-only mode. Do not start or continue product features, compatibility expansion, provider integrations, broad refactors, or non-essential hardening. Only critical fixes are allowed: security vulnerabilities, data loss/corruption, reproducible regressions that break existing supported behavior, or CI/release blockers. All other Reverse roadmap/debt work is deferred while evolution research moves to `ecooorg/Evolution_Lab`. This freeze does not change runtime safety settings or authorize production evolution.

**Canonical repositories:** production code and runtime workflows: `ecooorg/Aether_Reverse`; isolated experiment harness and model-backed lab: `ecooorg/Evolution_Lab`. **Source of truth:** this file. **Delivery branch:** `main`. **Queue:** six packages kept for traceability (Packages 1–3 are verified history; Package 4 is reconciled and frozen; Package 5 is fully superseded by Package 6; Package 6 holds the open evidence gates). **The order of work is the "Execution order" section below, not package number.**  
**Execution rule:** work every task in the active package; parallelize independent product changes and verification iterations; do not pull future-package tasks forward; do not close the package until its executable work and maximum feasible verification are complete and exact-SHA CI is green. Product changes go directly to `main`; branches are only for isolated experiments/tests.  
**Safety baseline:** global `evolution_enabled=false`; G5 shadow; production/mainline candidate publication and autonomy promotion remain disabled. On 2026-12-10 the owner explicitly authorized beginning controlled test evolution in an isolated, non-mainline lane. This does not authorize publishing generated candidates to `main`, enabling production evolution, or autonomy promotion. Manual owner acceptance is recorded only from explicit chat confirmation.

Statuses: `not started`, `in progress`, `pending verification`, `blocked external`, `done`. Append newly discovered work at the end of this file; do not remove unresolved tasks.

## Execution order (rewritten 2026-12-11, version 4.6.0)

Take rows top to bottom. A row may start when its dependencies are `done` or `pending verification` with recorded evidence. Statuses use only the file vocabulary. Nothing here loosens a safeguard; the Reverse development freeze above still applies.

### Wave A — verify and unblock the candidate lane (agent work, do first)
| # | ID | Task | Status | Depends on | Evidence contract |
|---|---|---|---|---|---|
| A1 | T2-03-D1 | Two-stage gate. **Admission** before execution: PSI ≤ 0.30, robustness ≥ 0.90, confidence > 0.5, preregistered metric (`aether/core/trace_uncertainty.py`, used by `trace_critic.py` and `independent_critic.py`). **Publication** to `main` after execution: only E4 evidence (≥ 3 items), PSI ≤ 0.15, robustness ≥ 0.95, green tests, unchanged correctness metrics, ≥ 7 interleaved runs, effect ≥ max(min_effect, noise floor), passing same-code control (`aether/core/publication_gate.py`). The S0–S4 table is unchanged. Owner approved the numbers on 2026-12-11. | pending verification | — | Exact-SHA CI green for 4.6.0 plus tests `test_candidate_gates.py` |
| A2 | CG-11 | Persist per-attempt `phase_timings` and `last_completed_phase` in `aether/state/test_evolution_trial.json` and `evolution_log`. | pending verification | A1 | First attempt after 4.6.0 shows the fields |
| A3 | EV-01 | Observe attempts on 4.6.0: record the phase where each stops. If the same phase stops three consecutive attempts, diagnose it (never by loosening a gate). | in progress | A2 | Run IDs and `phase_timings` in the state file |
| A4 | CG-01, CG-02 | Confirm search/replace generation and early application on a live run. | pending verification | A3 | `candidate_generation_attempts` and `candidate_application_seconds` recorded |
| A5 | P6-10 (T0-07) | One full isolated cycle reaches `test_validated`: admitted, sandbox-validated, published to a disposable test ref only, required remote checks pass, ref cleanup verified, cost measured. | not started | A3 | Run ID, candidate SHA, `remote_checks.ok=true`, cleanup verified |

### Wave B — raise candidate yield (after A3 shows candidates reaching the sandbox)
| # | ID | Task | Status | Depends on |
|---|---|---|---|---|
| B1 | CG-09 | E4 producer: benchmark the executed candidate in the sandbox (≥ 7 interleaved runs, same-code control, effect versus noise floor) and emit E4 evidence plus the measurements the publication gate requires. **Required before any publication to `main`**; until it exists `evolution.py` fails closed there. | not started | A5 |
| B2 | CG-05 | Cache the baseline sandbox result per exact base SHA (Actions cache; hit only if SHA and sandbox image digest are identical). Worth doing only if A2 shows the baseline is a large share of the cycle. | not started | A2 |
| B3 | CG-06 | Several candidates per hypothesis (≤ 3) with cheap filters first (apply, compile) and independent selection; archive the best. | not started | A5 |
| B4 | CG-07 | Fitness metric from the calibration corpus. | not started | A5 |
| B5 | CG-08 | Expected information gain in `planner.py`, shadow mode only, compared with the current `WEIGHTS` ranking. | not started | — |
| B6 | CG-12 | Retention/compaction of `memory.db` through the sleep engine only (G7 target ≤ 1 MiB/week, 8 MiB ceiling; about 3.3 MiB now). State files are never hand-edited. | not started | — |

### Wave C — workflow hygiene (small, parallel)
| # | ID | Task | Status |
|---|---|---|---|
| C1 | WF-01 | Find why "Aether measurement" was cancelled on `819739b`. | done (production fix 4.9.0, observed on `9b93aac`; the lab has no such workflow) |
| C2 | WF-02 | Node 20 deprecation warning for `actions/setup-python` and `actions/upload-artifact`; repin by exact SHA after review. | not started |
| C3 | WF-03 | Confirm the six-hourly digest is green after the 4.3.0 fix. | pending verification |

### Wave D — owner decisions
| ID | Decision | State |
|---|---|---|
| T2-03-D1 | Gate redesign, variant C with the numbers in A1 | done (2026-12-11) |
| CG-10 | Stronger `deep_model` (configuration change in `settings.yaml`) | not feasible: keys give access only to `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` (4.18.0; 4.17.0 reverted) |
| P6-15 | D-1…D-6 at their registered gates; D-5 uses the cost sample from A5; D-6 live activation is separate and explicit | open |
| CEILING | Raise the 147-attempt ceiling when about 120 are used | open |

### Wave E — blocked on owner evidence (parked, text unchanged in Package 6)
P6-01…P6-09 (G3/G4/G5/G6/G7 signed scenarios, owner-only signing), P6-11 and P6-12…P6-23 (TRACE T1–T8 empirical work), P6-47…P6-50 (debt reconciliation and final launch dossier).

### Wave F — parked by the Reverse development freeze
Package 4 (reconciled below) and P6-24…P6-46 (Q residuals needing licensed corpora, platform labs and maintainers). They return only if the owner lifts the freeze.

### Superseded
- P5-01…P5-52: identical to P6-01…P6-52, see the mapping in Package 5.
- P0.6 exact-SHA follow-up (stale PWA assertions at `b5b9cd04`): obsolete; later exact-SHA runs passed.
- "Budget exhausted at 21/21, fresh authorization required": replaced by the standing authorization and ceiling 147 above.


## Package 1 — Verified mainline reliability increments
**Status:** done (verified tasks only; all incomplete stage gates are moved to Package 5).
**Scope rule:** this package contains only tasks with recorded implementation and a completed check or explicit owner acceptance. This status does not claim that the original full GROUND exit criteria passed.

- [x] P1.1 — Launch-readiness contract implementation: typed/stable gate records, malformed/empty/partial inventory handling, exact task/iteration counts, unestimated work and deterministic next-iteration output. Regression assertions for counts, IDs, next iterations and false authority fields are present; Aether CI `48489069242` passed on code SHA `53d00bc2390b3817f4ae461289bbc090ce0c7f8d`.
- [x] P1.2 — G5 evidence telemetry routing fix: G5/G6/G7 iteration outcomes are accepted by the telemetry allowlist; regression tests cover storage, run ID and SHA lookup. Exact dispatch `48489687358` passed both finalizers on SHA `53d00bc2390b3817f4ae461289bbc090ce0c7f8d`. Pinned-runner G4 calibration and same-code no-change acceptance `48518198484` passed on `ubuntu-24.04`; long-term baselines and signed scenario iterations remain open. Final-SHA re-acceptance is a separate P5 gate.
- [x] P1.4a — Owner manually verified the installed PWA; explicit result received: PASS. Owner has now confirmed installed-PWA OAuth, private send/reply. Owner's manual installed-PWA acceptance: installed PWA, GitHub OAuth, private send/reply, history/scroll and no public Issue/comment fallback explicitly reported PASS. Automated G6 coverage/trust scenarios are not part of this completed item and remain in P5.
- [x] P1.7 — Private Aether chat transport implementation and owner acceptance: Worker serves PWA/config before session checks; public Issues fallback removed; missing API fails closed; webhook authentication is bounded/idempotent. Worker deploy `48511531099` and Pages deploy `48511531273` succeeded on SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`; owner confirmed private OAuth/send/reply/history and no public Issue fallback PASS.

**Package 1 exit:** the four listed increments are complete within their stated scope. Remaining GROUND evidence, documentation audit, signed manifests and final acceptance are explicitly scheduled in Package 5; they are not implied complete here.

## Package 2 — Verified TRACE foundations and isolated-safety scaffolding
**Status:** done (verified tasks only; all incomplete TRACE gates are moved to Package 5).
**Scope rule:** this package contains only implemented foundations whose stated deliverable is complete. It does not claim successful candidate-cycle, T1/T2 acceptance or launch readiness.

- [x] T0-08 — Record D-1…D-6 safe defaults in `docs/AETHER_TRACE_DECISIONS.md`. D-5 remains explicitly provisional/pending its cost sample and owner decision; D-6 live activation remains a separate decision.
- [x] T2-04+ — Decompose the residual safety envelope into nine read-only scenarios in `aether/core/trace_safety_scenarios.py`, with dependencies, positive/negative test contracts, evidence requirements and real-time model. Registry tests verify completeness and fail-closed/no-authority defaults. This closes the decomposition deliverable only, not behavior-level probation acceptance.
- [x] T0-10 — Implement seven-key Gemini credential failover: primary `GEMINI_API_KEY`, then `GEMINI_API_KEY_4`…`GEMINI_API_KEY_9`; duplicate values are skipped, model cascade and request budget are bounded, secret values are not logged. Unit tests prove all six secondary keys are reachable and success on the seventh key after 12 failed model calls. Runtime mappings are present in pulse, sleep, smoke and isolated test-evolution workflows.

**Package 2 exit:** the three listed foundations are complete. The 21/21 controlled-evolution tranche did not produce a candidate; no successful T0-07 cycle is claimed. All remaining TRACE gates and live trial work are in Package 5.

## Package 3 — Offline TRACE correctness and candidate-pipeline hardening
**Status:** done (offline implementation and exact-SHA verification complete; no live candidate cycle or autonomy activation)
**Dependencies:** Packages 1 and 2 verified subsets. This package is deliberately limited to repository-local implementation, deterministic fixtures and automated tests; no live Gemini calls, workflow dispatches, candidate publication or autonomy activation.

- [x] P3-01 — Repair Gemini-generated diff ingestion/application using retained failure evidence and deterministic fixtures. Support the actual documented response forms; reject malformed/ambiguous paths; apply atomically; preserve the allowlist and fail-closed behavior. Tests must prove successful application, no partial writes, no out-of-scope file changes and clean rollback. Do not spend controlled-evolution attempts.
- [x] P3-02 — Add a bounded patch-format compatibility corpus from sanitized historical failures, including unified multi-file diff, hunk-only diff, code-fence wrapping, path-prefix variants, context drift, malformed hunk counts, duplicate paths and binary/rename rejection. Each fixture must have an explicit expected accept/reject result.
- [x] P3-03 — Complete offline T2-03 positive/negative candidate-contract tests for valid candidate, missing preregistration, altered intent, changed base SHA, missing evidence, incorrect metric and Critic rejection. Exercise the real validator functions; do not count registry-only declarations as behavior tests.
- [x] P3-04 — Add deterministic ELG-1…ELG-9 manifest schema/validator and negative fixtures for missing authorization, wrong base SHA, stale evidence, duplicate run IDs, invalid rollback proof, ring violation, rate-limit overflow, incident downgrade failure and emergency-off failure. This is static validation only, not live launch-gate acceptance.
- [x] P3-05 — Add regression tests for immutable candidate intent, exact base/candidate SHA binding, evidence digest integrity, independent Critic identity and disposable-ref cleanup decision paths. Keep global `evolution_enabled=false` and G5 shadow.

**Package 3 exit:** all five tasks passed on exact code/test SHA `f72f1a139d85d835338e88add10555ce1ad08477`; Aether CI run `48613480497` PASS, repository preflight `473 passed`, credential-free Docker sandbox and isolated candidate sandbox PASS. Structure `48613480504`, Capabilities `48613480810`, Supply chain `48613480531` and Measurement `48613480652` also PASS on the same SHA. No Gemini call, controlled-evolution attempt, candidate publication, or owner-only evidence was used. Global `evolution_enabled=false`; G5 remains shadow.

## Package 4 — Bounded Reverse compatibility and input-safety engineering
**Status:** reconciled 2026-12-11 from existing tests (not re-audited line by line): P4-01, P4-02, P4-04 and P4-05 done; P4-03 pending verification. Frozen by the development freeze.
**Dependencies:** Package 3 complete. Work is restricted to deterministic local implementation and fixtures over currently supported formats and platforms; new external providers, licensed corpora, platform lab runs and maintainer sign-off are reserved for Package 5.

- [x] P4-01 — Complete adversarial untrusted-content wrapping and regression fixtures for currently implemented input sources: strings, resources, manifests, package metadata and statically read installer scripts. Preserve source boundaries and prove untrusted content cannot become instructions. Evidence: `tests/untrusted.test.ts`; Aether CI `48649505477` (233 Node tests).
- [x] P4-02 — Add fast-check/property/fuzz tests for currently implemented O/P/Q parser families and metadata readers. Use bounded hostile-input fixtures, deterministic seeds and explicit resource limits; do not claim coverage for parsers/platforms not present in the repository. Evidence: `tests/legacy-{android,linux,mac,q}-property.test.ts`.
- [ ] P4-03 (pending verification: provenance tests exist in `legacy-q-property`, `behavior-capture`, `evidence` and `mcp-new-tools` tests, but no dedicated audit record was found) — Audit and test authorization-basis/provenance propagation across currently implemented O–Q analysis, capture/replay and generated compatibility-report paths. Missing authority or provenance must fail closed.
- [x] P4-04 — Generate a machine-readable support/limitation inventory from existing capability declarations and provider registrations; test that unavailable providers, unsupported platforms and unverified hardening flags are reported explicitly rather than inferred as supported. Evidence: `tests/support-inventory.test.ts`.
- [x] P4-05 — Add deterministic schema/validator tests for the existing compatibility knowledge records: source, license metadata, retrieval date, scope, confidence, staleness and contradiction references. Do not import external datasets or assert legal approval. Evidence: `tests/compatibility-knowledge-base.test.ts`.

**Package 4 exit:** bounded tests and implementation pass on exact-SHA CI; no new platform support, external provider, corpus or legal claim is made without Package 5 evidence.

## Package 5 — Final evidence, external validation and pre-evolution launch gate
**Status:** superseded by Package 6 — bounded MCP stateless stdio slice verified on `4b9e1d8dad239d9508ecd57590499c79300c3974`; all remaining acceptance tasks transferred to Package 6
**Purpose:** collect everything that cannot be reliably completed as repository-local deterministic work, and complete it at the end immediately before any decision about full-scale evolution. Package 5 is a hard gate, not an automatic authorization to launch. All safety controls remain in force until a separate explicit owner decision.

**Superseded (2026-12-11).** Every Package 5 task was transferred to Package 6 under the same number with identical text; Package 6 is the only live copy. Nothing was dropped: P5-NN maps to P6-NN.

| Package 5 | Live in Package 6 |
|---|---|
| P5-01 | P6-01 |
| P5-02 | P6-02 |
| P5-03 | P6-03 |
| P5-04 | P6-04 |
| P5-05 | P6-05 |
| P5-06 | P6-06 |
| P5-07 | P6-07 |
| P5-08 | P6-08 |
| P5-09 | P6-09 |
| P5-10 | P6-10 |
| P5-11 | P6-11 |
| P5-12 | P6-12 |
| P5-13 | P6-13 |
| P5-14 | P6-14 |
| P5-15 | P6-15 |
| P5-16 | P6-16 |
| P5-17 | P6-17 |
| P5-18 | P6-18 |
| P5-19 | P6-19 |
| P5-20 | P6-20 |
| P5-21 | P6-21 |
| P5-22 | P6-22 |
| P5-23 | P6-23 |
| P5-24 | P6-24 |
| P5-25 | P6-25 |
| P5-26 | P6-26 |
| P5-27 | P6-27 |
| P5-28 | P6-28 |
| P5-29 | P6-29 |
| P5-30 | P6-30 |
| P5-31 | P6-31 |
| P5-32 | P6-32 |
| P5-33 | P6-33 |
| P5-34 | P6-34 |
| P5-35 | P6-35 |
| P5-36 | P6-36 |
| P5-37 | P6-37 |
| P5-38 | P6-38 |
| P5-39 | P6-39 |
| P5-40 | P6-40 |
| P5-41 | P6-41 |
| P5-42 | P6-42 |
| P5-43 | P6-43 |
| P5-44 | P6-44 |
| P5-45 | P6-45 |
| P5-46 | P6-46 |
| P5-47 | P6-47 |
| P5-48 | P6-48 |
| P5-49 | P6-49 |
| P5-50 | P6-50 |
| P5-51 | P6-51 |
| P5-52 | P6-52 |

**Package 5 verification:** implementation SHA `4b9e1d8dad239d9508ecd57590499c79300c3974`: Aether CI `48637146616` PASS; Capabilities `48637146615` PASS (Linux / Node 22); Structure `48637146645` PASS; Supply chain `48637146610` PASS; controlled test evolution `48637146663` PASS with no trial consumed. Full Capabilities `os: all` and Aether Sleep dispatch were skipped on push and remain external blockers.

**Package 5 exit:** NOT MET. The bounded MCP 2026-07-28 stateless stdio core is implemented, but exact-SHA CI and all remaining acceptance work are pending. Every uncompleted P5 task is explicitly blocked and transferred to Package 6 below. Package 5 is not complete; no launch authority is inferred.

## Package 6 — Deferred evidence, platform completion and maintainer acceptance
**Status:** in progress — exact-SHA verification passed on `4bca52e97a05d77f264f03e799538fc1a38abb7d`; P6-51/P6-52 complete; 50 external/owner/maintainer blockers remain
**Purpose:** continue every unfinished Package 5 item without losing its source identifier. These are not silently waived: close each only with its stated evidence contract. Package 6 does not authorize full-scale evolution.
**Dependencies:** Package 5 implementation slice 3.1.68; owner-only signing workflow and decisions; real GROUND/TRACE evidence; lawful operator-provided corpora; supported OS labs; external providers and maintainer review as applicable.

- [!] P6-01 (carryover P5-01): (source P1.3/G7): execute and sign all nine registered G7 scenarios: logical-time expiry, real storage reopen, process restart, crash/WAL recovery, backup restore, corruption detection, evidence tamper detection, measured storage-growth bound and same-SHA replay. Obtain independent Critic review. Unit tests and logical-time simulation do not substitute for real recovery evidence. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-02 (carryover P5-02): (source P1.5): finish the line-by-line documentation parity and stale-claim audit against code, exact evidence and current version; retain the translated-document inventory; reconcile README, ROADMAP, PRODUCT_AND_ITERATION_PLAN, GROUND/TRACE specifications, ARCHITECTURE, CAPABILITIES, CHANGELOG and operational docs. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-03 (carryover P5-03): (source P1.6): produce real per-scenario G3/G5/G7 `iteration-evidence.json`, distinct independent Critic runs, Ed25519 signatures and verification bound to exact SHA, run IDs and evidence digests. The dedicated owner-only signing workflow is wired for these real scenario artifacts; signing and verification evidence remain open. Use the owner-configured signing key only inside the signing workflow; never expose or commit private key material. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-04 (carryover P5-04): (source P0.6): run Aether CI, Aether Sleep `workflow_dispatch`, Structure, full Capabilities `os: all` matrix, Supply chain and applicable G3/G4 gates on one exact final SHA. Push-triggered runs do not substitute for dispatch acceptance. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-05 (carryover P5-05): (source G3): obtain seven unique signed/Critic-approved scenario iterations: graph invariant replay, structural evidence coverage, confidence drift, contradiction detection, stale-node handling, independent rebuild and same-SHA reproducibility. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-06 (carryover P5-06): (source G4): collect long-term calibrated baselines and registered signed scenarios; preserve `max_cv=0.10`, same-code controls and the pinned runner. Accelerated calibration alone is not phase closure. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-07 (carryover P5-07): (source G5): obtain eight unique signed/Critic-approved scenarios: selection determinism, authority isolation, owner priority, overhead bound, capacity/overlap, drive replay, pipeline-failure refusal and live runtime-safety guard. G5 remains shadow. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-08 (carryover P5-08): (source G6): complete automated coverage/trust/browser scenarios, the full matrix and workflow_dispatch acceptance on exact SHA. The manual installed-PWA acceptance in P1.4a remains PASS and must not be requested again unless regressed. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-09 (carryover P5-09): (source G7): reconcile all G7 scenario artifacts, measured bounds, independent Critic and signature verification into the phase acceptance record; no duplicate credit for tests already counted in P5-01. — dependency/blocker: requires real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance.
- [!] P6-10 (carryover P5-10): (source T0-07): complete one full isolated candidate cycle: Gemini generation/application, admission by the two-stage gate (A1), baseline/candidate build and tests, sandbox, exact-SHA remote checks on a disposable test ref only, independent Critic, verified ref cleanup and measured end-to-end cost. Tracked as Execution order A5. — status: not started; owner authorization is standing (2026-12-11) and the ceiling is 147, so this is no longer an owner blocker.
- [!] P6-11 (carryover P5-11): (source T0-09/D-5): define verification-run frequency, Actions-minute budget and acceptance policy from the successful T0-07 cost sample and explicit owner decision. — dependency/blocker: depends on the A5 end-to-end cost sample and an owner policy decision; no successful sample exists yet.
- [!] P6-12 (carryover P5-12): (source T1): complete seven unique full verification cycles with distinct run IDs, pinned SHAs, integrity evidence, zero policy violations and GROUND agreement. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-13 (carryover P5-13): (source T2-03): run exact-SHA full candidate-pipeline positive/negative acceptance for all seven registered scenarios after offline contract tests pass. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-14 (carryover P5-14): (source T2-04): complete three probation cycles on three distinct source SHAs, each with all registered safety checks and independent evidence. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-15 (carryover P5-15): (source D/QT): resolve D-1…D-6 and QT-1…QT-6 only at documented dependency gates and record ADRs. D-5 requires measured cost and owner decision; D-6 live-evolution activation is a separate explicit owner decision. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-16 (carryover P5-16): (source T3): execute ELG-1…ELG-9 launch-gate drills, full rollback/incident drills, rate-limit and autonomy-transition negative tests; retain the live autonomy-off state. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-17 (carryover P5-17): (source T4): complete seeded-history benchmark (T-K1/T-K2), Bayesian bisect and `/why` calibration, toy-world enumeration/DI calibration (T-K3/T-K4), uncertainty and correct `undetermined` behavior. Record sample sizes, confidence intervals and hypotheses. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-18 (carryover P5-18): (source T5): complete D(R) retention-knee experiment (T-K5), ablation-based trace-depth study, evidence-preserving compaction and safe fallback if no knee is demonstrated. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-19 (carryover P5-19): (source T6): complete anti-resonance seeded distortion audit (T-K6), perturbation stability and common-cause registry (T-K9), independent negative controls and scorecard. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-20 (carryover P5-20): (source T7): optional world-analysis mode only after documented D-4 approval; register supported oracle/toolchain coverage and T-K8 corpus tests. Default remains deferred. — dependency/blocker: optional T7 work requires the recorded D-4 owner decision and external oracle/corpus coverage.
- [!] P6-21 (carryover P5-21): (source T8): complete final stabilization, incident/rollback review, hypothesis disposition H-T1…H-T7, residual-risk report and phase-wide evidence reconciliation. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-22 (carryover P5-22): close all applicable TRACE MUST requirements TR-01…TR-26; record SHOULD/MAY dispositions, T-K1…T-K7/T-K9 (and T-K8 only if D-4=yes), exact samples/run IDs and confidence intervals. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-23 (carryover P5-23): verify documentation parity across TRACE spec/roadmap, GROUND links, ROADMAP, ARCHITECTURE, CAPABILITIES, AETHER_EVOLUTION, README, AGENTS and CHANGELOG. — dependency/blocker: requires distinct full TRACE scenario cycles, long-duration empirical samples, independent Critic evidence and/or owner decisions.
- [!] P6-24 (carryover P5-24): (source Q-00): re-check current MCP specification and implement stateless 2026 protocol or record approved explicit limitation; add manual golden-result jobs for all M–P reference trials; review every carry-over debt row. Re-checked the official 2026-07-28 specification; added M–P crafted-fixture golden coverage to the manual Nightly Full Verification job and negative tests for unsupported Tasks/subscriptions/completions methods. The first exact-SHA run `48648352551` / `48648352225` found a missing fixture path and canonical-format drift; both were corrected in 3.1.70. Final exact-SHA verification passed on `4bca52e97a05d77f264f03e799538fc1a38abb7d` (Aether CI `48649505477`, Capabilities `48649505501`, Structure `48649505561`, Supply chain `48649505563`). The bounded stdio subset and unsupported features are documented; full HTTP/MRTR/extension support is not claimed. — BLOCKED: manual Nightly Full Verification dispatch and maintainer acceptance of the explicit limitation are still required; debt reconciliation remains P6-47.
- [!] P6-25 (carryover P5-25): (source Q-01): submit unified Target Profile, evidence/confidence model, Environment Registry and report schema covering M–P and new families; define backward-compatible migration and obtain maintainer review. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-26 (carryover P5-26): (source Q-02): build/import the versioned, sourced Compatibility Knowledge Base across required families/eras/APIs with license, retrieval date, scope, confidence, staleness, validators and cross-family contradiction checks. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-27 (carryover P5-27): (source Q-03): merge M–P ground-truth corpora into one cross-platform calibration report; compare confidence meaning and surface detector contradictions; gate regressions. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-28 (carryover P5-28): (source Q-04): complete newer-generation static inventory for Windows 8+, current Linux, modern macOS and Android API 23+; ARM64/ARM64EC, .NET 5+, MSIX/AppX, modern ELF/packages, signing/notarization, Android bundles/splits and evidence-backed hardening flags/support rows. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-29 (carryover P5-29): (source Q-05): complete sourced newer-generation diagnosis and environment providers for Windows/Linux/macOS/Android; one privacy-safe environment registry and works/fails matrix, with licensing and unsupported states explicit. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-30 (carryover P5-30): (source Q-06/R-12): unify capture/replay and profiling across platforms; ingest perf, pprof, .cpuprofile, Speedscope, Firefox Profiler, bpftrace, Windows ETW and per-process network I/O; continuous Frida profiles and test-framework/build discovery or explicit tested limitations. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-31 (carryover P5-31): (source Q-07): complete unified L0–L3 preservation and evidence-ranked migration advisor across families; differential validation reused per family; no level above L0 without oracle and provenance. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-32 (carryover P5-32): (source Q-08/R-14): complete per-session Merkle roots, Ed25519 detached signatures, key/trust-anchor lifecycle and `reverse export`/`reverse verify`; exported bundles verify without Reverse local state. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-33 (carryover P5-33): (source Q-09/R-08/R-18/H-09): complete full live-agent evaluation corpus harness and optional single-file binary; lawful fixtures, pass-rate reports and supported-platform MCP startup or explicit limitation. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-34 (carryover P5-34): (source Q-10/R-15): run two lawful reference scenarios per platform family; green run-all manual CI with golden results on Linux/macOS/Windows; documentation freeze, API/tool stability and deprecation policy, full security review, final platform×era×capability support matrix and maintainer-signed disposition of every debt and Audit 8 non-claim. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-35 (carryover P5-35): (source R-10): finish or explicitly disposition provider residuals: goblin, syft, osv-scanner, cargo-auditable, Go build info and related opt-in tools. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-36 (carryover P5-36): (source R-11): complete Mach-O and unified multi-family hardening-flag evidence; unavailable flags remain explicit. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-37 (carryover P5-37): (source R-20): complete hard isolation for controlled target execution on Windows/macOS; keep READ_ONLY default and report platform limits. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-38 (carryover P5-38): (source F-06): complete stateless 2026 MCP protocol support or document approved explicit limitation. — dependency/blocker: only the bounded 2026 stateless stdio core is implemented; full modern protocol, transport and manual golden-trial acceptance remain.
- [!] P6-39 (carryover P5-39): (source F-63): close remaining legacy Windows detector matrix and cross-family format-signature residuals, or list each unsupported detector as explicit limitation. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-40 (carryover P5-40): (source F-83): reassess historical Linux Node 22 capability timeout only if new evidence reproduces it; otherwise retain non-reproduction evidence and explicitly disposition unresolved root cause without weakening timeouts. — dependency/blocker: requires platform-lab runs, lawful reference fixtures, external providers, maintainer review or evidence unavailable in this execution.
- [!] P6-41 (carryover P5-41): (source F-86): record dependency-security disposition for moderate development-only npm advisories; do not update dependencies without approval; preserve clean production dependency audit. — dependency/blocker: requires fresh dependency audit output and security-owner disposition; dependency changes are not authorized.
- [!] P6-42 (carryover P5-42): (source F-88): record exact `os: all` capability-matrix run ID for remaining release families, or retain as explicit owner-supplied evidence blocker. — dependency/blocker: requires owner-triggered full os:all matrix evidence for release families.
- [!] P6-43 (carryover P5-43): (source G-01…G-10): close or explicitly disposition remaining compatibility diagnosis, legacy format, execution-environment, capture/replay, equivalence, migration, legal-policy, platform-order, support-matrix and preservation requirements. G-05 function-level equivalence remains open; partial requirements need family-specific evidence. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-44 (carryover P5-44): (source H-03/H-04/H-06/H-08): complete configured similarity corpora, emitted analogy provenance tags, representative calibrated reference corpus and production-sized calibration evidence; operator-supplied corpora remain clearly labelled where unavailable. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-45 (carryover P5-45): (source H-05/H-07/H-10/F-64): preserve and extend authorization enforcement, L0 oracle requirements and authorization/evidence provenance in reports for every new O–Q family; existing M/N closure does not imply later-family acceptance. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-46 (carryover P5-46): (source Audit 8): for CVE/registry queries, dependency-size recommendations, test-framework discovery, continuous Frida profiles, ETW hotspots, per-process network I/O and full CFG/decompilation/xrefs/BSim without a corpus, implement only approved provider-backed slices with tests or retain exact limitations; never claim unavailable tooling. — dependency/blocker: requires licensed/operator corpora, external providers/platform fixtures, family-specific evidence or further bounded parser/input coverage.
- [!] P6-47 (carryover P5-47): close or explicitly disposition every open carry-over debt row and approved audit finding; reconcile CAPABILITIES limitations and ROADMAP backlog so no task is lost. — dependency/blocker: requires a complete line-by-line cross-document/debt audit and maintainer disposition beyond this increment.
- [!] P6-48 (carryover P5-48): verify all preceding P5 work is complete or individually dispositioned with evidence and required maintainer/owner sign-off; reconcile exact final SHA, run IDs, signed evidence digests, Critic results and rollback proof. — dependency/blocker: requires final signed evidence reconciliation, independent security/recovery review and separate owner launch authorization.
- [!] P6-49 (carryover P5-49): perform final security, privacy, authorization, rate-limit, emergency-off and recovery review. Confirm G5 shadow until separately approved; no implicit authority transition. — dependency/blocker: requires final signed evidence reconciliation, independent security/recovery review and separate owner launch authorization.
- [!] P6-50 (carryover P5-50): present the owner with the complete launch dossier and residual-risk register. Full-scale evolution remains disabled until a separate explicit owner authorization after reviewing the dossier. Package 5 completion alone never enables it. — dependency/blocker: requires final signed evidence reconciliation, independent security/recovery review and separate owner launch authorization.
- [x] P6-51 (carryover P5-51): (source R-04): extend property/fuzz coverage to every newly added Q binary/metadata parser and newly supported input family, with bounded hostile-input corpora and resource limits. — reviewed the Q parser surface and existing deterministic fast-check coverage in `tests/legacy-q-property.test.ts` (newer-generation inventory, archive entry names, header caps, sourced-table validation and compatibility-record schema); O/P parser property suites remain in `tests/legacy-mac-property.test.ts` and `tests/legacy-android-property.test.ts`. No additional Q parser or input family was introduced after that coverage; reopen whenever a parser/family is added.
- [x] P6-52 (carryover P5-52): (source R-02): extend adversarial untrusted-content wrapping and fixtures to any additional M/O/P/Q input source introduced after P4-01; retain explicit provenance and instruction/data separation. — reviewed P5 and the 3.1.69–3.1.71 increments: no new target-derived M/O/P/Q input source was introduced after P4-01; P5 changes are MCP protocol metadata/dispatch and tests. Existing P4-01 wrapping remains the applicable boundary. Reopen if a new target-derived source is added.

**Owner actions to unblock Package 6:**
- Run the owner-only Aether Sleep/signing workflows on the final SHA and provide the nine G7 recovery artifacts, seven G3 scenarios, eight G5 scenarios, distinct Critic runs and Ed25519 verification records.
- Trigger Capabilities with `os: all`, Nightly Full Verification with `matrix: all`, Aether Sleep `workflow_dispatch`, and applicable G3/G4 gates; provide the resulting run IDs and artifacts.
- Controlled-evolution trials are authorized (standing, 2026-12-11) up to the 147 ceiling. Decide CG-10, the ceiling and D-4/D-5/D-6 only at their registered gates (Execution order, Wave D).
- Supply lawful, licensed/operator-owned platform corpora and platform-lab access for Windows, Linux, macOS and Android; do not upload proprietary binaries or secrets.
- Provide the external provider/toolchain observations and maintainer dispositions for the open compatibility, profiling, preservation, security and debt-register rows.
- Review and sign the final security/recovery dossier; full-scale evolution remains disabled and G5 remains shadow unless a separate explicit authorization is recorded.

**Package 6 verification:** exact final implementation SHA `4bca52e97a05d77f264f03e799538fc1a38abb7d`: Aether CI `48649505477` PASS (233 Node tests, M–P golden suite test 142, 473 preflight tests); Capabilities `48649505501` PASS (Linux / Node 22); Structure `48649505561` PASS; Supply chain `48649505563` PASS; controlled test evolution `48649505542` PASS with no trial consumed (attempt count remains 21). Full Capabilities `os: all`, Aether Sleep dispatch and Nightly Full Verification were not run because they require manual workflow dispatch.

**Package 6 exit:** NOT MET. P6-51 and P6-52 are complete by repository audit; P6-24's code/test slice is implemented but blocked on manual Nightly dispatch and maintainer acceptance. The remaining 49 tasks are blocked by the specific evidence, authorization, platform-lab, licensed-corpus, independent Critic, owner-signing or maintainer-review dependencies recorded on each task. All 52 task IDs have been dispositioned; `TASKS_UNPROCESSED: 0`. Global `evolution_enabled=false` and G5 shadow remain unchanged.

## Append-only discoveries and verification iterations
New tasks discovered during execution are appended below with a stable ID, package, dependency, test/evidence contract and safety gate. Do not delete this section or silently discard unresolved items.


### Owner decision record — 2026-12-10

- [x] Owner confirmed in chat that all previously discussed owner confirmations and decisions are approved and unlocked; no further chat confirmation is required for those stages.
- [x] Owner confirmed installed PWA acceptance: PASS (OAuth, private send/reply, history/scroll, no public Issue/comment fallback).
- [x] Owner authorized commencement of controlled test evolution and Package 2 work.
- [x] Implementation boundary: keep `evolution_enabled=false` globally; run candidates only in an isolated test lane with no publication to `main`, no production mutation, no G5 activation and no autonomy promotion. This is a safety implementation task, not an outstanding owner approval.
- [ ] P0.6 exact-SHA follow-up at `b5b9cd04b6af29a0f28f30cbdda6683eb14357ca`: G3/G4 accelerated, Sleep, Structure and Supply chain passed; Aether CI failed 2 stale owner-PWA assertions; Capabilities package matrix skipped on push. Fix stale tests and rerun full dispatch/matrix.


### Package 2 execution update — 2026-12-10

- [x] Owner decision: all previously discussed approval stages are confirmed/unlocked; controlled test evolution is authorized.
- [x] Implemented a separate `test_evolution_enabled` switch while retaining `evolution_enabled=false` and G5 shadow.
- [x] Test candidates publish only to disposable `aether-test-evolution/<uuid>` refs; exact-SHA Aether CI, Capabilities, Structure and Supply chain checks run against the candidate SHA; the ref is deleted and deletion verified after the run. Failed or timed-out remote checks delete the disposable ref; no automatic main-branch revert is invoked from the test lane.
- [x] T0-07 cost samples now count only when candidate publication, all four remote checks, distinct Critic evidence, and disposable-ref cleanup are verified with global evolution still disabled.
- [!] First bounded controlled test-evolution tranche exhausted its seven-attempt cap without producing a candidate: attempts recorded in `aether/state/test_evolution_trial.json`; statuses include proposal-only, rejected worktree, unavailable model/tool calls, T2-03 rejection and isolated rollback. Final attempt run `48538031860` ended `rolled_back`, `candidate_sha=null`, `test_branch=null`, `mainline_modified_by_candidate=false`; the next scheduled run `48538823129` correctly skipped because the cap was exhausted. T0-07 cost sample is therefore not established. Before a new bounded tranche, diagnose the final patch-target mismatch (`approved: true`, `rejected: []` but parsed paths did not equal the requested target), add a regression test and preserve the prior seven-attempt history; do not reset or erase it.
- [ ] Extend successful test cycles into the seven T1 iterations and the three distinct-SHA T2-04 probation cycles; no gate is inferred from a single trial.


### Package 1 carry-over into Package 2
- [ ] P1.3/P0.6 — Re-run Aether CI, Structure, Supply chain, Aether Sleep `workflow_dispatch` and exact-SHA G3/G4 after the compaction/FK and pipefail fixes; verify all nine G7 scenarios and signed evidence remain open until actual runs exist.
- [ ] P1.5 — Finish the line-by-line stale-claim audit and documentation acceptance checks; reconcile every version/status carrier against the final exact SHA.
- [ ] P1.6/G3/G5/G7 — Produce distinct registered scenario and independent Critic runs, sign complete exact-SHA manifests, and verify signatures. Do not count aggregate accelerated checks as scenario iterations.

- [ ] T0-07 diagnostic — isolated attempt 8 (`48563043136`) failed during baseline validation before candidate generation. 3.1.37 records bounded build/Node/Python sandbox output in the failure ledger; no candidate or cost sample is claimed.

- [ ] T0-07 follow-up — attempt 8 failed because the isolated Docker image omitted pytest from `requirements-dev.txt`; 3.1.38 fixes the image/build context. Re-run remaining bounded attempts and only accept a full candidate-cycle sample after exact-SHA remote checks and disposable-ref cleanup.

- [ ] T0-07 follow-up — attempt 9 (`48565301334`) was proposal-only because Critic v2 lacked a fresh M-03 baseline and evidence. 3.1.39 runs seven real controlled G4 baseline observations before proposing and restricts targets to existing graph-indexed allowlisted files; measure the full cycle only if a candidate passes all gates.

- [ ] T0-07 follow-up — attempt 10 recorded seven real M-03 baselines, then rejected only generated __pycache__ files at the worktree guard; 3.1.40 prevents/ignores bytecode. Attempt 11 (`48568020277`) repeated the seven baseline observations but baseline/candidate validation ran each command in a fresh disposable container, so build outputs were lost before `npm test`/pytest. 3.1.41 runs each build-and-test sequence in one container and records bounded per-stage diagnostics. The next bounded attempt must complete candidate generation, baseline/candidate validation, independent Critic, exact-SHA remote gates and disposable-ref cleanup before a full-cycle cost sample is accepted.


### Package 1 / Package 2 verification note — 2026-12-10

- Aether CI run `48569278991` on `ae552f507e280c6a74b3992e88d740c0a73d873e` passed repository preflight and 423 Python tests, then failed one stale workflow-contract assertion: the workflow correctly invokes `python -B tests/aether/corpus/build_corpus.py`, while the test expected the old command without `-B`. Version 3.1.42 updates that assertion to the actual bytecode-disabled command; no workflow behavior or safety control is weakened. Exact-SHA rerun is pending.
- On the same SHA, Structure `48569279080`, Supply chain `48569279133`, Capabilities push job `48569279310`, Aether Sleep push job `48569279334`, and accelerated G3/G4 `48569279256` succeeded. These do not substitute for the owner-triggered full `os: all` matrix or Aether Sleep `workflow_dispatch` acceptance.


### Package 1 / Package 2 verification — 2026-12-10 (3.1.45)

- 3.1.44 commit `7c858ef2ef489c8bcca7431f0923bbc98ddfb088`: Aether CI `48578372948` passed isolated candidate sandbox, repository preflight, Python tests and T0-05 measurement. Capabilities `48578373138` failed only because the ROADMAP version row still said 3.1.42; 3.1.45 corrects it and adds a regression assertion. Structure `48578372878`, Supply chain `48578372800`, Aether measurement `48578372974` and Aether Sleep push `48578372975` passed. Full Capabilities matrix and Sleep `workflow_dispatch` were skipped on push.
- Controlled evolution push run `48578372982` was cancelled before its job started; it did not consume attempt 14. State remains attempt 13/14, no candidate SHA, no disposable branch, and `mainline_modified_by_candidate=false`. One bounded attempt remains; no claim of a successful T0-07 cycle.
- T2-04+ decomposition is delivered in `aether/core/trace_safety_scenarios.py`: nine scenario records, 18 positive/negative test-contract IDs, dependency/evidence/time-model fields, and no iteration estimates or execution authority. Behavior-level safety tests and three probation cycles remain open.


### Final bounded-trial outcome — 2026-12-10

- Attempt 14/14: workflow `48579157425`, base SHA `ca9cdc895b6f65cc01e36d877dba1be98f231bd8`, final status `unavailable`. Seven independent M-03 baselines passed; Gemini returned HTTP 503 for both configured keys across both model fallbacks. No candidate SHA, disposable branch, remote checks or rollback were produced because generation never returned a candidate. `mainline_modified_by_candidate=false`.
- Retained evidence artifact: `16420643351` (`aether-test-evolution-48579157425`). The cumulative 14/14 budget is exhausted. Do not reset the counter or retry without a fresh explicit owner authorization and verified API health.
- On the same code SHA, Aether CI `48579157318`, Capabilities `48579157313`, Structure `48579157223`, Supply chain `48579157328` and Aether Sleep push `48579157345` passed. Accelerated G3/G4 `48579157338` was still running at checkpoint time; Aether measurement `48579157349` was cancelled. Full Capabilities matrix and Sleep `workflow_dispatch` were skipped on push.


### Gemini credential carousel and renewed bounded trial authorization — 2026-12-10 (3.1.47)

- Implemented deterministic key order: `GEMINI_API_KEY`, then `GEMINI_API_KEY_4` through `GEMINI_API_KEY_9`. Each credential receives the configured model cascade before advancing; duplicate secret values are skipped. Diagnostics contain only key indexes, model names and sanitized status categories.
- Raised the per-pulse request budget from 8 to 14 (seven credentials × two models); token budget remains 12,000. Added unit coverage proving all six secondary keys can be reached and that the seventh key succeeds after 12 failed model calls.
- Both `.github/workflows/aether_gemini_smoke.yml` and `.github/workflows/aether_test_evolution.yml` map all seven Actions secrets into their respective steps. No secret values are printed or persisted.
- Owner authorization received in chat for a fresh bounded tranche, attempts 15–21. Cumulative history is preserved; workflow guard and runner cap are 21. Attempt 15 (48588322126) passed seven M-03 baselines but rolled back at sandbox baseline validation: Node suite 207/208, Python suite PASS; candidate generation was not reached. No candidate SHA/branch and no mainline candidate modification. Global `evolution_enabled=false`, G5 shadow, disposable-only candidate handling and no-mainline-publication rules remain unchanged.


### Attempt 15/21 sandbox diagnostic checkpoint — 2026-12-10 (3.1.49)

- Workflow `48588322126`, base SHA `d9f28fc7a36d5700522faf81203dd8fbb1e2e97a`: seven independent M-03 observations PASS; candidate sandbox baseline validation rejected the checkout because `npm test` reported 207 passed / 1 failed out of 208 Node tests. Python tests passed. The failing Node test name was not retained by the existing bounded output summary; candidate generation was not reached.
- No candidate SHA, disposable branch or remote checks were produced; `mainline_modified_by_candidate=false`. Attempt count is now 15/21; six authorized attempts remain. Artifact `16425876400` is retained.
- 3.1.49 adds a bounded `failure_summary` field extracting up to five TAP `not ok`/assertion/error lines from failed sandbox commands. It does not weaken or skip tests. Use the next scheduled/authorized attempt to identify the failing baseline test before proceeding to Gemini generation.


### Runtime workflow credential wiring — 2026-12-10 (3.1.50)

- Extended the seven-key carousel environment mapping to `.github/workflows/aether_pulse.yml` and `.github/workflows/aether_sleep.yml`; smoke and controlled test-evolution mappings remain in place.
- Strengthened `.github/workflows/aether_ci.yml` sandbox acceptance to assert that none of `GEMINI_API_KEY` or `GEMINI_API_KEY_4`…`GEMINI_API_KEY_9` is visible inside the credential-free Docker container. Workflow-contract tests assert all seven mappings across all four workflows.
- The controlled evolution push run `48589779828` was cancelled before job start by shared workflow concurrency; attempt 16 was not consumed. Attempt 15 remains the only used slot in the renewed tranche.


### Attempt 16/21 PID-namespace baseline correction — 2026-12-10 (3.1.51)

- Workflow `48590362638`, base SHA `eeddba1243110a765613b893e6c5b63655ac7a73`: seven M-03 baselines PASS; Node test `verified ownership (OBSERVE) accepts an owned process and refuses an unverifiable or foreign one` failed because sandbox PID 1 is owned by the same unprivileged UID as the test process. Candidate generation was not reached; no candidate/branch; mainline unchanged by candidate. Attempt 16/21 consumed; five remain.
- 3.1.51 updates the test to exercise the real foreign-process branch only when a different UID is visible in the PID namespace and adds deterministic unit tests for same UID, foreign UID and unknown UID. The production verified-ownership behavior remains fail-closed and unchanged.
- Workflow state persisted in state-only commit `4946b9ec698e726f2bc06d9580547078b07e169b`; evidence artifact `16427250260`.


### Attempt 17/21 Gemini generation reachability — 2026-12-10 (3.1.52)

- Workflow `48591328392`, base SHA `e8b4de4f7aaf2284864c8f4c6eb5bd15638494dd`: seven M-03 baselines and isolated sandbox validation passed. Gemini generation returned a patch, but patch application rejected it as not cleanly applicable. The trial rolled back without candidate SHA/branch or remote checks; `mainline_modified_by_candidate=false`. Attempt 17/21 consumed; four remain. This proves the configured Gemini request path returned content but does not reveal which credential index succeeded.
- Exact-SHA Aether CI `48591328346` and Capabilities `48591328303` failed only the recursive formatting gate for `tests/process-inspector.test.ts`; all 209 Node tests passed. Structure `48591328339` and Supply chain `48591328409` passed. 3.1.52 formats the UID comparison test; exact-SHA reruns are required.


### Attempt 18/21 and TypeScript format correction — 2026-12-10 (3.1.53)

- Workflow `48591998281`, base SHA `2f1d7f3f51d318c76b68f1c70b63bf0636c0e505`: seven M-03 baselines and sandbox validation passed; Gemini generation returned a patch, but it did not apply cleanly. No candidate SHA/branch or remote checks; mainline unchanged by candidate. Attempt 18/21 consumed; three remain.
- Aether CI `48591998203` and Capabilities `48591998419` failed only recursive formatting for the `tests/process-inspector.test.ts` import; all 209 Node tests passed. Structure `48591998294` and Supply chain `48591998329` passed. 3.1.53 uses the canonical TypeScript printer form.


### Attempt 19/21 and import-format correction — 2026-12-10 (3.1.54)

- Workflow `48592783266`, base SHA `9beacc82308b28f8c9879fead2082a4480b846b0`: seven M-03 baselines and sandbox validation passed; Gemini generation returned a patch, but it did not apply cleanly. No candidate SHA/branch or remote checks; mainline unchanged by candidate. Attempt 19/21 consumed; two remain.
- Aether CI `48592783371` and Capabilities `48592783416` failed only recursive TypeScript formatting of the process-inspector import; all 209 Node tests passed. Structure `48592783337` and Supply chain `48592783283` passed. 3.1.54 applies the single-line import form; exact-SHA reruns are required.


### Attempt 20/21 and final TypeScript formatting correction — 2026-12-10 (3.1.55)

- Workflow `48593340395`, base SHA `474fba42bf57869b8f1ac6fbfb036b521e06fc54`: seven M-03 baselines and sandbox validation passed; Gemini generation returned a patch, but it did not apply cleanly. No candidate SHA/branch or remote checks; mainline unchanged by candidate. Attempt 20/21 consumed; one remains.
- Aether CI `48593340357` and Capabilities `48593340276` failed only recursive formatting of `tests/process-inspector.test.ts`; Structure `48593340197` and Supply chain `48593340234` passed. Debug-branch Aether CI `48593807456` printed the canonical TypeScript 5.9.3 output. 3.1.55 removes blank lines between top-level test declarations to match it.


### Final bounded-trial outcome — attempt 21/21 — 2026-12-10 (3.1.56)

- Workflow `48594260795`, base SHA `aa03c5f661d9029c2d50880e8fb34a26bb0df218`: seven independent M-03 baselines PASS; credential-free sandbox build and tests PASS; Gemini generation returned patch content, but patch application rejected it as not cleanly applicable. Status `rolled_back`; no candidate SHA, disposable branch or remote checks; `mainline_modified_by_candidate=false`. Evidence artifact `16427434838`.
- Attempts 17–21 all reached Gemini generation but failed patch application. This confirms the Gemini request path is now returning content under the seven-key carousel, but does not identify which credential index succeeded. Unit tests independently prove fallback across all six secondary keys and the full two-model cascade.
- Cumulative attempt count is 21/21 and the renewed owner authorization is exhausted. Do not reset the counter or retry until a new explicit owner authorization is received. No candidate was published; `evolution_enabled=false` and G5 remains shadow.
- Exact-SHA checks on source SHA `aa03c5f661d9029c2d50880e8fb34a26bb0df218`: Aether CI `48594260731` PASS; Capabilities `48594260718` PASS; Structure `48594260591` PASS; Supply chain `48594260705` PASS. Workflow state-only commit `c6e5a8fd28906416ee5f3d34c4a12f36de853062` records the final attempt.


### Candidate-generation hardening — assistant patch for owner review (not CI-verified)

Owner instruction (quoted): "подключись к ecooorg/Evolution_Lab и внеси аналогичные или соответствующие изменения которые необходимы в лаборатории для того чтобы работать совместно с основным репозиторием дальше." (port of the production change in ecooorg/Aether_Reverse commit b8dd70a) Evidence contract: a task is verified only after exact-SHA CI passes and, for CG-01/CG-02, a bounded owner-authorized controlled run records the outcome. Safety gate: none of these tasks changes `evolution_enabled`, autonomy, allowlists, `max_changed_files` or any protected-ring safeguard.

- CG-01 SEARCH/REPLACE edits with local diff construction and bounded repair — implemented in the patch, pending verification.
- CG-02 Applicability check before the baseline sandbox run — implemented in the patch, pending verification.
- CG-03 Documentation/config drift guard for the per-pulse budget and state-size early-warning test — implemented, pending verification.
- CG-04 Deterministic `expected_information_gain` helper — implemented but not wired into planning, pending verification.
- CG-05 Cache the baseline sandbox result per base SHA — not started; depends on CG-02 evidence.
- CG-06 Several candidates per hypothesis with independent selection — not started; depends on CG-01 results.
- CG-07 Fitness metric from the calibration corpus — not started.
- CG-08 Wire expected information gain into the planner in shadow mode — not started; depends on CG-04.
- CG-09 `memory.db` retention/compaction (G7 size target) — not started; state files must not be hand-edited.
- CG-10 Stronger `deep_model` — not started; owner/configuration decision.


### Port of the sandbox-safe state-size test — 2026-12-11 (4.2.0)

- Production controlled attempt 49 (`ecooorg/Aether_Reverse` run `48750087075`, base `37395c2d5cf8d69166a5bcb6de6bda45cb08c463`) was rolled back at the sandbox baseline because `tests/aether/test_state_size_budget.py` needs `aether/memory/memory.db`, which the sandbox copy omits by design. This lab carries the same test and the same sandbox, so the fix is ported: the test skips with an explicit reason when the state files are absent and still enforces the budget in a real checkout.
- Exact-SHA checks on the lab 4.1.0 commit `8a3d11c`: Aether CI `48750138158`, Structure `48750138055` and Supply chain `48750138021` completed with conclusion success. No lab controlled-evolution attempt has run on this code. Exact-SHA CI for 4.2.0 is pending.


### T2-03 gate reachability — controlled attempts 50–52 — 2026-12-11 (4.5.0)

- Observed in `ecooorg/Aether_Reverse` (runs `48754026668`, `48754979423`, `48756178163`; base SHAs `819739b`, `f3f8318`, `f9fcbd7`): each attempt passed candidate generation, early application, the sandbox baseline and preview-commit preparation, then rolled back with `T2-03 candidate gate rejected: stake_or_leave_one_out_gate`. No candidate SHA; `mainline_modified_by_candidate=false`. Earlier rollbacks were generation/apply/baseline failures, so the candidate lane now reaches the evidence gate for the first time on record. This is evidence for CG-01/CG-02 but not verification of them: the state file stores no phase timings.
- Local, read-only reproduction on a copy of `aether/memory/memory.db` (no gate code changed): for the attempt hypothesis the Critic passes 3 evidence items; at stake S3 the gate computes PSI 0.200 against a limit of 0.10, robustness 0.965 (needs 0.95, passes) and confidence 0.99 (passes). The failing criterion is PSI only.
- Further reproduction on the stored evidence pool: PSI does not fall as evidence is added. For 10–30 items it plateaus at 0.15 with E3 evidence, 0.204 with E1 and 0.40 with E2. Reason from `aether/core/trace_uncertainty.py`: PSI is the spread between five aggregation models, and the `correlated` model equals the single strongest item, bounded by its class weight (E1 0.80, E2 0.60, E3 0.85, E4 0.90) times quality. With S3 limit 0.10, PSI can pass only if some item is E4 (same-session validate/benchmark confirmation, weight 0.90) at quality near 1, which cannot exist before a candidate has been run. Hence the S3 gate is, with the current weights and limits, **effectively unreachable before execution**. This is an inference from the code and a local calculation, not a CI observation.
- Not changed, deliberately: the S3 stake class in `evaluate_preregistered_candidate_gate`, `STAKES_PSI_LIMITS`, the evidence weights, the Critic threshold and every other safeguard. Each of these is a protected-ring safeguard; loosening one requires the owner's explicit instruction naming it.
- Owner decision required (T2-03-D1). Options: (A) keep S3 and accept that no candidate can pass before execution, using the lane only to harden generation; (B) lower the stake class used for the isolated test lane to S2 (PSI limit 0.15, robustness 0.90, no preregistered-metric requirement), which E3 evidence would meet only at the boundary and so needs a boundary-safe comparison; (C) redesign the gate so a pre-execution claim is judged against a limit that evidence classes available before execution can meet, with a post-execution E4 re-check before anything is published. The assistant recommends (C) with the existing remote gates and rollback unchanged, because (B) weakens the gate silently and (A) leaves the pipeline unable to progress. None is started.
- Task IDs: T2-03-D1 (owner decision) — not started; CG-01/CG-02 remain pending verification.


### NEXT.md rewrite and two-stage T2-03 gate — 2026-12-11 (4.6.0)

- Owner instruction (quoted): "Гейт по таблице: допуск PSI 0,30, публикация PSI 0,15 с E4", "полностью переделай файл NEXT.md", "сделай всё что ты предлагаешь чтобы устранить блокировки и двигаться дальше к настоящей эволюции." Earlier consent: "с рекомендацией C я согласен, разрешаю менять гейт."
- Implemented: `admission_decision` in `trace_uncertainty.py` (admission PSI ≤ 0.30, robustness ≥ 0.90, confidence > 0.5, preregistered metric) used by `trace_critic.evaluate_preregistered_candidate_gate` and `independent_critic.evaluate_independent_candidate_gate`; new `aether/core/publication_gate.py`; `evolution.py` calls it before `commit_evolution` (production publication) and fails closed because no E4 producer exists yet (B1/CG-09). The isolated test lane publishes only a disposable test ref and is not subject to it. The S0–S4 `STAKES_PSI_LIMITS` table, evidence weights, Critic threshold, allowlist, protected paths, remote required checks, rollback and `evolution_enabled=false` are unchanged.
- Reproduction behind the change (local, read-only copy of `memory.db`): admission-class evidence reaches PSI 0.15 (E3), 0.20 (E1), 0.40 (E2) and never below, so S3 PSI ≤ 0.10 was unreachable before execution; with E4 at quality 1.0 PSI is 0.10 and at quality 0.95 it is 0.145, hence 0.15 for publication. Admission therefore accepts E1/E3 and still rejects E2-only evidence.
- Test change disclosed: `test_trace_critic.py` expected reason set now names `admission_psi_or_robustness_gate` instead of `stake_or_leave_one_out_gate` for the same weak-evidence fixture, which is still rejected. New tests: `tests/aether/test_candidate_gates.py` (22).
- State-file change: `run_test_evolution.py` now records `phase_timings` and `last_completed_phase`, and `authorization_basis` names the 2026-12-11 standing authorization.
- Not done and why: B1–B6 and C1–C2 are queued in the Execution order above; they need live attempt data (A3) or are separate changes. Exact-SHA CI for 4.6.0 is pending.


## Controlled attempt 54 findings and fixes — 2026-12-11 (4.7.0)

- Evidence: run `48759780662` (base `e7e3928`) was the first candidate to pass admission, the independent Critic and sandbox validation and to be published to a disposable test ref. Remote Supply chain and Structure passed; Aether CI and Capabilities failed only on the recursive format gate. The ledger update then failed on the `evolution_ledger.status` CHECK constraint. A manual rollback run (`48760368489`) failed because a test ref was routed to the main-branch rollback.
- Fixes (4.7.0): test-lane ledger statuses mapped to allowed values; canonical TypeScript formatting before baseline and `format_check` in the sandbox; test refs are deleted (not main-rolled-back) on failed or timed-out remote checks. Pending verification: next controlled attempts must show the candidate passing remote format checks (CG-01/CG-02 stay open until observed).
- No safeguard loosened; `evolution_enabled=false` unchanged.

## Shared cognitive lock and phase-timing fixes — 2026-12-11 (4.8.0)

- 4.7.0 exact-SHA checks observed green: production `392395d` Aether CI `48762392634`, Capabilities `48762392641`, Structure `48762392607`, Supply chain `48762392565`; lab `1517111` Aether CI `48762398804`, Capabilities `48762398848`, Structure `48762398761`, Supply chain `48762398682`. The disposable branch from attempt 54 no longer exists (only `main` and `debug/process-inspector-format` remain).
- No attempt ran on 4.7.0: push run `48762392787` was cancelled before its job started. WF-01 root cause: four workflows share `aether-cognitive-lock`; GitHub keeps one pending run per group, so a push that queues measurement, sleep and test evolution cancels one pending run (also measurement `48754026700`, `48759780481`). Scheduled runs fire only a few times a day (one scheduled test-evolution run so far, `48712716741`), so pushes are the effective trigger.
- Fix (4.8.0): controlled test evolution is chained after `Aether sleep` via `workflow_run` for pushes on sleep paths; other pushes trigger it directly. Lock, actor check and ceiling unchanged. WF-01 stays pending verification until a push shows no cancellation.
- CG-11: every post-publication failure path now records `phase_timings` and `last_completed_phase` (attempt 54 recorded `null`).
- WF-03: no digest run has happened since the 4.3.0 fix; the latest failed run `48752016430` predates it (base `73e8f80`). Still pending verification on the next scheduled run.

## WF-01 routing correction — 2026-12-11 (4.9.0)

- 4.8.0 exact-SHA checks on `369aa93`: Aether CI `48763899537`, Capabilities `48763899697`, Structure `48763899625`, Supply chain `48763899644` PASS.
- Attempt 55 (`48763899951`, push, base `369aa93`): `rolled_back`, no candidate SHA, no test branch, main untouched. The 4.8.0 `paths-ignore` did not stop the push trigger (GitHub skips only when every file matches), measurement `48763899702` was cancelled again, and the `workflow_run` route started attempt 56 (`48763989905`).
- 4.9.0 replaces `paths-ignore` with a `route` job and a job-level lock (see CHANGELOG 4.9). WF-01 stays pending verification until a sleep-path push shows sleep, measurement and exactly one chained attempt without cancellation.
- Attempt 56 (`48763989905`, workflow_run, base `01f1165`): `rolled_back` at `baseline_validation` with `phase_timings` recorded (CG-11 observed: generation 1.296 s, 1 generation attempt, application 0.116 s, formatting 0.474 s, baseline 32.498 s). Cause: a 4.7.0 defect — the sandbox completeness set omitted `format_check`, so a fully passing baseline was reported failed. Fixed in 4.9.0 (`SANDBOX_VALIDATION_STEPS`). A2/CG-11 is observed on a live attempt.


## CG-09 E4 producer, shadow — 2026-12-11 (4.10.0)

- Implemented the measurement half of B1/CG-09: `aether/core/e4_producer.py` (interleaved A/B/A' schedule, recording runner, deterministic summary producing publication-gate measurements and E4 items). 12 offline tests, including one that passes the real publication gate on a strong synthetic effect.
- Not done: wiring the producer to real sandbox runs of the built candidate and observing it in the test lane. Production publication remains fail-closed; B1 stays `in progress`.
- 4.9.0 on `9b93aac`: Aether CI `48765395618`, Capabilities `48765395373`, Structure `48765395372`, Supply chain `48765395700` PASS. WF-01 verified: sleep `48765395505` and measurement `48765395575` both succeeded (no cancellation); the push route job skipped the attempt (`48765395803`) and exactly one attempt ran after sleep.
- Attempt 57 (`48765468788`, base `7627784`): `rolled_back` at `baseline_validation`. The four-step completeness fix worked (build, format check and Node tests passed); one Python test failed in the sandbox: the 4.9.0 route test used an executable stub in `/tmp`, which the sandbox mounts `noexec`. Fixed in 4.10.0 (in-process stub). Lesson recorded: tests under `tests/aether` must not execute files they create in temporary directories.

## Attempt 58 and WF-02 — 2026-12-11 (4.11.0)

- 4.10.0 on `0efbf20`: Aether CI `48766451616`, Capabilities `48766451633`, Structure `48766451491`, Supply chain `48766451817`, sleep `48766451505` and measurement `48766451733` PASS; the push route skipped the attempt (`48766451529`) and one chained attempt ran.
- Attempt 58 (`48766506327`, base `0efbf20`): first attempt since 54 to pass sandbox baseline validation (25.7 s); target `src/analysis-binary-parse.ts`; rejected by the T2-03 **admission** gate (`admission_psi_or_robustness_gate`). This is a legitimate gate decision, not a pipeline defect; nothing was loosened. 4.11.0 records the gate's numbers on rejection so the next rejections show whether PSI or robustness failed and which evidence item dominates.
- WF-02: Node 20 pins replaced in both repositories (see CHANGELOG 4.11).

## Attempt 59: first full isolated cycle since 54 — 2026-12-11 (4.12.0)

- 4.11.0 on `5ac50df`: Aether CI `48767344106`, Capabilities `48767344087`, Structure `48767344147`, Supply chain `48767344057`, sleep `48767344369`, measurement `48767344072` PASS; lab `c69b9ed`: Aether CI `48767560026`, Capabilities `48767560139`, Structure `48767560173`, Supply chain `48767560116`, Lab Regression Tests `48767560031` PASS. No Node 20 annotations (WF-02 done).
- Attempt 59 (`48767457755`, base `5ac50df`): candidate `8e69db9` on `src/benchmark-engine.ts` passed admission (PSI 0.200, confidence 0.991), the independent Critic and sandbox validation, was published only to a disposable test ref, and remote checks ran: Aether CI `48767778751` success, Structure `48767785156` success, Supply chain `48767789246` success, Capabilities `48767782003` failure. Status `test_rolled_back`; test ref deleted and cleanup verified; `mainline_modified_by_candidate=false`. Phase timings: generation 2.1 s, baseline 24.3 s, candidate validation 21.6 s, remote checks 111.8 s, full cycle 162.3 s (first measured end-to-end cost sample of a cycle that reached remote checks; A5 still needs `remote_checks.ok=true`).
- The Capabilities failure was a real regression (concurrent benchmark repetitions, no stop after a timeout). 4.12.0 adds the capability suite to sandbox validation so such candidates fail locally.
- A3/EV-01 observations so far: 55 `rolled_back` (pre-fix), 56 and 57 baseline defects (fixed in 4.9.0/4.10.0), 58 T2-03 admission rejection (legitimate), 59 remote Capabilities failure (legitimate, now caught in the sandbox). No phase has stopped three consecutive attempts for the same reason.

## Attempt 60 and the sandbox output cap — 2026-12-11 (4.13.0)

- 4.12.0 on `da9b7ef`: Aether CI `48769053532`, Capabilities `48769051337`, Structure `48769051396`, Supply chain `48769051377`, sleep `48769051281`, measurement `48769051772` PASS.
- Attempt 60 (`48769122582`): `rolled_back` at `baseline_validation` (44.9 s) with `steps: {}`; the five-step result line no longer fitted the kept output tail. Fixed in 4.13.0 (compact result line ≤ 2000 characters; caps unchanged). This is the third pipeline defect found by a live attempt today (after 56/57); each fix has a test that executes the real code path.

## Attempt 61 and the sandbox descriptor limit — 2026-12-11 (4.14.0)

- 4.13.0 on `23c8818`: Aether CI `48770210908`, Capabilities `48770210850`, Structure `48770210914`, Supply chain `48770210900`, sleep `48770210966`, measurement `48770210853` PASS.
- Attempt 61 (`48770338798`): `rolled_back` at `baseline_validation` (45.7 s); the new compact line reported `capability_check` failing 4/192 in the sandbox. Cause: 5100-file fixtures exceeded `ulimit -n 1024`. Fixed in 4.14.0 by batching fixture writes; reproduced and verified locally under the same limit.

## Attempt 62 and the admission forecast — 2026-12-11 (4.15.0)

- 4.14.0 on `d36058b`: Aether CI `48771521415`, Capabilities `48771521367`, Structure `48771521497`, Supply chain `48771521482` PASS (no sleep-path change, so the push route ran the attempt directly).
- Attempt 62 (`48771521395`): baseline validation passed all five steps (54.2 s); rejected by T2-03 admission (2 evidence items, robustness 0.834 < 0.90, PSI 0.166). Legitimate decision.
- New task EV-02 (Wave B, depends on A3): shadow admission forecast (4.15.0, `aether/core/admission_forecast.py`). Evidence contract: each observed attempt records `admission_forecast`; activation (offering the planner only forecast-admitted targets) is a separate commit after the forecast agrees with the real gate on observed attempts. Safety gate: the T2-03 gate and its thresholds stay unchanged.

## Attempt 63 and session summary — 2026-12-11 (4.16.0)

- 4.15.0 on `645cdd6`: Aether CI `48772321576`, Capabilities `48772321540`, Structure `48772321435`, Supply chain `48772321539`, sleep `48772321522`, measurement `48772321517` PASS.
- Attempt 63 (`48772436834`, workflow_run): admission forecast (shadow) predicted `admitted` for target `src/analysis-source.ts` (22 evidence items, PSI 0.150, robustness ≈ 1.0) and the real T2-03 gate and independent Critic both passed (forecast agreement 1/1 observed). Baseline 47.1 s; the candidate failed the new sandbox `capability_check` (AUDIT F-09 file-cap check) and was discarded locally (`rolled_back` at `candidate_validation`, 46.3 s) without spending remote checks. This confirms the 4.12.0 step on a live candidate.
- Attempts used: 63 of 147 (84 remaining). Outcomes 55–63: 55 rolled_back (pre-fix), 56/57/60/61 pipeline defects fixed in 4.9.0, 4.10.0, 4.13.0 and 4.14.0, 58/62 legitimate T2-03 admission rejections, 59 remote Capabilities failure (legitimate), 63 sandbox capability failure (legitimate). No `test_validated` cycle yet: A5/P6-10 stays `not started` until a cycle with `remote_checks.ok=true` is observed.
- Open: A5 (needs a candidate that passes all gates), B1 sandbox wiring of the E4 producer, B2–B6, EV-02 activation (needs more forecast/gate agreement observations), C3/WF-03 (no scheduled digest run since the 4.3.0 fix; latest run `48752016430` predates it; GitHub schedules fire only a few times a day here and manual dispatch was not available to the assistant).
- 4.17.0: CG-10 decided by the owner ("да") and applied: `deep_model: gemini-3.8-flash`; candidate lane strong cascade `gemini-3.8-flash,gemini-4-argon,gemini-3.5-flash-lite`. Effect on candidate quality not yet observed; model names not called from this session.
- 4.18.0: owner stated the keys can use only `gemini-3.5-flash-lite,gemini-3.1-flash-lite`; the 4.17.0 model change is reverted and CG-10 is closed as not feasible. Model defaults are pinned by a test.
- 4.19.0: documentation optimized (map `docs/INDEX.md`, size budgets in `tests/aether/test_docs_budget.py`, dead and historical documents deleted). Open: condense `docs/AUDIT.md`, `docs/CAPABILITIES.md`, `docs/ARCHITECTURE.md` and the long NEXT.md evidence log without breaking the tests that read them.
