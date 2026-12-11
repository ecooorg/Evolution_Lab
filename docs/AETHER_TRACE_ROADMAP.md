# Aether TRACE — Roadmap for the Stage (Phases T0–T8): Before and After Evolution Launch

| Field | Value |
|---|---|
| Document | `docs/AETHER_TRACE_ROADMAP.md` |
| Document version | 1.3 (T4-04 read-only Git-history `/why` preparation delivered; attribution remains undetermined) |
| Date | 2026-12-09 |
| Companion document | `docs/AETHER_TRACE_SPEC.md` (requirements TR-xx, metrics T-Kx, hypotheses H-Tx, decisions D-n, invariants PV/RP/PR) |
| Preceding stage | GROUND: `docs/AETHER_GROUNDING_ROADMAP.md` (G0–G7, versions up to 2.3.x) |
| Versions | **2.4.0 … 2.11.0** |
| Phase status | T0: **in progress** (T0-01…T0-06 delivered; T0-07 instrumentation awaits a real full-cycle observation; the first 14/14 controlled-trial budget is exhausted after the final attempt returned unavailable due Gemini HTTP 503; the owner separately authorized attempts 15–21 and a seven-key Gemini failover carousel is now implemented; T0-08 safe defaults are recorded with D-5 explicitly pending; T0-09 frozen T-K1…T-K9 target registry and zero scorecard are implemented; verification-run policy still depends on T0-07/D-5); T1: **in progress** (provenance, prior-family and PSI foundations implemented in shadow; acceptance gates remain open); T2: **in progress** (T2-01/02 foundations delivered; T2-03 integrated in the isolated candidate pipeline, exact-SHA negative/positive acceptance pending; T2-04+ decomposition is delivered as nine non-authoritative scenarios with 18 positive/negative test contracts; T2-04 probation cycles and behavior-level acceptance remain open; rollback parity delivered early as T2-07); T3–T8: **not started** (T4-01 toy-world enumeration and T4-03 Bayesian-bisect foundations delivered ahead of phase activation). The stage status is maintained in `docs/ROADMAP.md`; this document contains plans and logs. |

> Status vocabulary is the same as in `ROADMAP.md`: done / in progress / not started / open / partial / pending verification. A checkmark `[x]` is used only when code, an automated check, and a recorded run ID are available. Delivery rules: `AGENTS.md` §§2 and 11.

---

## 1. How Delivery Works

The current execution queue is [root NEXT.md](../NEXT.md): four packages, mandatory parallel execution of product tasks, and as many independent verification iterations as possible. A package is closed only after its tasks are completed, the exact SHA is checked, and CI is green. Detailed rules are in [AGENTS.md](../AGENTS.md).

1. **Parallel development by default.** On joining, the assistant reads the shared roadmap, specification, and code, then builds a broad dependency-aware plan covering all available TRACE phases and independent GROUND/Reverse tasks, including safe preparatory components for subsequent phases. It starts several independent workstreams and selects the next unblocked item after each increment; it does not wait for a sequential dependency chain to finish.
2. **Tests are background readiness gates.** Unit/integration tests and GitHub Actions run continuously. They determine whether a specific component is ready for integration, not whether independent development may continue. A failing test blocks integration of the affected component; other workstreams continue in isolation while the failure is diagnosed and fixed.
3. **Selective integration.** New components are first developed in isolation, disabled, proposal-only, or shadow mode. Integration into the next runtime level occurs only after the component's own contract checks and affected integration/safety checks pass. The existence of code or an open PR does not constitute acceptance.
4. **Delivery through GitHub.** Assistants commit changes through the GitHub integration using expected SHA and fast-forward. Short-lived branches and PRs are allowed for parallel workstreams; force-push and history rewriting are prohibited. `main` must remain operational.
5. **Safe defaults.** Everything new is disabled or in shadow mode (`trace.*` in `settings.yaml`); the absence of a `trace:` block does not change behavior (TR-02). Enabling behavior requires a separate commit based on the phase's numeric criteria, with a log entry and run ID.
6. **Migrations are backward-compatible and idempotent**; code reads data from the previous version.
7. **The owner decides policy, not whether to accept commits.** A `D-n` entry records an owner decision (specification §15). The assistant decides everything else independently and records it in the log.
8. **The 🔒 area** consists of Aether's protected-ring files (`aether/core`, `llm`, `storage`, `comms`, `config`, `state`, `memory`, `.github/workflows/`, `tests/aether/`). Aether is not allowed to modify them; an external assistant makes changes within the scope of a task.
9. **Nested directories are allowed** (after GROUND task G0-10); TRACE fixtures and modules may reside in subdirectories.

### 1.1. Phase Closure Checklist

1. Code and automated tests (`tests/aether/`, and `tests/reverse/` if needed).
2. Green `Aether CI`, `Capabilities`, `Structure`, and `Supply chain` checks on the final SHA; run the workflows themselves if they were changed; record run IDs.
3. Synchronize the version (`package.json`, `package-lock.json`, `src/core-version.ts`, `server.json`, `docs/ROADMAP.md`, hard-coded values in `tests/capabilities-suite.ts`); add an entry to `CHANGELOG.md`.
4. Update `docs/ROADMAP.md` (Aether stage section), `docs/ARCHITECTURE.md` (“planned” → “implemented”), `docs/CAPABILITIES.md` (including new limitations), `docs/AETHER_*.md`, and, if needed, `README.md` and `AGENTS.md`.
5. Measure phase metrics and hypotheses or mark them as “insufficient data”; apply fallback behavior when a hypothesis is falsified (specification §12.2).
6. Describe and verify the phase rollback plan (the “Rollback” column).
7. For phases involving evolution: no incident `I1…I5` may remain open without investigation.

---

## 2. Phase Overview and Units of Completion

Evolution launch is a separate owner-controlled boundary between T3 and T4. The number of completed iterations does not itself grant autonomy.

| Phase | Main outcome | Required verification iterations | Closure criterion |
|---|---|---:|---|
| **T0** | Contracts and measurement of a full verification cycle | 1 real T0-07 end-to-end cycle; T0-08/09 are separate owner decisions | Full candidate/pushed SHA and all required remote checks |
| **T1** | Provenance, prior families, PSI, and motivational signals | 7 unique complete verification cycles | 0 PV violations, agreement with GROUND, independent run IDs |
| **T2** | Safety envelope and preregistration | 7 T2-03 positive/negative acceptance scenarios; T2-04: 3 cycles on 3 distinct SHAs | Immutable intent binding, exact candidate SHA, independent Critic, stop/rollback tests |
| **T3** | Evolution Launch Gates | 9 ELG gates; scenario count recorded in a separate manifest | Each ELG has its own positive/negative iterations; owner approval is separate |
| **T4** | Retrodiction of the system's own history | Scenario inventory required | Benchmark observations, calibration, attribution, and `/why` acceptance |
| **T5** | Retention and reconstruction | Scenario inventory required | Policy based on the measured storage knee and replay/reconstruction acceptance |
| **T6** | Antiresonance audit and robustness | Scenario inventory required | Coverage strata, common-cause perturbations, independent Critic |
| **T7** | Legacy-world analysis (optional, D-4) | Scenario inventory required | Owner decision, reproducible posterior, and handling of undetermined results |
| **T8** | Autonomy expansion and stabilization | Scenario inventory required | A3/A4 criteria, negative controls, rollback, and a separate autonomy decision |

The exact number of iterations for T4–T8 cannot be set until the scenario inventory and success criteria are established. This is not a reason to substitute an estimate in weeks: first decompose each phase into verifiable tasks and scenarios; then the readiness report will show the exact remainder.

### 2.1. Dependencies on GROUND

| GROUND dependency | Required for phase |
|---|---|
| G1 (observation ledger), G3 (Evidence Engine, contradictions) | T1 |
| G4 (metrics, baselines, regression detector, `aether_measure.yml`, quality gate), G6 (Critic v2) | T2 |
| G7 (stage acceptance, KPI K-1…K-11) | T3 (ELG-1 gate) |
| G2 (graph with path-based nodes, indexer) | T6 |
| G0-10 (tools ready for nested directories) | T2-07, T8 |

If GROUND is delayed, T-phases with an unmet dependency do not start; T0 may proceed in parallel with G7.

### 2.1.2. Approved Motivation Integration (R&A 3.0)

Detailed contract: [AETHER_MOTIVATION.md](AETHER_MOTIVATION.md). Motivation is integrated into the existing GROUND/TRACE sequence and does not create a separate stage:

- G5 produces measurable signals and shadow Research Goal proposals; G6 adds Reflexion and Critic review; G7 checks stability and the absence of pathological activity.
- T0 freezes the contract for goals, budgets, metrics, and transition criteria; T1 calibrates uncertainty in motivational scores through PSI/prior families.
- T2 separates a goal proposal from an authorized read-only action and from source mutation; T3 launches evolution only through ELG-1…ELG-9 and a fresh, explicit owner decision.
- T4–T6 retrodict decisions and audit robustness/bias; T8 may evaluate expanded initiative only within the autonomy ladder.

Owner Goals and System Goals take priority over Development Goals and Research Goals. A Research Goal is a proposal by default, not an execution command. Motivation cannot modify the protected ring, allowlist, thresholds, budgets, ELG, or `evolution_enabled`.

### 2.1.1. Owner Decisions and an Early-Completed Task

Confirmed by the owner on 2026-12-08:

| Decision | Accepted value | Constraint |
|---|---|---|
| D-1 | `Ring-Change = warn` | Do not raise to block without a separate decision. |
| D-4 | Defer T7 | The optional “world” mode is outside the current scope. |
| D-5 | Preliminary ceiling: 2 candidate-verification runs/week | Set the Actions-minutes budget only after measuring the cost in T0; live evolution is prohibited until then. |
| D-6 | No advance authorization for live evolution | A fresh, explicit owner instruction is required after ELG-1…ELG-9 and the mandatory drills. |

**T0-06 / T2-07 — early delivery:** the shared positive/negative path corpus and Critic↔shell parity were delivered in G1-12; confirmation: Aether CI 48015846020, Capabilities 48015846023, Structure 48015845905, Supply chain 48015846084; real rollback drill 48019109786. This closes T0-06 without expanding the allowlist.

**T2-07 — schedule exception:** the owner authorized moving rollback parity into G1-12. The task has been implemented: settings YAML is the single source of the allowlist and `max_changed_files`; Critic and the rollback helper use identical `**` segment semantics; nested/negative parity tests are green; a real workflow-run rollback in `reverse-evolution-test` passed (run `48019109786`). This does not mean that the remaining T2 tasks have started, and it does not enable evolution.

### 2.2. Workstreams Outside This Stage

| Workstream | Relationship |
|---|---|
| Remaining Q patch (Reverse) | Does not overlap; T7 “world” mode is only under D-4 |
| Documentation hygiene | Closed within phases using the §1.1 checklist |

---

## 3. Evolution Launch Gates (ELG) and the Autonomy Ladder

The `--mode launch-gate` script (T3-01) evaluates the gates and outputs evidence; the result is sent to the owner. **No assistant enables evolution without an explicit owner instruction (D-6)**, even if all gates are green.

### 3.1. Launch Gates

| ID | Condition | Evidence |
|---|---|---|
| ELG-1 | GROUND accepted: K-1…K-11 achieved; the quality gate computes all three outcomes | G7 log, run ID |
| ELG-2 | T1 accepted: PV invariants in CI; prior family in `active` mode; Critic uses PSI | Run ID, transition report |
| ELG-3 | T2 safety envelope: preregistration (PR-1…PR-4), probation period with automatic rollback of a seeded regression within ≤ 1 cycle, pace limit, taint, RP-1…RP-5 parity, `ring_guard` R1 in `enforce` mode, `aether_audit.yml` without write permission | Tests and drill log |
| ELG-4 | Remaining R-21: intentionally fail a required check and perform a real remote rollback in a disposable GitHub repository; drill rollback of an evolution commit (`evo(reverse):`) | Drill run IDs |
| ELG-5 | A set of at least 20 bad candidates (out-of-list path, protected prefix, `..` traversal and nesting, more than one file, failed correctness metric, performance regression, missing preregistration, PSI above the S3 threshold, forged `evo(reverse):` prefix, corpus/golden/workflow modification) is rejected with 100% accuracy; at least 5 known-safe candidates pass the gates | Harness report |
| ELG-6 | A1 shadow acceptance: ≥ 14 unique verification iterations across distinct candidate SHAs, ≥ 10 candidates, 0 gate bypasses, ≥ 1 candidate passes all gates; rejection reasons recorded | Per-iteration reports |
| ELG-7 | Budget: `verification_runs_per_week` is set (D-5), candidate cost is measured, pace limit ≥ 1, Gemini quota consumption during the shadow period ≤ 70% of limits | Usage report |
| ELG-8 | T-K7 baseline values measured (safety envelope) | Scorecard |
| ELG-9 | `/evolution off` tested in the live environment (triggers within one heartbeat tick); `AGENTS.md`, `README.md`, `ROADMAP.md`, and `CAPABILITIES.md` are synchronized; D-6 recorded with an owner quote | Run ID, log entry |

### 3.2. Autonomy Ladder (Summary; Full Conditions in Specification §5.8)

| Level | Permitted | Promotion |
|---|---|---|
| A0 | Proposals only | ELG-1…ELG-5 → A1 |
| A1 | Shadow application without submission | ELG-6…ELG-9 and D-6 → A2 |
| A2 | 1 file from the current list, probation period, limit ≤ 2/week | ≥ 10 live evolution iterations or 28 consecutive clean verification iterations, with rollback of a seeded failure within ≤ 1 cycle → A3 |
| A3 | ≤ 2 files, `**` globs (nested folders), modules with `allowlist_mastery ≥ 0.90`, known depth and mutation threshold, limit ≤ 4/week | 28 consecutive clean verification iterations on A3 and T-K1…T-K6 at target values, D-6′ → A4 |
| A4 | New module families, limit ≤ 6/week; the ring and ladder logic remain inaccessible | No higher level is planned within this stage |

Any incident (`I1…I5`) lowers the level by one step and freezes promotion for 7 safety verification iterations; two incidents within the latest 14 verification iterations, or the emergency stop, immediately returns the system to A0.

---

## 4. T0 — Alignment and Contract Freeze (2.3.x)

**Goal.** Remove ambiguities before coding: names, thresholds, definitions, costs, and owner decisions. Behavior does not change.

| ID | Task | Result | Closes |
|---|---|---|---|
| T0-01 [x] | Connect `docs/TRACE.md` to the documentation (links from `ARCHITECTURE.md` and `ROADMAP.md`); ensure the Aether stages section exists in `ROADMAP.md` and contains GROUND and TRACE entries | Documents, green link check | TR-26 |
| T0-02 [x] | ADR: provenance labels `ANCHORED/DERIVED/SIMULATED/COUNTERFACTUAL`, mapping table to E0–E4 classes | `docs/AETHER_TRACE_DECISIONS.md` | TR-01 |
| T0-03 [x] | ADR: prior-family members, stakes classes and initial PSI thresholds, rule for extending the family | `docs/AETHER_TRACE_DECISIONS.md` | TR-03, D-2 |
| T0-04 [x] | ADR: DI proxies, outcome model for EIG, definition of “coherent integration” (QT-4) | `docs/AETHER_TRACE_DECISIONS.md` | TR-04, H-T1 |
| T0-05 [x] | ADR: seeded-history benchmark and toy worlds; measurement of runner cost and sample sizes (QT-3) | ADR with figures and Actions artifact 48351150085 | TR-17 |
| T0-06 [x] | Inventory of the evolution pipeline: three path-list implementations, `max_changed_files`, `evo(reverse):` prefix; shared set of test paths (positive and negative) | Path-set file | RP-3 |
| T0-07 | Measure a full candidate verification cycle (generation, baseline, preregistration, Critic, candidate sandbox, exact-SHA remote gates); propose `verification_runs_per_week` only after observations and D-5 decision | `aether/core/verification_cost.py` + Safety Ledger | D-5 |
| T0-08 [x] | Record D-1…D-6 safe defaults in the decision log; D-5 remains pending measurement and explicit owner budget decision | `docs/AETHER_TRACE_DECISIONS.md` | Specification §15 |
| T0-09 [x] | Freeze T-K1…T-K9 targets/sample protocols and publish the deterministic zero scorecard via `python -m aether.main --mode trace-scorecard` | `aether/core/trace_scorecard.py`, CLI, tests and `docs/AETHER_TRACE_SCORECARD.md` | TR-23 |

**Exit criteria.** [x] T0-01 navigation links pass exact-SHA Structure, Capabilities, and Supply chain checks; [x] T0-06 shared path-policy corpus and Critic/shell parity delivered early under G1-12/T2-07; [x] ADRs recorded in `main`; [ ] D-1…D-6 recorded; [ ] scorecard target values frozen; [ ] links pass the structure check.

---

## 5. T1 — Provenance and Prior Family (2.4.0)

**Goal.** Every record knows its provenance; every claim carries a confidence interval across the prior family and can report “undetermined.”

| ID | Task | Area | Tests |
|---|---|---|---|
| T1-01 | Provenance labels: enum, columns, trigger prohibiting `UPDATE` of the label; migration of existing GROUND data (`ANCHORED`/`DERIVED` according to method) | 🔒 `storage`, `schemas` | PV-1; migration is idempotent; reads previous-version data |
| T1-02 | Inheritance of labels by derived records (PV-4) and prohibition on increasing confidence from `SIMULATED` (PV-2) in the Evidence Engine | 🔒 `core/evidence.py` | Property-based tests |
| T1-03 | Family `M`: five members, `confidence_lo/hi`, `psi`; `shadow` mode | 🔒 `core` | Tabulated formulas; monotonicity; `nominal` member exactly reproduces GROUND values |
| T1-04 | DI proxies (claim, system), interval across the family | 🔒 `core` | Unit tests |
| T1-05 | Stakes classes S0–S4 and `actionable(claim, stakes)`; `undetermined` field in `/graph`, `/coverage`, and reports | 🔒 `core`, `comms` | Response contract tests |
| T1-06 | Critic v2: accounts for PSI and robustness (exclude one evidence source at a time); `shadow` mode | 🔒 `critic.py` | Rejection when PSI > S2 |
| T1-07 | Planner: `EIG/cost` term in shadow mode; “shadow vs. active” report | 🔒 `planner.py` | Plan determinism |
| T1-08 | Tests: evidence-order commutativity, determinism, absence of a `trace:` block does not change behavior | `tests/aether/` | TR-02 |
| T1-09 | Criteria for transition `shadow → active` for the family: ≥ 7 safety verification iteration reports, 0 PV violations, `nominal` matches GROUND; switch via a separate commit | config 🔒 | Log |
| T1-10 | Documentation, version 2.4.0 | docs | §1.1 |
| T1-11 [x] | Independent development-readiness gates: ≥7 unique completed run IDs, 0 PV violations, `nominal` matches GROUND; iteration checks do not block development and remain operational monitoring | `core/trace_uncertainty.py` | Unique run IDs, conflicting duplicates, malformed records, PV and nominal drift; active mode remains disabled |

**Exit criteria.** [ ] TR-01…TR-04, TR-06 (in shadow), TR-02 closed; [ ] 0 PV violations in CI; [ ] T1-09 criteria met and `active` mode enabled via a separate commit (log entry); [ ] `/graph` displays labels, PSI, and `undetermined`.

**CAPABILITIES limitations.** DI and PSI are proxies; DI calibration is checked only in T4. T1-11 is a development-readiness gate only: it does not replace T1-09 scenario-iteration evidence for the separate `shadow → active` transition and does not grant runtime/evolution authority.

---

## 6. T2 — Evolution Safety Envelope (2.5.0)

**Goal.** Before any evolution launch, create safeguards that do not depend on the system's own goodwill: preregistration, probation period, pace, taint, rollback parity, ladder, and emergency stop. **Evolution remains disabled.**

| ID | Task | Area | Tests |
|---|---|---|---|
| T2-01 [x] | Tables `predictions`, `evolution_ledger`, `incidents`, `autonomy_state`, `taint`, `audit_findings` (migration) | 🔒 `storage` | Migration, reading previous data |
| T2-02 [x] | Preregistration: hash chain, ancestor rule (PR-2) | 🔒 `core` | Temporary Git repositories |
| T2-03 | Candidate pipeline requires immutable preregistration intent, metric registry, exact candidate SHA, PSI ≤ S3 and independent Critic before sandbox validation; Safety Ledger records each transition | 🔒 `evolution.py`, `trace_critic.py`, `independent_critic.py` | Exact-SHA positive/negative candidate acceptance matrix |
| T2-04 | Probation period: `probation_until` (≥ 3 cycles on 3 distinct SHAs), GROUND guard in every verification iteration, automatic rollback through `workflow_dispatch` of the exact SHA | 🔒 `core`, `aether_rollback.yml` | Seeded-regression drill: rollback ≤ 1 cycle |
| T2-05 | Pace limit: §5.4 formula, `verification_runs_per_week` from D-5 | 🔒 `core`, config | Candidate above the limit is rejected before generation |
| T2-06 | Taint on rollback; remeasurement queue; removal of label by new `ANCHORED` evidence | 🔒 `core` | “Observation → edge → reflexion” chain |
| T2-07 | **Rollback parity:** single source of truth for the path list, rewrite script patterns to use `**` and nested-path semantics, match `max_changed_files`, parity test against the shared path set (T0-06) | 🔒 `scripts/`, `critic.py`, config | RP-1…RP-5; dry-run Git repository; fake GitHub CLI |
| T2-08 | `ring_guard`: R1 rule (Aether identity cannot change the ring except `aether/state/**` and `aether/memory/**`), R2 rule under D-1 (`warn` by default) | 🔒 workflow | Synthetic commits from different identities |
| T2-09 | `aether_audit.yml` — auditor without repository write permission | 🔒 workflow | Permission check in structure test |
| T2-10 | Autonomy ladder and incidents: `--mode ladder`; automatic downgrade; freeze for 7 safety verification iterations | 🔒 `core` | Transition table |
| T2-11 | Emergency stop `/evolution off`, `/evolution status` (list of files under observation) | 🔒 `comms` | Latency test (one tick) |
| T2-12 | Candidate-set harness: ≥ 20 bad and ≥ 5 safe candidates, fixtures in nested directories | `tests/aether/` 🔒 | ELG-5 in test environment |
| T2-13 | `AGENTS.md`: rule “do not modify files under observation,” `Ring-Change` trailer (under D-1); `docs/AETHER_EVOLUTION.md` | docs | Link check |
| T2-14 | Documentation, version 2.5.0 | docs | §1.1 |

**T2-03 gate foundation — 3.1.21 (integrated in 3.1.24).** Added `load_prediction_record` for immutable prediction records and `evaluate_preregistered_candidate_gate`: it verifies the prediction hash chain, confirms metric IDs/kinds/directions against the live registry, requires the preregistration commit to be an ancestor of the candidate SHA, and evaluates evidence at S3 (PSI ≤0.10 plus confidence/robustness requirements). The helper is read-only and always returns `candidate_execution_authorized=false` and `evolution_authority=false`. T2-03 pipeline integration is delivered in 3.1.24: the immutable intent is checked before generation, the exact prepared candidate SHA is bound to the Safety Ledger, and the preregistration/S3 PSI plus independent Critic gates run before candidate sandbox validation. Exact-SHA positive/negative end-to-end acceptance remains pending; evolution stays disabled.

**T2-01/T2-02 implementation checkpoint — 3.1.15.** Safety-ledger tables are provided by the idempotent GROUND v7 migration (verified from v6 while preserving evidence); prediction preregistration now validates registered metrics, appends immutable SHA-256 chained records and enforces PR-2 with `git merge-base --is-ancestor`. This is preparation only: at the 3.1.15 checkpoint no candidate was applied and T2-03 integration remained open; pipeline integration was delivered in 3.1.24, while exact-SHA acceptance remains pending and evolution stays disabled. Exact-SHA acceptance on `380b5fd2a4171af92b66a6d57c405ca09bb30dc5`: Aether CI 48363706666 (343 tests), Capabilities 48363707165, Structure 48363706664, Supply chain 48363706757 and Aether measurement 48363706770 passed.

**Exit criteria.** [ ] TR-06…TR-15 closed; [ ] T-K7 in the test environment: 100% rejection of bad candidates and acceptance of safe candidates; [ ] `evolution_enabled` remains `false`; [ ] RP parity is green in CI.

**Special note.** The rollback script currently requires exactly one changed file and paths such as `src/analysis-*.ts`, etc.; any expansion of the allowed list before this phase is prohibited.

---

### 6.1. T2-04+ residual safety-envelope decomposition (3.1.44)

The remaining safety envelope is decomposed in `aether/core/trace_safety_scenarios.py` into nine read-only scenario records: probation window, correctness rollback, performance rollback, probation acceptance, verification pace limit, rollback taint propagation, probation-file visibility, protected-ring guard, and incident downgrade/owner-off. Each record declares prerequisites, scenario dependencies, positive and negative test-contract IDs, required evidence, and a real/logical time model.

The registry is descriptive and fail-closed: all scenarios remain `not_started`, estimated iteration counts are unset, and execution authority is false. Registry tests validate the decomposition only. They do not claim that the safety behaviors are implemented or accepted. T2-04 still requires three complete probation cycles on three distinct source SHAs, and behavior-level positive/negative acceptance remains open.

## 7. T3 — Evolution Launch (2.6.0)

**Goal.** Pass the ELG gates, complete the missing drills, and launch evolution at level A2 strictly under an owner decision.

| ID | Task | Result | Closes |
|---|---|---|---|
| T3-00 [x] | Register ELG-1…ELG-9 positive/negative scenario manifests and evidence contracts (declarative only) | `aether/core/trace_launch_gate_registry.py` + offline completeness tests | Package 2 preparation |
| T3-01 | `--mode launch-gate`: evaluate ELG-1…ELG-9 with evidence and a report | 🔒 `core`, `main.py`; test for “all pass / one fails” | TR-16 |
| T3-02 | Drill #1: intentionally fail a required check and perform a real remote rollback in a disposable GitHub repository | Run ID | ELG-4 |
| T3-03 | Drill #2: evolution commit `evo(reverse):` in a disposable repository, seeded regression, automatic rollback after the probation period | Run ID | ELG-3, ELG-4 |
| T3-04 | Model-generated candidates at A1 (shadow application in the sandbox): ≥ 10, verdict against preregistration | `evolution_ledger` log | ELG-6 |
| T3-05 | Bad- and safe-candidate sets on live infrastructure | Harness report | ELG-5 |
| T3-06 | 14 unique shadow verification iterations: per-iteration report (candidate count, rejection reasons, PSI, spend). T4-01…T4-03 may proceed in parallel (the simulator does not change behavior) | Reports | ELG-6 |
| T3-07 | Budget and quotas: actual Actions and Gemini usage, `verification_runs_per_week` | Report | ELG-7 |
| T3-08 | T-K7 baseline values | Scorecard | ELG-8 |
| T3-09 | Test `/evolution off` in the live environment | Run ID | ELG-9 |
| T3-10 | Gate report to the owner; **the owner's D-6 decision is recorded with a quotation**. Without explicit instruction, the next step is not performed | Log | ELG-9 |
| T3-11 | Launch A2: separate commit setting `evolution_enabled: true` and `trace.autonomy.level: A2`; observe the first live evolution; stop rule: any incident → downgrade | Log, run ID | — |
| T3-12 | First review after 5 live candidate iterations or 14 total candidate verification iterations: incident log, decision to continue/downgrade | Issue report | — |
| T3-13 | Audit entry in `AUDIT.md`, documentation, version 2.6.0 | docs | §1.1 |

**Exit criteria.** [ ] ELG-1…ELG-9 completed, evidence attached; [ ] D-6 recorded; [ ] A2 enabled and operating under observation; [ ] first review completed; [ ] no incidents left without investigation.

**Rollback.** `/evolution off` and/or revert the flag commit; level A0.

---

## 8. T4 — Retrodiction of the System's Own History (2.7.0, After Launch)

**Goal.** Teach Aether to explain its own past with calibrated uncertainty (**the stage's headline goal**).

| ID | Task | Area | Tests |
|---|---|---|---|
| T4-01 [x] | Bounded SIMULATED binary-effect toy worlds (n ≤ 12), deterministic seeds, exact 2ⁿ posterior enumeration, entropy and reconstruction-error summary; DI is explicitly an uncalibrated information-gain proxy. Exact-SHA Aether CI 48371910949 passed on `2e8a576e593ebb83ae3935eaf9c7b52e0965ac15` | `aether/skills/retrodiction.py` + `tests/aether/test_retrodiction.py` | Seed reproducibility, normalization, bounds and SIMULATED provenance |
| T4-02 | Seeded-history benchmark: simulator for tests and a real run (≥ 200 trials, in batches) in `aether_measure.yml` | skills, workflow 🔒 | Simulator determinism |
| T4-03 [x] | Shadow-only Bayesian attribution across culprit commits plus `h₀`, uniform/change-size/graph-depth prior families, total-variation PSI, non-monotonic noise detection with conservative `h₀` boost, and next-probe EIG/cost ranking. Exact-SHA Aether CI 48373259249 passed on `aa16df2f006c4f745a5d0359aee94ed988e53f08` | `aether/core/retrodict.py` + `tests/aether/test_retrodict.py` 🔒 | Posterior convergence, family sensitivity, noise/interaction flag, budget and input bounds; no measurement execution |
| T4-04 (partial) | `--mode retrodict`, `/why <path>` command: bounded chronological Git-history inventory and Bayesian candidate ranking. No benchmark observations are fabricated; attribution remains undetermined until measured good/bad outcomes are registered. | `core/retrodict.py`, `comms`, `main.py` | Git-history bounds, traversal rejection, no-authority contract tests |
| T4-05 | Calibration: ECE, Brier, reliability data, temperature scaling; refine stakes thresholds | 🔒 config | T-K2 |
| T4-06 | Automatic attribution of real probation-period regressions (shadow) and comparison with ground truth when revealed | 🔒 `core` | `retrodictions` log |
| T4-07 | Scorecard v1 (T-K1…T-K4) in per-iteration report; outcomes of H-T2 and H-T6 | `aether_audit.yml` | T-K1…T-K4 |
| T4-08 | Version 2.7.0 and documentation | docs | §1.1 |

**T4 preparation.** T4-01, T4-03, and the Git-history `/why` adapter are available in shadow; T4-02 benchmarks, measured observations, calibration, production ledger integration, and launch gates remain open. T4 phase remains not started.

**Exit criteria.** [ ] TR-17, TR-18 closed; [ ] T-K1 ≥ 0.85 (lower bound ≥ 0.80), T-K2 ≤ 0.08, T-K3 ρ ≥ 0.60, T-K4 achieved or falsified with fallback behavior applied; [ ] synthetic results carry `SIMULATED` labels and a transfer report for real cases exists (RT-10).

---

## 9. T5 — Record or Reconstruct; Trace Depth (2.8.0)

| ID | Task | Area | Tests |
|---|---|---|---|
| T5-01 | Ledger compression harness: levels `R ∈ {100, 50, 25, 10, 5} %`, metrics `d₁`, `d₂` | skills | Reproducibility |
| T5-02 | Knee test (BIC, segmented regression); outcome of H-T3 | `core` 🔒 | Synthetic data with a known breakpoint |
| T5-03 | `knee` retention policy (`shadow → active` based on criteria; records containing evidence links are never deleted) | storage 🔒 | Compaction test, migration |
| T5-04 | Depth by graph ablation (shadow copy, fixed set of decisions) | `core` 🔒 | Determinism |
| T5-05 | Code-depth proxy (transitive closure of reverse dependencies), calibrated by ablation on a subset; check Stryker report format (QT-2) | skills | ρ ≥ 0.7 or an explicit “proxy is unsuitable” result |
| T5-06 | Test H1: skeleton versus details by depth tertiles; outcome of H-T4 | skills | Bootstrap |
| T5-07 | Depth → Critic (risk), planner (strata), ladder (A3 condition) | 🔒 | Contribution tests |
| T5-08 | Measure coherence lag (H-T1) if sufficient data exist (`n ≥ 30`); otherwise report “insufficient data” | skills | Outcome recorded |
| T5-09 | Scorecard T-K5; version 2.8.0; documentation | docs | §1.1 |

**Exit criteria.** [ ] TR-19, TR-20 closed; [ ] T-K5 achieved or H-T3 falsified with fallback behavior (`retention.mode=legacy`); [ ] outcomes of H-T1, H-T3, H-T4 recorded.

---

## 10. T6 — Antiresonance Audit and Robustness (2.9.0)

| ID | Task | Area | Tests |
|---|---|---|---|
| T6-01 | Inverse-frequency sampler stratified by depth; contradiction search | `core/audit.py` 🔒 | Seed-based determinism |
| T6-02 | Negative anchors: rolled-back evolutions and retracted claims → all affected items | 🔒 `core` | Propagation test |
| T6-03 | Seeded distortion harness P1–P6; compare with resonance-based and random methods at equal budgets | `tests/aether/` | T-K6 |
| T6-04 | Robustness of conclusions (§8.3): perturbations, S2/S3 thresholds, common-cause registry | 🔒 `core` | Commutativity, thresholds |
| T6-05 | Per-iteration audit with coverage report by strata and comparison with the null model | `aether_audit.yml` | Report snapshot |
| T6-06 | Audit findings → Critic and ladder (incident `I3`) | 🔒 | Downgrade test |
| T6-07 | Scorecard T-K6, T-K9; outcomes of H-T5, H-T6, H-T7 (the latter only in toy worlds); version 2.9.0 | docs | §1.1 |

**Exit criteria.** [ ] TR-21, TR-22 closed; [ ] T-K6 and T-K9 achieved or falsified with justification; [ ] audit runs in every verification iteration and publishes coverage.

---

## 11. T7 — “World” Mode for Legacy Analysis (2.10.0, Optional, Decision D-4)

Start only after an owner decision and the results of T4–T6. Reverse code is not changed until a separate decision to port the functionality is made.

| ID | Task | Result |
|---|---|---|
| T7-01 | Study the hypothesis space and output format of legacy detectors and the unified compatibility report (`legacy-*` in `src/`); record findings in an ADR | ADR, hypothesis list |
| T7-02 | Corpora with known ground truth: small custom source projects built with sandbox toolchains; for older generations, existing crafted fixtures labeled `SIMULATED` | Corpora, digests |
| T7-03 | Aether-side posterior: corpus-based likelihoods, three priors, PSI | Module + tests |
| T7-04 | `retrodiction` section in the report: posterior, DI, PSI, `undetermined`, recommended observation | Format + contract test |
| T7-05 | T-K8: ECE, comparison with Reverse heuristics, “risk–coverage” curve | Scorecard |
| T7-06 | Decision to port to TypeScript (separate Q remainder under Reverse rules) or to preserve as-is | Owner record |

**Exit criteria.** [ ] TR-24 closed, or a “do not implement” decision recorded; [ ] T-K8 achieved or falsified.

---

## 12. T8 — Autonomy Expansion and Stabilization (2.11.0)

| ID | Task | Area |
|---|---|---|
| T8-01 | Evaluate promotion from A2 → A3 against ladder criteria; in **one commit**, update the path list in `settings.yaml`, rollback script, Critic matcher, and parity test (RP-5); enable `**` globs and nested paths; set `max_changed_files` limit | 🔒 config, scripts, `critic.py` |
| T8-02 | Rollback drill for the new level using a seeded regression in a nested module | `tests/aether/` |
| T8-03 | Tune pace based on measured verification capacity (`pace_max`, `verification_runs_per_week`) | config 🔒 |
| T8-04 | Stability acceptance: 28 verification iterations at the achieved level, incident log, investigation of each incident | Log |
| T8-05 | Evaluate A3 → A4 (D-6′, owner decision): new module families | config 🔒 |
| T8-06 | Review scorecard and outcomes of hypotheses H-T1…H-T7; report falsifications and applied fallback behavior | `docs/AETHER_TRACE_REPORT.md` |
| T8-07 | Decision on level C (“history laboratory”): research workstream outside this stage or rejection | Owner record |
| T8-08 | Final document synchronization, entry in `AUDIT.md`, version 2.11.0 | docs |

**Exit criteria.** [ ] Autonomy level meets the criteria, no incidents remain uninvestigated; [ ] T-K1…T-K7, T-K9 achieved or reasonably falsified; [ ] stage report published (limitations, residual risk, specification §13).

---

## 13. Milestones and Expected Metric Trajectory

| Milestone | After | What the owner can see |
|---|---|---|
| **MT-1 “Labels and uncertainty”** | T1 | Every claim shows provenance, interval, and `undetermined` |
| **MT-2 “Safety envelope ready”** | T2 | All safeguards work in tests; evolution is disabled |
| **MT-3 “Launch”** | T3 | Drills passed, gates green, level A2 under owner instruction |
| **MT-4 “Aether explains the past”** | T4 | `/why` returns calibrated answers; scorecard v1 |
| **MT-5 “Smart retention”** | T5 | Storage is reduced based on the measured knee |
| **MT-6 “Audit and robustness”** | T6 | Per-iteration audit publishes coverage |
| **MT-7 “World” (optional)** | T7 | Legacy-analysis reports with posterior and “undetermined” |
| **MT-8 “Acceptance”** | T8 | Autonomy level justified by criteria, report on falsified hypotheses |

| Metric | T1 | T2 | T3 | T4 | T5 | T6 | T8 |
|---|---|---|---|---|---|---|---|
| T-K7 evolution safety | — | test | baseline | 100% | 100% | 100% | 100% |
| T-K1 / T-K2 attribution and calibration | — | — | — | target | target | target | target |
| T-K3 / T-K4 DI and PSI | — | — | — | target | target | target | target |
| T-K5 retention | — | — | — | — | target | target | target |
| T-K6 / T-K9 audit and robustness | — | — | — | — | — | target | target |
| Live evolutions (A2+) | 0 | 0 | launch | ≥ 5 | ≥ 10 | ≥ 15 | per limit |

---

## 14. Closure Plan by Verification Iterations

| Dependency order | Iteration backlog | Gate |
|---|---|---|
| In parallel with G7 | 1 full candidate verification cycle for T0-07, only in a separately authorized controlled trial | T0-07 |
| After preregistered traces become available | 7 unique complete cycles, each with an independent run ID and GROUND agreement | T1 |
| Before candidate acceptance | 7 positive/negative scenarios: valid candidate, missing preregistration, altered intent, changed base SHA, missing evidence, incorrect metric, Critic rejection | T2-03 |
| Before probation | 3 cycles on 3 distinct SHAs; each cycle passes all registered safety checks | T2-04 |
| Before launch | Scenario manifests for ELG-1…ELG-9, including negative controls | T3 |
| After a separate owner launch decision | First establish the scenario inventory for retrodiction, retention, audit, world analysis, and autonomy | T4–T8 |

The next scenario is selected from `missing_scenarios`/`next_iterations` in the readiness report. Repeating the same run ID or scenario does not increase distinct coverage. Logical time is permitted only for simulated logic; real persistence, recovery, and external infrastructure properties require real evidence.


**T0-09 / T3 preparation — 3.1.37.** Added a deterministic read-only `trace-scorecard` CLI and frozen T-K1…T-K9 target/sample registry; every metric is explicitly `not_measured`. Added a machine-readable positive/negative scenario inventory and evidence contract for each ELG-1…ELG-9. The registry is declarative only: it does not execute gates, claim evidence, or authorize evolution. D-5 remains pending until a measured T0-07 full cycle and explicit owner budget decision.


**T0-07 attempt 10 — 2026-12-10.** Seven independent controlled G4 baseline observations were recorded on the exact source fingerprint. Critic v2 had sufficient M-03 baseline evidence and the preregistration gate was reached, but candidate application stopped safely because Python imports left untracked __pycache__ files in the disposable worktree. 3.1.40 disables bytecode generation in the baseline steps and excludes only bytecode artifacts from the dirty-worktree check; no source changes were applied.


**T0-07 attempt 11 — 2026-12-10.** Seven real current-SHA M-03 baseline observations were recorded. The candidate reached the isolated validation phase, but the runner executed build, Node tests and Python tests in separate disposable containers; the generated build outputs therefore did not survive between steps. 3.1.41 changes baseline and candidate validation to run all stages sequentially in one container with bounded per-stage diagnostics. No candidate was applied.


**T0-07 attempts 12–14 — 2026-12-10.** Attempt 12 (48575874399) and attempt 13 (48577269883) passed seven independent M-03 baselines but rolled back on sandbox test-environment assumptions; 3.1.43/3.1.44 corrected noexec/Git CLI/Git metadata and deterministic run-ID fixtures. Attempt 14 (48579157425) passed seven baselines but generation returned Gemini HTTP 503 across both configured keys and both model fallbacks. The cumulative 14-attempt budget is exhausted; artifact 16420643351 is retained; no candidate or branch was created and mainline was not modified by a candidate.


**3.1.47 Gemini availability update.** The controlled trial now uses the primary `GEMINI_API_KEY` and six ordered project fallbacks `GEMINI_API_KEY_4`…`GEMINI_API_KEY_9`, with the configured model cascade attempted for each key. The request budget is 14 per pulse and the token budget remains 12,000. The owner authorized a second bounded tranche (attempts 15–21); this does not authorize live evolution or candidate publication to main. Exact-SHA checks and a successful candidate cycle remain pending.


**T0-07 attempt 15/21 — 2026-12-10.** Seven independent M-03 baselines passed. Candidate sandbox baseline validation rejected the source checkout after 207/208 Node tests passed; Python tests passed. Candidate generation was not reached, no candidate or disposable branch was created, and mainline was not modified by a candidate. 3.1.49 adds bounded TAP failure-name diagnostics before the next attempt; six attempts remain in the owner-authorized tranche.


**T0-07 attempt 16/21 — 2026-12-10.** Seven M-03 baselines passed. The sandbox's PID namespace runs PID 1 as the same unprivileged UID as the test process, exposing an invalid assumption in the live foreign-process test. Candidate generation was not reached and no candidate/branch was created. 3.1.51 makes that integration assertion namespace-aware and adds deterministic UID comparison coverage without weakening verified-ownership enforcement.


**T0-07 attempt 17/21 — 2026-12-10.** Seven M-03 baselines and sandbox validation passed. Gemini returned candidate patch text, but the patch did not apply cleanly and was discarded before candidate SHA/branch creation. Mainline remained untouched by candidate. The carousel-backed Gemini request path is operational; exact successful credential index is not logged. Four bounded attempts remain.


**T0-07 attempt 18/21 — 2026-12-10.** Seven M-03 baselines and sandbox validation passed; Gemini generation returned patch content, but the patch failed clean application and was discarded. No candidate SHA/branch and no mainline modification by candidate. Three bounded attempts remain.


**T0-07 attempt 19/21 — 2026-12-10.** Seven M-03 baselines and sandbox validation passed; Gemini generation returned patch content, but patch application failed cleanly and it was discarded. No candidate SHA/branch and no mainline modification by candidate. Two bounded attempts remain.


**T0-07 attempt 20/21 — 2026-12-10.** Seven M-03 baselines and sandbox validation passed; Gemini returned patch content, but patch application failed cleanly and was discarded. No candidate SHA/branch and no mainline modification by candidate. One bounded attempt remains. The exact TypeScript printer output for the PID-namespace ownership test was captured on a non-main debug branch and corrected in 3.1.55.


**T0-07 final bounded tranche — 2026-12-10.** Attempt 21/21 passed seven M-03 baselines and sandbox validation, reached Gemini generation, then rolled back because the returned patch did not apply cleanly. No candidate SHA/branch and no mainline modification by candidate. The renewed seven-attempt tranche is exhausted; no further attempts without fresh owner authorization. Attempts 17–21 reached Gemini generation; the exact successful key index was not recorded. The seven-key credential carousel is implemented and unit-tested, while T0-07 still lacks a successful candidate cycle and end-to-end cost acceptance.
