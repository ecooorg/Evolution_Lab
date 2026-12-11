# Aether TRACE — T0 decisions (recorded retrospectively)

| Field | Value |
|---|---|
| Document | `docs/AETHER_TRACE_DECISIONS.md` |
| Status | T0 technical decisions recorded against the already-approved specification and actual implementation; owner decisions are not substituted |
| Recorded | 2026-12-09 |
| Normative sources | `AETHER_TRACE_SPEC.md` §§3–4, 5, 15; `AETHER_TRACE_ROADMAP.md` §4 |

This ADR closes a documentation gap: TRACE T1 implementation had advanced ahead of the T0 decision record. It adds no features, changes no Critic thresholds or access rights, and does not authorize autonomous evolution.

## T0-02 — Evidence origin

TRACE origin is a separate axis from the strength of the GROUND evidence class.

| TRACE origin | Meaning | GROUND class |
|---|---|---|
| `ANCHORED` | External measurement or intervention: Reverse, CI, sandbox | E2, E3, E4 |
| `DERIVED` | Deterministic, verifiable inference: indexing, typing, testing/static analysis | E1 |
| `SIMULATED` | LLM hypothesis, mental simulation, synthetic calibration | E0 |
| `COUNTERFACTUAL` | Counterfactual claim about the system | No direct class |

The implementation preserves the `trace_origin` field name in the `evidence` table and API schemas. `provenance` remains a general concept name and may be used by other entities (for example, a retrodiction record); it is not an alternative name for this column. The label is assigned at creation and protected against modification by a SQLite trigger.

Inheritance: derived evidence cannot be more reliable than its weakest parent. Trust decreases in this order: `ANCHORED > DERIVED > SIMULATED > COUNTERFACTUAL`. `SIMULATED` and `COUNTERFACTUAL` cannot raise edge confidence above 0.30.

## T0-03 — Prior family and PSI

The family is fixed as `M = {nominal, conservative, correlated, no-model, logit-pool}`:

- `nominal`: noisy-OR with weights E0=0.15, E1=0.80, E2=0.60, E3=0.85, E4=0.90.
- `conservative`: same weights ×0.75 (upper bound 0.90), freshness of 0.4 for stale evidence, and a minimum age factor of 0.35.
- `correlated`: maximum individual contribution `max(wᵢ·qᵢ)`; all evidence is treated as dependent.
- `no-model`: nominal, but the SIMULATED contribution is zero.
- `logit-pool`: sigmoid of the sum of logits from `clip(wᵢ·qᵢ, 0.01, 0.99)`.

For a binary claim, PSI is the maximum probability difference between family members; for attribution, it is the maximum total variation between posterior distributions.

| Class | Use | Maximum PSI |
|---|---|---:|
| S0 | Owner report | 0.50 |
| S1 | Scheduler priority | 0.30 |
| S2 | Graph write with confidence > 0.5 / Critic approval | 0.15 |
| S3 | Applying an evolution candidate | 0.10 |
| S4 | Protected ring, protocol and thresholds | Automation prohibited |

Exceeding the threshold means `undetermined` for the corresponding action class. These values are initial normative thresholds from the specification, not empirically calibrated boundaries. They may be revised only after T4 calibration; expanding the family requires an assistant proposal and owner acceptance under D-2.

## T0-04 — DI, EIG and coherent integration

- For an individual binary claim, the DI proxy is `H₂(cμ)`; the report shows the interval across all μ.
- For attribution, the DI proxy is posterior entropy over candidates, normalized by `log₂(n)`.
- The system DI proxy is the share of claims with DI > 0.8 bits and mean PSI across stake classes.
- EIG is the expected reduction in binary entropy using sensitivity/specificity derived from measured GROUND noise; priority is `EIG / cost`. Until T1 passes, EIG is shadow diagnostics only and does not change task ordering.
- “Coherent integration” for H-T1 means completing an observation period without contamination/incidents while incorporating new independent anchored/derived information into the existing graph and passing graph invariants. Absence of an incident alone is not evidence of a causal relationship.

All DI quantities are proxies, not estimates of the true entropy of the entire history.

## T0-05 — Seeded histories and cost

The principle is confirmed: known truth is defined by seed fixtures; synthetic histories are labelled SIMULATED; real measurements remain a separate ANCHORED layer. Metrics, seeds and criteria must be versioned and protected from evolution candidates.

**Measurement on final code SHA `65ed56e1b1213ed16400522259a3a3aa52bf4b59`.** Aether CI run `48351150085`, artifact `trace-t0-runner-cost-48351150085` (artifact ID `16307612641`):

| Metric | Result |
|---|---:|
| Runner | Linux x86_64, Python 3.12.16, 4 logical CPUs |
| Histories | 200 deterministic SIMULATED histories |
| Toy world | 12 binary variables, 4096 states, 24 observations per history |
| Total time | 1.536868 s |
| Median per history | 7.6532 ms |
| p95 per history | 8.0365 ms |
| Linear estimate for 1,000 histories | 7.6843 s |
| Estimate with 25% reserve | 9.6054 s / 0.1601 runner-minutes |
| SHA-256 of seed-result set | `d5466bda997159c9a1e2f9f2360c91215d0e05e84947efb64fa05ffdeae0a979` |

This measures exact enumeration for a bounded synthetic workload, not the full production retrodiction pipeline cost and not the actual Actions billing minutes. T4-02 must repeat the measurement using the real retrodiction algorithm and test batch scaling. Therefore D-5 remains preliminary: the ceiling of 2 candidate-verification runs/week remains; the full verification-cycle budget is determined separately in T0-07.

## T0-07 — Preliminary remote-gate cost baseline

**Exact-SHA measurement:** code SHA `2e8a576e593ebb83ae3935eaf9c7b52e0965ac15`, 2026-12-09. Raw GitHub job start/end durations were summed across the required Linux verification jobs; skipped matrix jobs are excluded.

| Gate | Run ID | Runner time |
|---|---:|---:|
| Aether CI (Reverse Node tests, Aether Python suite, Docker sandbox, preflight, T0-05 probe) | 48371910949 | 126 s |
| Capabilities + artifact job | 48371911163 | 81 s |
| Structure + artifact job | 48371911051 | 26 s |
| Supply chain + artifact job | 48371910987 | 43 s |
| Workflow-dispatch probe | 48372303434 | 4 s |
| **Total** | | **280 s / 4.67 runner-minutes** |

This is a measured lower-bound remote-gate baseline for one Linux code-verification cycle, not billed Actions minutes. It excludes the full OS × Node matrix, model-generated candidate creation, isolated baseline/candidate build-and-test comparison, production metric evaluation and rollback drill. Therefore T0-07 remains **open**; do not extrapolate this value into a full candidate-verification budget. The conservative limit of 2 candidate-verification runs/week remains unchanged until the full cycle is measured.

## Name and data compatibility

- `evidence.trace_origin` is an immutable origin label; it is added by GROUND v5 migration and is the source of truth for evidence.
- `observations` remain GROUND measurements and do not receive a separate TRACE origin column; origin is defined on the evidence created from them.
- `retrodictions.provenance` is the origin field for a retrodiction record, not equivalent to the evidence column.
- API/JSON responses retain the explicit name `trace_origin`; do not introduce a second alias without a migration, as it could diverge from the original field.
- New schemas must document both axes: GROUND `class` and TRACE `trace_origin`.

## T0 summary

| Task | Result |
|---|---|
| T0-02 | Decision recorded |
| T0-03 | Family and initial PSI thresholds recorded; empirical calibration remains in T4 |
| T0-04 | DI/EIG and coherent-integration definition recorded |
| T0-05 | Corpus principle and runner-cost measurement recorded; task complete. Full verification-cycle cost remains a separate T0-07 task |
| T0-07 | Preliminary remote-gate baseline measured: 280 s / 4.67 runner-minutes; full candidate-verification cycle remains open; limit of 2 runs/week retained |

Recording this ADR does not close T0 as a whole: implementation conformance and runner cost have been checked/measured for a bounded synthetic workload; T0-07…T0-09, full scorecard synchronization and the remaining acceptance criteria remain open. T0-05 must not be counted again as incomplete. No phase status is upgraded solely on the basis of this document.

## Change history

| Date | Change |
|---|---|
| 2026-12-09 | Retrospective record of T0-02…T0-05 against the current specification; clarified the names `trace_origin` and `provenance`. |

## Decision — evidence-based verification iterations

Readiness is expressed in unique completed verification iterations and remaining scenario tasks. Elapsed time is not a development-completion criterion. Logical-time simulation is accepted only for logic that can be simulated; real storage, restart, crash, backup and external-service behavior requires real infrastructure evidence. Every iteration binds a run ID, source SHA, evidence digest, independent Critic result and integrity proof. Owner authorization remains a separate control.


## T0-08 — Owner decision safe defaults (recorded 2026-12-10)

The following values are the specification's safe defaults, not inferred owner approvals. Authorization for isolated controlled test evolution does not authorize live evolution.

| Decision | Recorded default / state | Boundary |
|---|---|---|
| D-1 | `Ring-Change` enforcement remains `warn` | Do not switch to `enforce` before T2-07 parity acceptance. |
| D-2 | Prior-family expansion requires an assistant ADR proposal and explicit owner approval | No family expansion is approved by this record. |
| D-3 | A separate Auditor GitHub App is not required for this stage; shared-token identity remains a documented residual risk | Revisit before T3. |
| D-4 | World mode is deferred (`later`) | T-K8 is not active; no world-mode execution is authorized. |
| D-5 | **Pending measurement and owner decision.** The provisional ceiling remains 2 controlled candidate-verification runs/week; the 280-second/4.67-runner-minute remote-gate baseline is only a lower bound and is not the full candidate-cycle cost. | Set the Actions-minute budget and `verification_runs_per_week` only after a valid T0-07 full-cycle sample and explicit owner decision. |
| D-6 | Live evolution remains disabled | A fresh explicit owner instruction is required after ELG-1…ELG-9 and mandatory drills. |
| D-6′ | A3→A4 promotion remains disabled | Requires a separate explicit owner decision after A3 criteria. |

The owner authorized controlled test evolution in an isolated disposable-ref lane only. This is not D-6 approval, does not enable `evolution_enabled`, and does not authorize candidate publication to `main`.
