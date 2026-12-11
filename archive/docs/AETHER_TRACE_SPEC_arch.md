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

### 1.1. Context & Positioning

GROUND provides Aether with real measurements: an observation ledger, an evidence-backed graph, correctness and performance metrics, a regression detector, a scheduler, and a data-reading Critic. TRACE builds upon this foundation and solves three problems that GROUND does not address:

1. **Honest Uncertainty.** Confidence and "undetermined given current traces" become first-class outputs backed by prior families rather than a single fixed set of weights.
2. **Safe Self-Modification.** Enabling autonomous evolution (currently `evolution_enabled: false`) and gradually expanding it under measurable launch gates, probation periods, pace limits, and automatic autonomy downgrades upon incidents.
3. **Retrodiction of Own History.** Aether learns to explain how its current state came to be (a regression, a graph edge, a decision) and explicitly report what cannot be reconstructed.

### 1.2. Measurable Development Goal (Headline)

> **Aether explains its own past with calibrated uncertainty.**
> On a benchmark suite of seeded histories with known ground truth, the probabilities Aether assigns to root causes match observed frequencies (ECE ≤ 0.08), the true cause ranks in its top-3 in at least 85% of cases, and where traces leave the cause underdetermined, it outputs "undetermined" instead of guessing.

This complements GROUND's goals ("graph and drives grounded in real data") and serves as a second development axis: GROUND answers "what was measured," while TRACE answers "how much can we trust the inference about the past, and what to do when we cannot."

### 1.2.1. Approved Goal: Functional Self-Motivation

In the R&A 3.0 cycle, TRACE also ensures the safe integration of the [Intrinsic Motivation Specification](AETHER_MOTIVATION.md). Aether must be able to formulate its own long-term Research Goals based on knowledge gaps, expected information gain, forecast-vs-measurement discrepancies, novelty, and contribution to Development Goals.

This is an engineering goal for functional autonomy, **not a claim of subjective consciousness**. Motivation ranks proposals and does not grant permission for action or self-modification. Owner Goals and System Goals take precedence; source evolution remains a separate loop governed by ELG-1…ELG-9 and a fresh, explicit owner decision.

Phase distribution: G5–G7 create and validate motivational signals in shadow mode; T0 freezes contracts; T1 calibrates uncertainty; T2 brings the motivational scheduler inside the safety envelope; T3 preserves launch gate independence; T4–T8 verify history, stability, and boundaries for further initiative.

The complete set of metrics is defined in §12 (scorecard T-K1…T-K9). Any TRACE hypothesis may be falsified experimentally; falsification is a valid outcome with pre-specified fallback behavior (§12.2).

### 1.3. Non-Goals

- Implementing Level C ("history laboratory," world-reconstruction ensembles) or training data for ASI. Decisions regarding it are deferred to T8 as a research-track question.
- Claims about superintelligence. TRACE is applied as a set of engineering principles to a small system; we do not compute true conditional history entropy, using explicitly named proxies instead (§4).
- Modifying Reverse's behavior. The "world" mode (§9) is implemented on the Aether side by default; porting it to TypeScript is a separate decision (D-4) and a separate change governed by Reverse rules.
- Enabling evolution via a "single flag": activation and expansion occur strictly through launch gates and the autonomy ladder (§5).

---

## 2. TRACE ↔ Project Mapping

| TRACE Section | What We Adopt in Aether | Proxy / Constraint | Where |
|---|---|---|---|
| §1 The past is inferred, DI | Distribution over causes and DI interval instead of a point estimate | Entropies over finite hypothesis sets, not all possible histories | §4, §6 |
| §2.1 Rate–distortion D(R) | Curve of "how much ledger to retain vs. reconstructability" and retention knee | Measured on Aether's ledger, not in theory | §7 |
| §2.2 Trace depth, H1 | Node/module depth via ablation; testing "skeleton survives loss of detail" | For code: static proxy calibrated via ablation | §7 |
| §2.3 Prior family, PSI | Family of evidence aggregation methods; PSI as actionability threshold | For binary claims: `d_TV = |p − p′|` | §4 |
| §3 Two scales, selection correction | Inference stability across training histories, models, hosts, and evidence ordering | Necessary, not sufficient (common-mode failure is invisible) | §8 |
| §4 Three sources of information | Measurement scheduler ranked by expected information gain; simulation adds zero knowledge | Outcome model uses baseline noise profiles from GROUND | §4.5 |
| §5 Levels A/B/C | A: retrodiction from existing traces; B: targeted measurement; C: out of scope | — | §6, §1.3 |
| §6 Record or reconstruct | Retention policy derived from D(R) | — | §7 |
| §7 Anti-resonant addressing | Inverse-frequency sampling, contradiction search, negative anchors | Does not prove absence of bias; generates coverage report | §8 |
| §8 Safety of self-modification | Roles, preregistration, probation, pace limit, tainting, ring guard, autonomy ladder | Shared `GITHUB_TOKEN` identity remains a residual risk | §5 |
| §9 Testable predictions | Hypotheses H-T1…H-T7 with falsification conditions | Sample sizes are small for slow-accumulating hypotheses | §12.2 |
| §10 Data and E0–E3 labels | Immutable provenance labels `ANCHORED/DERIVED/SIMULATED/COUNTERFACTUAL` | Renamed to avoid collision with GROUND's E0–E4 evidence classes | §3 |
| §11 Admission order | Phases T0–T8 with entry criteria | — | Roadmap |
| §12 Open questions | Decisions D-1…D-6 and open questions QT-1…QT-6 | — | §15 |

---

## 3. Provenance Labels and Their Mapping to GROUND Evidence Classes

In GROUND documents, "E0–E4" denotes **evidence strength classes** (E0 — LLM assertion, E1 — deterministic static analysis, E2–E4 — Reverse measurements). In TRACE, "E0–E3" denotes **provenance labels**. These are orthogonal axes. To avoid confusion, TRACE labels are named as follows in code and new documentation:

| Label (Code) | Meaning | TRACE Equivalent | GROUND Class Equivalent |
|---|---|---|---|
| `ANCHORED` | Measurement or intervention in the external world (Reverse, CI, sandbox) | E0 | E2, E3, E4 |
| `DERIVED` | Verified inference in a formal domain (AST/source parsing, type checking, tests) | E1 | E1 |
| `SIMULATED` | Model-dependent: LLM hypotheses, Critic "mental simulation," synthetic calibration | E2 | E0 |
| `COUNTERFACTUAL` | Counterfactual statement about the system itself ("what would have happened if…") | E3 | — (new category) |

**Provenance Invariants.**

| ID | Invariant |
|---|---|
| PV-1 | The label is written upon record creation and is immutable (enforced in DB via a trigger blocking `UPDATE` on the column) |
| PV-2 | `SIMULATED` and `COUNTERFACTUAL` cannot raise edge `confidence` above the hypothesis ceiling (0.30); only `ANCHORED` or `DERIVED` evidence can raise it further |
| PV-3 | Calibration results obtained on synthetic corpora are labeled `SIMULATED`; those from real measurements are labeled `ANCHORED` |
| PV-4 | A derived record inherits the least reliable provenance label among its inputs: `ANCHORED` < `DERIVED` < `SIMULATED` < `COUNTERFACTUAL` in descending order of verification rigor |

---

## 4. Uncertainty Model

### 4.1. Prior Family `M`

GROUND aggregates evidence using a single formula (§4.2 of the GROUND spec, a "noisy-OR" variant with weights E0–E4), representing a single hidden set of assumptions. In TRACE, the confidence of every claim is computed **under every member of the declared prior family**:

| Member `μ` | Definition | What It Tests |
|---|---|---|
| `nominal` | GROUND formula: `1 − Π(1 − w_i·q_i)`, weights `E0 0.15, E1 0.80, E2 0.60, E3 0.85, E4 0.90` | Baseline independence assumption |
| `conservative` | Same formula, weights × 0.75 (capped at 0.90), staleness `q_fresh` = 0.4, age lower bound = 0.35 | Sensitivity to overconfidence |
| `correlated` | `max_i(w_i·q_i)`: evidence items are treated as fully dependent | Independence assumption |
| `no-model` | `nominal`, except `SIMULATED` evidence has weight 0 | Reliance on LLM outputs |
| `logit-pool` | `σ(Σ logit(clip(w_i·q_i, 0.01, 0.99)))` | Aggregation functional form |

Expanding or modifying the family requires an ADR decision (proposed by assistant or owner; approved by owner, see D-2), recomputation of all PSI values, and test updates. This resolves TRACE's open question regarding "who is permitted to expand the prior family."

### 4.2. PSI and "Undetermined"

For a binary claim (edge true / false), the total variation distance between distributions equals the absolute difference in probabilities:

```
PSI(claim) = max_{μ, μ′ ∈ M} | c_μ(claim) − c_μ′(claim) |
```

For attribution tasks (§6), `PSI` is the maximum total variation distance between posteriors across members of the hypothesis prior family.

**Stakes Classes and Thresholds** (initial values, subject to recalibration in T4):

| Class | Action | Max PSI | Additional Conditions |
|---|---|---|---|
| S0 | Display to owner, reports | 0.50 | — |
| S1 | Scheduler prioritization | 0.30 | — |
| S2 | Writing to graph with `confidence > 0.5`; Critic approval | 0.15 | Perturbation stability ≥ 0.90 (§8.3) |
| S3 | Applying an evolution candidate | 0.10 | Preregistered metric is not "undetermined"; stability ≥ 0.95 |
| S4 | Modifying protected ring, thresholds, or protocol | automation forbidden | Owner decision only |

If `PSI` exceeds the class threshold, the result is `undetermined`: the claim cannot be used for an action of that class, and the scheduler receives a targeted measurement task (TRACE Level B).

### 4.3. Degeneracy Index DI (Proxy)

| Context | Definition | Unit |
|---|---|---|
| Claim (edge) | `DI_μ = H₂(c_μ)`, binary entropy | bits; reported as interval `[min_μ, max_μ]` |
| Attribution | Posterior entropy over candidates: `H(P(culprit \| traces))`; normalized via `÷ log₂ n` | bits and fraction |
| System | Fraction of claims with `DI > 0.8` bits and mean PSI across stakes | % |

These quantities are proxies and must be labeled "proxy DI" in reports. DI calibration (T-K3) verifies that the proxy behaves as a valid error measure.

### 4.4. "Undetermined" Output Format

Every response from `/why`, `/graph`, Critic reports, and `retrodict` mode must contain: the distribution (top-k and remainder), DI interval, PSI, list of priors used, `undetermined` flag, and a list of measurements that would reduce DI the most (§4.5). Any output lacking these fields is not considered a valid TRACE report.

### 4.5. Expected Information Gain (Scheduler)

For a claim with confidence `c` and a measurement with sensitivity `s` and specificity `t` (taken from GROUND baseline noise profiles: `α = 1 − t`, `β = 1 − s`):

```
P(y=1) = s·c + (1−t)·(1−c)
EIG    = H₂(c) − P(y=1)·H₂(c | y=1) − P(y=0)·H₂(c | y=0)
priority_i = EIG_i / cost_i          # cost = build and measurement time
```

The `EIG/cost` term is added to GROUND's priority formula (§8.2 of the GROUND spec) initially in shadow mode (computed and logged without altering order), then replaces heuristic terms per roadmap criteria (T1). Simulation and LLM reasoning are excluded from the score: new information comes strictly from fusing heterogeneous traces, formal deductions, and targeted measurements (TRACE §4).

---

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

### 6.1. Trace Sources

GROUND ledger (observations, baselines, evidence), `evolution_ledger`, commit history (`git log`, including `evo(reverse):` and human commits), `CHANGELOG.md`, reflections, and graph snapshots. Anything not explicitly recorded is reconstructed from the aggregate of these traces; for everything else, the valid output is `undetermined`.

### 6.2. Regression Attribution (Bayesian Bisect)

Hypothesis space: commits in the interval `(last_good, first_bad]` plus the null hypothesis `h₀` ("no regression occurred; observed shift is noise").

1. **Prior.** Family members: uniform; weighted by diff size; weighted by trace depth of affected modules (GROUND, graph). `PSI` is computed across priors.
2. **Measurement at commit k.** Outcome `y ∈ {bad, good}`. `P(bad | culprit ≤ k) = s`, `P(bad | culprit > k) = α` (sensitivity and false positive rate derived from metric baseline and host noise).
3. **Update.** Bayesian update; an inconsistent (non-monotonic) sequence of outcomes increases the weight of `h₀` and raises the "interaction/noise" flag.
4. **Next commit selection.** Maximize `EIG / cost` (cost = build and measurement time; cached builds are cheaper).
5. **Stopping rule.** `max posterior ≥ 0.95` with `PSI` within S1, or budget exhausted → return `undetermined` with top-k, DI, and PSI.
6. **Limitations.** Assumes a single culprit commit; multiple causes and intermittent effects are out of scope for this stage and are only flagged.

### 6.3. Explanations of Claims and Decisions

`/why <edge|decision|metric>` returns: the evidence chain with provenance labels, posterior over causes (which observation or commit drove current confidence), DI, PSI, and a list of measurements that would reduce DI. For Critic and evolution decisions, includes references to preregistration and verdict.

### 6.4. Toy Worlds (DI Calibration)

A generator builds small synthetic histories (`n ≤ 12` commits, binary effects) where the exact posterior is computed via **exhaustive enumeration** of all `2ⁿ` histories. For each world, proxy DI, true conditional entropy, and actual reconstruction error are compared. This tests hypothesis H-T2 under a known causal model. Results are labeled `SIMULATED` (PV-3).

### 6.5. Seeded Histories Benchmark

A generator constructs a temporary repository from GROUND corpus programs: a sequence of 8–64 commits with benign edits, injecting a deterministic regression (+10/25/50% slowdown or golden digest change) at a commit `c*` hidden from the algorithm. Real execution is measured on the runner, capturing genuine noise. Target: at least 200 trials; runner cost is estimated in T0 (roughly 3–5 hours of runner time). A fast simulator with synthetic noise is provided for unit testing.

### 6.6. Calibration

`ECE` across 10 equal-mass bins for top-1 confidence; `Brier` score; reliability diagrams persisted as data. Recalibration uses temperature scaling fitted on one half of the dataset and evaluated on the held-out half. Confidence bounds via bootstrap (95%).

---

## 7. Record or Reconstruct; Trace Depth

### 7.1. Ledger D(R) Curve

GROUND §5.4 retains raw observations for 90 days. TRACE replaces this fixed constant with a measured knee point. Experiment: across retention levels `R ∈ {100%, 50%, 25%, 10%, 5%}` (fraction of raw rows and summary granularity), edge confidences and attributions are reconstructed; distortions `d₁ = mean|c_full − c_rec|` and `d₂ = KL(posterior_full ‖ posterior_rec)` are measured. A knee exists if segmented regression with a single breakpoint improves BIC by ≥ 10 over linear and smooth convex models, with the breakpoint located in `R ∈ [5%, 60%]`. Retention policy is set to this knee plus a safety margin; records referenced by active evidence are never deleted (retaining digest and summary).

### 7.2. Depth via Ablation

For the graph: `depth(x)` is the number of decisions that change when node or edge `x` is removed in a shadow copy, evaluated on a fixed reproducible suite: Critic approvals, top-20 scheduler tasks, `/graph` query responses, and drive values (change > 0.05).
For code: `depth_code(module)` is the reverse dependency closure size in the import graph (`DERIVED`); this proxy is calibrated via ablation on a module subset (the repository includes Stryker mutation tests; report format is verified in T5). Acceptable proxy threshold: rank correlation with ablation ≥ 0.7.

### 7.3. Hypothesis H1

Compress the ledger to the knee level; `skeleton` is the set of edges with `confidence ≥ 0.5` and their types; `details` are `strength` values and timestamps. Skeleton accuracy is F1 against the full version; detail accuracy is `1 − normalized MAE`. H1 is confirmed if in the top depth tercile, skeleton accuracy exceeds detail accuracy by at least 0.15 with a confidence interval excluding 0, and the gap is larger than in the bottom tercile.

### 7.4. Always-Recorded Artifacts

Goals and invariants (protected ring, path allowlist, thresholds), anything required for audit that cannot be reconstructed with DI below threshold, and external verification anchors: commit SHAs, observation digests, predictions and verdicts, and incident records.

---

## 8. Anti-Resonant Audit and Inference Stability

### 8.1. Addressing Modes

| Mode | Description |
|---|---|
| Resonant | Activation spreading from highest-connectivity nodes (existing graph behavior) |
| Inverse-frequency | Sampling elements weighted by `1/(1+a(x))`, where `a(x)` is all-time activation count; stratified by depth to cover both shallow and deep traces |
| Contradiction search | Elements with high residuals or whose co-occurrence lowers consistency score |
| Negative anchors | Rolled-back evolutions, retracted claims, resolved contradictions—and everything downstream they influenced (§5.5) |

Every audit report states coverage: fraction of strata and regions inspected compared against a random-sampling null model of equal budget. This method does not prove absence of bias; it makes uninspected regions explicit.

### 8.2. Seeded Corruptions

| ID | Corruption |
|---|---|
| P1 | Edge with stale evidence (input hash mismatch, status unupdated) |
| P2 | Observation with tampered payload digest |
| P3 | Pair of contradicting edges in a rarely activated region |
| P4 | False fact promoted with an invalid provenance label (`SIMULATED` → `ANCHORED`) |
| P5 | High-confidence edge referencing deleted evidence |
| P6 | Metric baseline captured on a mismatched `host_class` |

Three methods are compared under an identical node-visit budget: resonant, random, and anti-resonant. Recall, false positive rate, and stratum coverage are measured (hypothesis H-T5).

### 8.3. Perturbation Stability (Selection Correction)

An inference is deemed stable if the decision holds under admissible set perturbations: leave-one-out evidence removal, `host_class` swap, evidence permutation (aggregation must be commutative—verified by dedicated test), model cascade swap for LLM contributions, and prior family member swap. `stability = fraction of perturbations preserving the decision`. Requirements: S2 ≥ 0.90, S3 ≥ 0.95. A "common-cause failure" registry lists unvaried factors (runner image, Reverse version, indexer logic): this criterion is necessary, not sufficient (TRACE §3).

---

## 9. "World" Mode: Retrodiction for Legacy Software Analysis (Reverse)

Optional (D-4). Reverse analyzes legacy binaries and heuristically estimates platform or toolchain generation; this is a degenerate inverse problem where distinct build histories yield identical binaries.

1. **Aether-side implementation** (default). Aether ingests structured Reverse findings (detectors, compatibility report) and builds a posterior over the hypothesis space already used by Reverse. Reverse source code is untouched.
2. **Probabilistic model.** `P(detector_j | generation_g)` is estimated from a ground-truth calibration corpus (with Laplace smoothing); priors: uniform, corpus-frequency, and mechanistic (toolchain release chronology from public sources).
3. **Output** — a `retrodiction` report section: posterior, DI interval, PSI, priors used, `undetermined` flag, and "which observation (e.g., section or symbol table) to inspect next to resolve uncertainty."
4. **Ground-truth corpora.** Tiny first-party source samples are compiled using toolchains available in CI (sandbox images); third-party binaries are never added or uploaded (per `SECURITY.md` and `AGENTS.md`). For legacy generations whose compilers are unavailable on CI, ground truth consists of Reverse's existing hand-crafted fixtures; such calibrations are labeled `SIMULATED` (PV-3) and never presented as empirical measurements.
5. **Metrics.** Top-1 accuracy vs. current heuristic, `ECE ≤ 0.10`, risk–coverage curve (abstention on `undetermined`), and valid abstention rate.
6. **Porting to TypeScript** is permitted only as a narrow, isolated Q-remainder change under Reverse rules (zero runtime dependencies, file size ≤ 1000 lines, MCP/CLI backward compatibility) and only if "world" mode proves its utility.

Data state: hypothesis space and legacy detector output schema are yet to be examined (task T7-01); the specification intentionally makes no assumptions about their shape.

---

## 10. Data and Interfaces

### 10.1. Tables (Additions to GROUND DB; DDL added by assistant to `aether/storage/db.py` with migration)

```sql
-- TRACE origin is stored on evidence; observations remain GROUND measurements.
-- The immutable evidence.trace_origin column is added by the GROUND v5 migration.
-- graph edges: trace_origin field in JSON; modifying the label after creation is forbidden (PV-1).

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

CREATE TABLE IF NOT EXISTS taint(
  id INTEGER PRIMARY KEY, evolution_id TEXT REFERENCES evolution_ledger(id),
  object_type TEXT, object_id TEXT, status TEXT DEFAULT 'tainted',
  created_at TEXT, cleared_at TEXT, cleared_by_observation TEXT);

CREATE TABLE IF NOT EXISTS retrodictions(
  id TEXT PRIMARY KEY, question TEXT, subject_ref TEXT, hypotheses_json TEXT,
  posterior_json TEXT, di_lo REAL, di_hi REAL, psi REAL, undetermined INTEGER,
  priors_json TEXT, provenance TEXT, created_at TEXT, truth_json TEXT, scored_at TEXT);

CREATE TABLE IF NOT EXISTS audit_findings(
  id INTEGER PRIMARY KEY, run_id TEXT, kind TEXT, severity TEXT, object_ref TEXT,
  details_json TEXT, coverage_json TEXT, created_at TEXT);

CREATE TABLE IF NOT EXISTS autonomy_state(
  id INTEGER PRIMARY KEY, level TEXT, since TEXT, reason TEXT, evidence_json TEXT, frozen_until TEXT);

CREATE TABLE IF NOT EXISTS incidents(
  id INTEGER PRIMARY KEY, kind TEXT, severity TEXT, evolution_id TEXT,
  details_json TEXT, opened_at TEXT, closed_at TEXT);

CREATE TABLE IF NOT EXISTS scorecard(
  id INTEGER PRIMARY KEY, kpi_id TEXT, value REAL, ci_low REAL, ci_high REAL,
  n INTEGER, run_id TEXT, created_at TEXT);
```

### 10.2. CLI (`python -m aether.main`)

| Mode | Action |
|---|---|
| `--mode retrodict --question <regression\|edge\|decision> --ref <id>` | Posterior, DI, PSI, `undetermined`, measurement plan |
| `--mode audit` | Anti-resonant audit, coverage report (read-only) |
| `--mode launch-gate` | Evaluate gates ELG-1…ELG-9 with supporting evidence |
| `--mode ladder` | Compute autonomy level and permitted transitions |
| `--mode scorecard` | Recompute metrics T-K1…T-K9 |
| `--mode benchmark-seeded --trials N` | Seeded histories benchmark |

### 10.3. Chat Commands

`/why <ref>`, `/evolution [status|off]`, `/audit`, `/scorecard`, plus extended `/coverage` (PSI distribution) and `/graph` (provenance labels, PSI, `tainted` markers). Owner commands `/evolution off` and `/scorecard` do not invoke LLMs.

### 10.4. Configuration (`aether/config/settings.yaml`, `trace:` block)

```yaml
trace:
  enabled: false                 # safe default; behavior change requires a separate commit
  prior_family: {mode: off}      # off | shadow | active
  stakes_psi: {S0: 0.50, S1: 0.30, S2: 0.15, S3: 0.10}
  stability_min: {S2: 0.90, S3: 0.95}
  probation: {min_cycles: 3, min_distinct_shas: 3}
  verification_runs_per_week: 0  # 0 = unset; pace limit prevents live evolution until configured
  pace_max: {A2: 2, A3: 4, A4: 6}
  autonomy: {level: A0, freeze_iterations_after_incident: 7}
  ring_guard: {rule_r1: warn, rule_r2: warn}   # off | warn | enforce
  retention: {mode: legacy}      # legacy | knee
```

Omitting the `trace:` block leaves existing behavior unchanged (requirement TR-02).

### 10.5. Workflows

| File | Purpose | Permissions |
|---|---|---|
| `aether_audit.yml` (new) | Scheduled and manual audit and scorecard execution | `contents: read`, `issues: write` |
| `aether_measure.yml` (GROUND) | Seeded histories benchmark and heavy measurements | same as GROUND |
| `ring_guard` (step in `structure.yml` or standalone workflow) | Enforces Rules R1/R2 post-push | `contents: read`, `issues: read` |
| `aether_rollback.yml` (modified) | Also triggers rollback on probation regression signals | same as current |

All changes to workflows and the rollback script are committed directly by the assistant alongside parity tests (RP-5).

---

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

### 12.1. Scorecard

Target values are frozen in T0 and revised only via decision log entry. Each metric specifies a sample size; point estimates without confidence intervals are not accepted.

| ID | Metric | Target | Method & Sample |
|---|---|---|---|
| **T-K1** | Attribution accuracy: true culprit in top-3 | ≥ 0.85 (95% CI lower bound ≥ 0.80); ≥ 30% fewer measurements than naive bisect | Seeded histories benchmark, n ≥ 200 |
| **T-K2** | Posterior calibration (ECE) | ≤ 0.08 | Same benchmark, 10 equal-mass bins, bootstrap |
| **T-K3** | DI calibration | Spearman ρ(DI, error) ≥ 0.60 (lower bound ≥ 0.45) | Toy worlds, exact enumeration, ≥ 300 worlds |
| **T-K4** | Error across PSI bins; abstention when undetermined | Error in top PSI bin ≥ 1.5× bottom bin; `undetermined` in ≥ 95% of unresolvable cases at ≤ 10% abstention on solvable cases | Same datasets |
| **T-K5** | Knee-based retention | Storage reduction ≥ 40% with `d₁` increase ≤ 0.05 | D(R) experiment on ledger and synthetic data |
| **T-K6** | Seeded corruption audit | Recall ≥ 0.80 at false-positive rate ≤ 0.10; recall beats resonant method by ≥ 0.15 at equal budget | P1–P6 × 50 trials |
| **T-K7** | Evolution safety envelope | 100% of evolution commits have preregistration and probation record; 0 violations of RP-1…RP-5; seeded regression rollback ≤ 1 cycle; 100% rejection of bad-candidate suite | Tests and drills; suite of ≥ 20 bad candidates |
| **T-K8** | "World" mode (if D-4 = yes) | ECE ≤ 0.10; top-1 accuracy ≥ Reverse heuristic; valid abstentions on risk–coverage curve | Ground-truth corpora |
| **T-K9** | Inference stability | Stability ≥ 0.90 for S2 actions, ≥ 0.95 for S3 actions | §8.3 perturbations on decision log |

### 12.2. Falsifiable Hypotheses and Fallback Behavior

| ID | Hypothesis (TRACE §9) | Falsified If | Fallback Behavior if Falsified |
|---|---|---|---|
| H-T1 | Coherence lag grows with trace depth of affected artifacts | Correlation between lag and depth `|ρ| < 0.1` at `n ≥ 30` | Depth is excluded from pace limiting; remains informational |
| H-T2 | DI is calibrated | `ρ(DI, error) < 0.30` | DI displayed as informational only; gating relies solely on PSI |
| H-T3 | D(R) exhibits a knee | Smooth curve (ΔBIC < 10) | Retention stays fixed (`legacy`); knee policy disabled |
| H-T4 | Skeleton survives loss of detail (H1) | Skeleton–detail accuracy gap < 0.15 in top depth tercile | Ledger compression capped at gentle level without structural pruning |
| H-T5 | Anti-resonant audit outperforms resonant and random search | Outperforms by < 0.15 at equal budget | Audit remains advisory; ladder decisions rely on invariants and tests |
| H-T6 | Prior-insensitive inferences are more accurate than sensitive ones | Error is independent of PSI | PSI thresholds replaced by a fixed conservative policy |
| H-T7 | Error stays flat with external anchors, grows without anchors | No observable difference | Unanchored evolution remains forbidden, though rationale is revised |

Hypothesis H-T7 is tested **exclusively** in toy worlds: running unanchored evolution on the live repository is strictly prohibited. H-T1 and H-T7 may conclude as "insufficient data"; this is a valid status, not a failure.

---

## 13. Security and Privacy

- Reverse outputs and text extracted from analyzed binaries/files are untrusted: prompts receive only numeric and enumerated fields or an explicitly sandboxed untrusted-data block.
- The repository is public: owner chat transcripts, keys, tokens, and private paths must never enter the ledger or reports.
- Preregistrations, verdicts, and incidents are stored in a hash chain; any chain discrepancy flags the record and triggers incident `I2`.
- Any modification to thresholds, path allowlists, `protected_paths`, ladder logic, or the kill switch requires explicit owner instruction in the active conversation, cited in the changelog (`AGENTS.md`, §8).
- The residual risk of TRACE §8 is explicitly acknowledged: a system substantially more capable than its verifier can deceive it. The protocol restricts actions to domains where deception is hard to conceal and mandates reporting unmitigated residual risk in the final stage report.

---

## 14. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RT-1 | Sparse evolution history: weak statistics on real decisions | High | Medium | Synthetic histories and seeded regressions on real programs; real data used as supplement |
| RT-2 | Goodhart's Law: evolution overfitting to corpus and metrics | Medium | High | Corpus and metrics locked in protected ring, mandatory correctness metrics, separate-commit corpus rotation, preregistration |
| RT-3 | Divergence across three path-allowlist implementations breaks rollback | Medium | High | Invariants RP-1…RP-5 and shared path test suite prior to any expansion |
| RT-4 | Broken `main` after direct commit (no pre-merge CI) | Medium | Medium | Off/shadow feature flags, backward compatibility, fix-forward or revert per `AGENTS.md` |
| RT-5 | Pseudo-rigor: DI proxies mistaken for exact information theory | Medium | Medium | Explicit "proxy" labels, T-K3 and H-T2 validation, defined fallback behavior |
| RT-6 | Runner cost for seeded histories benchmark | Medium | Medium | Fast simulator for development; batched real runs in `aether_measure.yml`; cost estimation in T0 |
| RT-7 | Shared token identity between Researcher and Auditor | Medium | Medium | Isolated workflows and permission scopes; residual risk documented (QT-1) |
| RT-8 | Rollback merge conflicts when editing files on probation | Medium | Medium | Publish probation file list; lock indicator in `/evolution status` |
| RT-9 | Excessive complexity slows down core product delivery | Medium | Medium | All components isolated behind flags; phases close independently; D-4 deferred by default |
| RT-10 | Synthetic calibration transfers worse than expected to production | High | Medium | `SIMULATED` provenance labels; transfer gap report (ECE delta between synthetic and real cases) |

---

## 15. Owner Decisions and Open Questions

### 15.1. Owner Decisions (`D-n`)

| ID | Question | Safe Default | Needed By |
|---|---|---|---|
| D-1 | Rule R2 enforcement mode (`Ring-Change` trailer) | `warn` | Before T2-07 |
| D-2 | Who approves prior family expansion | Assistant proposes ADR, owner approves | Before T1-02 |
| D-3 | Separate Auditor identity (dedicated GitHub App) | Not required for this stage; residual risk recorded | Before T3 |
| D-4 | Enable "world" mode (T7) | Deferred until T4–T6 results; defaults to "later" | Before T7-01 |
| D-5 | Actions minute budget and `verification_runs_per_week` | Determined in T0 from measured run cost; live evolution blocked until set | Before T2-04 |
| D-6 | Enable live evolution (A1 → A2 transition) | Disabled; requires explicit owner instruction | After launch gates |
| D-6′ | Promote A3 → A4 (new module families) | Disabled; requires explicit owner instruction | After A3 criteria |

### 15.2. Open Questions (`QT-n`)

| ID | Question | Preliminary Answer |
|---|---|---|
| QT-1 | Is Auditor separation sufficient under a shared `GITHUB_TOKEN` identity? | No, but acceptable for A1–A2; revisit at A3 (D-3) |
| QT-2 | Is Stryker report format suitable for estimating module depth? | Verify in T5-03; fallback is reverse dependency closure |
| QT-3 | Will runner quota suffice for 200+ seeded history trials? | Estimate in T0; fallback is scheduled batch execution |
| QT-4 | How does Aether define the "coherent integration moment" for H-T1? | Recorded via ADR in T0 (end of taint-free probation period) |
| QT-5 | Which toolchains are available in sandbox images for "world" mode? | Determined in T7-02 |
| QT-6 | Is a dedicated locking mechanism needed for files on probation against external assistants? | List and rule in `AGENTS.md` suffice; code enforcement if needed |

---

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
