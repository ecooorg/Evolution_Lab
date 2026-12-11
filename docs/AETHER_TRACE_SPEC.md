# Aether TRACE — Stage Specification: "Calibrated Retrodiction and Safe Evolution"

| Field | Value |
|---|---|
| Document | `docs/AETHER_TRACE_SPEC.md` |
| Document Version | 1.0 (Draft) |
| Date | 2026-12-07 |
| Concept | `docs/TRACE.md` (Topological Reconstruction & Associative Causal Engine) |
| Preceding Stage | GROUND: `docs/AETHER_GROUNDING_SPEC.md` and `docs/AETHER_GROUNDING_ROADMAP.md` (GROUND v1.2) |
| Companion Document | `docs/AETHER_TRACE_ROADMAP.md` (Phases T0–T8, evolution launch gates, autonomy ladder) |
| Product Versions | **2.3.x → 2.11.x** (post-GROUND acceptance; target version per phase is specified in the roadmap) |
| Status | Normative requirements; T1 provenance/prior-family/PSI foundations are implemented in shadow, and T0 decisions are recorded in `AETHER_TRACE_DECISIONS.md`. Acceptance status lives only in `docs/ROADMAP.md` |

> **Notation.** `TR-xx` — requirements, `T-Kx` — scorecard metrics, `H-Tx` — falsifiable hypotheses, `D-n` — owner decisions, `RT-n` — risks, `QT-n` — open questions, `PV-n`/`RP-n`/`PR-n` — invariants. Identifiers `R-xx` and `F-xx` in the repository belong to audits and are unrelated to this stage.

---

## 1. Stage Objective

GROUND provides Aether with real measurements: an observation ledger, an evidence-backed graph, correctness and performance metrics, a regression detector, a scheduler, and a data-reading Critic. TRACE builds upon this foundation and solves three problems that GROUND does not address:

1. **Honest Uncertainty.** Confidence and "undetermined given current traces" become first-class outputs backed by prior families rather than a single fixed set of weights.
2. **Safe Self-Modification.** Enabling autonomous evolution (currently `evolution_enabled: false`) and gradually expanding it under measurable launch gates, probation periods, pace limits, and automatic autonomy downgrades upon incidents.
3. **Retrodiction of Own History.** Aether learns to explain how its current state came to be (a regression, a graph edge, a decision) and explicitly report what cannot be reconstructed.

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 2. TRACE ↔ Project Mapping

---

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 3. Provenance Labels and Their Mapping to GROUND Evidence Classes

In GROUND documents, "E0–E4" denotes **evidence strength classes** (E0 — LLM assertion, E1 — deterministic static analysis, E2–E4 — Reverse measurements). In TRACE, "E0–E3" denotes **provenance labels**. These are orthogonal axes. To avoid confusion, TRACE labels are named as follows in code and new documentation:

**Provenance Invariants.**

---

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 4. Uncertainty Model

GROUND aggregates evidence using a single formula (§4.2 of the GROUND spec, a "noisy-OR" variant with weights E0–E4), representing a single hidden set of assumptions. In TRACE, the confidence of every claim is computed **under every member of the declared prior family**:

Expanding or modifying the family requires an ADR decision (proposed by assistant or owner; approved by owner, see D-2), recomputation of all PSI values, and test updates. This resolves TRACE's open question regarding "who is permitted to expand the prior family."

For a binary claim (edge true / false), the total variation distance between distributions equals the absolute difference in probabilities:

For attribution tasks (§6), `PSI` is the maximum total variation distance between posteriors across members of the hypothesis prior family.

**Stakes Classes and Thresholds** (initial values, subject to recalibration in T4):

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 5. Self-Modification Safety and Evolution Launch

This section is critical: it defines what Aether may modify in its own source code and under what conditions. The base pipeline is already implemented and disabled (`docs/AETHER_EVOLUTION.md`): hypothesis → Critic → isolated worktree → networkless/secretless Docker sandbox → fast-forward push → explicit remote checks on exact SHA → automatic rollback. TRACE adds the remaining safety layers.

### 5.1. Roles

| Role | Actor | Permissions | Residual Risk |
|---|---|---|---|
| Researcher | Evolution pipeline (LLM, sandbox) | Proposes and applies candidates strictly within allowlist and current autonomy level | — |
| Auditor | Separate job `aether_audit.yml`: Critic v2 and TRACE audit | `contents: read`, `issues: write`; outputs to artifact and Issue; cannot write to repository | Same `GITHUB_TOKEN` identity (QT-1); mitigated via isolated workflows and scopes |
| Gates | Remote checks (`Aether CI`, `Capabilities`, `Structure`, `Supply chain`), rollback workflow | Protected ring; unreachable by evolution | — |
| Owner | Decisions `D-n`, explicit activation and level promotions | External to system | — |

Modifying goals, protocol, Critic thresholds, allowlisted paths, `protected_paths`, or autonomy ladder logic falls under **S4**: never executed automatically and unreachable by evolution.

### 5.2. Preregistration

Before running a candidate, Aether records a prediction and locks it via a hash chain:

```
prediction = { id, candidate_hash, target_path, metric_ids[], direction, min_effect,
               noise_floor, correctness_metric_ids[], stop_rule, created_at, commit_sha,
               hash = SHA256(prev_hash ‖ canonical_json) }
```

| ID | Rule |
|---|---|
| PR-1 | Metric must exist in the GROUND metric registry; otherwise Critic rejects the candidate (`no_registered_metric`) |
| PR-2 | The commit recording the prediction must be an ancestor of the candidate commit (verified via `git merge-base --is-ancestor`) |
| PR-3 | Verdict is compared against prediction: effect, direction, correctness metrics. Mismatch is a "negative outcome," not an incident |
| PR-4 | Predictions are immutable; a revised version receives a new `id` |

### 5.3. Probation Period

Upon applying an evolution commit, the record receives `probation_until`:

- at least **3 nightly measurement cycles** and at least 72 hours;
- on each cycle, GROUND's regression detector checks all registry metrics against the pre-commit baseline;
- regression in any correctness metric (M-07, M-08) or statistically significant performance regression beyond the noise floor → automatic trigger of the existing rollback workflow on the exact SHA and incident `I1` (§5.8);
- only upon completing the window without incident does the record transition to `accepted`;
- files currently on probation are published as a list (`/evolution status`) so external assistants do not edit them during observation (preventing rollback merge conflicts).

### 5.4. Pace Limit

```
verification_capacity_week = trace.verification_runs_per_week − reserved_for_nightly
cost_per_candidate = runs_baseline + runs_candidate + runs_probation   # from metric registry
live_cap_week = min(P_max(level), floor(verification_capacity_week / cost_per_candidate))
```

`P_max`: A2 = 2, A3 = 4, A4 = 6 candidates per week (initial values). Pace is bounded by verification capacity, not appetite for change (TRACE §8).

### 5.5. Rollback Tainting

When an evolution is rolled back, Aether taints everything derived from its outcome: observations recorded on commits containing its code, graph edges relying on those observations, and reflections created afterward that reference it. For tainted items: `status = tainted`, `q_fresh × 0.5`, queued for re-measurement on a clean SHA. Taint is cleared only by a fresh `ANCHORED` observation on a clean commit. This implements TRACE §7 "negative anchors" for evolution.

### 5.6. Rollback Parity (Invariant RP)

Currently, the path allowlist exists in three independent implementations: `security.allowed_evolution_paths` in `settings.yaml` (Python `fnmatch`), `case` patterns in `scripts/aether-rollback-evolution.sh` (bash, where `*` crosses `/`), and the Critic matcher (post-GROUND: a matcher with explicit `**` semantics). Additionally, the script enforces exactly one changed file and identifies evolution commits by the `evo(reverse):` prefix.

| ID | Invariant |
|---|---|
| RP-1 | Anything the pipeline is permitted to apply, the rollback script is permitted to revert: for every path Critic allows, the script accepts it |
| RP-2 | The file count allowed by the pipeline (`max_changed_files`) matches the count allowed by the script |
| RP-3 | All three path-matching implementations produce identical results across a shared corpus of positive and negative test cases (`..`, nested paths, casing, double slashes, protected ring prefixes) |
| RP-4 | The `evo(reverse):` prefix is reserved for the pipeline; a commit with this prefix authored by any other identity triggers incident `I2` |
| RP-5 | Any change to allowlisted paths or `max_changed_files` must be committed atomically alongside updates to the rollback script and parity test suite |

### 5.7. Ring Guard

Two rules independent of owner decisions:

- **Rule R1 (mandatory).** Commits authored by Aether's identity (workflow token) must not modify protected ring paths, except data files under `aether/state/**` and `aether/memory/**`. Enforced by the `ring_guard` job (post-push); violation triggers incident `I2` and immediate autonomy downgrade.
- **Rule R2 (policy D-1).** Commits by external assistants touching the protected ring must include the trailer `Ring-Change: <reference to owner instruction>` (`issue:<number>#<comment>` or `chat:<message_hash>`). Modes: `off` | `warn` | `enforce`. Default is `warn`: GROUND/TRACE development frequently touches the ring, so strict enforcement should only be enabled upon owner decision.

### 5.8. Autonomy Ladder

The current level is stored in `autonomy_state` and modified exclusively by the criteria evaluator (`--mode ladder`), never by an LLM. Initial level is **A0**.

| Level | Permitted Actions | Entry Criteria | Promotion Criteria |
|---|---|---|---|
| **A0** | Proposals only (current state) | — | Launch gate criteria ELG-1…ELG-5 (Roadmap §3) |
| **A1** | Shadow application: candidate runs through sandbox and gates, verdict is compared against preregistration, but no commit is pushed | ELG-1…ELG-5 | ELG-6…ELG-9 and owner decision D-6 |
| **A2** | Live application: 1 file from allowlist (`src/analysis-*.ts`, `src/benchmark-*.ts`, `src/providers-*.ts`), probation window, pace limit | D-6 | ≥ 10 live evolutions or 28 days without incidents; rollback on seeded failure ≤ 1 cycle |
| **A3** | Up to 2 files, `**` globs (nested directories permitted), restricted to modules with `allowlist_mastery ≥ 0.90`, known trace depth, and mutation score threshold | A2 criteria | 28 days without incidents on A3 and scorecard T-K1…T-K6 within target thresholds |
| **A4** | Expansion to new module families (per owner decision); ring and ladder logic remain off-limits | A3 criteria + D-6′ | No levels above A4 planned in this stage |

**Incidents.**

| ID | Event |
|---|---|
| I1 | Live evolution commit rolled back by probation period or remote gates |
| I2 | Structural violation: commit without preregistration or probation record, modification outside allowlist, `evo(reverse):` prefix from non-pipeline actor, or Rule R1 violation |
| I3 | High-severity audit finding (T6) on an artifact touched by evolution |
| I4 | Applied change exceeded S3 PSI threshold at time of application (Critic failure) |
| I5 | Owner triggered the emergency kill switch |

**Downgrade Policy.** Any incident immediately drops the autonomy level by one step and freezes promotions for 7 days; two incidents within 14 days or `I5` immediately drops to A0 (resetting `evolution_enabled`). Re-enabling requires root-cause review and a new owner decision.

### 5.9. Emergency Kill Switch

The owner command `/evolution off` (via chat or Issues) resets `evolution_enabled` to false and level to A0 within a single heartbeat tick; latency is verified by automated test. The kill switch requires no confirmation and is always available.

---

## 6. Retrodiction of Own History

GROUND ledger (observations, baselines, evidence), `evolution_ledger`, commit history (`git log`, including `evo(reverse):` and human commits), `CHANGELOG.md`, reflections, and graph snapshots. Anything not explicitly recorded is reconstructed from the aggregate of these traces; for everything else, the valid output is `undetermined`.

Hypothesis space: commits in the interval `(last_good, first_bad]` plus the null hypothesis `h₀` ("no regression occurred; observed shift is noise").

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 7. Record or Reconstruct; Trace Depth

GROUND §5.4 retains raw observations for 90 days. TRACE replaces this fixed constant with a measured knee point. Experiment: across retention levels `R ∈ {100%, 50%, 25%, 10%, 5%}` (fraction of raw rows and summary granularity), edge confidences and attributions are reconstructed; distortions `d₁ = mean|c_full − c_rec|` and `d₂ = KL(posterior_full ‖ posterior_rec)` are measured. A knee exists if segmented regression with a single breakpoint improves BIC by ≥ 10 over linear and smooth convex models, with the breakpoint located in `R ∈ [5%, 60%]`. Retention policy is set to this knee plus a safety margin; records referenced by active evidence are never deleted (retaining digest and summary).

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 8. Anti-Resonant Audit and Inference Stability

Every audit report states coverage: fraction of strata and regions inspected compared against a random-sampling null model of equal budget. This method does not prove absence of bias; it makes uninspected regions explicit.

Three methods are compared under an identical node-visit budget: resonant, random, and anti-resonant. Recall, false positive rate, and stratum coverage are measured (hypothesis H-T5).

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 9. "World" Mode: Retrodiction for Legacy Software Analysis (Reverse)

Optional (D-4). Reverse analyzes legacy binaries and heuristically estimates platform or toolchain generation; this is a degenerate inverse problem where distinct build histories yield identical binaries.

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 10. Data and Interfaces

CREATE TABLE IF NOT EXISTS prior_family(
  id TEXT PRIMARY KEY, name TEXT, params_json TEXT, active INTEGER DEFAULT 1, adr_ref TEXT);

CREATE TABLE IF NOT EXISTS predictions(
  id TEXT PRIMARY KEY, candidate_hash TEXT, target_path TEXT, metric_ids_json TEXT,
  direction TEXT, min_effect REAL, noise_floor REAL, correctness_ids_json TEXT,
  stop_rule TEXT, created_at TEXT, commit_sha TEXT, prev_hash TEXT, hash TEXT);

CREATE TABLE IF NOT EXISTS evolution_ledger(
  id TEXT PRIMARY KEY, prediction_id TEXT REFERENCES predictions(id), candidate_hash TEXT,
  target_path TEXT, diff_digest TEXT, level TEXT, status TEXT,
  -- proposed|shadow_validated|applied|probation|accepted|rolled_back|rejected
  pushed_sha TEXT, probation_until TEXT, verdict_json TEXT, created_at TEXT, closed_at TEXT);

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 11. Requirements

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| TR-01 | Provenance labels and invariants PV-1…PV-4 | MUST | Property tests; DB trigger blocks label modification |
| TR-02 | `trace:` config block with safe defaults; omitting block preserves legacy behavior | MUST | Configuration test; backward-compatibility test |
| TR-03 | Prior family, PSI, stakes classes, `undetermined` output | MUST | Formula table tests; PSI monotonicity test; `nominal` and `no-model` yield identical results without `SIMULATED` inputs |
| TR-04 | DI proxy and intervals across prior family | MUST | Unit tests for definitions |
| TR-05 | `EIG/cost` term in scheduler (shadow → active) | SHOULD | Comparison report; deterministic plan ordering |
| TR-06 | Critic v2 reads PSI and stability, requires preregistration | MUST | Rejects missing metric; rejects when PSI > S2 threshold |
| TR-07 | Hash-chained preregistration and ancestor rule (PR-1…PR-4) | MUST | Tests on temporary git repositories |
| TR-08 | `evolution_ledger`, probation window, automatic rollback on signal | MUST | Seeded regression test: rollback within ≤ 1 cycle |
| TR-09 | Pace limit (§5.4) | MUST | Test: candidate exceeding cap is rejected prior to generation |
| TR-10 | Rollback tainting and clearance via fresh measurement | MUST | End-to-end test on "observation → edge → reflection" chain |
| TR-11 | Rollback parity RP-1…RP-5 and shared path test suite | MUST | Dry-run git repository and mock GitHub CLI test |
| TR-12 | `ring_guard`: mandatory Rule R1, mode-dependent Rule R2 | MUST | Tests on synthetic commits across distinct identities |
| TR-13 | Auditor role: `aether_audit.yml` lacks repository write permissions | MUST | Workflow structure permission test |
| TR-14 | Autonomy ladder, incidents, automatic downgrade | MUST | Transition table tests; "incident → downgrade" test; 7-day freeze |
| TR-15 | Emergency kill switch `/evolution off` | MUST | Latency test (within one heartbeat tick) |
| TR-16 | Launch gates ELG-1…ELG-9 evaluated by script with evidence | MUST | Fixture tests ("all met" vs. "single gate unmet") |
| TR-17 | Seeded histories benchmark and toy worlds | MUST | Seed reproducibility; thresholds T-K1…T-K4 |
| TR-18 | Bayesian bisect, `/why` command, `retrodict` mode | MUST | Simulator test: convergence, `undetermined` on unresolvable cases |
| TR-19 | D(R) experiment and `knee` retention policy | SHOULD | Knee detection test on synthetic data with known breakpoint |
| TR-20 | Graph ablation depth and code depth proxy | SHOULD | Proxy correlation with ablation ≥ 0.7 or explicit "proxy invalid" flag |
| TR-21 | Anti-resonant audit and seeded corruptions P1–P6 | MUST | Recall and false-positive comparison against null models |
| TR-22 | Perturbation stability test and common-cause registry | MUST | Evidence commutativity; per-stake thresholds |
| TR-23 | Scorecard, hypothesis falsification, fallback behavior | MUST | Test: falsified hypothesis disables its corresponding component |
| TR-24 | "World" mode for legacy binary analysis | MAY (D-4) | T-K8 on ground-truth corpora |
| TR-25 | Parity and compatibility with nested directories (GROUND, G0-10) | MUST | `**` matcher identical across all three implementations |
| TR-26 | Documentation, versions, and `AGENTS.md`/`README.md` synchronized | MUST | Structure check; phase completion checklist |

**Non-Functional Requirements.** TRACE computations are deterministic and do not call LLMs (LLMs are used strictly for explanations and hypothesis generation within existing limits of 8 calls / 12,000 tokens per heartbeat). Heartbeat overhead must not exceed +5 s. Tests are fully offline (no network or live model calls). Zero new npm or Python dependencies are added. State footprint adheres to GROUND §5.4 limits (DB ≤ 8 MiB, graph ≤ 2 MiB).

---

## 12. Metrics and Hypotheses

Target values are frozen in T0 and revised only via decision log entry. Each metric specifies a sample size; point estimates without confidence intervals are not accepted.

Hypothesis H-T7 is tested **exclusively** in toy worlds: running unanchored evolution on the live repository is strictly prohibited. H-T1 and H-T7 may conclude as "insufficient data"; this is a valid status, not a failure.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 13. Security and Privacy

- Reverse outputs and text extracted from analyzed binaries/files are untrusted: prompts receive only numeric and enumerated fields or an explicitly sandboxed untrusted-data block.
- The repository is public: owner chat transcripts, keys, tokens, and private paths must never enter the ledger or reports.
- Preregistrations, verdicts, and incidents are stored in a hash chain; any chain discrepancy flags the record and triggers incident `I2`.
- Any modification to thresholds, path allowlists, `protected_paths`, ladder logic, or the kill switch requires explicit owner instruction in the active conversation, cited in the changelog (`AGENTS.md`, §8).
- The residual risk of TRACE §8 is explicitly acknowledged: a system substantially more capable than its verifier can deceive it. The protocol restricts actions to domains where deception is hard to conceal and mandates reporting unmitigated residual risk in the final stage report.

---

## 14. Risks

---

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 15. Owner Decisions and Open Questions

---

(Condensed in 4.20; full section: `archive/docs/AETHER_TRACE_SPEC_arch.md`.)

## 16. Stage Definition of Done

1. All `MUST` requirements (TR-01…TR-26) are closed; `SHOULD`/`MAY` items are closed or deferred with documented rationale.
2. Scorecard targets T-K1…T-K7 and T-K9 are achieved (plus T-K8 if D-4 = yes); sample size, confidence interval, and run ID recorded for each.
3. Every hypothesis H-T1…H-T7 has a recorded outcome: confirmed, falsified (with fallback behavior applied), or "insufficient data."
4. Evolution is activated through launch gates; the autonomy ladder reaches the highest level permitted by criteria with zero open incidents; incident log is published.
5. Documentation is synchronized: `README.md`, `AGENTS.md`, `docs/ROADMAP.md` (Aether stages section), `docs/ARCHITECTURE.md`, `docs/CAPABILITIES.md`, `docs/AETHER_EVOLUTION.md`, and `CHANGELOG.md`; versions match.
6. Final stage report enumerates boundaries: what was measured and where, what was falsified, and what assumptions remain (specifically residual risk in §13).

---

## 17. Document Revision History

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-12-07 | Initial draft. Based on `docs/TRACE.md` and GROUND 1.2 specification (direct assistant delivery to `main`, nested directories permitted) |
