## Current release and resource policy

Production repository: `ecooorg/Aether_Reverse`. Isolated evolution experiments: `ecooorg/Evolution_Lab`. Product versions are decimal only (the current version is in `package.json`; every change raises it by 0.1; no patch-digit releases). Owner rule of 2026-12-11 (quoted): "from now on raise the version by one tenth with every change of documentation or product code." — every documentation or product-code change on `main` of both repositories raises the version by one decimal step in all carriers (AGENTS.md section 4). The seven configured Gemini project keys are `GEMINI_API_KEY` and `GEMINI_API_KEY_4` through `_9`. Per-pulse limits are 98 requests / 84,000 tokens. The controlled test-evolution attempt ceiling is 400 in this lab (owner decision 2026-12-12; production 250). Standing owner authorization (quoted, 2026-12-11): "I allow you to make new attempts and spend limits if it is in the interest of the project's development". Attempts run automatically on every push to `main` and every 15 minutes; they stay confined to the isolated test lane. Global `evolution_enabled=false`; production evolution remains disabled and every safeguard is unchanged.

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

If `BLOCKED > 0`, immediately follow the tag with a concise list of the owner actions required to unblock the task or confirm its deferral. This protocol never permits invented evidence, weakened safeguards, unauthorized …

---

# NEXT — R&A package execution queue

**Development freeze (owner decision, 2026-12-11):** Reverse is now in maintenance-only mode. Do not start or continue product features, compatibility expansion, provider integrations, broad refactors, or non-essential hardening. …

**Canonical repositories:** production code and runtime workflows: `ecooorg/Aether_Reverse`; isolated experiment harness and model-backed lab: `ecooorg/Evolution_Lab`. **Source of truth:** this file. **Delivery branch:** `main`. …
**Execution rule:** work every task in the active package; parallelize independent product changes and verification iterations; do not pull future-package tasks forward; do not close the package until its executable work and maximum feasible verification are complete and exact-SHA CI is green. Product changes go directly to `main`; branches only for isolated tests.  
**Safety baseline:** global `evolution_enabled=false`; G5 shadow; production/mainline candidate publication and autonomy promotion remain disabled. On 2026-12-10 the owner explicitly authorized beginning controlled test evolution in an isolated, non-mainline lane. This does not authorize publishing generated candidates to `main`, enabling production evolution, or autonomy promotion. Owner acceptance is recorded only from explicit chat confirmation.

Statuses: `not started`, `in progress`, `pending verification`, `blocked external`, `done`. Append newly discovered work at the end of this file; do not remove unresolved tasks.

## Execution order (rewritten 2026-12-11 at 4.6)

Take rows top to bottom. A row may start when its dependencies are `done` or `pending verification` with recorded evidence. Statuses use only the file vocabulary. Nothing here loosens a safeguard; the Reverse development freeze …

### Wave A — verify and unblock the candidate lane (agent work, do first)
| # | ID | Task | Status | Depends on | Evidence contract |
|---|---|---|---|---|---|
| A1 | T2-03-D1 | Two-stage gate. **Admission** before execution: PSI ≤ 0.30, robustness ≥ 0.90, confidence > 0.5, preregistered metric (`aether/core/trace_uncertainty.py`, used by `trace_critic.py` and `independent_critic.py`). …
| A2 | CG-11 | Persist per-attempt `phase_timings` and `last_completed_phase` in `aether/state/test_evolution_trial.json` and `evolution_log`. | pending verification | A1 | First attempt after 4.6.0 shows the fields |
| A3 | EV-01 | Observe attempts on 4.6.0: record the phase where each stops. If the same phase stops three consecutive attempts, diagnose it (never by loosening a gate). | in progress | A2 | Run IDs and `phase_timings` in the …
| A4 | CG-01, CG-02 | Confirm search/replace generation and early application on a live run. | pending verification | A3 | `candidate_generation_attempts` and `candidate_application_seconds` recorded |
| A5 | P6-10 (T0-07) | One full isolated cycle reaches `test_validated`: admitted, sandbox-validated, published to a disposable test ref only, required remote checks pass, ref cleanup verified, cost measured. | done (attempt 71, run `48796095314`, base `778a157`: candidate `e1553526` passed T2-03, independent Critic, sandbox and remote checks; see 4.25 below) | A3 | …

### Wave B — raise candidate yield (after A3 shows candidates reaching the sandbox)
| # | ID | Task | Status | Depends on |
|---|---|---|---|---|
| B1 | CG-09 | E4 producer: benchmark the executed candidate in the sandbox (≥ 7 interleaved runs, same-code control, effect versus noise floor) and emit E4 evidence plus the measurements the publication gate requires. **Required …
| B2 | CG-05 | 4.43: test-lane baseline validation (~52 s of ~7 min) is reused when the tree key (tree minus `aether/state`, `aether/memory`, plus the script) matches; at most 2 reuses, 24 h, never in production; candidate validation never cached. | done (4.43); GitHub hits `baseline_cache_hit=1` in attempts 96, 98, 99 (`48916359812`) |
| B3 | CG-06 | Several candidates per hypothesis (≤ 3) with cheap filters first (apply, compile) and independent selection; archive the best. | in progress (4.29, test lane) | A5 |
| B4 | CG-07 | Deterministic fitness score in [0, 1] from measured evidence (`aether/core/evolution_fitness.py`; the grounding corpus is the fixed E4 input, so no separate calibration corpus is needed). Shadow. | done (4.32, shadow) | A5 |
| B5 | CG-08 | `planner.py` EIG already runs in shadow (`_trace_eig_shadow`). New in 4.32: `aether/core/outcome_predictor.py` ranks admitted (metric, target) pairs from the attempt archive (shadow, in `details.outcome_forecast`). It needs per-attempt features, which are archived from 4.32 on, so it starts almost empty. | in progress (4.32, shadow) | — |
| B6 | CG-12 | `memory.db` retention through the sleep engine only (G7 ≤ 1 MiB/week, 8 MiB ceiling). 4.36 analysis: 1.77 MiB (Dec 10) to 4.5 MiB (Dec 11, push-driven), bounded by `compact_measurement_ledger(retention_days=1)`; no code change yet, revisit above 6 MiB. | analyzed (4.36) | — |

### Wave C — workflow hygiene (small, parallel)
| # | ID | Task | Status |
|---|---|---|---|
| C1 | WF-01 | Find why "Aether measurement" was cancelled on `819739b`. | done (production fix 4.9.0, observed on `9b93aac`; the lab has no such workflow) |
| C2 | WF-02 | Node 20 deprecation warning for `actions/setup-python` and `actions/upload-artifact`; repin by exact SHA after review. | not started |
| C3 | WF-03 | Digest failed on `gh issue list` without a repository (`48752016430`, 09:13 UTC); `GH_REPO` was added in 4.12.0 (11:00 UTC). No scheduled run since; the next one confirms. | done (4.52; `48922575352`, issue 63) |
| LAB-P0 | LAB-P0 | No sleep, one experiment per run, real result check, 3-error stop, state restore. | done (4.55) |
| LAB-P1 | LAB-P1 | Benchmark, `lab-ledger`, Gemini errors and cost, isolation. | benchmark, Gemini policy ran on GitHub (4.56); ledger fixed 4.57; isolation done (4.58, local checks) |
| LAB-P2 | LAB-P2 | Target Registry, self-chosen experiments. | registry 8 targets (4.75), was 3; selection from ledger, 11-step record done (4.59, local checks); knowledge reuse done (4.60, local checks) |
| LAB-P5 | LAB-P5 | Lab drafts proposals for new targets; one open PR at a time. | drafting + verifier path done (4.63, local checks); proposal turn every 6 entries and worker budget 192 (4.68, owner); assistant merges after green verifier (owner 2026-12-12); first PR not observed |
| LAB-P4 | LAB-P4 | Unattended sessions, status file, stop rules. | conductor + `lab-status` done (4.62); sessions hand back to the conductor (4.75) |
| LAB-P3 | LAB-P3 | Lab proposes architecture PRs. | verifier + PR workflow done (4.61, local checks); proposal generation by the lab not started |
| AD-1 | audit2 §2.6 | Self-Model snapshot: read-only, deterministic file built from metrics, `outcome_forecast.calibration`, the attempt archive and budgets (no LLM, shadow, tested). | planned (next) |
| AD-2 | audit2 §2.2 | Goal lifecycle (proposed, approved, active, done, dropped; review date) in `goals.py`; Research Goals stay proposals. | planned (after G5-G7 acceptance) |
| AD-3 | audit2 §8 | Experiments A/B/C (autonomous discovery, learning progress, long run) become G7 soak criteria; nothing new is built for them. | planned (G7) |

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

### Wave G — deterministic evolution path (owner agreed 2026-12-11)
Why: wall-time E4 has a 4–8% noise floor on GitHub runners while edits give 1–2%, so a proof may never appear; the model is not the bottleneck. Order: remove noise, choose targets from measurements, let code do the mechanical edits.
| ID | Task | Status |
|---|---|---|
| EV-07 | (4.33: M-04..M-06 pairs are offered first.) Exact operation count (file-system calls + hash updates + 64 KiB blocks, one call after warm-up) next to wall time, same 7 interleaved pairs, same correctness digest, noise floor 0 (`details.e4_shadow.ops`). The 7/7 sign test and `min_effect` are unchanged. B3 pre-screen ranks exact evidence first. | done (4.32, shadow) |
| EV-08 | `experiment.steer_by_attribution`: the sandbox counts exact operations per source file for the baseline (`details.ops_attribution`) and the test lane keeps only pairs whose target itself produces them (≥ 20 and ≥ 10%). Finding: M-04 spends 3772 of 3811 operations in `core-util.ts`, M-06 only 10; the editable hot spot is M-05 `analysis-source.ts` (197 of 198). 4.39: no editable hot spot drops the exact-count pairs (none left: no model call, `no_exact_ops_headroom`). | done (4.36, 4.39); admitted after the 19:13 UTC index, used in attempt 90 |
| EV-09 | `mutation_operators.py`: deterministic candidates (`reuse_listed_size`, `read_file_direct` for `analysis-source.ts`) join the B3 pre-screen before model alternatives and pass every gate. Emulated sandbox: 404 → 212 operations, 7/7 wins, floor 0, digest unchanged (E4); on GitHub attempt 90 chose `read_file_direct` (ops effect 0.475, 7/7). 4.43: candidates are canonically formatted before the pre-screen (measured and style-checked as they will land). New operators go here. | done (4.36, 4.43; GitHub-confirmed 4.42) |
| EV-10 | JEPA / LeWorldModel (arXiv 2603.19312, Maes et al., 2026): about 15M parameters, one GPU, plans up to 48x faster than foundation-model world models (DINO-WM) and stays competitive on 2D/3D control from pixels; it does not claim to beat 72B LLMs (the research note overstates this). It predicts action consequences, writes no code and needs PyTorch, a GPU and trajectory data. Verdict: not a generator; the idea lives on as the B5 outcome predictor without new dependencies. | done (4.32, note) |
| EV-11 | Attempt archive keeps `features`; `outcome_predictor.walk_forward` scores the predictor on past attempts (`outcome_forecast.calibration`). Enable selection only when `better_than_base` is true over at least 20 scored attempts and the owner agrees. | scorer done (4.36); production attempt 108 (`48918633534`): 20 scored, `better_than_base` true; selection off until owner agrees |

### Superseded
- P5-01…P5-52: identical to P6-01…P6-52, see the mapping in Package 5.
- P0.6 exact-SHA follow-up (stale PWA assertions at `b5b9cd04`): obsolete; later exact-SHA runs passed.
- "Budget exhausted at 21/21, fresh authorization required": replaced by the standing authorization and ceiling 147 above.

Evolution launch plan (single source): `Aether_Reverse/docs/EVOLUTION_LAUNCH_PLAN.md`; lab tasks A1-A5.

## Package 1 — Verified mainline reliability increments
**Status:** done (verified tasks only; all incomplete stage gates are moved to Package 5).
**Scope rule:** this package contains only tasks with recorded implementation and a completed check or explicit owner acceptance. This status does not claim that the original full GROUND exit criteria passed.

- [x] P1.1 — Launch-readiness contract implementation: typed/stable gate records, malformed/empty/partial inventory handling, …
- [x] P1.2 — G5 evidence telemetry routing fix: G5/G6/G7 iteration outcomes are accepted by the telemetry allowlist; regression tests cover storage, run ID and SHA lookup. Dispatch `48489687358` passed both finalizers on SHA `53d00bc2390b3817f4ae461289bbc090ce0c7f8d`. Pinned-runner G4 calibration and same-code no-change acceptance `48518198484` passed on `ubuntu-24.04`; long-term baselines and signed scenario iterations stay open; final-SHA re-acceptance is a P5 gate.
- [x] P1.4a — Owner manually verified the installed PWA; explicit result received: PASS. Owner has now confirmed installed-PWA OAuth, private send/reply. Manual acceptance: installed PWA, GitHub OAuth, private send/reply, history/scroll and no public Issue/comment fallback explicitly reported PASS. Automated G6 coverage/trust scenarios remain in P5.
- [x] P1.7 — Private Aether chat transport implementation and owner acceptance: Worker serves PWA/config before session checks; public Issues fallback removed; missing API fails closed; webhook authentication is bounded/idempotent. Worker deploy `48511531099` and Pages deploy `48511531273` succeeded on SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`; owner confirmed private OAuth/send/reply/history and no public Issue fallback PASS.

**Package 1 exit:** the four listed increments are complete within their stated scope. Remaining GROUND evidence, documentation audit, signed manifests and final acceptance are explicitly scheduled in Package 5; they are not …

## Package 2 — Verified TRACE foundations and isolated-safety scaffolding
**Status:** done (verified tasks only; all incomplete TRACE gates are moved to Package 5).
**Scope rule:** this package contains only implemented foundations whose stated deliverable is complete. It does not claim successful candidate-cycle, T1/T2 acceptance or launch readiness.

- [x] T0-08 — Record D-1…D-6 safe defaults in `docs/AETHER_TRACE_DECISIONS.md`. D-5 remains explicitly provisional/pending its …
- [x] T2-04+ — Decompose the residual safety envelope into nine read-only scenarios in `aether/core/trace_safety_scenarios.py`, …
- [x] T0-10 — Implement seven-key Gemini credential failover: primary `GEMINI_API_KEY`, then …

**Package 2 exit:** the three listed foundations are complete. The 21/21 controlled-evolution tranche did not produce a candidate; no successful T0-07 cycle is claimed. All remaining TRACE gates and live trial work are in Package …

## Package 3 — Offline TRACE correctness and candidate-pipeline hardening
**Status:** done (offline implementation and exact-SHA verification complete; no live candidate cycle or autonomy activation)
**Dependencies:** Packages 1 and 2 verified subsets. This package is deliberately limited to repository-local implementation, deterministic fixtures and automated tests; no live Gemini calls, workflow dispatches, candidate …

- [x] P3-01 — Repair Gemini-generated diff ingestion/application using retained failure evidence and deterministic fixtures. …
- [x] P3-02 — Add a bounded patch-format compatibility corpus from sanitized historical failures, including unified multi-file …
- [x] P3-03 — Complete offline T2-03 positive/negative candidate-contract tests for valid candidate, missing preregistration, …
- [x] P3-04 — Add deterministic ELG-1…ELG-9 manifest schema/validator and negative fixtures for missing authorization, wrong base …
- [x] P3-05 — Add regression tests for immutable candidate intent, exact base/candidate SHA binding, evidence digest integrity, independent Critic identity and disposable-ref cleanup decision paths. Keep global `evolution_enabled=false` and G5 shadow.

**Package 3 exit:** all five tasks passed on exact code/test SHA `f72f1a139d85d835338e88add10555ce1ad08477`; Aether CI run `48613480497` PASS, repository preflight `473 passed`, credential-free Docker sandbox and isolated candidate sandbox PASS. Structure `48613480504`, Capabilities `48613480810`, Supply chain `48613480531` and Measurement `48613480652` also PASS on the same SHA. No Gemini call, controlled-evolution attempt, candidate publication, or owner-only evidence was used. Global `evolution_enabled=false`; G5 remains shadow.

## Package 4 — Bounded Reverse compatibility and input-safety engineering
**Status:** reconciled 2026-12-11 from existing tests (not re-audited line by line): P4-01, P4-02, P4-04 and P4-05 done; P4-03 pending verification. Frozen by the development freeze.
**Dependencies:** Package 3 complete. Work is restricted to deterministic local implementation and fixtures over currently supported formats and platforms; new external providers, licensed corpora, platform lab runs and …

- [x] P4-01 — Complete adversarial untrusted-content wrapping and regression fixtures for currently implemented input sources: …
- [x] P4-02 — Add fast-check/property/fuzz tests for currently implemented O/P/Q parser families and metadata readers. Use …
- [ ] P4-03 (pending verification: provenance tests exist in `legacy-q-property`, `behavior-capture`, `evidence` and `mcp-new-tools` tests, but no dedicated audit record was found) — Audit and test authorization-basis/provenance …
- [x] P4-04 — Generate a machine-readable support/limitation inventory from existing capability declarations and provider …
- [x] P4-05 — Add deterministic schema/validator tests for the existing compatibility knowledge records: source, license …

**Package 4 exit:** bounded tests and implementation pass on exact-SHA CI; no new platform support, external provider, corpus or legal claim is made without Package 5 evidence.

## Package 5 — Final evidence, external validation and pre-evolution launch gate
**Status:** superseded by Package 6 — bounded MCP stateless stdio slice verified on `4b9e1d8dad239d9508ecd57590499c79300c3974`; all remaining acceptance tasks transferred to Package 6
**Purpose:** collect everything that cannot be reliably completed as repository-local deterministic work, and complete it at the end immediately before any decision about full-scale evolution. Package 5 is a hard gate, not an …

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

**Package 5 verification:** implementation SHA `4b9e1d8dad239d9508ecd57590499c79300c3974`: Aether CI `48637146616` PASS; Capabilities `48637146615` PASS (Linux / Node 22); Structure `48637146645` PASS; Supply chain `48637146610` …

**Package 5 exit:** NOT MET. The bounded MCP 2026-07-28 stateless stdio core is implemented, but exact-SHA CI and all remaining acceptance work are pending. Every uncompleted P5 task is explicitly blocked and transferred to …

## Package 6 — Deferred evidence, platform completion and maintainer acceptance
**Status:** in progress — exact-SHA verification passed on `4bca52e97a05d77f264f03e799538fc1a38abb7d`; P6-51/P6-52 complete; 50 external/owner/maintainer blockers remain
**Purpose:** continue every unfinished Package 5 item without losing its source identifier. These are not silently waived: close each only with its stated evidence contract. Package 6 does not authorize full-scale evolution.
**Dependencies:** Package 5 implementation slice 3.1.68; owner-only signing workflow and decisions; real GROUND/TRACE evidence; lawful operator-provided corpora; supported OS labs; external providers and maintainer review as …

- [!] P6-01: (source P1.3/G7): execute and sign all nine registered G7 scenarios: logical-time expiry, real storage reopen, process restart, …
- [!] P6-02: (source P1.5): finish the line-by-line documentation parity and stale-claim audit against code, exact evidence and current version; …
- [!] P6-03: (source P1.6): produce real per-scenario G3/G5/G7 `iteration-evidence.json`, distinct independent Critic runs, Ed25519 signatures and verification bound to exact SHA, run IDs and evidence digests. The dedicated owner-only signing workflow is wired for these real scenario artifacts; signing and verification evidence remain open. Use the owner-configured signing key only inside the signing workflow; never expose or commit private key material.
- [!] P6-04: (source P0.6): run Aether CI, Aether Sleep `workflow_dispatch`, Structure, full Capabilities `os: all` matrix, Supply chain and …
- [!] P6-05: (source G3): obtain seven unique signed/Critic-approved scenario iterations: graph invariant replay, structural evidence coverage, …
- [!] P6-06: (source G4): collect long-term calibrated baselines and registered signed scenarios; preserve `max_cv=0.10`, same-code controls and the …
- [!] P6-07: (source G5): obtain eight unique signed/Critic-approved scenarios: selection determinism, authority isolation, owner priority, overhead …
- [!] P6-08: (source G6): complete automated coverage/trust/browser scenarios, the full matrix and workflow_dispatch acceptance on exact SHA. The manual installed-PWA acceptance in P1.4a remains PASS and must not be requested again unless regressed.
- [!] P6-09: (source G7): reconcile all G7 scenario artifacts, measured bounds, independent Critic and signature verification into the phase …
- [!] P6-10: (source T0-07): complete one full isolated candidate cycle: Gemini generation/application, admission by the two-stage gate (A1), …
- [!] P6-11: (source T0-09/D-5): define verification-run frequency, Actions-minute budget and acceptance policy from the successful T0-07 cost sample …
- [!] P6-12: (source T1): complete seven unique full verification cycles with distinct run IDs, pinned SHAs, integrity evidence, zero policy …
- [!] P6-13: (source T2-03): run exact-SHA full candidate-pipeline positive/negative acceptance for all seven registered scenarios after offline …
- [!] P6-14: (source T2-04): complete three probation cycles on three distinct source SHAs, each with all registered safety checks and independent …
- [!] P6-15: (source D/QT): resolve D-1…D-6 and QT-1…QT-6 only at documented dependency gates and record ADRs. D-5 requires measured cost and owner …
- [!] P6-16: (source T3): execute ELG-1…ELG-9 launch-gate drills, full rollback/incident drills, rate-limit and autonomy-transition negative tests; …
- [!] P6-17: (source T4): complete seeded-history benchmark (T-K1/T-K2), Bayesian bisect and `/why` calibration, toy-world enumeration/DI calibration …
- [!] P6-18: (source T5): complete D(R) retention-knee experiment (T-K5), ablation-based trace-depth study, evidence-preserving compaction and safe …
- [!] P6-19: (source T6): complete anti-resonance seeded distortion audit (T-K6), perturbation stability and common-cause registry (T-K9), …
- [!] P6-20: (source T7): optional world-analysis mode only after documented D-4 approval; register supported oracle/toolchain coverage and T-K8 …
- [!] P6-21: (source T8): complete final stabilization, incident/rollback review, hypothesis disposition H-T1…H-T7, residual-risk report and …
- [!] P6-22: close all applicable TRACE MUST requirements TR-01…TR-26; record SHOULD/MAY dispositions, T-K1…T-K7/T-K9 (and T-K8 only if D-4=yes), …
- [!] P6-23: verify documentation parity across TRACE spec/roadmap, GROUND links, ROADMAP, ARCHITECTURE, CAPABILITIES, AETHER_EVOLUTION, README, …
- [!] P6-24: (source Q-00): re-check current MCP specification and implement stateless 2026 protocol or record approved explicit limitation; add …
- [!] P6-25: (source Q-01): submit unified Target Profile, evidence/confidence model, Environment Registry and report schema covering M–P and new …
- [!] P6-26: (source Q-02): build/import the versioned, sourced Compatibility Knowledge Base across required families/eras/APIs with license, …
- [!] P6-27: (source Q-03): merge M–P ground-truth corpora into one cross-platform calibration report; compare confidence meaning and surface …
- [!] P6-28: (source Q-04): complete newer-generation static inventory for Windows 8+, current Linux, modern macOS and Android API 23+; …
- [!] P6-29: (source Q-05): complete sourced newer-generation diagnosis and environment providers for Windows/Linux/macOS/Android; one privacy-safe …
- [!] P6-30: (source Q-06/R-12): unify capture/replay and profiling across platforms; ingest perf, pprof, .cpuprofile, Speedscope, Firefox Profiler, …
- [!] P6-31: (source Q-07): complete unified L0–L3 preservation and evidence-ranked migration advisor across families; differential validation reused …
- [!] P6-32: (source Q-08/R-14): complete per-session Merkle roots, Ed25519 detached signatures, key/trust-anchor lifecycle and `reverse …
- [!] P6-33: (source Q-09/R-08/R-18/H-09): complete full live-agent evaluation corpus harness and optional single-file binary; lawful fixtures, …
- [!] P6-34: (source Q-10/R-15): run two lawful reference scenarios per platform family; green run-all manual CI with golden results on …
- [!] P6-35: (source R-10): finish or explicitly disposition provider residuals: goblin, syft, osv-scanner, cargo-auditable, Go build info and …
- [!] P6-36: (source R-11): complete Mach-O and unified multi-family hardening-flag evidence; unavailable flags remain explicit.
- [!] P6-37: (source R-20): complete hard isolation for controlled target execution on Windows/macOS; keep READ_ONLY default and report platform …
- [!] P6-38: (source F-06): complete stateless 2026 MCP protocol support or document approved explicit limitation.
- [!] P6-39: (source F-63): close remaining legacy Windows detector matrix and cross-family format-signature residuals, or list each unsupported …
- [!] P6-40: (source F-83): reassess historical Linux Node 22 capability timeout only if new evidence reproduces it; otherwise retain …
- [!] P6-41: (source F-86): record dependency-security disposition for moderate development-only npm advisories; do not update dependencies without …
- [!] P6-42: (source F-88): record exact `os: all` capability-matrix run ID for remaining release families, or retain as explicit owner-supplied …
- [!] P6-43: (source G-01…G-10): close or explicitly disposition remaining compatibility diagnosis, legacy format, execution-environment, …
- [!] P6-44: (source H-03/H-04/H-06/H-08): complete configured similarity corpora, emitted analogy provenance tags, representative calibrated …
- [!] P6-45: (source H-05/H-07/H-10/F-64): preserve and extend authorization enforcement, L0 oracle requirements and authorization/evidence …
- [!] P6-46: (source Audit 8): for CVE/registry queries, dependency-size recommendations, test-framework discovery, continuous Frida profiles, ETW …
- [!] P6-47: close or explicitly disposition every open carry-over debt row and approved audit finding; reconcile CAPABILITIES limitations and …
- [!] P6-48: verify all preceding P5 work is complete or individually dispositioned with evidence and required maintainer/owner sign-off; reconcile …
- [!] P6-49: perform final security, privacy, authorization, rate-limit, emergency-off and recovery review. Confirm G5 shadow until separately approved; no implicit authority transition.
- [!] P6-50: present the owner with the complete launch dossier and residual-risk register. Full-scale evolution remains disabled until a separate …
- [x] P6-51: (source R-04): extend property/fuzz coverage to every newly added Q binary/metadata parser and …
- [x] P6-52: (source R-02): extend adversarial untrusted-content wrapping and fixtures to any additional …

**Common blocker for P6-01..P6-09 (previously repeated on each line):** real GROUND recovery/scenario evidence, owner-only signing, independent Critic and/or workflow_dispatch acceptance. Other blockers are named on their line.

**Owner actions to unblock Package 6:**
- Run the owner-only Aether Sleep/signing workflows on the final SHA and provide the nine G7 recovery artifacts, seven G3 scenarios, eight G5 scenarios, distinct Critic runs and Ed25519 verification records.
- Trigger Capabilities with `os: all`, Nightly Full Verification with `matrix: all`, Aether Sleep `workflow_dispatch`, and applicable G3/G4 gates; provide the resulting run IDs and artifacts.
- Controlled-evolution trials are authorized (standing, 2026-12-11) up to the 147 ceiling. Decide CG-10, the ceiling and D-4/D-5/D-6 only at their registered gates (Execution order, Wave D).
- Supply lawful, licensed/operator-owned platform corpora and platform-lab access for Windows, Linux, macOS and Android; do not upload proprietary binaries or secrets.
- Provide the external provider/toolchain observations and maintainer dispositions for the open compatibility, profiling, preservation, security and debt-register rows.
- Review and sign the final security/recovery dossier; full-scale evolution remains disabled and G5 remains shadow unless a separate explicit authorization is recorded.

**Package 6 verification:** exact final implementation SHA `4bca52e97a05d77f264f03e799538fc1a38abb7d`: Aether CI `48649505477` PASS (233 Node tests, M–P golden suite test 142, 473 preflight tests); Capabilities `48649505501` PASS …

**Package 6 exit:** NOT MET. P6-51 and P6-52 are complete by repository audit; P6-24's code/test slice is implemented but blocked on manual Nightly dispatch and maintainer acceptance. The remaining 49 tasks are blocked by the specific evidence, authorization, platform-lab, licensed-corpus, independent Critic, owner-signing or maintainer-review dependencies recorded on each task. All 52 task IDs have been dispositioned; `TASKS_UNPROCESSED: 0`. Global `evolution_enabled=false` and G5 shadow remain unchanged.

## Append-only discoveries and verification iterations

### 2026-12-14 — 48-hour audit decisions (4.99) and deferred lab work

Owner agreed to: (1) the `dense_duplicates` gate for `count_distinct` requires no regression (ratio ≥ 0.97) instead of 1.10; (2) one lab session per hour (`min_gap_minutes` 60 in `.github/lab-conductor.json`) until the corrections are verified; (3) novelty-based strategy fitness with a 35% share cap. Done in 4.99. Deferred, in this order:

| ID | Task | Status |
|---|---|---|
| LAB-N1 | Pre-benchmark dedupe: skip a candidate whose hash was already accepted, or tell the proposer which solutions are known. | open |
| LAB-N2 | Idle on saturation (no new distinct candidate in N sessions) instead of spending quota. | open |
| LAB-N3 | Harder lab targets once the distinct-candidate rate per 12 h stays low. | open |
| LAB-N4 | Review the three zero-accepted targets (`uniques_in_order`, `elements_in_order`, `elements_unique_order`); the last has a faster baseline, so its failures look like model errors. | open |
| LAB-N5 | Hourly gap until re-measured. | superseded (4.100) |

Freeze (4.100): back to back until 2026-12-15 15:42 UTC, then frozen; LAB-N1..N4 continue in ecooorg/Aether_Lab.

New tasks discovered during execution are appended below with a stable ID, package, dependency, test/evidence contract and safety gate. Do not delete this section or silently discard unresolved items.

### Owner decision record — 2026-12-10

- [x] Owner confirmed in chat that all previously discussed owner confirmations and decisions are approved and unlocked; no …
- [x] Owner confirmed installed PWA acceptance: PASS (OAuth, private send/reply, history/scroll, no public Issue/comment …
- [x] Owner authorized commencement of controlled test evolution and Package 2 work.
- [x] Implementation boundary: keep `evolution_enabled=false` globally; run candidates only in an isolated test lane with no publication to `main`, no production mutation, no G5 activation and no autonomy promotion. This is a safety implementation task, not an outstanding owner approval.
- [ ] P0.6 exact-SHA follow-up at `b5b9cd04b6af29a0f28f30cbdda6683eb14357ca`: G3/G4 accelerated, Sleep, Structure and Supply chain passed; Aether CI failed 2 stale owner-PWA assertions; Capabilities package matrix skipped on …

### Package 1 carry-over into Package 2
- [ ] P1.3/P0.6 — Re-run Aether CI, Structure, Supply chain, Aether Sleep `workflow_dispatch` and exact-SHA G3/G4 after the compaction/FK and pipefail fixes; verify all nine G7 scenarios and signed evidence remain open until …
- [ ] P1.5 — Finish the line-by-line stale-claim audit and documentation acceptance checks; reconcile every version/status carrier against the final exact SHA.
- [ ] P1.6/G3/G5/G7 — Produce distinct registered scenario and independent Critic runs, sign complete exact-SHA manifests, and verify signatures. Do not count aggregate accelerated checks as scenario iterations.

- [ ] T0-07 — attempts 8–11 diagnostics (image without pytest, missing M-03 baseline, `__pycache__` at the worktree guard) were fixed in 3.1.37–3.1.40; full text in `archive/NEXT_pre_4.22_arch.md`. Superseded by A5 (done, attempt 71).

### Candidate-generation hardening (CG-01…CG-10)

Status of each CG item lives in the Wave A/B tables above (CG-01/02 done, CG-05…CG-08 as B2–B5, CG-09 as B1, CG-10 not feasible, CG-12 as B6, CG-13 added in 4.25). Original list: `archive/NEXT_pre_4.22_arch.md`.

### NEXT.md rewrite and two-stage T2-03 gate — 2026-12-11 (4.6.0)

Condensed in 4.85; full text in `archive/NEXT_to_4.84_arch.md`. Gate by table: admission PSI ≤ 0.30, publication PSI ≤ 0.15 with E4 (`admission_decision`, `publication_gate.py`).

### Condensed history (4.22)

Attempts 1–52 (the bounded 7/14/21-attempt tranches, Gemini key carousel wiring, formatting and sandbox diagnostics, and the T2-03 reachability reproduction) are summarized by `archive/NEXT_pre_4.22_arch.md`. Outcome carried forward: no candidate has passed all gates; the 147 ceiling and the two-stage T2-03 gate (4.6.0) govern further attempts.

## Attempt log 54–64 (condensed; full text in `archive/NEXT_attempt_log_54-64_arch.md`)

Causes fixed 4.8–4.15: shared lock cancelling measurements (WF-01), `format_check` completeness, noexec `/tmp`, sandbox output cap, `ulimit -n`, missing capability suite in the sandbox. Attempts 58, 62, 64 were legitimate T2-03 admission rejections; 59 was the first full isolated cycle. Live counts: `aether/state/test_evolution_trial.json`.

## Evolution lane 4.23–4.31 (condensed in 4.32; full text in `archive/NEXT_evolution_lane_4.23-4.31_arch.md`)

- Done: EV-02 prefilter, G4-FLAKE control, B1 E4 sandbox measurement, CG-13 host type check, EV-03, EV-04, EV-05, EV-06, B3 pre-screen (4.23–4.30).
- A5/P6-10: first `test_validated` is attempt 71 (`48796095314`, base `778a157`, `src/analysis-binary.ts`, M-01); remote checks `48796638079`, `48796642189`, `48796646063`, `48796649592` success; ref deleted; main unchanged. D-5 cost: cycle 217 s, one model call.
- Attempts 71-107 (verbatim in `archive/NEXT_attempts_71-107_arch.md`): attempt 90 (`48855923817`) gave the first exact-count E4 evidence (M-05 `analysis-source.ts`, `read_file_direct`, ops effect 0.475, 7/7, p 0.0078); later attempts repeat it. Shadow, test ref only, no proven speedup. A push during a run rolls it back: batch pushes.

### Lab 4.85: archive and proposer meta-evolution

Owner request 2026-12-13. Done: LAB-ARCH-01 (`archive.py`), LAB-META-01 (`strategy.py`); tests `tests/aether_lab/test_archive_strategy.py`. Open, on owner request only: LAB-META-02 (accepted per attempt of selected strategies vs `legacy`, at least 20 attempts each), LAB-ARCH-02 (niches per target, accepts from non-best parents). Details: `aether_lab/README.md`.
