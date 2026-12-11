# Aether Grounding — Stage Specification: "Real Measurements and Grounded Graph"

| Field | Value |
|---|---|
| Document | `docs/AETHER_GROUNDING_SPEC.md` |
| Document Version | 1.2 (profiles verified against real CLI samples from G0-01; see §16) |
| Date | 2026-12-07 |
| Base Product Version | Reverse / Aether **2.0.45** (Q partial; `evolution_enabled: false`) |
| Target Versions | **2.1.x – 2.3.x** (see `AETHER_GROUNDING_ROADMAP.md`) |
| Companion Document | `docs/AETHER_GROUNDING_ROADMAP.md` |
| Status | G0 and G1 done; G2 in progress (G2-06 delivery pending exact-SHA CI); G3 in progress (7 registered graph-verification scenario iterations pending); G4 in progress (E3 provenance and GR-16 compaction implementation pending exact-SHA CI); G5 in progress (G5-01/G5-10 shadow foundations delivered); G6 in progress; G7 in progress (G7-03 read-only storage telemetry foundation delivered; 9 registered retention/recovery scenario iterations remain to be evidenced). Everything below specifies normative requirements and design decisions; phase status lives in `ROADMAP.md` |

> **Numbering.** In the repository, `R-xx` denotes audit finding IDs (e.g., R-21) and `A–Q` denotes product patches. To avoid collision, this stage is named **GROUND**, requirements are **GR-xx**, and phases are **G0–G7**.

---

## 1. Context and Problem Statement

**Important:** Table B-1…B-8 captures the initial design baseline of GROUND, not Aether's current state. Current implementation status and subsequent verification evidence reside in `docs/ROADMAP.md` and the `docs/AETHER_GROUNDING_ROADMAP.md` log.

Currently, Aether knows nothing about Reverse beyond whether it starts up. The knowledge graph, drives, Critic, and future evolution rest on empty structures or hardcoded constants. Enabling evolution in this state would yield a safe yet pointless modification loop: there is no way to measure improvement and no basis for inferring risk.

Transform Aether from "a chat interface with memory and a `doctor` wrapper" into **an agent with a closed "observation → evidence → graph → decision" loop**, where:

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 2. Principles (Inherited and Refined)

| ID | Principle | Implementation Consequence |
|---|---|---|
| P-1 | Model proposes, Reverse measures (README, Principle 1) | LLMs never create edges above class E0; promotion requires empirical evidence |
| P-2 | Every fact carries status, timestamp, host, coverage, limitations, and evidence reference (README, Principle 2) | Unified `Observation` envelope (§5.1) |
| P-3 | External engines are providers, never silently simulated (Principle 3) | If a command is unavailable, record `unavailable` rather than substituting synthetic values |
| P-4 | Runtime speedup does not prove behavioral equivalence (Principle 6) | Metrics are partitioned into **performance** and **correctness**; gates require both (§7) |
| P-5 | Motivation is neither evidence nor authorization | Drives and Research Goals rely strictly on typed grounds; motivation never alters allowlists, protected ring, thresholds, or evolution rights |
| P-5 | AI analogies and guesses are hypotheses, separate from facts (Principle 7) | Dedicated `origin = hypothesis` namespace in graph and DB |
| P-6 | Aether core is immutable to Aether itself (`protected_paths`) | Changes to `aether/core/`, `aether/storage/`, `.github/workflows/`, and `tests/aether/` are committed only by an external AI assistant directly to `main` (§2.1), never by Aether or its evolution |
| P-7 | Fail-closed | Unparsed, truncated, or schema-invalid output never becomes evidence |
| P-8 | Determinism before LLMs | Indexing, planning, and confidence calculation invoke zero models and are reproducible on a given commit |

### 2.1. Operational Assumptions (Effective from v1.1)

**Change Delivery and Development Model.**

- The owner does not copy or upload files to the repository. AI assistants push changes via GitHub integration, respecting expected SHA, fast-forward, and the ban on force-pushing/history rewriting. Independent work may proceed in isolated short-lived work branches and PRs when needed for parallel development; verified components are integrated as ready. ZIP fallbacks and manual file instructions to the owner are never used.
- Development proceeds on a broad parallel front: the assistant maintains a shared dependency-aware plan across G5–G7 and eligible TRACE preparatory tasks, implementing independent modules, tools, interfaces, tests, and observability concurrently. Phase ordering expresses dependencies rather than a blocking wait queue.
- Unit/integration tests and GitHub Actions run continuously in the background. Their outcomes govern when a specific component is ready to be wired into active runtime, not whether independent development may proceed. A red test blocks wiring the affected surface; other workstreams continue in isolation.
- Every incomplete component remains disabled, shadow, proposal-only, or isolated until it passes its own contract checks and affected integration/safety gates. `main` stays green/functional; migrations are backward-compatible and idempotent.
- Core protection against Aether self-modification remains enforced programmatically (`protected_paths`, Critic, "no self-modification" tests). Parallel implementation neither expands Aether's authority nor relaxes admission criteria.
- Every change is logged in `CHANGELOG.md`, versions are synchronized, and check results are recorded by run ID.

**Directory Structure.** Arbitrary directory nesting is permitted across `src/`, `tests/`, `aether/`, the measurement corpus, etc. Legacy constraints—flat `src/` (`AGENTS.md` §2) and single-level nesting outside Aether/tests (`tests/check-structure.mjs`)—are lifted (tasks G0-09…G0-12) **before** the first nested product file lands. Stage consequences:

- source traversal is recursive (`src/**/*.ts`); graph nodes are uniquely keyed by repo-relative path rather than basename;
- protected prefixes (`protected_paths`) apply recursively across all nested subdirectories;
- path matching against `allowed_evolution_paths` uses explicit `**` semantics rather than `fnmatch` where `*` crosses `/`;
- tools assuming a flat layout (listed in Q-7) are updated backward-compatibly for nesting;
- nesting is permitted, not mandatory: this stage does not require relocating existing files.

---

## 2.2. Development Model: Parallel Implementation, Selective Wiring

GROUND/TRACE implementation is not a serial queue where the next task waits for all prior tests to finish. Assistants must plan all independent components across eligible phases upfront and develop them in parallel. Checks run continuously in the background and act as integration readiness signals: a component is wired into the next runtime tier once its contract and affected integration/safety checks pass. Until then, it remains isolated, disabled, or in shadow/proposal-only mode. A failing test blocks wiring of the affected component without halting independent workstreams. Upon starting, each assistant forms a broad dependency-aware plan with multiple active workstreams and next actions, advancing to the next unblocked item after each increment. Detailed operational rules are in [AGENTS.md §2](../AGENTS.md) and [GROUND roadmap §18](AETHER_GROUNDING_ROADMAP.md).

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 3. Target Architecture

Placement rule: everything making trust decisions (Evidence Engine, Planner, Critic, metrics, corpus) resides in the protected zone and is unreachable by evolution. Components that only collect data (bridge, indexer) may later become candidates for cautious edits, but at this stage they are modified strictly by external assistants via direct commits, never by Aether itself.

Arbitrary nesting is permitted. Below are preferred locations; implementers may choose alternatives provided protected prefixes and §2.1 rules are respected.

Protection rule: a prefix in `protected_paths` protects its entire subtree (e.g., `aether/core/grounding/…` is protected identically to `aether/core/`). The list of Aether subdirectories in `AGENTS.md` §2 ceases to be a closed enumeration (G0-09).

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 4. Knowledge Model: Evidence and Confidence

For an edge backed by independent evidence items `i`:

Independence: evidence is deduplicated by `(method, input_hash)`; repeating the same method on the same input does not inflate confidence. For E3, replicates within a single run count as one evidence item.

An edge is flagged contradictory if for the same `(sources, relation, targets)` key, new evidence yields a `strength` discrepancy > 0.5 against existing confidence > 0.75 **or** a new measurement falls outside the baseline confidence interval (`baselines.ci_low..ci_high`) by ≥ 3 noise thresholds. Actions: insert into `contradictions` (`open`), reduce `coherence`, enqueue in planner with priority 1.0. Closure requires a new measurement; manual `resolved` marking is permitted for the owner via `/ledger`.

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 5. Data Model

Permitted `status` values: `completed | failed | timeout | unavailable | rejected | unparsed`. Only `completed` observations conforming to the profile schema may become evidence.

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 6. Measurement Bridge

The bridge does not accept arbitrary commands. Each **profile** is a registry entry in `profiles.py` with strictly bound command, arguments, mode, expected output schema, timeout, and output size limit. Signatures marked "TBD" are confirmed in G0 against `reverse --help` and golden samples.

Excluded from stage: `hotspots` (G0-01 returned `partial` in standard mode and reported requiring `CONTROLLED_EXECUTION` for host process profiling; no stable corpus target exists), `fixtures` (generic caller-authored JSON can specify arbitrary commands; safe subset is covered by fixed `validate_golden`), `processes`, `process`, `profile <pid>` (environment-dependent), `android`, `analyze-legacy-*`, `javascript`, `dotnet`, `wasm`, `mcp*`, `setup`, `workspace`, `decide`.

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 7. Metrics and Gates

Each entry specifies: unit, `noise_threshold` (relative, default 0.10), minimum run count (default 7, interleaved arm A/B), maximum CV for E3 promotion, and `host_class`.

A candidate is deemed **non-regressing** if and only if all of the following hold:

1. all correctness metrics (M-07, M-08) equal their reference values;
2. no performance metric degrades beyond baseline by more than `noise_threshold` with a confidence interval not overlapping baseline;
3. the metric is not flagged `noisy` (if flagged, it is excluded from gating, explicitly reported as such, and does not count as passed).

An improvement is credited only when condition 1 holds (Principle P-4).

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 8. Algorithms

For every `src/**/*.ts` file (recursive walk, no symlink following, technical depth cap 32):

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 9. Interfaces

Responses to the owner always distinguish: **measured** (linked to observation), **deterministically derived** (indexer), and **hypothesis** (E0). `/measure` never runs `controlled-exec` profiles; those require `workflow_dispatch` on `aether_measure.yml`.

- `aether_sleep.yml` (modified): adds `index` and `measure --plan` (read-only) steps prior to memory consolidation.
- `aether_measure.yml` (new): configured operational trigger + `workflow_dispatch`; builds Reverse, generates corpus, builds sandbox image, runs `controlled-exec` profiles strictly inside sandbox; uploads raw outputs as artifact (30 days); commits state via `git_sync` with retry; `concurrency: aether-cognitive-lock`, `cancel-in-progress: false`; `contents: write` permission.
- `aether_ci.yml` (modified): runs new tests and validates graph invariants I-1…I-7 against synthetic and real data.

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 10. Requirements

### 10.1. Functional

| ID | Requirement | Priority | Acceptance Criteria |
|---|---|---|---|
| GR-01 | `Observation` envelope and ledger tables per §5 | MUST | Idempotent migration; schema test; round-trip |
| GR-02 | Profiles, path/argument/output validation, statuses per §6 | MUST | Negative tests: root escape, symlink, extra arg, >1 MiB output, invalid JSON |
| GR-03 | `controlled-exec` restricted to sandbox | MUST | Test: rejected outside sandbox; succeeds inside sandbox |
| GR-04 | Structural indexer per §8.1, recursive and incremental | MUST | Golden graph on corpus and `src/`; unchanged rerun modifies zero files |
| GR-05 | Graph v2, v1 migration, invariants I-1…I-7 | MUST | Invariant property tests |
| GR-06 | Evidence Engine per §4.2, deduplication, E0 ceiling | MUST | Formula table tests; test "LLM cannot raise confidence > 0.30" |
| GR-07 | Hash-based staleness (I-6), queue re-enqueuing | MUST | Test: file edit → edges `stale` → task queued |
| GR-08 | Contradictions per §4.5, `coherence` reduction | MUST | Test: two conflicting measurements → `open` record, no silent overwrite |
| GR-09 | Metric registry, baselines, interleaved runs, `noisy` flag | MUST | Synthetic noise test; zero-change run series |
| GR-10 | Regression detector | MUST | Seeded +25% regression detected ≥ 95% of 20 runs; false positives ≤ 5% of 20 zero-change runs |
| GR-11 | Planner per §8.2 | MUST | Determinism: identical input → identical plan; budget enforcement test |
| GR-12 | Empirical codelets and drives per §8.3–8.4 | MUST | Unit tests for definitions; `reverse_mastery` matches manual calculation on fixture |
| GR-13 | Critic v2 per §8.5 | MUST | Rejects missing baseline; lowers score on historical regressions |
| GR-14 | `/measure`, `/coverage`, `/ledger`, and extended `/graph` commands | MUST | Output contract tests; distinguishes measured/derived/hypothesis |
| GR-15 | `aether_measure.yml` and `aether_sleep.yml` updates | MUST | Green Actions run, artifact saved, state committed |
| GR-16 | Retention and storage size limits per §5.4 | SHOULD | Compaction test; CI size guard |
| GR-17 | Deterministic corpus and `build_corpus.py` | MUST | Two runs yield identical digests |
| GR-18 | §7.2 quality gate computed and displayed without blocking | SHOULD | Tests for all three outcomes: pass / fail / insufficient data |
| GR-19 | Untrusted data never enters prompts as raw text | MUST | Test: injection payload in output never reaches prompt outside untrusted block |
| GR-20 | Documentation synchronized (README, ROADMAP, CAPABILITIES, ARCHITECTURE, CHANGELOG, versions, `AGENTS.md` §2/§3/§3.0, `docs/GITHUB.md`) | MUST | `structure` workflow check and phase checklist |
| GR-21 | Arbitrary directory nesting: indexer, bridge, Critic, and repo tools work at any depth | MUST | Tests on fixtures with `../` imports, `index.ts`, same-named files, symlink loop, `..` paths; `tsc`, `biome`, `knip`, `check-structure` accept nested files; explicit `**` path matcher |
| GR-22 | Direct delivery to `main` without pre-merge CI: safe defaults, backward compatibility, rollback procedure | MUST | Test: omitting `grounding` section in `settings.yaml` preserves behavior; code reads prior schema version; fix-forward/revert procedure documented |

### 10.2. Non-Functional

| ID | Requirement | Target |
|---|---|---|
| NR-01 | Heartbeat latency | +≤ 5 s, 0 LLM calls for new functionality |
| NR-02 | Reproducibility | Same commit + same corpus → 100% identical structural digests |
| NR-03 | Token budget | Graph computation, planning, and confidence use zero LLMs; LLMs used solely for explanations and hypotheses within existing limits (8 calls / 12,000 tokens per heartbeat) |
| NR-04 | Fault tolerance | Single-profile failure does not abort run; partial results persisted |
| NR-05 | Compatibility | Reverse CLI/MCP behavior and public APIs unchanged; backward-compatible updates to build/lint/check configs (`tsconfig`, `knip`, `biome`, `check-structure`) permitted for nesting; zero new npm dependencies; Python dependencies restricted to `requirements.txt` with explicit justification for additions |
| NR-06 | Observability | Every run records `measurement_runs`, observation list, and Actions job summary; `AI-DEBUG-SUMMARY` remains readable |
| NR-07 | Privacy | Only repository and corpus metrics enter the public repo; zero owner/chat data written to ledger |

---

## 11. Test Strategy

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 12. Stage Success Criteria (KPIs)

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 13. Risks

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 14. Open Questions (Resolved in G0)

---

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 15. Stage Definition of Done

The stage is complete when all of the following are satisfied simultaneously:

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

## 16. Document Revision History

**3.1.5 owner-command dispatch fix.** Explicit slash commands (`/ledger`, `/graph`, `/sleep`, `/experiment`, `/status`) now take precedence over the CLI's default `--mode status`. This is required for authenticated `/ledger resolve` to reach the owner-authorization gate rather than falling through to the status response. Exact-SHA verification pending.

**G5-11 prediction ledger (schema v3, 3.1.6; exact-SHA CI pending).** `prediction_records` stores a forecast before a measurement begins, its source fingerprint and noise model, then the observed value, normalized error and evidence references. Records are immutable in their prediction fields; only outcome fields are resolved. Repeated targets are novelty-decayed, and surprise is not evidence.

(Condensed in 4.20; full section: `archive/docs/AETHER_GROUNDING_SPEC_arch.md`.)

