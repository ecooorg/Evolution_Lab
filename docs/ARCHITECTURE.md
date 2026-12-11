# Architecture

Aether's TRACE theory is documented in [TRACE](TRACE.md); its implementation requirements and phase plan are in [AETHER_TRACE_SPEC.md](AETHER_TRACE_SPEC.md) and [AETHER_TRACE_ROADMAP.md](AETHER_TRACE_ROADMAP.md).

Sections marked **implemented**, or named after the patch that delivered them, describe what exists today (3.1.71). Headings still marked **(0.1.0)** (*Layers*, *Data flow*) describe the original structure that every later patch kept. Sections marked **(planned)** describe the target design and the patch in which it is scheduled; see [ROADMAP.md](ROADMAP.md) (start with its *Status at a glance*). Nothing marked *planned* should be treated as implemented.

## Delivery protocol

R&A development is delivered in six ordered packages from the root [NEXT.md](../NEXT.md). The assistant works the active package only, parallelizing independent product changes and the maximum feasible verification iterations; product changes land directly on `main`, while branches are reserved for isolated tests and experiments. A package is not complete until all executable tasks and feasible iterations are evidenced and required CI is green on the exact final SHA. External manual/owner actions remain explicit blockers, never inferred approvals. See [AGENTS.md](../AGENTS.md) for the mandatory execution protocol.

## TRACE

The preparatory T4 retrodiction surface includes a read-only Git-history inventory and `/why <path>` adapter. It supplies chronological commit candidates and explicitly labelled change-size priors to the Bayesian bisect evaluator; without registered benchmark outcomes it reports `undetermined`. It does not execute measurements or authorize evolution. The full T4 phase remains planned.

## Patch Q environment registry and unified preservation (3.1.23)

The read-only Environment Registry inventories installed compatibility adapters without executing targets. Binary paths and image references are represented by digests. The unified preservation report aggregates Windows, Linux, Mac and Android oracle comparisons and uses the weakest family level; missing families and unavailable oracles cap the overall level at L0. This does not claim persistent environment lifecycle or full Patch Q closure.

## Reverse Package 4 — bounded input safety and compatibility provenance (3.1.59)

MCP resource reads and prompt-supplied target facts are encoded as untrusted JSON data. The common untrusted wrapper bounds string values and keys, nesting depth, object/array width and total response bytes; it does not turn target text into instructions. Resource metadata, manifests, package metadata and statically inspected installer-script evidence continue to cross the MCP boundary through the same wrapper.

The newer-generation inventory now requires a valid operator authorization and returns the SHA-256 of its exact input buffer. Capture records bind a canonical scenario digest and a record-integrity digest; replay checks both before execution and refuses a scenario mismatch. The record digest is tamper-evident, not a signature. Unified compatibility reports reject asserted profile fields without source evidence and invalid confidence values.

`buildSupportInventory` and `collectSupportInventory` expose a machine-readable snapshot of registered providers, availability/probe state, observed versus unverified/unsupported host platforms, target-family execution limits and hardening coverage. Static flags, presence-only checks and not-implemented gaps are separate states; no runtime enforcement is inferred.

Compatibility knowledge records are validated for source, license metadata, real retrieval date, scope, confidence, deterministic 365-day staleness and explicit contradiction references. Confidence defaults to 0.5 only when a source row does not declare a value. License metadata remains descriptive and is not legal approval.

The implementation is limited to existing local formats and providers. No external provider, platform support, licensed corpus, runtime oracle or legal claim is added; the manual cross-platform matrix remains an acceptance requirement.

## TRACE T1 cycle readiness (3.1.14)

`evaluate_trace_cycle_gate` evaluates seven or more unique completed cycle run IDs, requires zero provenance violations and nominal agreement with GROUND, and rejects conflicting duplicate evidence. It is a development-readiness signal only: scenario-iteration evidence remains operational monitoring, `mode` stays `shadow`, and the gate never blocks runtime or grants evolution authority. Exact-SHA verification is pending.

## Aether assessment hardening (3.1.13)

The Aether pytest suite redirects SQLite, graph and CoreMemory/drive state into a session-scoped temporary directory before importing product modules. A teardown integrity assertion hashes the checked-in `aether/memory` and `aether/state` trees, and Aether CI independently runs `git diff --exit-code` on those paths after pytest.

The structural indexer v3 maps compiled `dist/*.js` test imports to `src/*.ts`, discovers MCP definitions, emits direct `tested_by` and lower-weight transitive `exercised_by` edges, derives STI from graph degree and prunes superseded indexer evidence only after it is unreferenced by the current graph. `/coverage` reports direct, transitive and uncovered evolution modules; A3 readiness remains false until its weighted threshold and mutation evidence are met.

SQLite schema v11 requires SHA-256 reflection hashes on every insert and adds SHA-256 reflection content hashes and a compact unique index rather than indexing full text. Older telemetry payloads are rolled into per-day/per-outcome summaries while the newest ten records of each outcome remain available. G5 mode and verifiable owner authorization live in `aether/state/g5_codelet_activation.json`; protected settings are defaults only. Repository preflight and exact dependency pins are part of Aether CI. Push-triggered state isolation and the private-digest boundary remain unchanged; autonomous evolution remains disabled.

TRACE T0-02…T0-05 decisions are recorded in `AETHER_TRACE_DECISIONS.md`; T0-05's bounded 200-history synthetic runner-cost measurement is complete. T0-07 verification-cycle cost and T0-08/09 remain open. A preparatory T4-01 helper generates bounded SIMULATED binary-effect histories and exactly enumerates 2ⁿ posterior states; its normalized entropy-reduction DI is explicitly an uncalibrated proxy. It is isolated from production evidence, exact-SHA tested by Aether CI 48371910949 on `2e8a576e593ebb83ae3935eaf9c7b52e0965ac15`, and does not start T4 or authorize evolution. A separate T4-03 shadow evaluator implements culprit/h₀ posterior updates across three prior families, total-variation PSI, non-monotonicity detection and EIG/cost next-probe ranking; exact-SHA Aether CI 48373259249 passed on `aa16df2f006c4f745a5d0359aee94ed988e53f08`. It recommends probes but executes no measurements. Autonomous evolution remains disabled.

## Reverse Patch Q compatibility contradiction foundation

`analyzeKnowledgeContradictions` compares only explicit structured assertions that share a normalized exclusive `claimKey` and `scopeKey` but declare different `claimValue`s. It reports the conflicting values, source fact IDs and platform families as advisory findings; it never selects a winner, changes confidence or interprets free-form prose. The four initial in-tree knowledge facts now carry explicit structured keys, but the corpus remains a small bounded summary set; full cross-family KB consistency, environment registry, L0–L3 report and stability policy remain incomplete. Patch Q remains partial.

## G6/G7 observability foundations (3.1.13)

The Owner Console's private `/coverage` response and PWA trust card are connected. The card separates measured, derived and hypothesis counts, and surfaces stale graph items, open contradictions and blind modules. The response is aggregate-only; it does not expose private evidence or conversation content. Automated contract and parser tests are in place; manual PWA acceptance remains open.

Aether's G7 storage telemetry records a read-only snapshot of SQLite main/WAL/SHM sizes, allowlisted aggregate row counts, and graph file size/node/edge counts. Graph parsing is bounded to 4 MiB and never exports stored conversation, episode, evidence or graph content. The nightly pipeline compacts telemetry, checkpoints SQLite, collects and persists the storage snapshot, and checkpoints again. The retention/recovery scenario iterations and storage-growth acceptance remain open.

## GROUND evidence, measurement and Critic v2 shadow implementation (2.0.106)

The structural indexer (`indexer@3`) recursively indexes TypeScript source and tests, attaches E1 evidence to nodes and structural hyperedges, and rotates provenance when content hashes change. Each verification iteration refreshes this graph before consolidation, evaluates evidence and confidence in shadow mode, checks I-1…I-7, and publishes confidence deltas without persisting proposed values. G3 remains shadow-only until seven daily reports meet the invariants and discrepancy threshold.

G4 uses a metric registry M-01…M-08. Fixed build/benchmark/validation commands run in the credential-free, networkless Docker sandbox; the full test-suite timing is collected by a fixed CI runner step. Read-only binary-header, source-inventory and dependency profiles feed M-04/M-05/M-06; repeated source-inventory digests feed M-08. Baselines are host- and source-fingerprint-scoped, and quality-gate output distinguishes pass, regression and insufficient data. The real 20+20 seeded runner detected a +32.3% M-03 regression (baseline median 23.93 ms, candidate 31.65 ms; CV 3.74%/5.06%). The quality gate remains `insufficient_data` until the multi-run baselines are calibrated; no evolution is enabled.

Critic v2 is available in shadow mode. Experiment proposals carry a registered `metric_id`; the shadow critic requires a fresh (≤scenario-iteration), non-noisy, same-source/same-host baseline, a structural graph node, and structured prior-outcome matching. It scores path safety, baseline availability, graph risk and prior outcomes separately, records every component in `evolution_log`, and returns evidence references. `grounding.critic_mode` defaults to `shadow`; the legacy critic remains the decision path until G6 acceptance. This implementation does not create, apply or publish candidates, and `evolution_enabled` remains false. G3's limited shadow→active readiness gate is now computed from seven independent graph-verification scenario iterations; push/manual runs are excluded, while the rolling iteration monitor continues non-blocking. G4's same-code no-change control uses 20 observations split 10+10; noise thresholds remain unchanged. G5-01 adds a deterministic, budgeted planner that persists a measurement plan and executes only read-only source-inventory profiles; it cannot modify source.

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

**Goal.** Reverse must let an agent fully analyze modern **and old** programs without source, find why they do not work or work badly on modern hardware and in a modern environment, and propose concrete improvements or a full rework with the highest verifiable preservation of functionality. Patches A–L form the completed 1.0 foundation. All remaining product work is delivered in one sequence: M (Windows through 2010), N (old Linux), O (Classic Mac/early macOS), P (legacy Android), and Q (newer generations plus unified compatibility intelligence). Do not plan separate platform waves or cross-cutting patch tracks. Patch M is closed at 1.2.0, Patch N at 1.3.5, and **Patch O at 1.4.0** (post-close hygiene through 1.4.2). Patch P (legacy Android) is complete; Patch Q (newer generations and unified compatibility intelligence) remains partial. See [ROADMAP.md](ROADMAP.md).

**Authorized use only.** The legacy track exists to help developers and rights holders restore old programs that no longer work. Reverse therefore works only with (a) open-source software, under its license, or (b) software whose developers and rights holders have given full consent to the analysis and any resulting rework. The basis is declared by the operator and recorded in the research session; Reverse cannot verify legal status and does not claim to. See [SECURITY.md](SECURITY.md).

**Host versus target.** The *host* is the machine Reverse runs on; the *target* is the analyzed program and its era. Static analysis does not depend on the host. Running an old target uses an execution environment (emulator, compatibility layer or virtual machine) that may live on any host.

**M/N authorization and provenance.** Windows/Linux static analysis, calibration, execution-environment runs, works/fails matrices, behavior observation/capture/replay, preservation reports and migration advice require an explicit operator authorization declaration (or a research session containing one). Their result records carry that declaration. This is not legal verification. Calibration manifests contain file references only; operator samples require SHA-256, source and license, and embedded binary payload fields are rejected. Confidence metrics from the small crafted corpora are descriptive, not production calibration.


**Implemented M/N baseline (M 1.2.0, N 1.3.5; cross-cutting authorization hardening 1.3.7).** `analyze_legacy_windows` recognizes DOS MZ, Windows NE, LE, LX and PE headers, reports machine/bitness/subsystem where available, scans up to 8 MiB for selected Borland/Delphi, VB6, MFC, Visual C++, DirectX and Glide strings; bounded PE import tables; Delphi form/RTTI-style, VB6 and MFC signatures; and preliminary compatibility candidates with explicit confidence and limitations. Shared contracts (step 1): every result emits a `TargetProfile` envelope whose fields each carry source evidence, confidence and coverage; a reusable authorization/provenance gate refuses every legacy operation without an operator declaration; sourced data tables use a validated format (one fact per entry with source, license, retrieval date, hashes/signatures only). `declare_legacy_authorization` records the declaration in a research session. A calibration harness (`runCalibration`) scores detectors against a ground-truth manifest (crafted fixtures + operator hash manifests); confidence calibration improves as the corpus grows (H-08). This is not a complete compatibility diagnosis, legal verification, or an execution environment.

**Target platform order.** The single patch sequence is M Windows through 2010, N old Linux, O Classic Mac/early macOS, P legacy Android, Q newer generations and unified compatibility intelligence. Each patch is an end-to-end vertical product slice; see [ROADMAP.md](ROADMAP.md).

### Components

- **Target Profile.** Required OS and era, CPU, bitness, ABI, runtime, installer and toolchain, each field with evidence, confidence and coverage (`ProfileField`; Patch M step 1). DOS/Windows MZ/NE/LE/LX/PE recognition and selected string markers feed the profile; installer remains null until detectors land; confidence values are uncalibrated until H-08. The schema permits an optional **analogy tag**, but M/N currently emit no legacy analogy tags; any future tag must carry confidence and a deterministic basis, never a bare label.
- **Compatibility Diagnosis.** Turns the profile and static facts into a list of probable causes of failure on a modern system: removed or changed APIs, missing libraries, privilege and virtualization assumptions, timing tied to CPU speed, graphics/audio/driver dependencies, DPI and locale assumptions, address-space and date limits. Causes that only running the program can confirm are marked as needing an execution environment (patch M, then maintained across N–Q). Version tables are sourced, versioned data, not code.
- **Execution Environments.** The implemented `ExecutionEnvironment` contract detects availability, reports detail/fingerprint and runs through the sandbox with explicit authorization, `CONTROLLED_EXECUTION` and confirmation. M/N adapters cover Wine, DOSBox, QEMU, QEMU-user, chroot-rootfs and OSS shims where installed. The works/fails matrix records unsupported engines honestly. Snapshot/restore/trace lifecycle operations and image-content hashing are not yet implemented; operator-supplied rootfs paths are recorded, not cryptographically hashed.
- **Behavior Capture and Replay.** The implemented M/N path seeds scenario input files, runs in the sandbox, normalizes stdout/stderr and records exit/signal plus output-file hashes; replay compares those observations. Registry/preferences, network, UI/audio events, time/randomness control and original-code coverage are not implemented and remain explicit limitations.
- **Equivalence Lab.** A full function-level equivalence harness is not implemented in M/N. The current preservation report can consume scenario replay comparisons and enforces the oracle rule; broad differential/property/fuzz execution remains planned.
- **Migration Advisor.** The current advisor ranks a limited set of evidence-backed runtime restoration, compatible-environment and hardening options. It does not yet search the full strategy space (wrappers, source ports, rebuilds and rewrites) or quantify effort/gain; the agent chooses, and Reverse must not imply unimplemented options. **Generative reconstruction** (a modern equivalent of a function designed by the agent from behavioral analogies) is allowed only when an oracle exists: the original function runnable in emulation or its original environment, or recorded data files. Without an oracle the option is marked `unverifiable` and capped at L0.
- **Hypothesis Ledger.** Records the agent's and providers' hypotheses with provenance, confidence and status (patch D). Not a separate engine: a record type next to Evidence.
- **Similarity Providers.** Function and structure similarity (Ghidra BSim and Function ID, FLIRT, capa, YARA-X, Detect It Easy, optionally local ML similarity models) behind `AnalyzerProvider` (patches F and M). Reverse ships no corpus of third-party binaries (see Corpus policy).

### Behavior-preservation levels

Full preservation cannot be proven for real programs, so Reverse reports a level and never a guarantee:

| Level | Meaning |
|---|---|
| L0 | Not checked, or checks failed |
| L1 | Outputs and side effects match on the supplied scenarios |
| L2 | L1 and the scenarios cover a stated, measured share of the original's code, with uncovered regions listed |
| L3 | L2 and replaced functions were compared with the original on large generated and recorded input sets without differences |

L4 (formal proof of equivalence) is out of scope. The level depends only on checks Reverse ran. How a candidate was produced (analogy, agent synthesis, decompilation) does not change it, and a candidate without an oracle never exceeds L0. A report always states the level, the coverage, the number of scenarios and inputs, the environments used and the residual risk.

### Scope and legal limits

Analysis is limited to open-source software and to software whose developers and rights holders have given full consent (see *Authorized use only* above and [SECURITY.md](SECURITY.md)).

**Corpus policy.** Reverse bundles no third-party binaries and no proprietary code. Any similarity corpus consists of hashes and signatures derived from open-source software or from material the consent holder supplied, and each entry carries source and license. Similarity lookups run locally; nothing is uploaded. Code produced by generative reconstruction carries a provenance record and must be compatible with the license or consent under which the target was analyzed.

Copy protection, dongles and license checks are reported as facts but are not defeated by Reverse; operating-system images and commercial tools are supplied by the user. See [SECURITY.md](SECURITY.md).

## Layers (0.1.0)

- **Analysis Core:** bounded file/header inspection, source inventory, direct manifest dependency inventory.
- **Process Core:** point-in-time process inventory and selected-process inspection. Windows CIM inventory, single-PID inspection, process-tree snapshots and benchmark sampling share one persistent PowerShell helper process per Reverse process (R-19 Windows; Windows CI verification pending after the 1.3.9 newline/framing fix); bounded request timeouts restart a failed helper.
- **Measurement Core:** bounded OS process sampling and repeated command benchmarks (wall-clock, sampled CPU time and peak RAM, binary size).
- **Validation Core:** exact caller-supplied stdout/stderr/exit-code checks with optional normalization (whitespace, timestamps, sortLines) and JSON fixture runner. This is not semantic equivalence checking.
- **Evidence Core:** timestamped, source-linked evidence records, hash-chained research sessions, optional HMAC-SHA256 integrity (`REVERSE_EVIDENCE_KEY`), and local JSON artifacts.
- **AI Interface:** CLI and an independent MCP stdio server over the same TypeScript functions.
- **Provider boundary:** optional specialist engines can be registered behind `AnalyzerProvider`.

## Data flow (0.1.0)

`CLI or MCP -> domain function -> structured Result -> evidence/artifact persistence`

The Result envelope contains `schemaVersion`, `id`, `target`, `operation`, `status`, `generatedAt`, `host`, `findings`, `evidence`, `limitations`, `errors`, and `coverage`.

### Fact categories (implemented)

Every response must make clear which kind of statement it carries, and a model assumption must never be presented as a measured fact:

1. **Measured facts** — observations from sampling, benchmarks and process inspection.
2. **Static analysis results** — facts derived from files, headers, sections/symbols/imports, lockfiles, comment-aware source imports and APK/AAB inventory (patch E). Deeper disassembly/decompilation is provider-backed (Ghidra postScript function list, Rizin; patch F).
3. **Hypotheses and analogies** — proposed by the agent or a similarity provider. They are stored only in the **hypothesis ledger**, never as evidence and never inside a `measured` or `static` finding. Records carry `hypothesis_id`, `target_id`, statement, provenance, confidence, status and optional `promotionEvidenceId`. Promotion to `supported` requires same-session Validation evidence with `passed: true` or Benchmark evidence with the verdict `improved`, confidence of at least 0.5 and an intact hash; refuted hypotheses are retained. MCP records mark them `kind: "hypothesis"`.
4. **Confirmed optimization results** — a before/after comparison backed by measurements and validation.

Every finding should carry its source, the target identifier, the time of observation, status, coverage, limitations, errors, supporting evidence, and a way to request more detail on demand. MCP responses stay compact; detailed evidence is returned on request.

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

**Implemented (Patch B).** The inspector collects OS-exposed PID/PPID, executable and arguments, uptime, thread count, RSS/VMS, CPU time where available, Linux disk I/O and open-FD count, plus visible child relationships. Linux reads `/proc`; Windows uses CIM (a filtered single-PID query for one process, the full table for the inventory; tree walks and kills use a lean table without command lines) and macOS uses `ps` (macOS does not report thread counts). Helper output is parsed by pure functions in `src/process-parse.ts`, which the capability suite verifies with fixtures on every platform. It records start-time identity tokens; Linux/macOS expose UID ownership checks. Metrics are not at parity across platforms.

**Advanced Process Inspector (implemented core; remaining platform work).** Beyond a point-in-time snapshot, the inspector collects: PID, PPID and the process tree; executable and launch arguments; process uptime; thread count; RSS and virtual memory; CPU utilization and accumulated CPU time; disk I/O; open file descriptors where available; child processes; and processes consuming disproportionate resources. Observation over a given interval — not only a snapshot — is a core requirement, so the agent sees the dynamics of consumption. An observation report states the target, PID, average and peak CPU, average and peak RSS, thread count, disk read/write totals, observation duration and sample count.

**Implemented (Patch B).** Bounded sampling persists structured JSON time series with available CPU, memory, thread, child and disk-I/O metrics; checks process identity between samples; supports AbortSignal and MCP request cancellation; and detects sustained CPU, CPU spikes and growing RSS.

**Time-Series Performance Profiler (implemented core; remaining advanced analysis).** Collects metrics at a configured frequency: interval CPU utilization, RSS and VMS, peak RAM and memory change, CPU time, read/write I/O and thread count. It detects sharp load spikes, prolonged high load, and processes with continuously growing memory. Modes:

| Mode | Purpose |
|---|---|
| Snapshot | Single measurement |
| Monitor | Continuous observation |
| Diagnostic | Monitor plus the deterministic anomaly findings (`anomalies`) of the same series |
| Compare | Monitor plus a comparison of the first and the second half of the series (`periods`; needs four samples) |

Results are stored in a structured format so the agent can answer: does RAM grow continuously? does CPU periodically reach 100%? does an idle process keep consuming resources? does load grow after a particular event? which child process creates the main load?

**Limitation.** This is process-level monitoring, not hot-function detection. Without Frida, perf, eBPF or another suitable profiler, Reverse can reliably identify resource-intensive processes, but not specific functions inside them. Function-level data is reported only when produced by a real external profiler through a provider.

## Benchmark methodology (implemented, 0.2.0-beta.6)

The Advanced Benchmark Engine runs repeated commands without a shell, enforces a byte-accurate 1 MiB output cap per stream, records warm-ups and cold/warm labels, and reports mean, median, min/max, P95, standard deviation, MAD, outliers and confidence intervals. Per-run CPU time and peak RAM are sampled on Linux, macOS and Windows (Windows PowerShell sampling has higher overhead); binary size and environment fingerprints are recorded. Benchmark suites execute cases in round-robin order to reduce temporal bias.

A comparison reports the per-metric change between baseline and optimized runs (execution time, CPU time, peak RAM, binary size), the number of repetitions and which robust statistics were available. A reduced mean alone must not be declared statistically significant: measurement spread and experimental conditions have to be taken into account.

A baseline lifecycle supports the full cycle: create the initial profile, record the starting parameters, run the program in a controlled environment, measure resource use, store the results, re-measure after a change, compare the indicators, and produce a report of changes. Indicators compared may include execution time, CPU time, peak and average RAM, disk operations, network traffic, startup time, executable size and program-specific metrics.

Measurement quality rules:

- Same input data, comparable hardware, same launch conditions.
- Record the target version and the analyzer version.
- Repeat measurements, store the results, record the error margin, detect regressions.
- Profiling itself adds load; profiled and unprofiled runs must not be mixed unconditionally.
- Target indicators are defined per experiment.
- An improvement must not be claimed because only the report size, line count or the volume of data sent to the model changed.

### Environment fingerprint (implemented, 0.2.0-beta.6)

To judge comparability, each experiment records OS/version, CPU architecture/model/core count, RAM, Node.js and Reverse versions, target command/arguments, allowlisted non-secret environment and benchmark parameters. Load average, CPU governor and a thermal sensor are included where exposed; high load is flagged, not normalized. Android-specific device/API/ABI/ART/thermal fields remain planned for the Android adapters.

## Evidence model (implemented, 0.2.0-beta.6)

Evidence records are stored locally as atomic JSON files indexed by evidence ID through one shared atomic JSON writer. Regular-file hashes are streamed. Typed session evidence includes source, timestamp, measurement, confidence, limitations and a record hash.

The Advanced Evidence Engine makes evidence the central store of technical facts. Every technical conclusion must be bound to its source — a file, function, address, offset, process, observed event or measurement result — so the agent receives structured facts and not prose. Evidence types: Process, Memory, CPU, I/O, Binary, Benchmark and Validation Evidence. Each record has:

| Field | Purpose |
|---|---|
| `evidence_id` | Unique identifier |
| `target_id` | Program under study |
| `type` | Evidence type |
| `source` | Source of the information |
| `timestamp` | Time of acquisition |
| `measurement` | Measured data |
| `confidence` | Level of reliability |
| `limitations` | Limitations |
| `hash` | Checksum |

Records are linked into a **research session**, so the agent gets the full history of an investigation rather than isolated JSON answers:

```text
Research Session
    |
    +-- Target
    +-- Process Observations
    +-- Performance Profile
    +-- Baseline
    +-- Optimization
    +-- New Benchmark
    +-- Comparison
    +-- Validation
    +-- Final Evidence Report
```

Research sessions append hash-chained events, evidence and hypotheses. The chain is tamper-evident at the entry level; optional HMAC-SHA256 signing of the terminal hash was delivered in patch I. Signature verification binds the declared terminal hash to the recomputed chain head, rejects unsupported algorithms and malformed signatures, and signing refuses an invalid chain. Merkle roots, public-key detached signatures and third-party verification are not implemented (ROADMAP carry-over debt register, R-14).

## Research cycle supported by the core (session ledger implemented, orchestration remains agent-led)

1. **Investigation** — the agent determines the application type, technologies, architecture, dependencies, source availability and available analysis tools.
2. **Diagnosis** — the core collects technical data; the agent identifies causes of excessive resource use, outdated components, inefficient algorithms, bottlenecks and modernization options.
3. **Hypotheses** — the agent proposes optimization options and estimates expected gain, complexity, risk, compatibility and required changes. They are recorded as `kind: hypothesis`, separate from evidence, with provenance, confidence and status. Promotion to `supported` requires same-session Validation or Benchmark evidence; refuted records are retained.
4. **Experiment** — the agent applies a chosen change (algorithm or source change, library replacement, dependency update, compiler parameters, runtime or configuration tuning, removal of components that are truly unnecessary), limited to what is technically possible for closed programs.
5. **Verification** — the core re-measures and checks behavior.
6. **Decision** — accept if performance improved and correctness is preserved; roll back if results worsened; investigate further if data is insufficient; reject if functionality is broken.
7. **Report** — what was found and changed and why, the metrics before and after, the improvement, residual risks and what can be optimized next.

The orchestration of this cycle belongs to the agent. Reverse provides the deterministic steps and does not ship its own workflow engine.

## Safety and process control

0.1.0 safe defaults and known gaps are described in [SECURITY.md](SECURITY.md). The core works locally and does not send target binaries to external models automatically; the external model must not receive unrestricted access to the local system.

### Implemented hardening (0.2.0-beta.6)

- Single-PID inspection fast path on Linux; process start-time identity tokens and identity rechecks before process-tree termination.
- Bounded child-process timeouts, tree termination, and byte-capped stdout/stderr.
- MCP command execution gate, command/cwd allowlists and child environment allowlist.
- AbortSignal and MCP cancellation for process sampling; test children are cleaned up.
- Preserve the original state of the program and allow recovery after a failed change; operations that may change the target, its configuration or the environment require separate permission.

### Operating modes (implemented)

```text
READ_ONLY
OBSERVE
CONTROLLED_EXECUTION
```

The default is `READ_ONLY`; new programs are studied in a mode that makes no changes to the original.

| Mode | Contract |
|---|---|
| `READ_ONLY` (default) | Static analysis and observation. Sampling works on any visible process; unknown ownership is reported as a limitation. No command execution. |
| `OBSERVE` | Everything `READ_ONLY` does, but `monitor_process` and `profile_process` sample only processes whose ownership is verified (same UID on Linux/macOS); a foreign process, or any process on Windows where ownership is unknown, is refused. No command execution. |
| `CONTROLLED_EXECUTION` | Command-running tools (after the allowlist and `cwd` root checks) and the scoped cgroup limiter. |

**Evidence from measurements.** Measurement tools accept an optional `session_id`; the Result is then stored in that research session as typed evidence (`src/evidence-collect.ts`): operation to type, source `reverse:<operation>#<result id>`, measurement from the findings, confidence from the result status and coverage (complete 1, incomplete 0.8, partial 0.4, other 0) and limitations from the result. Confidence is a quality grade, not a probability; a partial result can never promote a hypothesis. A further mode for applying changes would require explicit permission.

CPU and RAM control must not be presented as full system isolation. Real hard limits need separate OS mechanisms such as cgroups on Linux.

## Untrusted legacy-analysis data

Linux ELF strings, dynamic names and package metadata are target-controlled input. `analyzeLegacyLinux` applies the shared `wrapUntrusted` envelope at the library boundary, so direct API callers receive the same string-length and total-response bounds as MCP callers; the MCP transport applies its outer response guard as well. The adversarial ELF interpreter fixture verifies that an overlong target string is marked and truncated.

## Interface

### MCP tools

The MCP tool registry in `src/mcp-tools*.ts` is the source of truth for `tools/list`. `tests/mcp-docs.mjs` generates the `docs/MCP.md` tool table from the built registry, and `docs:mcp:check` makes documentation drift a failing gate (R-07).

The existing tools, the implemented 0.2 process tools and `get_environment_fingerprint` are listed in [MCP.md](MCP.md). Existing tools must be preserved and backward compatibility must not be broken. Before adding a command, the existing contracts are checked and compatible ones reused, instead of creating duplicate commands.

The 0.2 MCP surface includes benchmark-suite creation/execution/comparison and research-session creation, event/evidence attachment, hypothesis recording/promotion and retrieval. The live tool contract is listed in [MCP.md](MCP.md).

Provider-backed dynamic surface (patches G–H): `trace_execution` (Frida attach sample under CONTROLLED_EXECUTION), `get_hotspots` (perf/sample when present), `get_process_io` (Linux). Full continuous profiling and Windows ETW sessions remain limited.

## Implemented in 0.3–0.4 (patches E–I)

- **Static analysis (E):** ELF/PE/Mach-O structure (sections, symbols, imports/exports, fat slices); lockfile dependency resolution; comment-aware source imports; APK/AAB ZIP inventory.
- **Providers (F):** in-process `AnalyzerProvider` registry, executable discovery, Ghidra/Rizin/JADX/Apktool/ghidra-similarity adapters; `run_provider` MCP tool.
- **Dynamic (G):** Frida attach sample (modules/threads/backtraces); GDB/LLDB batch attach or file inspect; both gated by `CONTROLLED_EXECUTION`.
- **Hotspots (H):** `get_hotspots` via perf/sample when available; `get_process_io` on Linux; profiler presence adapters for eBPF/ETW/Instruments/Valgrind/simpleperf.
- **Validation & integrity (I):** normalization options, fixture runner, change reports, hash-chain verify, optional HMAC session signatures.
- **CLI (0.4.1):** `binary`, `source`, `dependencies`, `android`, `hotspots`, `fixtures`, `analyzers`, `doctor`, `mcp`, process/benchmark commands.

Live MCP tool names are listed only in [MCP.md](MCP.md).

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

Providers are independent so that connecting Ghidra, Rizin, Frida, GDB, eBPF, ETW or Instruments does not require rewriting the core. The core must not depend exclusively on any single engine; engines are connected through the common interface. Execution-environment providers (patch M, then extended in N–Q) use the same independence rule. Provider integrations implemented: Ghidra (headless import + postScript functions), Rizin, JADX, Apktool (F); Frida and GDB batch/attach under CONTROLLED_EXECUTION (G); perf/eBPF/ETW/Instruments/Valgrind/simpleperf detect adapters and Linux/macOS hotspots (H). GPU and other unimplemented provider domains remain planned; execution-environment providers are delivered within M–Q as each platform requires them. Android static inventory is in E; device-side profiling remains partial.

## Aether GROUND — delivered G0 foundation (2.0.62)

The GROUND stage is being delivered in phases; G0 is implemented and accepted. G1-01…G1-12 are implemented and accepted; the phase exit criteria are closed. G0 adds controlled-execution command/path gates for Reverse benchmark and validation, recursive source/test discovery across the repository tooling, process and architecture decisions for future evidence profiles, and a deterministic Docker acceptance fixture. The Linux Docker acceptance runs a real 10-repetition benchmark and exact golden validation with an explicit command allowlist, read-only corpus input, bounded writable workspace, no network and no host credentials. Nested tooling is exercised through a temporary nested source/test fixture; no nested product files are required or introduced by G0.

G1-01 now adds an idempotent, versioned SQLite schema for measurement runs, observations, metric samples, baselines, evidence, contradictions and the measurement queue while preserving all existing memory tables and rows. G1-02 adds strict Pydantic v2 contracts for Observation, Evidence and Profile, with hash, enum, range and output-bound validation. G1-03 adds the eight fixed profiles (health, analyzers, source inventory, dependencies, binary header, compare runs, benchmark and golden validation); only the last two are controlled-execution profiles. G1-04 implements the bounded read-only measurement bridge: canonical path confinement, symlink/parent-traversal rejection, shell-free allowlisted argv, process-tree timeout termination, a combined 1 MiB output cap, profile JSON validation, SHA-256 digests and SQLite Observation persistence. It is verified on exact SHA `64024be30a77bc9c5ceb659a807ccdb7cf036f5c` by Aether CI 47985186944, Capabilities 47985187116, Structure 47985186935 and Supply chain 47985187012. Controlled-execution profiles remain unavailable until G4. G1-05 preserves the legacy `reverse_adapter.run_reverse` contract and keeps its raw-command allowlist separate from the eight measurement profiles; compatibility tests passed on exact SHA `83084b369ecf88e55057dc021cd1c76c7d52a7fd` (Aether CI 47986031919, Capabilities 47986031953, Structure 47986031894, Supply chain 47986031983). G1-06 adds `--mode measure --profile` with dry-run and `--mode ledger --limit N` through read-only SQLite; the first Aether CI run found a missing standard-library JSON import (99 passed, 1 failed); a fix-forward adds the import and stronger decoded-field assertions. Exact-SHA verification is pending. G1-07 adds the deterministic mini-project, benchmark fixture scripts and a generator for minimal ELF/PE/Mach-O headers with committed expected digests; generated binaries are Git-ignored. Initial Aether tests passed (173), but the recursive format gate found four TypeScript fixture files; 2.0.77 used a two-space style and still failed the repository TypeScript-printer gate; 2.0.78 applied four-space indentation but three files still differed on quote style; version 2.0.79 applied canonical single quotes but retained blank lines that the printer removes; 2.0.80 matches that statement spacing and refreshes the digest before exact-SHA re-verification. G1-08…G1-12 are delivered and accepted. G2-01…G2-02 are implemented and accepted on exact SHA `61a2de5fc85f21da8daa1ecc4a2ec4043a3fb086` (Aether CI 48036479335, Capabilities 48036479324, Structure 48036479082, Supply chain 48036479305). G2-01 adds backward-compatible graph-v2 node/hyperedge contracts; G2-02 reads v1 without mutation, upgrades it in memory, persists v2 on first write, assigns deterministic legacy edge IDs, uses atomic replace/fsync and enforces a 2 MiB cap. G2-03…G2-09 (structural indexing, E1 evidence and graph invariants) and G3–G7 remain planned. G0–G2-02 verification does not imply indexing or evidence generation exist. `grounding.enabled` is true only in shadow mode; autonomous evolution remains disabled.

## Size guidance

The compact core is sized for planning, not as a measure of quality: roughly 20,000–30,000 lines of own TypeScript is the preferred target, up to about 50,000 where there is a justified technical need. Third-party engines are excluded from this count. Line count must never be a reason to remove necessary verification, security or evidence. The sensible approach is to build the minimum working core first, then measure its size and operating cost.

## Product direction

Reverse is intended to become a software performance research system, not merely an MCP wrapper over system commands, built on three strengths:

- **Deep Observation:** Reverse knows what happens inside the studied system at the level of the available system metrics.
- **Scientific Benchmarking:** Reverse objectively measures the effect of changes.
- **Verifiable Evidence:** Reverse can show where data came from and what conclusions rest on it.


## Aether cognitive subsystem (internal, optional; 2.0.13)

Aether is an isolated Python 3.12 package in aether/. It owns persistent CoreMemory and SQLite archival memory, a salience-based Global Workspace, homeostatic drives, a truth-valued knowledge hypergraph, a read-only Reverse CLI adapter and an owner-authorized GitHub Issues channel. It adds no runtime dependencies to the TypeScript product.

The authenticated Aether private-chat service is deployed on a Cloudflare Worker. The owner-confirmed runtime path covers GitHub OAuth sign-in, protected chat message submission, Gemini-backed assistant response and conversation-history recovery after a browser page reload. The direct Gemini credential/model-cascade smoke test is separately automated in GitHub Actions. These checks establish the normal private-chat user journey; they do **not** establish autonomous source modification. Autonomous evolution remains disabled until a controlled, reversible candidate-application trial passes its acceptance gate.

The current implementation routes free-text owner messages through Gemini when GEMINI_API_KEY is configured, including the last ten Issue comments, CoreMemory, top workspace signals and the Reverse doctor result. API calls and token usage are bounded per pulse. The sleep cycle consolidates memory and indexes source. Its Critic and hypothesis schema provide path/risk assessment. Gemini can return bounded structured CoreMemory append/replace actions, and the sleep cycle can store an optional model reflection after SQLite consolidation. The /experiment command can ask the deep model for a low-dimensional ConsciousHypothesis and score it with the Critic's path/risk simulation. The isolated evolution pipeline can stage one allowlisted file in a detached worktree, run baseline/candidate build and tests, compare runtime and fast-forward directly to main only when enabled. A workflow_run guard reverts failed evolution commits. The setting remains false until an end-to-end controlled trial succeeds. Unit tests verify local fast-forward commit and stale-remote rejection, but do not replace a live candidate/CI rollback test. Isolated worktree execution, candidate-vs-baseline metric gates, automatic commit and verified rollback remain open under R-21.


GROUND G1-11 is accepted: per-iteration read-only shadow observations include health plus source inventories for the corpus and nested mini-project. The sleep workflow persists state before its final gate, then reads the bounded SQLite ledger and requires three completed observations for the exact SHA with a stable Actions runner class. Dispatch run 48019937221 succeeded on SHA `09e255fae8a04c086ae043522eba4dc962d81ab4`; ledger verification confirmed all three observations. This is measurement collection only; it does not write facts to the knowledge graph or alter pulse behaviour.


## Aether GROUND structural indexer (implementation 2.0.98)

The explicit `index_repository` operation in `aether/skills/structural_indexer.py` builds a deterministic graph snapshot from recursive TypeScript source and test files. Module and test nodes use repository-relative identities and SHA-256 content hashes; statically resolvable relative imports and test-to-module relationships become structural edges. MCP/CLI registry names are extracted deterministically. Symlinks and generated/dependency directories are excluded. E1 evidence persistence and incremental no-op behaviour remain G2-04; integration into the legacy repository inspector remains G2-05. Exact-SHA acceptance is pending.


## Aether GROUND evidence engine and measurement foundation (2.0.101)

**Implemented, shadow-only; acceptance pending.** The evidence engine scores E0–E4 with deterministic noisy-OR aggregation, deduplicates by method/input hash, reduces freshness for changed inputs and age, applies coverage, and caps hypothesis-only confidence at 0.30. It records contradictions and remeasurement queue entries, exposes a shadow graph proposal/coherence score, checks graph invariants, and excludes hypothesis-origin edges from spreading activation by default.

The measurement foundation defines M-01…M-08 and deterministic robust summaries (median, MAD, approximate 95% median interval and CV), validates interleaved baseline/candidate arms, detects directional regressions and persists metric samples/baselines. The quality gate is informational and fail-closed; it is not connected to evolution.

**Remaining limitations:** G2-04 E1 indexer attachment and incremental indexing are still open; G3 CI invariant wiring and scenario-iteration shadow acceptance are open; G4 now has a fixed Docker benchmark/golden-validation runner and weekly/manual workflow, but real-run noise calibration, M-01/M-02/M-04…M-06/M-08 coverage, seeded regression and artifact retention acceptance remain open. Do not infer measured performance or phase completion from unit tests.


### GROUND G3/G4 fix-forward (2.0.102)

The initial 2.0.101 Aether CI run had 135 passing and four failing tests. Legacy cognitive-pipeline fixtures were updated to identify externally measured provenance explicitly; high-confidence contradiction testing now starts from a measured edge rather than allowing an LLM-style hypothesis to create one. Missing pytest imports were added. The implementation's E0 ceiling and default hypothesis exclusion remain intact. Exact-SHA acceptance on `158ce7661c66e88d2755cfe731121fe97a1e5551`: Aether CI 48075548740 (139 Aether/Reverse tests passed; Docker benchmark/validate and isolated sandbox passed), Capabilities 48075548676, Structure 48075548903, Supply chain 48075548712 — all success.


## G4 controlled Docker runner (2.0.104)

Fixed `bench_cli` and `validate_golden` profiles execute only the reviewed corpus harness through the existing networkless, credential-free Docker sandbox. The runner persists provenance-bound Observations and M-03/M-07 samples; E2 evidence is deduplicated using repository SHA + corpus hash + profile version. E3 M-03 evidence and a per-SHA/per-host baseline are admitted only after seven completed same-host observations meet the registered CV ceiling. Weekly/manual workflow added; it has not yet been manually dispatched, so no real run or E3 calibration is claimed. Exact-SHA acceptance: Exact-SHA acceptance on `5f6b301ab4c032b8c449f9d8bd97f80fd138de72`: Aether CI 48078138704 (143 tests passed; Docker benchmark/validate and isolated candidate sandbox passed), Capabilities 48078138666, Structure 48078138507, Supply chain 48078138613 — all success..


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

TRACE T0-07 phase timings are stored with Safety Ledger verdicts and exposed through the verification-cost report. A full-cycle sample is not yet available because no evolution candidate may run while the feature is disabled. The `launch-gates` CLI report evaluates recorded GROUND/TRACE evidence without mutating configuration. The PWA dashboard reads only public GitHub Actions, roadmap and configuration data.

The compatibility knowledge aggregator combines all built-in sourced Windows, Linux, Mac and Android tables and structured cross-family claims. The Evidence Integrity API adds domain-separated Merkle roots and Ed25519 signing/verification alongside the existing HMAC path. These are code-level foundations; key lifecycle, trust anchoring, full KB coverage and real oracle trials remain open.



## Offline TRACE candidate-pipeline hardening (3.1.57; Aether CI PASS on f72f1a139d85d835338e88add10555ce1ad08477)

The isolated candidate pipeline now normalizes the documented JSON patch response and Gemini content wrapper forms, accepts bounded fenced/raw unified diffs and target-bound hunk-only diffs, and rejects ambiguous wrappers, unsafe path variants, malformed hunk counts, binary/rename/mode changes and multi-file patches. Patch files are created inside the detached candidate worktree so the sandbox-visible path is valid; Git checks the patch before application, and a failed application restores the authorized target. The T2-03 gate also requires unique, bounded evidence IDs that resolve to registered evidence records.

A separate read-only ELG-1…ELG-9 manifest validator checks exact base/candidate-SHA binding, evidence freshness/digests and unique run IDs, independent Critic identity, rollback proof, protected-ring paths, rate limits, incident downgrade and emergency-off state. Static validation never runs a launch drill, changes configuration or grants execution authority. Global \`evolution_enabled=false\` remains in force and G5 remains shadow.

## Evidence-Based Iteration Readiness (3.1.25)

AETHER development readiness is measured by Verification Iterations, not elapsed duration. The canonical contract is implemented in aether/core/iteration_verification.py and consumed by aether/core/launch_gates.py.

1. Iteration-based readiness: readiness is determined by completed evidence-backed scenario iterations.
2. Verification Iteration: one uniquely identified scenario execution with a run ID, source SHA, evidence IDs/digest, independent Critic verdict and verified signature.
3. Evidence-gated completion: a gate passes only when its required scenario coverage, quality thresholds, negative controls, Critic review and integrity checks pass.
4. Logical time: deterministic simulation may accelerate expiry, timer and schedule logic; each record declares time_model=logical.
5. Real infrastructure evidence: storage reopen, process restart, crash/WAL recovery and backup restore require time_model=real; simulation cannot satisfy them.
6. Adaptive planning: the manifest evaluator returns missing_scenarios, next_iterations and iterations_remaining; the readiness report aggregates remaining tasks and iterations.
7. Owner-controlled launch: readiness reporting is diagnostic only. evolution_enabled=false remains mandatory until all launch gates pass and the owner separately authorizes activation.

The initial scenario catalogs require G3 = 7, G5 = 8 and G7 = 9 unique scenario iterations. These are minimum coverage sets, not a claim that any scenario has already passed. G7 additionally requires owner verification. Every failed, malformed, duplicated, unsigned or non-independent record fails closed.


## GROUND iteration evidence integrity (3.1.28)

G3/G5/G7 iteration manifests are accepted only when their Ed25519 signatures verify against the pinned `AETHER_ITERATION_TRUSTED_PUBLIC_KEY`. The signed payload binds the gate, scenario, iteration/run IDs, source SHA, evidence IDs/digest, time model and Critic result. Duplicate scenarios, reused evidence IDs, missing trust anchors and altered payloads fail closed. The matching private key is an Actions secret and is never stored in the repository. This verifier does not create scenario evidence or close any gate by itself; registered scenario runs and independent Critic results remain required.


## Package 1 delivery checkpoint — 2026-12-10

- Mainline SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`: Structure `48511531235`, Capabilities `48511531300`, Supply chain `48511531470`, Pages `48511531273` and private Worker deploy `48511531099` all succeeded. Worker deploy completed the deployment/configuration job successfully.
- The private chat UI now polls sequentially every 10 seconds, reconciles messages by stable ID/signature, preserves reading position, and does not redraw the full message list on every poll. This checkpoint is deployed.
- Package 1 remains open: exact-final-SHA Aether CI/measurement/sleep and accelerated G3/G4 acceptance must be green; G4's latest measured run failed unchanged noise limits; G3/G5/G7 signed scenario evidence, G6 manual PWA acceptance, owner-provisioned Ed25519 key pair and owner OAuth chat round-trip remain explicit blockers.
- This status does not infer owner approval and does not change `evolution_enabled=false` or G5 shadow mode.


**Gemini transport reliability (3.1.47).** Aether's direct Gemini client tries the primary credential and six ordered project fallbacks, each with the configured model cascade. Duplicate secret values are skipped, failure diagnostics are sanitized, and the 14-request/12,000-token per-pulse budgets remain explicit. Global source evolution remains disabled.


## MCP 2026-07-28 stateless stdio core (3.1.59)

The stdio server supports the modern stateless request envelope alongside legacy initialize-based revisions. Modern requests identify the protocol revision in `params._meta`; `server/discover` returns supported versions and the implemented tools/prompts/resources capabilities. Modern successful responses carry `resultType: complete` and the server identity metadata key. Cacheable list/read operations advertise the conservative `ttlMs: 0`, `cacheScope: private` policy. Legacy revisions remain available without changing their response shape. This is deliberately not represented as complete 2026 MCP conformance: Streamable HTTP, MRTR, Tasks, subscriptions, pagination and extension negotiation remain unimplemented.
