# Architecture

Aether's TRACE theory is documented in [TRACE](TRACE.md); its implementation requirements and phase plan are in [AETHER_TRACE_SPEC.md](AETHER_TRACE_SPEC.md) and [AETHER_TRACE_ROADMAP.md](AETHER_TRACE_ROADMAP.md).

Sections marked **implemented**, or named after the patch that delivered them, describe what exists today (product version: `package.json`; status: ROADMAP *Status at a glance* and NEXT.md). Headings still marked **(0.1.0)** (*Layers*, *Data flow*) describe the original structure that every later patch kept. Sections marked **(planned)** describe the target design and the patch in which it is scheduled; see [ROADMAP.md](ROADMAP.md) (start with its *Status at a glance*). Nothing marked *planned* should be treated as implemented.

## Delivery protocol

R&A development is delivered in six ordered packages from the root [NEXT.md](../NEXT.md). The assistant works the active package only, parallelizing independent product changes and the maximum feasible verification iterations; product changes land directly on `main`, while branches are reserved for isolated tests and experiments. A package is not complete until all executable tasks and feasible iterations are evidenced and required CI is green on the exact final SHA. External manual/owner actions remain explicit blockers, never inferred approvals. See [AGENTS.md](../AGENTS.md) for the mandatory execution protocol.

## TRACE

The preparatory T4 retrodiction surface includes a read-only Git-history inventory and `/why <path>` adapter. It supplies chronological commit candidates and explicitly labelled change-size priors to the Bayesian bisect evaluator; without registered benchmark outcomes it reports `undetermined`. It does not execute measurements or authorize evolution. The full T4 phase remains planned.

## Patch Q environment registry and unified preservation (3.1.23)

The read-only Environment Registry inventories installed compatibility adapters without executing targets. Binary paths and image references are represented by digests. The unified preservation report aggregates Windows, Linux, Mac and Android oracle comparisons and uses the weakest family level; missing families and unavailable oracles cap the overall level at L0. This does not claim persistent environment lifecycle or full Patch Q closure.

## Reverse Package 4 — bounded input safety and compatibility provenance (3.1.59)

MCP resource reads and prompt-supplied target facts are encoded as untrusted JSON data. The common untrusted wrapper bounds string values and keys, nesting depth, object/array width and total response bytes; it does not turn target text into instructions. Resource metadata, manifests, package metadata and statically inspected installer-script evidence continue to cross the MCP boundary through the same wrapper.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## TRACE T1 cycle readiness (3.1.14)

`evaluate_trace_cycle_gate` evaluates seven or more unique completed cycle run IDs, requires zero provenance violations and nominal agreement with GROUND, and rejects conflicting duplicate evidence. It is a development-readiness signal only: scenario-iteration evidence remains operational monitoring, `mode` stays `shadow`, and the gate never blocks runtime or grants evolution authority. Exact-SHA verification is pending.

## Aether assessment hardening (3.1.13)

The Aether pytest suite redirects SQLite, graph and CoreMemory/drive state into a session-scoped temporary directory before importing product modules. A teardown integrity assertion hashes the checked-in `aether/memory` and `aether/state` trees, and Aether CI independently runs `git diff --exit-code` on those paths after pytest.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Reverse Patch Q compatibility contradiction foundation

`analyzeKnowledgeContradictions` compares only explicit structured assertions that share a normalized exclusive `claimKey` and `scopeKey` but declare different `claimValue`s. It reports the conflicting values, source fact IDs and platform families as advisory findings; it never selects a winner, changes confidence or interprets free-form prose. The four initial in-tree knowledge facts now carry explicit structured keys, but the corpus remains a small bounded summary set; full cross-family KB consistency, environment registry, L0–L3 report and stability policy remain incomplete. Patch Q remains partial.

## G6/G7 observability foundations (3.1.13)

The Owner Console's private `/coverage` response and PWA trust card are connected. The card separates measured, derived and hypothesis counts, and surfaces stale graph items, open contradictions and blind modules. The response is aggregate-only; it does not expose private evidence or conversation content. Automated contract and parser tests are in place; manual PWA acceptance remains open.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## GROUND evidence, measurement and Critic v2 shadow implementation (2.0.106)

The structural indexer (`indexer@3`) recursively indexes TypeScript source and tests, attaches E1 evidence to nodes and structural hyperedges, and rotates provenance when content hashes change. Each verification iteration refreshes this graph before consolidation, evaluates evidence and confidence in shadow mode, checks I-1…I-7, and publishes confidence deltas without persisting proposed values. G3 remains shadow-only until seven daily reports meet the invariants and discrepancy threshold.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Purpose and design principles

Reverse is a compact, standalone analysis core that serves an AI research agent for software optimization. It gives the agent verifiable facts about third-party programs, libraries and running processes, so the agent can find the causes of excessive resource use, propose optimizations, and prove — by measurement — that a change helped and did not break behavior. It works with programs whose source is available and with closed binaries; for closed programs, the changes that can be made are limited to those technically possible without source.

Responsibilities are split deliberately:

- **The AI agent** is the intelligence: research, analysis, hypotheses, planning, solution design, experiment control and interpretation of results.
- **The Reverse core** is the toolset: access to programs, deterministic analysis, measurement, safe execution, evidence and verification.
- **External analyzers** (Ghidra, Rizin, Frida, GDB, perf, eBPF, ETW, Instruments, Valgrind) do the heavy specialist work behind providers.

- **Analogy produces candidates, never facts.** The agent may use semantic intuition and cross-domain analogy (a dead binary compared with documented software of the same era and domain) to form hypotheses. Reverse keeps those hypotheses apart from measured and statically derived facts, in a hypothesis ledger with provenance. A hypothesis becomes a confirmed result only through a deterministic check run by Reverse (execution, differential testing, measurement). Analogy never raises a behavior-preservation level.

The model must not invent technical facts about a target. It receives facts from the core, forms hypotheses and requests further investigation. The model proposes an optimization; its effectiveness is confirmed by measurement and its correctness by independent checks.

Development rules:

- Do not reimplement what existing specialist tools or the connected model already do well: no custom disassembler (use Ghidra), debugger (GDB), dynamic instrumentation (Frida), large knowledge base or planning system.
- Own code concentrates on connecting tools, normalizing results, measurement, evidence and verification.
- Do not delegate factual measurement or execution safety to the model; instructions to the model are not a substitute for enforcement in code.
- The core is an independent tool, not a part of one specific agent, so it can be attached to different models and agents without rewriting the analysis infrastructure.
- Do not turn the core into another universal reverse-engineering framework: no workflow system of its own, no duplicated analyzers, no duplicated AI logic, no heavy embedded knowledge bases, no unnecessary universal adapters. Heavy components are connected lazily and optional capabilities are modular.

## Product goal and sequential product plan (patches M–Q)

**Goal.** Reverse must let an agent fully analyze modern **and old** programs without source, find why they do not work or work badly on modern hardware and in a modern environment, and propose concrete improvements or a full rework with the highest verifiable preservation of functionality. Patches A–L form the completed 1.0 foundation. All remaining product work is delivered in one sequence: M (Windows through 2010), N (old Linux), O (Classic Mac/early macOS), P (legacy Android), and Q (newer generations plus unified compatibility intelligence). Do not plan separate platform waves or …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Layers (0.1.0)

- **Analysis Core:** bounded file/header inspection, source inventory, direct manifest dependency inventory.
- **Process Core:** point-in-time process inventory and selected-process inspection. Windows CIM inventory, single-PID inspection, process-tree snapshots and benchmark sampling share one persistent PowerShell helper process per Reverse process (R-19 Windows; Windows CI verification pending after the 1.3.9 newline/framing fix); bounded request timeouts restart a failed helper.
- **Measurement Core:** bounded OS process sampling and repeated command benchmarks (wall-clock, sampled CPU …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Data flow (0.1.0)

`CLI or MCP -> domain function -> structured Result -> evidence/artifact persistence`

The Result envelope contains `schemaVersion`, `id`, `target`, `operation`, `status`, `generatedAt`, `host`, `findings`, `evidence`, `limitations`, `errors`, and `coverage`.

Every response must make clear which kind of statement it carries, and a model assumption must never be presented as a measured fact:

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Target architecture (planned)

```text
Reverse
│
├── CORE
│   ├── Contracts
│   ├── Process Manager
│   ├── Security
│   └── Configuration
│
├── ANALYSIS
│   ├── Binary Analyzer
│   ├── Source Analyzer
│   ├── Dependency Analyzer
│   ├── Similarity Providers (via Provider Registry)
│   └── Provider Registry
│
├── PROCESS INTELLIGENCE
│   ├── Process Inspector
│   ├── Process Tree
│   ├── Process Monitor
│   └── Resource Collector
│
├── PERFORMANCE
│   ├── CPU Profiler
│   ├── Memory Profiler
│   ├── I/O Profiler
│   ├── Time-Series Engine
│   └── Anomaly Detector
│
├── BENCHMARK
│   ├── Benchmark Engine
│   ├── Baseline Manager
│   ├── Statistical Analyzer
│   └── Environment Fingerprint
│
├── VALIDATION
│   ├── Behavior Comparison
│   ├── Regression Testing
│   └── Result Verification
│
├── EVIDENCE
│   ├── Evidence Engine
│   ├── Evidence Storage
│   ├── Evidence Integrity
│   ├── Hypothesis Ledger
│   └── Research Sessions
│
├── INTERFACE
│   ├── MCP Server
│   └── CLI
│
└── EXTENSIONS
    ├── Ghidra
    ├── Rizin
    ├── Frida
    ├── GDB
    ├── eBPF
    ├── ETW
    ├── Instruments
    ├── JADX / Apktool
    ├── ADB / Android Device Bridge
    └── simpleperf / Perfetto / dumpsys
```

### Android analysis extension (static inventory in E; adapters delivered in F, G, H and J; parts still planned)

**Patch P status (1.5.7).** The MCP tool `collect_android_device_observations` exposes bounded, read-only `adb logcat` and `dumpsys activity activities` collection. It requires research-session authorization, `CONTROLLED_EXECUTION` and `confirm=true`; missing serials are refused without invoking adb. UI hierarchy, screenshots, seeded input replay and device-side scenario comparison remain planned.

Android packages are treated as analysis targets without expanding the core with heavyweight reverse-engineering engines. The static layer will inventory APK/AAB archives, parse binary `AndroidManifest.xml` (permissions, components, exported components and debug flags), and list `classes*.dex`, `lib/<abi>/*.so`, assets and resources. Dependency analysis will read `build.gradle`, `build.gradle.kts`, `gradle.lockfile` and `libs.versions.toml`, plus available `META-INF` metadata in built APKs.

Static providers: JADX for DEX-to-Java decompilation and Apktool for Smali/resources; Ghidra remains the native `.so` analyzer. Device operations use an ADB provider. Frida supports Java/ART (`Java.perform`) and native hooks, including remote `frida-server` through ADB. Android profiling uses simpleperf for CPU hotspots, Perfetto for system traces, and `dumpsys` for memory/CPU/battery context.

`CONTROLLED_EXECUTION` on Android requires a dedicated AVD or test device. Each benchmark restores app state (for example `pm clear` or an AVD snapshot rollback). APK modifications require rebuild (`apktool b`), alignment (`zipalign`) and test-key signing (`apksigner`) before install and regression verification. Apart from the items listed in the status paragraph below, these are planned provider workflows, not current built-in capabilities.

**Status (1.1.0-beta.2).** Implemented: APK/AAB ZIP inventory (E); opt-in JADX and Apktool providers (F); Frida attach sample with ADB environment passthrough (G); simpleperf detect adapter (H); APK rebuild pipeline on a copy and the gated `adb_install`, `adb_pm_clear` and `adb_emu_snapshot_load` helpers (J). Still planned: binary `AndroidManifest.xml` decoding, Gradle dependency analysis, Perfetto and `dumpsys` collection, `Java.perform` session scripts and device-side profiling beyond the listed adapters. Legacy Android (Dalvik, early ART, old API levels) is product patch P.

Specialist analysis beyond the built-in analyzers (native, JavaScript/Electron, .NET and WebAssembly analysis, hotspot detection, disk/network I/O) is reached through providers and extensions, not by reimplementing the underlying tools. Platform and domain extensions (Android, browser, GPU, network, database, firmware, container, cloud, compiler, algorithm, energy) are added through provider adapters with explicit contracts; the core must not know the internals of any extension. Android support was scheduled across patches E–J and delivered as listed in the status paragraph above. Patch P step 6 (1.5.6) adds authorization- and controlled-mode-gated, read-only adb collection of bounded `logcat` and `dumpsys activity activities` output. Device text is marked untrusted; UI replay, screenshots, network/state diffs and profiling ingestion remain planned. Linux is the first fully supported profiling environment; interfaces for Windows and macOS are designed in from the start.

## Process Intelligence (partially implemented, 0.2)

**Implemented (Patch B).** The inspector collects OS-exposed PID/PPID, executable and arguments, uptime, thread count, RSS/VMS, CPU time where available, Linux disk I/O and open-FD count, plus visible child relationships. Linux reads `/proc`; Windows uses CIM (a filtered single-PID query for one process, the full table for the inventory; tree walks and kills use a lean table without command lines) and macOS uses `ps` (macOS does not report thread counts). Helper output is parsed by pure functions in `src/process-parse.ts`, which the capability suite verifies with fixtures on every platform. …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Benchmark methodology (implemented, 0.2.0-beta.6)

The Advanced Benchmark Engine runs repeated commands without a shell, enforces a byte-accurate 1 MiB output cap per stream, records warm-ups and cold/warm labels, and reports mean, median, min/max, P95, standard deviation, MAD, outliers and confidence intervals. Per-run CPU time and peak RAM are sampled on Linux, macOS and Windows (Windows PowerShell sampling has higher overhead); binary size and environment fingerprints are recorded. Benchmark suites execute cases in round-robin order to reduce temporal bias.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Evidence model (implemented, 0.2.0-beta.6)

Evidence records are stored locally as atomic JSON files indexed by evidence ID through one shared atomic JSON writer. Regular-file hashes are streamed. Typed session evidence includes source, timestamp, measurement, confidence, limitations and a record hash.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Research cycle supported by the core (session ledger implemented, orchestration remains agent-led)

1. **Investigation** — the agent determines the application type, technologies, architecture, dependencies, source availability and available analysis tools.
2. **Diagnosis** — the core collects technical data; the agent identifies causes of excessive resource use, outdated components, inefficient algorithms, bottlenecks and modernization options.
3. **Hypotheses** — the agent proposes optimization options and estimates expected gain, complexity, risk, compatibility and required changes. They are recorded as `kind: hypothesis`, separate from evidence, with provenance, confidence and status. …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Safety and process control

0.1.0 safe defaults and known gaps are described in [SECURITY.md](SECURITY.md). The core works locally and does not send target binaries to external models automatically; the external model must not receive unrestricted access to the local system.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Untrusted legacy-analysis data

Linux ELF strings, dynamic names and package metadata are target-controlled input. `analyzeLegacyLinux` applies the shared `wrapUntrusted` envelope at the library boundary, so direct API callers receive the same string-length and total-response bounds as MCP callers; the MCP transport applies its outer response guard as well. The adversarial ELF interpreter fixture verifies that an overlong target string is marked and truncated.

## Interface

The MCP tool registry in `src/mcp-tools*.ts` is the source of truth for `tools/list`. `tests/mcp-docs.mjs` generates the `docs/MCP.md` tool table from the built registry, and `docs:mcp:check` makes documentation drift a failing gate (R-07).

The existing tools, the implemented 0.2 process tools and `get_environment_fingerprint` are listed in [MCP.md](MCP.md). Existing tools must be preserved and backward compatibility must not be broken. Before adding a command, the existing contracts are checked and compatible ones reused, instead of creating duplicate commands.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Implemented in 0.3–0.4 (patches E–I)

- **Static analysis (E):** ELF/PE/Mach-O structure (sections, symbols, imports/exports, fat slices); lockfile dependency resolution; comment-aware source imports; APK/AAB ZIP inventory.
- **Providers (F):** in-process `AnalyzerProvider` registry, executable discovery, Ghidra/Rizin/JADX/Apktool/ghidra-similarity adapters; `run_provider` MCP tool.
- **Dynamic (G):** Frida attach sample (modules/threads/backtraces); GDB/LLDB batch attach or file inspect; both gated by `CONTROLLED_EXECUTION`.
- **Hotspots (H):** `get_hotspots` via perf/sample when available; `get_process_io` on Linux; profiler …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Controlled optimization loop (patch J, 0.5.0-beta.2)

- Workspaces isolate changes under `REVERSE_HOME/workspaces/`; original paths are read-only for Reverse.
- Decision rules map benchmark verdict + validation → accept | roll_back | need_more_data | reject.
- APK rebuild pipeline uses opt-in host tools on a workDir copy only.
- Git worktree workspaces; adb install/pm clear/emu snapshot helpers.
- Fixture E2E trials for small_source, deps_source, closed_binary shapes.
- Agent still orchestrates what to change and when to measure.

## Runtime analyzers (patch K, 1.0.0-beta.1)

- Built-in providers: `javascript`, `dotnet`, `wasm` (static / structural only).
- Optional HTTP JSON-RPC tool gateway with Bearer token (`mcp-http.ts`).
- Additional domains stay extension-points until a concrete adapter is required.

## Agent integration (patch L, 1.0.0)

- MCP `prompts/list` / `prompts/get` for research cycle and hypothesis discipline.
- MCP `resources/list` / `resources/read` for `reverse://…` local artifacts.
- `reverse setup` registers stdio MCP in agent configs (dry-run default).
- `server.json` describes the stdio server for registries.

## Extension contract

Implement `AnalyzerProvider` from `src/providers-registry.ts`, declare concrete capabilities, check availability without side effects, and return structured observations with explicit coverage and limitations. Never report `available: true` unless the executable and required runtime are actually detected. Provider registration is in-process via `registerProvider` / `bootstrapExternalProviders`; adapters probe PATH and `GHIDRA_INSTALL_DIR` without fabricating results.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Aether GROUND — delivered G0 foundation (2.0.62)

The GROUND stage is being delivered in phases; G0 is implemented and accepted. G1-01…G1-12 are implemented and accepted; the phase exit criteria are closed. G0 adds controlled-execution command/path gates for Reverse benchmark and validation, recursive source/test discovery across the repository tooling, process and architecture decisions for future evidence profiles, and a deterministic Docker acceptance fixture. The Linux Docker acceptance runs a real 10-repetition benchmark and exact golden validation with an explicit command allowlist, read-only corpus input, bounded writable workspace, …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Size guidance

The compact core is sized for planning, not as a measure of quality: roughly 20,000–30,000 lines of own TypeScript is the preferred target, up to about 50,000 where there is a justified technical need. Third-party engines are excluded from this count. Line count must never be a reason to remove necessary verification, security or evidence. The sensible approach is to build the minimum working core first, then measure its size and operating cost.

## Product direction

Reverse is intended to become a software performance research system, not merely an MCP wrapper over system commands, built on three strengths:

- **Deep Observation:** Reverse knows what happens inside the studied system at the level of the available system metrics.
- **Scientific Benchmarking:** Reverse objectively measures the effect of changes.
- **Verifiable Evidence:** Reverse can show where data came from and what conclusions rest on it.


## Aether cognitive subsystem (internal, optional; 2.0.13)

Aether is an isolated Python 3.12 package in aether/. It owns persistent CoreMemory and SQLite archival memory, a salience-based Global Workspace, homeostatic drives, a truth-valued knowledge hypergraph, a read-only Reverse CLI adapter and an owner-authorized GitHub Issues channel. It adds no runtime dependencies to the TypeScript product.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Aether GROUND structural indexer (implementation 2.0.98)

The explicit `index_repository` operation in `aether/skills/structural_indexer.py` builds a deterministic graph snapshot from recursive TypeScript source and test files. Module and test nodes use repository-relative identities and SHA-256 content hashes; statically resolvable relative imports and test-to-module relationships become structural edges. MCP/CLI registry names are extracted deterministically. Symlinks and generated/dependency directories are excluded. E1 evidence persistence and incremental no-op behaviour remain G2-04; integration into the legacy repository inspector remains G2-05. Exact-SHA acceptance is pending.


## Aether GROUND evidence engine and measurement foundation (2.0.101)

**Implemented, shadow-only; acceptance pending.** The evidence engine scores E0–E4 with deterministic noisy-OR aggregation, deduplicates by method/input hash, reduces freshness for changed inputs and age, applies coverage, and caps hypothesis-only confidence at 0.30. It records contradictions and remeasurement queue entries, exposes a shadow graph proposal/coherence score, checks graph invariants, and excludes hypothesis-origin edges from spreading activation by default.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## G4 controlled Docker runner (2.0.104)

Fixed `bench_cli` and `validate_golden` profiles execute only the reviewed corpus harness through the existing networkless, credential-free Docker sandbox. The runner persists provenance-bound Observations and M-03/M-07 samples; E2 evidence is deduplicated using repository SHA + corpus hash + profile version. E3 M-03 evidence and a per-SHA/per-host baseline are admitted only after seven completed same-host observations meet the registered CV ceiling. Weekly/manual workflow added; it has not yet been manually dispatched, so no real run or E3 calibration is claimed. Exact-SHA acceptance: …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## G4 measurement correctness (2.0.105)

Measurement observations now take `duration_ms` from the bounded subprocess runner itself. The measured interval covers process launch, execution, output draining and completion, but excludes target validation, repository fingerprinting, and the separate Node-version probe. Source-inventory digest stability is evaluated over canonical semantic JSON with per-run identifiers, timestamps, hostnames and evidence artifact paths removed. Content, findings, coverage and stable evidence attributes remain part of the digest. Accelerated evidence is stored in an isolated workflow ledger and cannot overwrite production state.


## G4 M-01 measurement-noise handling (3.1.9)

M-01 build-time calibration uses 21 real samples and its same-code false-positive control uses 14+14 real observations. The maximum CV remains 0.10; insufficient or noisy data continues to block the quality gate. The accelerated runner derives the number of controlled-suite runs from the registry. This is evidence-depth hardening only; it does not authorize source changes or evolution. Exact-SHA acceptance pending.


## G4 M-01 calibration test fixture (3.1.10)

The calibration regression fixture now supplies the full 21-observation M-01 window after seven deliberately noisy older observations. This keeps the test aligned with the registry contract; no runtime or threshold change.


## Aether G5/G6/G7 and TRACE foundations (3.1.15)

- G5 scoring applies bounded novelty and anomaly input windows while preserving legacy attention authority and owner priority.
- G6 Owner Console exposes provenance-separated coverage, TRACE PSI/undetermined claims and A3 coverage diagnostics; reaching a coverage threshold is not an authorization signal.
- G7 aggregates read-only storage snapshots into database/graph growth deltas and surfaces them in per-iteration Actions summaries.
- TRACE T1-11 provides a seven-unique-cycle development-readiness signal without replacing the T1-09 scenario-iteration evidence. TRACE T2-01/02 provide safety ledgers, immutable prediction hash chaining and PR-2 ancestry verification; no evolution execution is enabled.


## Aether safety/readiness increment (3.1.24)

The isolated evolution candidate pipeline now requires a canonical preregistered intent hash before generation, verifies the exact prepared candidate commit SHA through the T2-03 S3 evidence gate and an independent deterministic Critic, and records the lifecycle in the Safety Ledger. Candidate validation remains inside the credential-free Docker sandbox. The final prepared commit is rechecked against its staged tree before publication. This integration is not a launch approval; the default `evolution_enabled=false` remains authoritative.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Offline TRACE candidate-pipeline hardening (3.1.57; Aether CI PASS on f72f1a139d85d835338e88add10555ce1ad08477)

The isolated candidate pipeline now normalizes the documented JSON patch response and Gemini content wrapper forms, accepts bounded fenced/raw unified diffs and target-bound hunk-only diffs, and rejects ambiguous wrappers, unsafe path variants, malformed hunk counts, binary/rename/mode changes and multi-file patches. Patch files are created inside the detached candidate worktree so the sandbox-visible path is valid; Git checks the patch before application, and a failed application restores the authorized target. The T2-03 gate also requires unique, bounded evidence IDs that resolve to …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## Evidence-Based Iteration Readiness (3.1.25)

AETHER development readiness is measured by Verification Iterations, not elapsed duration. The canonical contract is implemented in aether/core/iteration_verification.py and consumed by aether/core/launch_gates.py.

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## GROUND iteration evidence integrity (3.1.28)

G3/G5/G7 iteration manifests are accepted only when their Ed25519 signatures verify against the pinned `AETHER_ITERATION_TRUSTED_PUBLIC_KEY`. The signed payload binds the gate, scenario, iteration/run IDs, source SHA, evidence IDs/digest, time model and Critic result. Duplicate scenarios, reused evidence IDs, missing trust anchors and altered payloads fail closed. The matching private key is an Actions secret and is never stored in the repository. This verifier does not create scenario evidence or close any gate by itself; registered scenario runs and independent Critic results remain required.


## Package 1 delivery checkpoint — 2026-12-10

- Mainline SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`: Structure `48511531235`, Capabilities `48511531300`, Supply chain `48511531470`, Pages `48511531273` and private Worker deploy `48511531099` all succeeded. Worker deploy completed the deployment/configuration job successfully.
- The private chat UI now polls sequentially every 10 seconds, reconciles messages by stable ID/signature, preserves reading position, and does not redraw the full message list on every poll. This checkpoint is deployed.
- Package 1 remains open: exact-final-SHA Aether CI/measurement/sleep and accelerated G3/G4 …

(Condensed in 4.20; full section: `archive/docs/ARCHITECTURE_arch.md`.)

## MCP 2026-07-28 stateless stdio core (3.1.59)

The stdio server supports the modern stateless request envelope alongside legacy initialize-based revisions. Modern requests identify the protocol revision in `params._meta`; `server/discover` returns supported versions and the implemented tools/prompts/resources capabilities. Modern successful responses carry `resultType: complete` and the server identity metadata key. Cacheable list/read operations advertise the conservative `ttlMs: 0`, `cacheScope: private` policy. Legacy revisions remain available without changing their response shape. This is deliberately not represented as complete 2026 MCP conformance: Streamable HTTP, MRTR, Tasks, subscriptions, pagination and extension negotiation remain unimplemented.
