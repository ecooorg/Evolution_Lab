# Aether Grounding — GROUND Stage Roadmap (Phases G0–G7)

| Field | Value |
|---|---|
| Document | `docs/AETHER_GROUNDING_ROADMAP.md` |
| Document Version | 1.9 (G5-11 accepted; G5-12 goal registry and G6-09 structured Reflexion implemented; exact-SHA matrix and sleep acceptance recorded; see §17) |
| Date | 2026-12-10 |
| Companion Document | `docs/AETHER_GROUNDING_SPEC.md` (requirements GR-xx, KPIs K-x, invariants I-x, risks RK-x) |
| Starting Point | Reverse / Aether **2.0.45**, `evolution_enabled: false` |
| Target Outcome | **2.3.0** — Aether with a working measurement ledger, evidence-backed graph, real codelets/drives, and Critic v2 |
| Phase Status | **G0: done**; **G1: done**; G2: **done** (G2-01…09 accepted; G2-06 exact-SHA CLI dispatch regression accepted in 3.1.20 (Aether CI 48361501860; Capabilities 48361501532; Structure 48361501626; Supply chain 48361501508)); G3: **in progress** (G3-01…04/G3-07 accepted; accelerated G3 7/7 independent real-graph evaluations passed with 0 invariant violations (latest accelerated run 48490179256); scenario-iteration acceptance remains 0/7; manual sleep telemetry is not a substitute for the 7 registered G3 scenario iterations); G4: **in progress** (G4-01/02/05/10 accepted; run 48489069225 calibrated M-01…M-08 and passed same-code controls, but later rerun 48490179256 failed with noisy M-04/M-05/M-06 and a failed same-code control; full acceptance still awaits stable calibration, scenario-iteration evidence and long-term baselines); G5: **in progress** (G5-01…05/G5-10/G5-11 accepted; G5-12 hierarchy and proposal-only tests; G5-06/07 shadow instrumentation, independent replay, scenario-iteration evaluator and owner-authorized activation/legacy-rollback workflow implemented; exact-SHA sleep acceptance 48490837769 finalized G5 evidence, but `owner_authorization_ref=null`, eight G5 scenario iterations including runtime-safety evidence remain open; mode stays shadow; Aether CI 48375770642 passed); G6: **in progress** (G6-01…04/G6-06/07/G6-09 implemented; G6-05 installed-PWA owner acceptance is PASS; automated coverage/trust scenarios remain open); G7: **in progress** (G7-03 storage telemetry delivered; sleep acceptance 48490837769 captured two same-SHA reproducibility windows and five read-only profiles, but G7 retention and recovery scenario iterations remain open) |

> Status vocabulary matches `ROADMAP.md`: done / in progress / not started / open / partial / pending verification. A checkmark `[x]` is set only when code, automated verification, and a recorded run ID are all present.

**GROUND Status as of 2026-12-08 (G1 closed; product version 3.1.6).** G0-01 completed in 2.0.46; G0-02, G0-03, G0-06, and G0-08 in 2.0.47; G0-07 and G0-09–G0-11 implemented in 2.0.48; Biome fixture corrections released in 2.0.49–2.0.53; nested probe runs inside the real checkout; 2.0.54 fixes source file generation; 2.0.55 scopes the temporary Knip project strictly to the nested fixture; 2.0.56 migrates intentional Knip ignores into it; 2.0.57 restores the `mental_simulation` API; 2.0.58 adds controlled-execution CLI gates and Docker acceptance for benchmark/validate; 2.0.59 wires gate helpers into the CLI; 2.0.60 normalizes TypeScript formatting and synchronizes the Biome schema. 2.0.61 fixes the CLI acceptance harness: benchmark/validate pass only with explicit `CONTROLLED_EXECUTION`, allowlist, and temporary root. G0 closed on SHA `577c219edb22b38d487f15f60cb55ebf2b0a3c49`: Aether CI 47971783788, Capabilities 47971783810, Structure 47971784010, and Supply chain 47971783822 — all four green. G0-04 confirmed via real benchmark/validate in Docker; G0-05: two series of 10/10 successful runs, CV 8.55% and 3.02%, pooled CV 6.46% (`high-load flag=true` in both runs; per-metric calibration remains a G4 task). Nested-fixture/tooling probe green. G0-01…G0-12 closed; G1-01 (idempotent SQLite ledger schema migration) implemented in 2.0.63 and verified; G1-02 (Pydantic Observation/Evidence/Profile contracts) implemented and verified in 2.0.64; G1-03 (fixed allowlisted profile registry) implemented in 2.0.65; G1-04 implemented and verified on SHA `64024be30a77bc9c5ceb659a807ccdb7cf036f5c` (Aether CI 47985186944, Capabilities 47985187116, Structure 47985186935, Supply chain 47985187012; workflow dispatch probe 47985358650); G1-05 implemented and verified on SHA `83084b369ecf88e55057dc021cd1c76c7d52a7fd` (Aether CI 47986031919, Capabilities 47986031953, Structure 47986031894, Supply chain 47986031983; workflow dispatch probe 47986201817); G1-06 CLI (measure/ledger) implemented and verified on SHA `26043fc90a28340b7d70f3c9d1ebca1979a52514` (Aether CI 47987275668, Capabilities 47987275617, Structure 47987275637, Supply chain 47987275591; workflow dispatch probe 47987457973). Initial failure due to missing `json` import fixed in 2.0.74. G1-07 corpus v0 added in 2.0.76; initial Aether CI passed 173 tests, but the format gate flagged four TypeScript fixture files. 2.0.77 formatted them with two spaces, whereas the canonical TypeScript printer uses four; 2.0.78 applied four spaces, but three files still differed in quote style; the TypeScript printer uses single quotes. 2.0.79 applied single quotes and four spaces, but the printer also strips blank lines between top-level statements. 2.0.80 removes those lines and updates the digest. Exact-SHA verification pending. G1-08 implemented in 2.0.81: raw Reverse CLI output is wrapped in an explicit `<untrusted_data>` block; outside the block, only enum `status` and numeric `exit_code` are passed. Injection regression test added. G1-09 implemented in 2.0.82: added owner command `/ledger` backed by a bounded read-only ledger report; CLI and chat share a single contract. G1-10 implemented in 2.0.83: `grounding.enabled: true` is permitted only with `mode: shadow`; an omitted section in legacy settings defaults to disabled. G1-11 implemented in 2.0.84: sleep workflow runs `health`, `source_inventory` for `tests/aether/corpus` and nested `mini-project`, writing the summary to the GitHub Actions job summary. Added mandatory acceptance gate: all three JSON responses must contain `status=completed` and `observation.id`; otherwise the sleep job fails red. G1-11 accepted: sleep dispatch 48019937221 and Aether CI 48019704508 passed on SHA `09e255fae8a04c086ae043522eba4dc962d81ab4`; Capabilities 48019704437, Structure 48019704400, and Supply chain 48019704471 are also green. Read-only ledger post-persistence confirmed three records for this SHA (`obs_742dd051eaa942e29fb2807073a4d75a`, `obs_dbcc9e5d4f6d4546aa37eebd40cefd97`, `obs_bbbe26d8a08d45b79dd4332356edee62`) with `host_class=gh-linux-x64-ubuntu26-20261129.15.1`. `grounding.enabled=true` in shadow only; `evolution_enabled=false`. G1-12 closed in 2.1.0; G2-01 and G2-02 closed; next phase is G2-03.

**Delivery checkpoint — 2026-12-08 (code SHA `174b0dd577bd4bccae1fbfe818a7f1432529a1c0`; state commit `36d67ea4844f78c02c92d1185ea7c887e117eff1`).** Structural indexing is now provenance-backed: `indexer@2` attaches E1 to structural nodes and hyperedges, rotates evidence on content changes, and is a no-op on an unchanged second pass. `repo_inspector.inspect_repository` delegates to the indexer while retaining the external-root compatibility path. The nightly sleep cycle indexes the real graph, evaluates it in shadow mode without writing proposed confidence back, checks I-1…I-7, compares confidence deltas and publishes a summary. Successful nightly run **48087436701** recorded 162/162 structural nodes with E1, 390 E1-backed edges, zero invariant findings, zero confidence discrepancies >0.2, and 5/5 scheduled read-only observations. The initial report was push-triggered and is telemetry only and does not close a unique scenario iteration. G3-06 now requires seven independent graph-verification scenario iterations, with complete E1 coverage, zero invariant findings and zero unexplained confidence discrepancies; additional per-iteration monitoring remains informative and does not replace scenario acceptance. The owner is notified before any shadow→active change.

The G4 pipeline now records M-01 build time inside the fixed Docker sandbox, M-02 test-suite time on the CI runner, M-03 benchmark, M-07 golden validation, and per-iteration M-04/M-05/M-06/M-08 read-only profile samples. Baselines are host- and code-fingerprint-scoped and calibrate only after each metric's registered minimum; quality-gate output is currently `insufficient_data`, as expected for the first run. Successful measurement run **48087436811** persisted the ledger; seeded 20+20 regression is wired for a tagged/manual run but is not yet accepted. G3/G4 phases remain **in progress**; source evolution remains disabled.

**G3/G4 repeated accelerated exact-SHA acceptance — 2026-12-09.** Second run `48363706820` on SHA `380b5fd2a4171af92b66a6d57c405ca09bb30dc5` repeated the results: G3 7/7 independent real-graph shadow evaluations, zero invariant violations; G4 28 controlled repetitions; all M-01…M-08 calibrated; seeded positive control detected regression; same-code control passed; no acceptance errors. State remains `PROVISIONALLY_ACCEPTED`; scenario-iteration evidence and long-term baselines remain open. Artifact: `aether-accelerated-g3-g4-48363706820`.

**Exact-SHA stabilization and sleep acceptance — 2026-12-09.** Code SHA `092e37706768454603fedd1609ba0d404baabcc4` passed Aether CI `48375770642`, Capabilities `48375770422`, Structure `48375770487`, Supply chain `48375770559`, exact-SHA remote dispatch acceptance `48376122475`, and the full Linux/Windows/macOS Node 22/24 matrix `48376603230`. Rollback guard acceptance `48378044058` passed; its negative child `48378073766` refused to roll back the non-evolution commit (expected fail-closed behavior; no rollback occurred). Exact-SHA sleep acceptance `48378128170` completed G3 shadow graph publication, G5 read-only evidence and two G7 same-SHA reproducibility windows with five read-only profiles. State-only commits: `e13f410f229f80415fc4f09251b674faf23e7d3a` and `b6041635ce1f5c7a35475bf727ff336320304a6f`. This manual acceptance is not a scheduled workflow run and does not satisfy G3's seven independent graph-verification scenario iterations, G5's seven independent shadow scenario iterations or G7's G7 retention and recovery scenario iterations. The G5 activation/rollback step was skipped; `owner_authorization_ref=null`, `mode=shadow`, and `evolution_enabled=false` remain unchanged.

---

## 1. Delivery Model

The current execution queue is [root NEXT.md](../NEXT.md): four packages requiring parallel execution of product tasks and the maximum possible number of independent verification iterations. A package closes only after task completion, exact-SHA verification, and green CI. Detailed rules are in [AGENTS.md](../AGENTS.md).

### 1.1. Process Specifics (Factored into Planning)

- The owner does not copy or upload files to the repository. AI assistants push changes via GitHub integration: small, safe changes may go directly to `main`, while independent or unverified work goes into short-lived branches and PRs. All updates use expected SHA and fast-forward; force-pushing and history rewriting are prohibited (`AGENTS.md` §2).
- There is no pre-merge CI gate: checks run post-push in GitHub Actions. Therefore, every task is a small atomic commit leaving `main` functional, with new mechanisms disabled or in shadow mode by default.
- Failure diagnostics: the assistant reads run results (run ID, logs, `AI-DEBUG-SUMMARY.md`) via connector; if an artifact is inaccessible via connector, the summary is pasted into chat.
- Files in `aether/core/`, `aether/storage/`, `aether/llm/`, `aether/comms/`, `aether/config/`, `tests/aether/`, and `.github/workflows/` are protected from **Aether self-modification**, but are committed directly to `main` by an external assistant. Such changes are marked below with 🔒.
- Zero new npm dependencies are added (Reverse runtime remains unchanged). Python dependencies require an explicit decision.

### 1.2. Mandatory Per-Phase Checklist (Phase Definition of Done)

1. Code + automated tests in `tests/aether/` and/or `tests/reverse/`.
2. Green runs: **Aether CI**, **Capabilities** (Linux), **Structure**, **Supply chain**; for modified workflows, their own workflow run.
3. Run ID of every green run recorded in `ROADMAP.md` (*Status at a glance* block) and in the phase log (§9).
4. Synchronized versions: `package.json`, `package-lock.json`, `src/core-version.ts`, `server.json`, `docs/ROADMAP.md`; entry added to `CHANGELOG.md`.
5. Updated documentation: `docs/ARCHITECTURE.md` ("planned" → "implemented"), `docs/CAPABILITIES.md`, `README.md`, `docs/AETHER_*`.
6. Passed "no self-modification of protected paths" check (existing tests remain green).
7. Phase limitations (what is **not** proven) recorded in `CAPABILITIES.md`.
8. Phase rollback plan documented and verified (§2, "Rollback" column).
9. All phase changes committed in small atomic commits via GitHub integration. Use a short-lived branch/PR when a component requires isolation prior to verification; direct commits to `main` are permitted for small, safe edits. Expected SHA, fast-forward, and no force-push are mandatory.
10. New mechanisms are disabled or in shadow mode by default; migrations and schemas are backward-compatible.
11. If a post-push check fails red, the next commit fixes forward or reverts via a revert commit; the phase does not close until the final SHA achieves green runs.

### 1.3. "Flag → Shadow → Active" Principle

Every new mechanism first writes data in shadow mode (without altering heartbeat or chat behavior), is then surfaced to the owner, and only after sufficient data accumulation begins influencing codelets, drives, and Critic. This allows rolling back behavioral impact via `grounding.*` flags without losing collected data. Under a direct-delivery model without pre-merge checks, this principle is mandatory: code may land on `main` before behavioral verification, so behavioral activation is always decoupled from code landing and enabled via a separate commit against objective criteria (G3-06, G5-07).

### 1.4. Nested Directories Permitted

Arbitrary directory nesting is permitted (`src/`, `tests/`, `aether/`, corpus). Legacy restrictions—flat `src/` (`AGENTS.md` §2) and `tests/check-structure.mjs` rules (depth limit, "imports do not leave flat `src/`")—are lifted in G0, **before** introducing the first nested file. Sequence: (1) backward-compatible tooling updates with green checks on flat layout; (2) nested-structure test fixtures; (3) only then nested product files. Migrating existing files into subdirectories is out of scope for this stage.

---

## 2. Phase Overview and Completion Units

| Phase | Deliverable | Required Verification Iterations | Closure Criterion |
|---|---|---:|---|
| **G0** | Contracts and Tooling | 0 active; historical acceptance | Preserved ADRs and regression tests |
| **G1** | Measurements and Safety Ledger | 0 active; historical acceptance | Schemas, ledger, and read-only acceptance |
| **G2** | Structural Indexer and Graph | 0 active; historical acceptance | Real graph, E1 evidence, and invariants |
| **G3** | Evidence and Contradiction Engine | 7 scenario iterations | All 7 scenarios from G3 manifest pass Critic and integrity verification |
| **G4** | Performance and Correctness | Per registry: `min_runs` per metric plus no-change controls | Baselines bound to current source fingerprint and runner class; noise and regressions within thresholds |
| **G5** | Scheduler, Codelets, Drives, and Motivational Signals | 8 scenario iterations | All G5 scenarios pass; runtime overhead ≤ 5s; zero determinism/owner-priority violations; separate owner approval |
| **G6** | Critic v2 and Owner Interface | 1 PWA acceptance iteration plus registered coverage/trust scenarios | Manual PWA acceptance by owner plus automated coverage/trust checks |
| **G7** | Retention, Recovery, and Final Acceptance | 9 scenario iterations | Logical-time expiry and real storage/recovery scenarios verified by independent evidence |

Exact counts for G3/G5/G7 are taken from registered scenario manifests. For G4, iteration count is derived from `metrics.yaml` (`min_runs`) and the set of no-change controls; arbitrary estimates are not substituted. G0–G2 remain historically accepted phases and add no active iterations to the current backlog.

**Approved Intrinsic Motivation Integration (R&A 3.0, 2026-12-08).** Detailed specification: [AETHER_MOTIVATION.md](AETHER_MOTIVATION.md). This is an extension of G5–G7, not a separate stage:
- **G5-10:** Typed signals for Knowledge Gap, Information Gain, Prediction Error, Novelty, Goal Relevance, Actionability, Resource Cost, and Evidence Quality; all signals shadow-only.
- **G5-11:** Preregistration of forecasts prior to measurement and noise-aware Prediction Error; surprise is neither evidence nor an intrinsic reward.
- **G5-12:** Owner/System/Development/Research Goal hierarchy and Research Goal proposal generation without autonomous execution authority.
- **G6-09:** Structured Reflexion following significant actions/failures; lessons stored as testable hypotheses.
- **G7-09:** Motivation-loop verification iterations: calibration, repeatability, novelty decay, no-action, budgets, loop-freedom, and absence of Critic bypasses.

Phase readiness is determined solely by its scenarios, quality thresholds, negative checks, and evidence. Independent workstreams may run in parallel; wiring a component into active behavior is forbidden until its own gates pass and explicit owner approval is granted. Source evolution is not enabled by this migration.

### 2.1. Parallel Tracks (Non-Blocking to Stage)

| Track | Scope | Relation to Stage |
|---|---|---|
| **E-track** | Failed rollback drill in a throwaway GitHub repo; trial model candidate in sandbox (remaining R-21 conditions) | Independent. Trial candidate must **not** run until G4 completes (requires external metric); rollback drill may run anytime |
| **D-track** | Documentation hygiene (stale version 2.0.19 in README; outdated process descriptions in README, `AGENTS.md`, `docs/GITHUB.md`; condensing verbose sections of ROADMAP/AUDIT) | Closed incrementally across each phase (GR-20) |
| **Q-residual** | Remainder of patch Q (in CAPABILITIES) | Out of stage; non-overlapping |

### 2.2. Dependency Graph

```
G0 ──▶ G1 ──▶ G2 ──▶ G3 ──┐
        │                 ├─▶ G5 ──▶ G6 ──▶ G7
        └────────▶ G4 ────┘
```

G3 and G4 may run in parallel after G2 if assistant/session capacity allows; sequentially, the order is G3 → G4.

---

## 3. G0 — Discovery, Contracts, Process, and Nesting (2.0.46)

**Objective.** Eliminate assumptions: exact CLI signatures, output schemas, sandbox capabilities, and runner constraints; align process rules and repository tooling with direct assistant delivery and nested directories. Aether and Reverse runtime behavior remains unchanged.

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 4. G1 — Measurement Bridge and Ledger (2.1.0)

**Objective.** Every Aether invocation of Reverse leaves a verifiable `Observation` record. Read-only profiles only at this phase.

**Phase Exit.**
- [x] GR-01, GR-02, GR-17 (partial), GR-19 closed.
- [x] Every shadow iteration records observations; `/ledger` displays them.
- [x] New measurements and ledger writes are never called from `--mode pulse`; `test_pulse_mode_does_not_call_measurement_or_ledger` verifies pulse path isolation.
- [x] Zero graph writes in this phase (ledger only): state commit modified only `aether/memory/memory.db`; graph has 93 nodes, 0 hyperedges.

**What Remains Unproven After G1.** Performance measurements; impact on codelets; linkage between observations and graph.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 5. G2 — Structural Indexer and Graph v2 (2.1.1)

**Objective.** Populate the graph with real, verifiable structural facts about Reverse without using LLMs.

**Phase Exit.**
- [x] K-1: 100% of `src/**/*.ts` (162/162) are nodes backed by E1 evidence (Aether sleep 48087436701).
- [x] I-1…I-7 hold on the real graph (Aether sleep 48087436701: 0 findings).
- [x] Repeated `index` with no changes produces zero diff (K-5; `test_structural_indexer_attaches_e1_and_is_incremental_noop`).
- [x] `reverse_mastery` remains 0 in this phase under the new definition (no behavioral evidence yet)—expected and documented in the report to avoid simulating progress.

**Limitations (Recorded in CAPABILITIES).** Textual/static parsing only; dynamic imports and re-exports may be missed; E1 confidence is capped at 0.8.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 6. G3 — Evidence and Contradiction Engine (2.1.2)

**Objective.** Graph confidence is computed from evidence per §4 of the specification and protected against model inflation.

**Phase Exit.**
- [x] GR-05, GR-06, GR-07, GR-08 closed.
- [x] K-4 achieved: zero edges with `confidence > 0.5` lacking ≥ E1 evidence (I-2 real-graph report, 0 findings).
- [x] Test "model cannot raise confidence above 0.30 without external evidence" green.
- [ ] G3-06 criteria met, mode switched to `active` in a separate commit, switch recorded in decision log.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 7. G4 — Performance and Correctness Measurement (2.2.0)

**Objective.** Establish an external verification suite independent of evolution: golden correctness and performance metrics with noise thresholds.

**Phase Exit.**
- [ ] GR-03, GR-09, GR-10, GR-15, GR-17, GR-18 closed.
- [ ] K-6: ≥ 5 of 6 perf metrics achieve CV ≤ 10% or are properly flagged `noisy`.
- [ ] K-7: regression detector achieves ≥ 95% detection at ≤ 5% false-positive rate (20 + 20 runs).
- [ ] Correctness metrics M-07 and M-08 green on baseline commit.
- [ ] First E-track candidate **cleared for planning** (not for enabling evolution).

**Owner Advisory.** If runner noise prevents stable measurement of performance metrics, the stage does not halt: the gate relies on correctness metrics while performance metrics remain informational (documented in CAPABILITIES). This is an expected, normal outcome rather than a failure.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 8. G5 — Scheduler, Real Codelets, and Drives (2.2.1)

**Objective.** Aether's attention and motivation begin operating on real empirical data.

**Phase Exit.**
- [ ] GR-11, GR-12 closed.
- [ ] K-2 ≥ 0.40 intermediate (final threshold 0.60 at G7); K-3 increasing week-over-week.
- [ ] Heartbeat overhead ≤ 5s; verification-iteration plan ≤ 20 min (K-8).
- [ ] G5-07 criteria met, switch recorded in decision log.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 9. G6 — Critic v2 and Owner Interface (2.3.0)

**Objective.** Critic decisions are grounded in the graph and baselines; the owner sees exactly what was measured and how trustworthy it is.

**Phase Exit.**
- [ ] GR-13, GR-14, GR-18, GR-19 closed.
- [ ] Any hypothesis lacking a fresh baseline is rejected (K-11 = 100% on test suite).
- [ ] Owner completed scenarios: `/measure`, `/coverage`, `/ledger`, `/graph` in private chat and Issues, outcome recorded.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 10. G7 — Stabilization and Stage Acceptance (2.3.x)

**Objective.** Prove resilience across retention/recovery scenarios and decide whether the metric suite is suitable as a foundation for evolution.

**Stage Exit.** See §12 (acceptance criteria) and §15 of the specification.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 11. Milestones and Per-Phase Metrics

Expected KPI trajectory (targets, not guarantees):

(`reverse_mastery` growth in G4–G6 is driven by behavioral evidence: measurements and `tested_by` links. If G4 gains fall below target, that signals expanding the corpus or test links rather than weakening the metric definition.)

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 12. Stage Acceptance Criteria and Stop Conditions

1. Checklist §1.2 completed for all phases G0–G7.
2. K-1…K-11 achieved; every value backed by an Actions run with run ID recorded in `ROADMAP.md`.
3. ADRs and final boundary report (G7-06) committed to `main`; go/no-go decision recorded by owner (G7-07).
4. `evolution_enabled: false` remained unchanged.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 13. Verification-Iteration Closure Plan

The next iteration is selected from `next_iterations` in the launch-gate report. A failed, duplicated, unsigned, or Critic-rejected run does not close a scenario. Logical time is used strictly for simulated timers/expiry; storage reopen, restart, crash/WAL recovery, and backup restore require real infrastructure evidence.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## 18. Package 1 Integrity and Recovery Follow-Up (2026-12-10; product 3.1.28)

- Accelerated run 48490179256 passed seven independent G3 graph checks with zero invariant violations. It did not provide the seven distinct signed/Critic-reviewed G3 scenario iterations.
- The same run failed G4: M-04, M-05 and M-06 were classified noisy, and the same-code no-change gate did not pass. The earlier successful G4 control run 48489069225 remains historical evidence only; thresholds are unchanged.
- Aether Sleep 48490837769 completed two same-SHA reproducibility windows and the read-only G7 capture. Those windows do not replace the nine registered G7 scenarios.
- Added a G7 corrupt-database negative regression. Snapshot telemetry must fail closed and leave the corrupted database bytes unchanged.
- Iteration manifests now require Ed25519 verification against the pinned Actions public-key variable. The signing payload binds gate, scenario, iteration/run IDs, source SHA, …

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## Package 1 — Current Security and Deployment Parity (2026-12-10)

The current Aether security posture has two distinct trust boundaries: (1) static Owner Console assets are public and contain only non-secret runtime routing configuration; (2) chat messages and owner mutations are private Worker API data and require an authenticated owner session. Missing API configuration fails closed, and the UI has no GitHub Issues fallback. The Worker webhook uses fail-closed secret validation, constant-time comparison, bounded JSON parsing and duplicate-reply protection. Successful deployment runs `48511531099` (Worker) and `48511531273` (Pages) on SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3` establish deployment only; the owner subsequently confirmed OAuth, private send/reply, history/scroll and no-public-Issue behavior as PASS.

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_ROADMAP_arch.md`.)

## Package 1 Transport and Signature Integration Checkpoint — 2026-12-10

Private chat deployment is complete on the current deployed UI SHA: Worker `48511531099` and Pages `48511531273` succeeded. The PWA now reconciles messages incrementally and preserves reading position; owner-confirmed OAuth and private send/reply acceptance is PASS. The iteration verifier, Ed25519 signer helper and owner-only signing workflow are implemented, but the source workflows do not yet emit the required scenario artifact batches. G3/G5/G7 scenario evidence therefore remains pending. G4's earlier noisy rerun `48490179256` is superseded by pinned-runner acceptance `48518198484`, which passed all eight calibrations and same-code controls at unchanged limits. G5 remains shadow and `evolution_enabled=false`.

---

## Pinned G4 Runner Result — 2026-12-10

The accelerated G3/G4 workflow is pinned to `ubuntu-24.04` so runner-image drift does not contaminate the host-specific baseline. Run `48518198484` on SHA `6a0ba6bac0731b7eb499422dea9ffa7589bf6bff` passed all seven independent G3 graph evaluations, all eight G4 metric calibrations and the same-code no-change control. This does not close the seven registered signed G3 scenarios, the eight G5 scenarios, the nine G7 scenarios or long-term G4 baselines. `max_cv=0.10` and all metric thresholds are unchanged. This is accelerated acceptance evidence only; registered signed G3/G5/G7 scenarios and long-term baselines remain required.


## Package 1 owner-acceptance and evidence-signing reconciliation — 2026-12-10

The owner confirmed installed-PWA OAuth, private send/reply, history/scroll and no-public-Issue fallback as PASS. The owner also reports the paired Ed25519 Actions secret and public-key variable configured. The dedicated owner-only signing workflow is present; G3/G5/G7 source artifact production and distinct Critic run evidence remain open. These confirmations do not change `evolution_enabled=false` or G5 shadow mode.
