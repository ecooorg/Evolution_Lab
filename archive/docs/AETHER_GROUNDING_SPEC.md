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

### 1.1. Historical Baseline State (per 2.0.45 Code and Archive Data)

**Important:** Table B-1…B-8 captures the initial design baseline of GROUND, not Aether's current state. Current implementation status and subsequent verification evidence reside in `docs/ROADMAP.md` and the `docs/AETHER_GROUNDING_ROADMAP.md` log.

| # | Observation | Where Visible |
|---|---|---|
| B-1 | Knowledge graph is empty: `nodes = 0`, `hyperedges = 0` | `aether/memory/knowledge_graph.json` |
| B-2 | DB contains 7 episodes, 0 reflections, 0 `evolution_log` records; `reverse_mastery = 0` | `aether/memory/memory.db`, `aether/state/homeostasis.json` |
| B-3 | Reverse bridge permits only `doctor`, `analyzers`, and `--help`; enforced by test (`SAFE_COMMANDS == {"doctor","analyzers","--help"}`) | `aether/bridge/reverse_adapter.py`, `tests/reverse/test_adapter.py` |
| B-4 | Indexer adds one `module` node per `src/*.ts` file with `sti = 0.25` (non-recursive `glob("*.ts")`); no edges, content hashes, or evidence exist | `aether/skills/repo_inspector.py` |
| B-5 | Codelets emit hardcoded strings and constant `urgency`/`novelty`; `ReverseAnomalyCodelet` inspects only `doctor` output | `aether/core/attention.py` |
| B-6 | Critic: `score = 0.9` for allowlisted paths minus penalty for substring overlap between `risk_factors` and reflections; with zero reflections, the check reduces to path allowlisting | `aether/core/critic.py` |
| B-7 | Drives update via constant rules (`+0.08` per idle heartbeat, `+0.03` for "Reverse alive") and do not influence action selection | `aether/core/homeostasis.py`, `aether/core/loop.py` |
| B-8 | Evolution success criterion is "build and tests pass, validation duration did not regress"; no external analysis quality metric exists | `docs/AETHER_EVOLUTION.md` |

### 1.2. Problem

Currently, Aether knows nothing about Reverse beyond whether it starts up. The knowledge graph, drives, Critic, and future evolution rest on empty structures or hardcoded constants. Enabling evolution in this state would yield a safe yet pointless modification loop: there is no way to measure improvement and no basis for inferring risk.

### 1.3. Stage Objective

Transform Aether from "a chat interface with memory and a `doctor` wrapper" into **an agent with a closed "observation → evidence → graph → decision" loop**, where:

1. everything the graph treats as fact is anchored to a reproducible Reverse measurement or deterministic source analysis;
2. LLM assertions are stored as hypotheses and cannot raise confidence above a hard ceiling without external confirmation;
3. attention, drives, and Critic are fed by empirical metrics;
4. an evolution-independent suite of correctness and performance checks is established, later serving as the gate for R-21;
5. internal drives and the scheduler receive typed signals derived from evidence, uncertainty, and measurements rather than static rules alone;
6. a foundation is built for functional self-motivation and shadow Research Goals without granting source-mutation authority (see [AETHER_MOTIVATION.md](AETHER_MOTIVATION.md)).

### 1.4. Non-Goals

- Enabling `evolution_enabled` or any autonomous source-code modification.
- Analyzing arbitrary owner files (binaries, external projects). At this stage, only the repository itself and the built-in corpus are measured (see §6.4).
- Measurements on Windows/macOS: the measurement source is the GitHub Actions Linux runner (`host_class` is recorded; cross-platform inferences are prohibited).
- Vector embeddings, external databases, function-level call graphs (beyond module exports), or exposing Aether as an MCP server.
- Rewriting the chat interface beyond new commands and reports (§9).
- Merging Aether's graph with Reverse's internal knowledge base (`reverse query-knowledge`, Patch Q). They are distinct entities linked solely via evidence references.

---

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

Note: workflow schedules are purely an execution trigger for operational jobs. They do not define development deadlines, close gates, or determine readiness; readiness is governed strictly by evidence and completed verification iterations.

## 3. Target Architecture

```
                    ┌─────────────────────────── GitHub Actions ───────────────────────────┐
                    │  aether_sleep (scheduled trigger)      aether_measure (manual/dispatch trigger)         │
                    │   index + read-only measure   perf + correctness in Docker sandbox    │
                    └───────────────┬───────────────────────────┬───────────────────────────┘
                                    │                           │
          ┌─────────────────────────▼──────┐        ┌───────────▼─────────────┐
          │  Measurement Planner           │───────▶│  Measurement Bridge     │──▶ reverse CLI (JSON)
          │  (what to measure now)         │        │  profiles, validation   │
          └──────────▲─────────────────────┘        └───────────┬─────────────┘
                     │ queue                                    │ Observation
          ┌──────────┴─────────┐   ┌──────────────────┐   ┌─────▼──────────────┐
          │ Structural Indexer │──▶│ Evidence Engine  │◀──│ Measurement Ledger │ (SQLite)
          │(parse src/**/*.ts) │   │ class → confidence│   └────────────────────┘
          └────────────────────┘   └────────┬─────────┘
                                            │ edges with evidence_ids
                                   ┌────────▼─────────┐        ┌──────────────────────┐
                                   │ Knowledge Graph v2│───────▶│ Codelets / Homeostasis│
                                   └────────┬─────────┘        │ / Critic v2 / Chat    │
                                            │                  └──────────────────────┘
                                   Contradictions · Staleness · Metrics registry · Baselines
```

### 3.1. Components and Placement

| Component | Purpose | File (Proposed) | Access Zone |
|---|---|---|---|
| Measurement Bridge | Execute allowlisted Reverse profiles, validate arguments and output, construct `Observation` | `aether/bridge/measurement.py` (extends `reverse_adapter.py`) | outside `protected_paths`; tests in `tests/aether/` |
| Profiles registry | Define permitted commands, modes, output schemas | `aether/bridge/profiles.py` | same |
| Ledger | Tables for observations, metric samples, evidence, baselines, contradictions, queue | `aether/storage/db.py` + migrations | **protected** (for Aether; committed directly by assistant) |
| Structural Indexer | Deterministic recursive parsing of `src/**/*.ts`: exports, imports, MCP tool/CLI command registrations, test links | `aether/skills/structural_indexer.py` | Zone III (`aether/skills/`) |
| Evidence Engine | Confidence recomputation, staleness propagation, contradiction detection | `aether/core/evidence.py` | **protected** |
| Graph v2 | Provenance-aware graph schema and operations | `aether/core/hypergraph.py` (+ `schemas.py`) | **protected** |
| Planner | Scoring and scheduling measurement queue | `aether/core/planner.py` | **protected** |
| Metrics registry | Metric list, optimization direction, units, noise threshold, profile | `aether/config/metrics.yaml` | **protected** |
| Corpus | Tiny deterministic measurement targets | `tests/aether/corpus/` + `build_corpus.py` | **protected** |
| Workflows | `aether_measure.yml`, updates to `aether_sleep.yml` | `.github/workflows/` | **protected** |

Placement rule: everything making trust decisions (Evidence Engine, Planner, Critic, metrics, corpus) resides in the protected zone and is unreachable by evolution. Components that only collect data (bridge, indexer) may later become candidates for cautious edits, but at this stage they are modified strictly by external assistants via direct commits, never by Aether itself.

### 3.2. Directory Layout (Recommendation, Not Constraint)

Arbitrary nesting is permitted. Below are preferred locations; implementers may choose alternatives provided protected prefixes and §2.1 rules are respected.

| Purpose | Path |
|---|---|
| Bridge profiles | `aether/bridge/profiles/<profile>.py` or unified `profiles.py` |
| Indexer | `aether/skills/indexer/…` or `structural_indexer.py` |
| Measurement corpus | `tests/aether/corpus/<target>/…` (arbitrary depth) |
| Reverse output golden samples | `tests/reverse/samples/<command>/…` |

Protection rule: a prefix in `protected_paths` protects its entire subtree (e.g., `aether/core/grounding/…` is protected identically to `aether/core/`). The list of Aether subdirectories in `AGENTS.md` §2 ceases to be a closed enumeration (G0-09).

---

## 4. Knowledge Model: Evidence and Confidence

### 4.1. Evidence Classes

| Class | Source | Weight `w` | Condition |
|---|---|---|---|
| **E0** | LLM assertion, hypothesis | 0.15 | Without external confirmation, aggregate edge confidence is capped at **0.30** |
| **E1** | Deterministic source parsing by indexer | 0.80 | Versioned method, input hash recorded |
| **E2** | Single Reverse measurement (`Observation` with `status=completed`, valid schema) | 0.60 | Host and commit recorded |
| **E3** | Replicated measurement: ≥ 3 interleaved runs, coefficient of variation ≤ metric threshold | 0.85 | Registry metrics only |
| **E4** | Hypothesis confirmation via `validate`/`benchmark` within the same session | 0.90 | Hypothesis and evidence linked by `session_id` |

### 4.2. Confidence Formula

For an edge backed by independent evidence items `i`:

```
confidence = 1 − Π (1 − w_i · q_i)
q_i = q_fresh_i · q_cov_i
q_fresh_i = 1.0 if input hash matches current; 0.5 if changed (edge flagged stale)
            additionally: max(0.5, 1 − age_days / 180)
q_cov_i   = coverage fraction from observation's coverage field (default 1.0)
```

Independence: evidence is deduplicated by `(method, input_hash)`; repeating the same method on the same input does not inflate confidence. For E3, replicates within a single run count as one evidence item.

### 4.3. Graph Invariants (Verified by Tests and CI)

| ID | Invariant |
|---|---|
| I-1 | Every edge with `confidence > 0.50` has ≥ 1 evidence item of class E1 or higher |
| I-2 | Every edge has non-empty `evidence_ids`, except `origin = hypothesis` |
| I-3 | An edge with `origin = hypothesis` never enters `spreading_activation` by default (only via explicit flag and labeled in output) |
| I-4 | No edge with `confidence > 0.75` is silently overwritten; discrepancies create an entry in `contradictions` |
| I-5 | `evidence_ids` reference existing `evidence` rows, which in turn reference existing `observations` |
| I-6 | Every `module` node carries `content_hash`; upon change, all incident edges transition to `status = stale` in the same transaction |
| I-7 | `strength`, `confidence`, and `sti` values lie within `[0, 1]` |

### 4.4. `strength` Semantics by Relation Type

| Relation | Meaning of `strength` |
|---|---|
| `depends_on` (import) | 1.0 on presence of import; unfractionated |
| `exposes` (module → MCP tool / CLI command) | 1.0 on presence of registration |
| `tested_by` | fraction of module exports referenced in the test (0..1) |
| `measured_as` (module → metric) | normalized contribution (e.g., share of command execution time) for which the module is primary |
| `bottlenecks` | share of total time/resource confirmed by measurement |
| `regressed_by` | normalized regression magnitude relative to baseline (clamped to 0..1) |
| `breaks_when`, `optimized_by`, `implements` | as in current schema; created strictly via ≥ E2 evidence or as E0 hypotheses |

### 4.5. Contradictions

An edge is flagged contradictory if for the same `(sources, relation, targets)` key, new evidence yields a `strength` discrepancy > 0.5 against existing confidence > 0.75 **or** a new measurement falls outside the baseline confidence interval (`baselines.ci_low..ci_high`) by ≥ 3 noise thresholds. Actions: insert into `contradictions` (`open`), reduce `coherence`, enqueue in planner with priority 1.0. Closure requires a new measurement; manual `resolved` marking is permitted for the owner via `/ledger`.

### 4.6. Staleness

Any file content change (SHA-256 hash of normalized text) marks incident edges `stale`, multiplies `q_fresh` by 0.5, and queues the node for re-indexing/re-measurement. Edges unverified for > 180 days decay to the floor `q_age = 0.5` without being deleted.

---

## 5. Data Model

### 5.1. `Observation` Envelope (JSON Schema, Abbreviated)

```json
{
  "id": "obs_<first 16 hex chars of sha256(run_id+profile+args+index)>",
  "run_id": "run_2026-12-14T03:00:00Z_<repo_sha7>",
  "profile": "source_inventory",
  "command": "source",
  "args": ["tests/aether/corpus/mini-project"],
  "target": "tests/aether/corpus/mini-project",
  "target_hash": "sha256:…",
  "repo_sha": "<40 hex>",
  "reverse_version": "2.1.0",
  "host": {"os": "linux", "arch": "x64", "node": "22.x", "host_class": "gh-ubuntu-latest", "cpus": 4},
  "started_at": "2026-12-14T03:00:12Z",
  "duration_ms": 412,
  "status": "completed",
  "exit_code": 0,
  "payload_digest": "sha256:…",
  "summary": {"files": 12, "imports": 31},
  "coverage": {"files_seen": 12, "files_skipped": 0},
  "limitations": ["textual imports only"],
  "artifact_ref": "actions-artifact://<run>/<name>"
}
```

Permitted `status` values: `completed | failed | timeout | unavailable | rejected | unparsed`. Only `completed` observations conforming to the profile schema may become evidence.

### 5.1.1. Pydantic Contracts (Implemented in G1-02)

- `Observation`: identifiers `id/run_id`, profile and command, fixed args, target/target_hash, 40-hex `repo_sha`, Reverse version, host (OS/arch/Node/host_class/CPU), UTC start timestamp, bounded `duration_ms`, status per §5.1, exit code, SHA-256 payload digest, summary, coverage, limitations, and `artifact_ref`.
- `Evidence`: id, optional `observation_id` (nullable for structural E1), alias `class ∈ E0…E4`, method, SHA-256 `input_hash`, quality ∈ [0,1], optional `session_id`, and `created_at`. E2–E4 require a completed Observation; E3 additionally requires ≥ 3 completed same-host observations and an in-threshold registered metric; E4 requires a session identifier and independent hash-chain verification.
- `Profile`: name, command, `fixed_args`, mode ∈ {read-only, controlled-exec}, `target_scope` ∈ {none, repository, corpus}, `expected_schema`, timeout 1…120 s, `max_output_bytes` 1…1 MiB, `schema_version`, and description.
- All three models forbid extra/unknown fields. They validate contracts without executing commands or writing state.

### 5.2. DDL (Added to `aether/storage/db.py` with `schema_version` Table)

```sql
CREATE TABLE IF NOT EXISTS schema_version(
  id INTEGER PRIMARY KEY CHECK(id = 1), version INTEGER NOT NULL,
  applied_at TEXT DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS measurement_runs(
  run_id TEXT PRIMARY KEY, trigger TEXT, repo_sha TEXT, started_at TEXT, finished_at TEXT,
  planned_json TEXT, status TEXT);

CREATE TABLE IF NOT EXISTS observations(
  id TEXT PRIMARY KEY, run_id TEXT REFERENCES measurement_runs(run_id),
  profile TEXT, command TEXT, args_json TEXT, target TEXT, target_hash TEXT,
  repo_sha TEXT, reverse_version TEXT, host_json TEXT, started_at TEXT, duration_ms INTEGER,
  status TEXT, exit_code INTEGER, payload_digest TEXT, summary_json TEXT,
  coverage_json TEXT, limitations_json TEXT, artifact_ref TEXT);

CREATE TABLE IF NOT EXISTS metric_samples(
  id INTEGER PRIMARY KEY, observation_id TEXT REFERENCES observations(id),
  metric_id TEXT, value REAL, unit TEXT, run_index INTEGER, arm TEXT);  -- arm: baseline|candidate|single

CREATE TABLE IF NOT EXISTS baselines(
  metric_id TEXT, repo_sha TEXT, host_class TEXT, n INTEGER, median REAL, mad REAL,
  ci_low REAL, ci_high REAL, noisy INTEGER DEFAULT 0, created_at TEXT,
  PRIMARY KEY(metric_id, repo_sha, host_class));

CREATE TABLE IF NOT EXISTS evidence(
  id TEXT PRIMARY KEY, observation_id TEXT REFERENCES observations(id),
  class TEXT CHECK(class IN ('E0','E1','E2','E3','E4')), method TEXT, input_hash TEXT,
  quality REAL, session_id TEXT, created_at TEXT);

CREATE TABLE IF NOT EXISTS contradictions(
  id INTEGER PRIMARY KEY, edge_key TEXT, existing_json TEXT, proposed_json TEXT,
  status TEXT DEFAULT 'open', opened_at TEXT, resolved_at TEXT, resolution TEXT);

CREATE TABLE IF NOT EXISTS measure_queue(
  id INTEGER PRIMARY KEY, node_id TEXT, reason TEXT, priority REAL,
  status TEXT DEFAULT 'queued', enqueued_at TEXT, started_at TEXT, finished_at TEXT);
```

### 5.3. Graph Schema v2 (`knowledge_graph.json`, `schema_version: 2`)

Node:

```json
{"id": "module:src/analysis-binary.ts", "type": "module", "name": "analysis-binary.ts",
 "path": "src/analysis-binary.ts", "content_hash": "sha256:…", "sti": 0.25,
 "first_seen": "…", "last_verified": "…", "origin": "structural", "updated_at": "…"}
```

Edge:

```json
{"id": "edge_<hash>", "sources": ["module:src/analysis-binary.ts"], "relation": "depends_on",
 "targets": ["module:src/analysis-binary-parse.ts"], "strength": 1.0, "confidence": 0.8,
 "evidence_count": 1, "evidence_ids": ["ev_…"], "origin": "structural",
 "status": "active", "stale_since": null, "updated_at": "…"}
```

Enum extensions (changes to `aether/storage/schemas.py`, committed directly by assistant): node types `+ test | mcp_tool | cli_command | measurement`; relations `+ tested_by | exposes | measured_as | regressed_by`; `origin ∈ structural | measured | hypothesis`; `status ∈ active | stale | contradicted`. The reader must load v1 (empty) without error and migrate on first write. Node ID is `module:<repo-relative path>`; `name` is the display basename and is **not unique** (same-named files in distinct directories are permitted), so `id`/`path` always serves as the primary key.

### 5.4. Footprint and Storage (Graph and DB Committed in Git)

| Constraint | Value |
|---|---|
| `knowledge_graph.json` size | ≤ 2 MiB; if exceeded, shard by directory/prefix with a shard index |
| `memory.db` size | ≤ 8 MiB; growth ≤ 1 MiB per 1,000 completed workload iterations |
| What is stored in DB | `summary` only (≤ 2 KiB), digest, and artifact reference; full Reverse output goes to Actions artifact (30-day retention) |
| Retention | Raw `observations` rows kept 90 days, then rolled up into daily aggregates. Observations referenced by `evidence` are never deleted (digest and summary retained) |
| Merge conflicts | State is committed from a single serialized job (`aether-cognitive-lock` concurrency group); `git_sync` uses `pull --rebase` with retry, no force-push |

**GR-16 Implementation (3.1.4, exact-SHA CI pending).** Schema v2 adds `daily_observation_summaries` and an idempotent `compact_measurement_ledger()` operation. Rows older than 90 days are aggregated by day/profile/host/repository; non-evidence-linked raw observations and their metric samples are removed, while evidence-linked observations and their digests/summaries are retained. The operation checkpoints/VACUUMs the database and reports whether the 8 MiB guard is met. No evidence-linked observation is deleted.

---

## 6. Measurement Bridge

### 6.1. Profiles (Allowlist)

The bridge does not accept arbitrary commands. Each **profile** is a registry entry in `profiles.py` with strictly bound command, arguments, mode, expected output schema, timeout, and output size limit. Signatures marked "TBD" are confirmed in G0 against `reverse --help` and golden samples.

| Profile | Reverse Command | Mode | Target | Purpose |
|---|---|---|---|---|
| `health` | `doctor` | read-only | — | Environment health, version |
| `analyzers` | `analyzers` | read-only | — | Provider inventory |
| `source_inventory` | `source <dir>` | read-only | directory in repo or corpus | Files and textual imports |
| `dependencies` | `dependencies <dir>` | read-only | same | Direct npm dependencies |
| `binary_header` | `binary <file>` | read-only | generated corpus files only | ELF/PE/Mach-O header parsing |
| `bench_cli` | `benchmark --command node --arg <script> --cwd <corpus-dir> --timeout T --repeat N` | controlled-exec | fixed corpus scenario | Performance; profile sets N ≥ 7 |
| `validate_golden` | `validate --command node --arg <script> --cwd <corpus-dir> --expected <json> --timeout T --repeat N` | controlled-exec | fixed corpus pairs | Golden output correctness |
| `compare_runs` | `compare <before.json> <after.json>` | read-only | saved results | Baseline vs. candidate comparison |

Excluded from stage: `hotspots` (G0-01 returned `partial` in standard mode and reported requiring `CONTROLLED_EXECUTION` for host process profiling; no stable corpus target exists), `fixtures` (generic caller-authored JSON can specify arbitrary commands; safe subset is covered by fixed `validate_golden`), `processes`, `process`, `profile <pid>` (environment-dependent), `android`, `analyze-legacy-*`, `javascript`, `dotnet`, `wasm`, `mcp*`, `setup`, `workspace`, `decide`.

### 6.2. Execution Safety Rules

1. `argv` list only, never invoked via shell.
2. Argument paths are canonicalized (`realpath`) and must reside inside `ROOT` or `tests/aether/corpus/` (at any depth); symlinks escaping these boundaries are rejected. Nesting depth is unrestricted by policy; technical traversal cap is 32 levels against cycles, and directory traversal does not follow symlinks.
3. Limits: profile timeout ≤ 120 s (existing `run_reverse` bound), output ≤ 1 MiB (Reverse bound); exceeding either yields `unparsed`/`timeout`.
4. `controlled-exec` profiles run **exclusively** inside the existing Docker sandbox (`--network=none`, read-only input, tmpfs, memory/CPU/PID limits, zero secrets) with `REVERSE_MODE=CONTROLLED_EXECUTION` and an exact `REVERSE_COMMAND_ALLOWLIST` scoped to specific corpus scenarios. Outside the sandbox, they are unavailable (fail-closed).
5. Reverse output is always validated against the profile schema. Schema mismatch → `unparsed`: digest and failure reason are recorded, no evidence is created.
6. Output containing strings extracted from analyzed files is treated as untrusted (prompt-injection hazard). Only numeric and enumerated fields enter LLM prompts directly; free-form text is wrapped in an explicit `<untrusted_data>` block, matching web-result handling.
7. Secrets are never passed to profiles; subprocess environment variables use an explicit allowlist.
8. Any bridge error is returned structurally (`status`, `errors`); exceptions never propagate uncaught into the cognitive loop.

### 6.3. Execution Modes

| Context | Permitted Profiles | Budget / Limits |
|---|---|---|
| Heartbeat (every 30 min, and chat) | Read-only queries against existing ledger; `health` | 0 additional LLM calls, +≤ 5 s per tick |
| Owner command `/measure` | Read-only profiles, target inside corpus/repo | ≤ 60 s, ≤ 5 observations per invocation, rate-limited |
| Nightly sleep (`aether_sleep`) | Indexing + read-only profiles per scheduler plan | ≤ 20 min |
| `aether_measure` (configured operational trigger and `workflow_dispatch`) | All profiles, including `controlled-exec` | Bounded by job timeout; 30-day artifacts |

### 6.4. Measurement Corpus

`tests/aether/corpus/` is a protected zone containing deterministic, tiny targets:

- `mini-project/` — directory with several `.ts`/`.js` files and `package.json` for `source` and `dependencies`, featuring nested subdirectories (`../` imports, `index.ts`, same-named files across directories);
- `build_corpus.py` — script that **generates** minimal ELF/PE/Mach-O headers from fixed byte sequences on each run (binaries are never committed to git; expected result digests reside alongside);
- `bench/` — small Node scenarios with predictable workloads (CPU-bound, I/O-bound, startup);
- `expected/` — golden JSON fixtures for `validate`.

The corpus is never modified by evolution and may only be changed together with updated golden files and a decision log entry.

---

## 7. Metrics and Gates

### 7.1. Metric Registry (`aether/config/metrics.yaml`)

| ID | Metric | Class | Direction | Profile |
|---|---|---|---|---|
| M-01 | `build_time_ms` (`npm run build`) | perf | ↓ lower better | sandbox, external command |
| M-02 | `test_suite_ms` | perf | ↓ | sandbox |
| M-03 | `cli_startup_ms` (`reverse doctor`) | perf | ↓ | `bench_cli` |
| M-04 | `binary_header_latency_ms` (corpus) | perf | ↓ | `bench_cli` |
| M-05 | `source_inventory_latency_ms` | perf | ↓ | `bench_cli` |
| M-06 | `dependencies_latency_ms` | perf | ↓ | `bench_cli` |
| M-07 | `golden_pass_rate` | **correctness** | = 1.0 | `validate_golden` |
| M-08 | `analysis_digest_stable` (analyzer output digest on corpus) | **correctness** | = reference | `source_inventory`/`binary_header` |

Each entry specifies: unit, `noise_threshold` (relative, default 0.10), minimum run count (default 7, interleaved arm A/B), maximum CV for E3 promotion, and `host_class`.

### 7.2. Quality Gate (Used by Evolution Later; Computed and Displayed Only in This Stage)

A candidate is deemed **non-regressing** if and only if all of the following hold:

1. all correctness metrics (M-07, M-08) equal their reference values;
2. no performance metric degrades beyond baseline by more than `noise_threshold` with a confidence interval not overlapping baseline;
3. the metric is not flagged `noisy` (if flagged, it is excluded from gating, explicitly reported as such, and does not count as passed).

An improvement is credited only when condition 1 holds (Principle P-4).

### 7.3. Noise and Baselines

- Runs are interleaved (baseline/candidate/baseline/…), matching the existing `benchmark-suite`.
- Baselines are keyed by `(metric_id, repo_sha, host_class)`: median, MAD, and confidence interval. Metrics with CV above threshold are marked `noisy = 1`.
- GitHub runner noise is measured in G4 via "zero-change" series (same commit run twice), calibrating thresholds to empirical variance.

**Iterative Acceptance Protocol (Owner Decision, 2026-12-08).** G3-06 closes only after 7/7 unique graph-verification scenario iterations with 100% E1 coverage of structural nodes, zero I-1…I-7 violations, and zero unexplained confidence discrepancies > 0.2; scheduled/manual workflow runs serve solely as evidence collection triggers and do not substitute for scenarios. G4 uses 20 real same-code no-change observations per metric (two disjoint 10+10 arms) plus a 20+20 seeded positive control; M-04 and M-06 use a 21-sample trailing baseline window because a 7-sample window remained noisy; `control_min_runs=10` applies strictly to the 10+10 same-code negative control, whereas live candidate comparisons retain 21 observations per arm; `max_cv=0.10` and all CV/noise thresholds are never loosened. G5 requires 8 registered shadow/runtime-safety iterations, and G7 requires 9 retention/recovery scenario iterations using logical time strictly for expiry logic and real infrastructure evidence for reopen/restart/crash/backup. TRACE T3 and ELG-6 must maintain dedicated scenario inventories and independent evidence manifests; fixed calendar waiting is not a readiness criterion.

---

## 8. Algorithms

### 8.1. Structural Indexer (Deterministic, Zero LLM)

For every `src/**/*.ts` file (recursive walk, no symlink following, technical depth cap 32):

1. Read file, normalize line endings, compute `content_hash`.
2. Extract: static relative `import … from './x.js'` / `'../y/z.js'` / `'./dir/index.js'` (→ `depends_on` target module by full repo-relative path; `.js` → `.ts`; unresolved imports go to `limitations` with no edge created), top-level `export` declarations (names stored in `summary`, no function nodes created), MCP tool and CLI command registrations via explicit patterns (→ `exposes`), and module references in `tests/*.test.ts` (→ `tested_by`, `strength` = fraction of exports referenced in the test).
3. Create class E1 evidence (`method = "indexer@<version>"`, `input_hash = content_hash`) for each extracted fact.
4. Incremental execution: skip files with unchanged hashes; on change, mark incident edges `stale`, recompute, and retire obsolete edges.
5. Parsed via regular expressions and a lightweight tokenizer; no full TypeScript AST parser is added (zero new npm dependencies). Method limitations (dynamic imports, re-exports, templated registrations) are recorded in `limitations`.

### 8.2. Measurement Planner

Candidates are `module` nodes and registry metrics. Priority score:

```
priority = 0.35·staleness + 0.25·(1 − confidence) + 0.20·sti + 0.10·centrality + 0.10·cost_efficiency
staleness       = 1 if stale; else min(1, age_days / 30)
centrality      = normalized in-degree of depends_on
cost_efficiency = 1 − min(1, expected_duration_s / budget_s)
```

An open contradiction raises priority to 1.0. Ties are broken deterministically by `id`. Plans are bounded by execution budget (command count, seconds), and the serialized plan is persisted to `measurement_runs.planned_json`.

### 8.3. Real Codelets

| Codelet | Before | Target Behavior |
|---|---|---|
| `OwnerCodelet` | as-is | unchanged |
| `NoveltyScorer` (for all signals) | constants | `novelty = 1 − max_i Jaccard(tokens(signal), tokens(episode_i))` over last 20 episodes |
| `ReverseAnomalyCodelet` | inspects `doctor` only | reads ledger: regressions vs. baseline, open contradictions, `failed/timeout` streaks; `urgency` scales with deviation in noise-threshold units |
| `CuriosityCodelet` | constant | pulls top item from planner queue; `novelty` per above; `drive_alignment = curiosity` |
| `HomeostasisCodelet` | constant | fires when any drive breaches bounds (`coherence < 0.5`, `efficiency < 0.4`) |

### 8.4. Drives (Empirical Definitions)

| Drive | Definition |
|---|---|
| `reverse_mastery` | fraction of `src/**/*.ts` modules with E1 structure **and** at least one fresh (≤ 30 days) behavioral evidence item (E2+ or `tested_by` with `strength ≥ 0.5`) |
| `allowlist_mastery` (new, informational) | same definition, restricted to files matching `allowed_evolution_paths` |
| `coherence` | `1 − open_contradictions / max(1, edges_with_confidence>0.5)`, clamped to 0..1; plus penalty on gate failure |
| `efficiency` | `1 − 0.5·tokens_today/limit − 0.5·min(1, measurement_runtime/budget)` |
| `curiosity` | `min(1, queue_length / 20)`, smoothed with 0.8/0.2 exponential moving average; legacy idle-heartbeat increment retained as a lower-bound additive term ≤ 0.1 |

### 8.5. Critic v2 (Changes to Protected `aether/core/critic.py`)

In addition to path validation:

1. **Baseline existence.** If the target metric in `expected_effect` is absent from the registry or lacks a valid baseline bound to the current source SHA, runner class, and registry revision, reject with `no_baseline`. Record age alone is not a readiness criterion.
2. **Graph-based risk.** `risk = f(dependent_module_count, tested_by_presence, regressed_by_history, open_contradictions)`, sourced from the graph rather than string matching.
3. **Past failures.** Match against reflections using structural keys (target, metric, outcome) rather than substring matching.
4. `approval_score` is computed as a sum of logged components; `approved = score ≥ critic_min_score` with all hard constraints satisfied.
5. Critic report includes citations to all supporting evidence.

---

## 9. Interfaces

### 9.1. CLI (`python -m aether.main`)

| Mode | Action |
|---|---|
| `--mode index` | Structural indexing; `--full` ignores cached hashes |
| `--mode measure --profile <id>` | Run single profile (read-only on host; `controlled-exec` inside sandbox only) |
| `--mode measure --plan` | Build and execute planner queue within budget |
| `--mode ledger --limit N` | Recent observations, baselines, contradictions |
| `--mode coverage` | Module evidence coverage, drives, queue depth |

### 9.2. Chat Commands (Issues and Private Chat)

| Command | Output |
|---|---|
| `/measure [profile]` | Execute read-only profiles (≤ 5 observations, ≤ 60 s), return summary and observation IDs |
| `/coverage` | `reverse_mastery`, `allowlist_mastery`, node/edge counts by provenance, top-5 lowest-coverage modules |
| `/ledger [N]` | Last N observations with status, duration, and digest |
| `/graph [query]` | Existing view plus `confidence`, `origin`, evidence class/count, and `stale`/`contradicted` flags |

Responses to the owner always distinguish: **measured** (linked to observation), **deterministically derived** (indexer), and **hypothesis** (E0). `/measure` never runs `controlled-exec` profiles; those require `workflow_dispatch` on `aether_measure.yml`.

### 9.3. `settings.yaml` Extensions

```yaml
grounding:
  enabled: true
  ledger_retention_days: 90
  max_observations_per_chat_measure: 5
  chat_measure_timeout_seconds: 60
  sleep_measure_budget_seconds: 1200
  profiles_read_only: [health, analyzers, source_inventory, dependencies, binary_header, compare_runs]
  profiles_controlled_exec: [bench_cli, validate_golden]
  evidence_weights: {E0: 0.15, E1: 0.80, E2: 0.60, E3: 0.85, E4: 0.90}
  hypothesis_confidence_cap: 0.30
  stale_quality_factor: 0.5
  age_floor: 0.5
  age_days_full_decay: 180
  graph_size_limit_bytes: 2097152
  source_globs: ["src/**/*.ts"]
  follow_symlinks: false
  max_scan_depth: 32
```

### 9.4. Workflows

- `aether_sleep.yml` (modified): adds `index` and `measure --plan` (read-only) steps prior to memory consolidation.
- `aether_measure.yml` (new): configured operational trigger + `workflow_dispatch`; builds Reverse, generates corpus, builds sandbox image, runs `controlled-exec` profiles strictly inside sandbox; uploads raw outputs as artifact (30 days); commits state via `git_sync` with retry; `concurrency: aether-cognitive-lock`, `cancel-in-progress: false`; `contents: write` permission.
- `aether_ci.yml` (modified): runs new tests and validates graph invariants I-1…I-7 against synthetic and real data.

---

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

| Layer | Scope | Location |
|---|---|---|
| Unit | Formulas (§4.2, §8.2–8.4), profile parsers, path validation | `tests/aether/test_grounding_*.py` |
| Property | Invariants I-1…I-7 (Hypothesis-style checks in `pytest` using custom generators, zero new deps) | `tests/aether/` |
| Golden | Indexer output on corpus and `src/` (tolerant of `src/` edits; golden stores structure, updated deliberately) | `tests/aether/corpus/expected/` |
| Reverse Contract | Output schemas of every profile validated against real `reverse <cmd> --json` samples | `tests/reverse/` |
| Fault Injection | Timeout, malformed JSON, >1 MiB output, missing `node`, sandbox failure | `tests/aether/` |
| Nested Structure | Recursive traversal, `../` imports, `index.ts`, same-named files across directories, symlink loop, `..` paths, `**` matcher, protected prefixes on nested paths | `tests/aether/` + temporary fixtures |
| Integration | Mini-run `index → measure --plan → coverage` on corpus in Actions | `aether_ci.yml` |
| Seeded Regression | Deliberate +25% corpus scenario slowdown must be detected | `aether_measure.yml` (manual dispatch) |
| Mutation | Critical formulas (confidence, E0 ceiling, invariants) | No Stryker extension needed; manual Python-level mutation spot checks |

---

## 12. Stage Success Criteria (KPIs)

| ID | Metric | Stage Exit Target |
|---|---|---|
| K-1 | Indexer coverage | 100% of `src/**/*.ts` files (at any depth) represented as E1-backed nodes; same-named files in distinct directories are distinct nodes |
| K-2 | `reverse_mastery` (per §8.4 definition) | ≥ 0.60 |
| K-3 | `allowlist_mastery` | ≥ 0.90 |
| K-4 | Edge provenance | 100% of edges (except `hypothesis`) carry `evidence_ids`; 0 edges with `confidence > 0.5` lack ≥ E1 evidence |
| K-5 | Reproducibility | 100% identical structural digests across two runs on the same commit |
| K-6 | Metric noise | ≥ 5 of 6 perf metrics achieve CV ≤ 10% on runner; remainder properly flagged `noisy` |
| K-7 | Regression detector | Recall ≥ 95%, false-positive rate ≤ 5% |
| K-8 | Overhead | Heartbeat +≤ 5 s; single `measure --plan` verification iteration ≤ 20 min |
| K-9 | Repository growth | `memory.db` + graph ≤ 10 MiB; growth ≤ 1 MiB per 1,000 completed workload iterations |
| K-10 | Resilience | 9/9 registered G7 retention/recovery scenario iterations passed; all failures and recoveries logged in Safety Ledger |
| K-11 | Critic | Every hypothesis lacking a fresh baseline is rejected (100% on test suite) |

---

## 13. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-1 | GitHub runner noise invalidates perf metrics | High | High | Interleaving, ≥ 7 runs, `noisy` flagging, correctness-anchored gating; zero-change baseline series prior to locking thresholds |
| RK-2 | Git storage bloat (DB/graph) | Medium | Medium | §5.4: summaries instead of raw payloads, retention compaction, sharding |
| RK-3 | Regex-based indexer misses language constructs | Medium | Medium | Explicit `limitations`, golden tests, 0.8 confidence cap for E1 |
| RK-4 | Proxy metric gaming (Goodhart): edits overfit to corpus | Medium | High | Corpus and metrics locked in protected zone; correctness metrics mandatory in gate; corpus rotation via deliberate separate commit with updated golden fixtures and decision log entry |
| RK-5 | Prompt injection via Reverse output | Low | High | §6.2 rule 6; GR-19 test |
| RK-6 | State write conflicts across parallel jobs | Medium | Medium | Single concurrency group, rebase retry loop, idempotent operations |
| RK-7 | CLI signatures differ from assumptions | Medium | Low | Phase G0: golden samples and verification; unconfirmed profiles marked "TBD" |
| RK-8 | External assistant edits to protected paths break invariants (no PR approvals) | Low | High | Programmatic barriers: "no self-modification" tests, `structure` workflow checks, CI invariants I-1…I-7; small commits; immediate fix-forward/revert |
| RK-9 | No pre-merge CI: red commit lands directly on `main` | Medium | Medium | §2.1 rules: atomic commits, off/shadow defaults, backward-compatible migrations, fix-forward or revert; `AI-DEBUG-SUMMARY` for diagnostics |
| RK-10 | Documentation drift (stale 2.0.19 in README; legacy tablet/ZIP/flat-layout descriptions out of sync with reality) | High | Low | GR-20, per-phase sync checklist, G0-09 |
| RK-11 | Repository tooling breaks on first nested file (flat `include`, globs, structure rules) | High | Medium | G0-10: backward-compatible tooling updates and green flat-layout run before permitting nested files; nested fixture tests |
| RK-12 | Ambiguous path-glob semantics (`fnmatch` `*` crosses `/`) causes unintended allowlist matches | Medium | High | GR-21: explicit `**` matcher; negative tests (`..`, symlinks, casing, double slashes); protected prefixes checked first |

---

## 14. Open Questions (Resolved in G0)

| # | Question | Preliminary Resolution |
|---|---|---|
| Q-1 | Does Reverse CLI expose a way to export/reference hash-chained evidence (currently known for MCP research sessions)? | Resolved in G0-03: no standalone CLI interface exists; MCP provides `get_research_session`, `verify_evidence_integrity`, and resource `reverse://…/sessions`. Aether stores `external_ref` to `session_id`/`evidence_id` and hash; evidence class is not elevated without chain verification |
| Q-2 | Exact signatures and output schemas of `hotspots`, `compare`, `fixtures` | Capture `--help` and samples in CI during G0; unconfirmed profiles are excluded |
| Q-3 | Is `REVERSE_COMMAND_ALLOWLIST` sufficient to run corpus scenarios inside the sandbox? | Verify in G4; fallback is external scenario timing inside sandbox without `benchmark` |
| Q-4 | Should `npm run build`/`test` (M-01, M-02) be measured through the same bridge? | Non-Reverse commands; executed by sandbox as separate profile `external_build`, labeled class E2 |
| Q-5 | How to select dispatch/event triggers given Actions minutes and quotas? | Repository is public; if constrained, fall back to selective profile runs |
| Q-6 | Should graph schema version be surfaced in owner reports? | Yes, `schema_version` is displayed in `/coverage` |
| Q-7 | Which tools and configs assume a flat `src/`? | Identified from archive: `tsconfig.json` (`include: src/*.ts`, `rootDir: src`), `knip.json` and `biome.json` (`src/*.ts`), `tests/check-structure.mjs` (depth limit and "imports do not leave flat `src/`"), `aether/skills/repo_inspector.py` (`glob("*.ts")`), `aether/core/critic.py` (`fnmatch`), `allowed_evolution_paths`; `.jscpd.json` walks `src` recursively. Quick scan found no direct assumptions in `size-gate`, `quality-static`, `format-check`, `mcp-docs`—confirm in G0 (G0-11) |
| Q-8 | How does Reverse (`source`, `binary`) traverse nested directories and resolve `../` imports? | Capture samples on nested fixture in G0; if traversal is non-recursive, record as profile limitation rather than working around in custom code |

---

## 15. Stage Definition of Done

The stage is complete when all of the following are satisfied simultaneously:

1. All `MUST` requirements (GR-01…GR-20) are closed; `SHOULD` requirements are closed or explicitly deferred with rationale.
2. KPIs K-1…K-11 are achieved and backed by Actions runs with recorded IDs (per repo standard: linked run ID in `ROADMAP.md`).
3. G7 manifest confirms 9/9 required retention/recovery scenario iterations; each carries unique run/iteration IDs, source SHA, evidence digest, independent Critic sign-off, and verified signature.
4. Documentation is synchronized: `README.md`, `docs/ROADMAP.md` (status and version), `docs/ARCHITECTURE.md` ("planned" → "implemented"), `docs/CAPABILITIES.md`, `docs/AETHER_*`, `AGENTS.md` (§2, §3, §3.0), `docs/GITHUB.md`, and `CHANGELOG.md`; versions match across `package.json`, `package-lock.json`, `src/core-version.ts`, and `server.json`.
5. `evolution_enabled` remains `false`. Wiring the §7.2 gate to the evolution pipeline is decided separately post-stage alongside completing remaining R-21 prerequisites (failed rollback drill in a throwaway repo and trial model candidate).
6. Explicit boundary report published: what was measured, on which host, which metrics are flagged `noisy`, and known indexer limitations.

---

## 16. Document Revision History

| Version | Date | Changes |
|---|---|---|
| 1.0 | 2026-12-07 | Initial draft |
| 1.1 | 2026-12-07 | Added §2.1: AI assistants commit changes directly to `main` via connectors/plugins (no branches, PRs, ZIPs, or extra confirmations), owner never copies files; design consequences (atomic commits, off/shadow defaults, backward compatibility, fix-forward/revert). Arbitrary directory nesting permitted: recursive `src/**/*.ts` indexer, full-path node IDs, explicit `**` semantics in Critic, §3.2 layout, new requirements GR-21/GR-22, risks RK-11/RK-12, questions Q-7/Q-8; updated K-1, NR-05, GR-04, GR-20, RK-4, RK-8…RK-10, §6.4 corpus, and §11 test strategy |
| 1.2 | 2026-12-07 | G0-01 real CLI samples; G0-03 Q-1 resolved via MCP-only hash-chained sessions; G0-06 locked weights/thresholds/corpus/retention; G0-08 refined profile allowlist: `hotspots` and generic `fixtures` excluded, `benchmark`/`validate` assigned exact argv and sandbox-only mode |

**3.1.5 owner-command dispatch fix.** Explicit slash commands (`/ledger`, `/graph`, `/sleep`, `/experiment`, `/status`) now take precedence over the CLI's default `--mode status`. This is required for authenticated `/ledger resolve` to reach the owner-authorization gate rather than falling through to the status response. Exact-SHA verification pending.

**G5-11 prediction ledger (schema v3, 3.1.6; exact-SHA CI pending).** `prediction_records` stores a forecast before a measurement begins, its source fingerprint and noise model, then the observed value, normalized error and evidence references. Records are immutable in their prediction fields; only outcome fields are resolved. Repeated targets are novelty-decayed, and surprise is not evidence.

**G5-12 goal registry (schema v4, 3.1.7; exact-SHA CI pending).** `goal_records` stores typed Owner/System/Development/Research goals, parent links, evidence references, expected value, uncertainty, budget, safe method, stop condition and status. Research Goals are proposal-only; even owner approval does not set `execution_authorized`.

**G6-09 Reflexion contract (3.1.8, exact-SHA CI pending).** Reflexion records are stored as `reflexion@1` entries in the reflection ledger. They include prediction, observed result, cause hypothesis, cause uncertainty, lesson, applicability, E1+ evidence references, outcome and expiry. Critic reuse requires matching target and metric, active/unexpired status, evidence and uncertainty ≤0.5; open contradictions block approval.
