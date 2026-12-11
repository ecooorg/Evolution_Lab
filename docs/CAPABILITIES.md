- Manual M–P reference-trial golden acceptance now covers Windows, Linux, classic Mac and Android crafted fixtures in the Nightly Full Verification workflow; this is deterministic L0/static regression coverage only, not a platform oracle or behavioral-equivalence claim.
- MCP 2026-07-28 stateless stdio core: `server/discover`, per-request protocol-version metadata, response server identity and conservative private/no-cache hints are implemented alongside legacy initialize-based revisions. Streamable HTTP, MRTR, Tasks, subscriptions, pagination and extension negotiation remain unsupported; see [MCP](MCP.md).
- Offline TRACE candidate ingestion normalizes documented Gemini response wrappers and unified diffs; malformed hunks, ambiguous/multi-file paths and unsafe patch forms fail closed. Detached-worktree application is checked before write and rolled back on failure. T2-03 requires unique registered evidence IDs. ELG-1…ELG-9 static manifests are validated for authorization, exact SHA, evidence freshness/integrity, independent Critic, rollback, ring, rate-limit, incident and emergency-off contracts. These are offline implementation capabilities only; exact-SHA Aether CI `48613480497` PASS on `f72f1a139d85d835338e88add10555ce1ad08477` (473 preflight tests); no launch authority.
- Gemini direct transport now supports a deterministic seven-key credential carousel (primary plus six project fallbacks), model fallback per key, sanitized diagnostics, and a 98-request / 84,000-token per-pulse budget (`runtime.max_api_calls_per_pulse` and `runtime.max_tokens_per_pulse` in `aether/config/settings.yaml`, raised sevenfold in 4.0; a full seven-key, two-model traversal needs 14 requests); owner pulse, sleep, smoke and isolated evolution workflows receive all seven secrets; the candidate sandbox is explicitly verified to receive none. Live provider health remains dependent on the configured Actions secrets.
- The authoritative package queue is root `NEXT.md`; package rules are in `AGENTS.md`. Full pre-4.20 text: `archive/docs/CAPABILITIES_arch.md`.
- Linux support: Linux a.out (OMAGIC/NMAGIC/ZMAGIC/QMAGIC) plus ELF32 and ELF64 binaries are inventoried by `analyze_legacy_linux` (PT_INTERP, DT_NEEDED, RPATH/RUNPATH, PIE/NX/RELRO hints).

## Package execution protocol — 3.1.58

- Package 4 implementation: untrusted prompt/resource JSON envelopes and bounded keys/depth/collections; deterministic O/P/Q parser and metadata property tests; exact authorization/scenario/source-SHA provenance; machine-readable provider/platform/hardening support inventory; compatibility record source/license/date/scope/confidence/staleness/contradiction validation. Exact-SHA CI and manual full `os: all` matrix verification are pending.
- The support inventory explicitly reports `unavailable`, `not_probed` and `extension_point` providers; non-current host platforms as `not_verified` (or …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether safety and readiness increment — 3.1.24

- T2-03 is integrated into the isolated candidate pipeline: canonical preregistered intent, exact prepared candidate SHA, immutable prediction-chain/metric checks, S3 PSI and independent Critic run before candidate sandbox validation. Safety Ledger transitions bind the patch digest and candidate SHA. Exact-SHA positive/negative acceptance is pending.
- T0-07 phase timings cover generation, baseline validation, candidate validation and exact-SHA remote checks. `--mode verification-cost` summarizes only observed complete cycles; no complete cycle is claimed while `evolution_enabled=false`.
- …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## TRACE T4 preparation — 3.1.22

- Read-only `/why <path>` / `--mode retrodict` inventories up to 64 matching Git commits in chronological order and feeds a change-size prior into the Bayesian bisect evaluator.
- Without registered benchmark observations, the result is explicitly `undetermined`; change-size-derived probe costs are labelled proxies, not measured runtime. The adapter does not run benchmarks, modify the worktree, block runtime or grant evolution authority. T4 remains not started; T4-02, measured-history integration and calibration remain open.


## Signed residual register (Audit 37 / audit-2.0.5) — why not now

These items are **explicit non-claims**. Green Capabilities **43426001819** does not prove them.

**Maintainer sign-off:** residual rows above are accepted for 2.0.7 so documentation matches code (audit-2.0.5). Deepening requires an explicit new task, not silent checkbox ticks.

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether GROUND implementation status — 2026-12-10 / product 3.1.25

- Structural graph: `indexer@3` emits E1-backed nodes and hyperedges, maps compiled test imports to source modules, discovers MCP tools from registry files and timestamps structural evidence; unchanged indexing is a no-op. Each verification iteration evaluates the real graph in shadow mode and reports invariant/confidence checks.
- Evidence and metrics: E0–E4 evidence engine, contradiction ledger, M-01…M-08 registry, host/code-fingerprint-scoped calibration, and a fail-closed controlled runner are implemented.
- Acceptance remains open: the registered scenario iterations and repeated …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether assessment remediation — 3.1.12 (merged PR #55; exact-SHA verified)

- Test isolation: session-scoped pytest setup redirects SQLite, graph, workspace and drive paths into temporary storage; teardown verifies checked-in memory/state hashes are unchanged; Aether CI repeats the protection with a git diff gate.
- Structural graph: indexer v3 maps compiled test imports back to source modules, discovers real MCP definitions in registry files, and records evidence-derived verification timestamps. Contract tests compare the live count with the 78-tool MCP documentation and require tested_by edges.
- Ledger: SQLite schema v11 deduplicates historical identical …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Historical product status snapshot (2.0.97)

Aether private chat is deployed and owner-verified end to end: GitHub OAuth sign-in, protected message exchange, assistant response, and conversation-history persistence after page reload. Live Gemini direct authentication and the configured model cascade passed Actions smoke run **47848371504**. Reverse Doctor reported healthy runtime, memory/orchestration and 26 registered analysis providers. Autonomous source evolution remains disabled. A networkless Docker candidate sandbox, explicit remote CI dispatch/wait and an idempotent rollback script are implemented and covered by tests; Aether CI …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether GROUND G0 — verified

G0 is **done** on commit `577c219edb22b38d487f15f60cb55ebf2b0a3c49`. The four required Linux workflows passed on that exact SHA: Aether CI **47971783788**, Capabilities **47971783810**, Structure **47971784010**, Supply chain **47971783822**.

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Product status 2.0.0

Patches **A–P** are complete; Patch **Q remains partial**. Reverse covers legacy Windows/Linux/Mac/Android analysis plus a **unified compatibility report envelope**, a bounded newer-generation inventory (PE mitigations, ELF/Mach-O markers, AAB/MSIX paths), and an advisory structured contradiction-analysis foundation.

These are **not** matrix defects; they remain out of claim until future maintainer-approved work:

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Status


### Verification baseline (1.5.20 green → P closed 1.5.22)

Green Capabilities run **43410508116** (commit `0235676`, 2026-11-13) on Linux/macOS/Windows × Node 22/24. Structure **43410586035**, Supply chain **43410611527**, Mutation **43410529473**.

**Delivered and matrix-verified:** authorization-gated `analyze_legacy_android`; binary AXML/ARSC summary/DEX class+method sample/signature schemes; diagnosis tables; MCP observation tools (device/UI/seeded monkey/compare/Frida plan/profiler detect/file/network); L0 preservation/migration; L0 reference trials; works/fails without serial/AVD.

**Explicit limitations (not defects):** no bundled system images; device oracle not supplied → preservation stays L0; continuous Frida profiles, MITM proxy/pcap, full ARSC config/value tables, full certificate chain validation, TEXTREL/bionic deep ABI analysis, and Play-services dependency graphs are not claimed.


Patch **M** closed at **1.2.0**, Patch **N** at **1.3.5**, Patch **O** at **1.4.0**, and Patch **P** remains in progress through **1.5.10** (2026-11-12); post-N debt increments through **1.3.10** close R-01, R-04, R-05, R-07, R-19 Windows, F-80, F-81, F-82 and F-84. Full matrix green on commit `78a47fd` (Capabilities 43172993614, Structure 43173076031, Mutation 43173019792, Golden 43173044415, Supply chain 43173096703). Residual limitations listed per row (L0 without oracle; Windows/macOS hard-isolation gaps; no full `SHT_GNU_verneed` walk, no `goblin`; F-08 / R-19 macOS closed in 1.3.11; O step 1 (`analyze_legacy_mac`) in 1.3.13 (`ps -p` / `pgrep -P`; true libproc not used)).

# Capability matrix

This file states what really works and what does not. Planned work is only in the last section and in [ROADMAP.md](ROADMAP.md). The first table covers the core areas; the sections below cover the capabilities added by later patches, newest area last.

| Area | Implemented (cumulative through 1.3.10; the patch that added a part is named in brackets) | Explicit limitations |
|---|---|---|
| ELF / PE / Mach-O / Java class | Header magic (Java `.class` is told apart from universal Mach-O), architecture/bitness, file size, hash evidence; **sections, symbols, imports/exports and load commands** where the format tables are present in the read window (Patch E) | No disassembly, decompilation, call graph, or malware verdict (provider engines in F) |
| Android APK/AAB | ZIP inventory: entries, `classes*.dex`, `lib/<abi>/*.so`, ABI list, AndroidManifest/resources.arsc presence, R8/ProGuard path indicators, sibling Gradle lock notes (Patch E) | Binary AXML decoded for manifest fields; no DEX class listing; no full Gradle resolution |
| Source | Bounded file inventory (5000 files, 2 MiB read per file), extension counts, approximate lines, **comment- and string-aware external imports** (JS/TS/Python/Go/Rust/Java), package manifest (Patch E) | Not a full language AST; no call graph, dead-code proof, or vulnerability scan |
| Dependencies | package.json direct deps plus **lockfile resolution** (package-lock, yarn.lock, Cargo.lock, go.sum, requirements.txt, poetry.lock) with transitive/lock-only nodes and duplicate-version notes (Patch E) | No CVE database, no registry outdated query, no size/replacement recommendations |
| Processes | Visible inventory (listing cap 500; single-process inspection searches the full inventory), PID/PPID, executable/arguments, uptime, threads, RSS/VMS, CPU time where exposed, disk I/O and open-FD count on Linux; visible child tree; start-time identity tokens; UID ownership checks on Linux/macOS | No memory maps or thread stacks; Linux selected-PID inspection uses a direct `/proc/<pid>` fast path; Windows uses a persistent PowerShell CIM helper for inventory, filtered single-PID inspection and process-tree snapshots; macOS uses `ps -p` single-PID inspection and `pgrep -P` for children (F-08 / R-19 macOS closed in 1.3.11; true libproc not used — zero runtime native deps); Windows ownership is not verified; Windows does not report CPU % (RSS only); macOS does not report thread counts (BSD `ps` has no such column); cross-platform metrics are not at parity |
| Profiling | Process-level time series (CPU/RSS/IO); **function hotspots via `get_hotspots` when perf/sample is present and CONTROLLED_EXECUTION is set** (Patch H); disk I/O via `get_process_io` on Linux | Network per-process metrics limited; hotspots never fabricated without a real profiler |
| Benchmark | Repeated command execution, wall-clock duration, median/mean/min/max, stdout/stderr hard-capped at 1 MiB (bytes) per stream with truncation flags, whole-process-tree kill on timeout | Per-run CPU time and peak RAM are SAMPLED (Linux `/proc`, macOS `ps`; lower bounds, direct child only) and Windows uses the persistent PowerShell `Get-Process` helper (verified green on the 1.3.10 full matrix; first-sample startup overhead remains; very short runs may have no sample; Windows samples RSS only, not CPU %); I/O metrics and hardware normalization are not implemented. Interleaved benchmark suites and local baseline artifacts are available. Also reported: binary size of the command, cold/warm label (first process of a call is `cold`; the OS file cache is not dropped). Statistics: P95, std-dev, MAD, outliers, 95% interval, warm-up runs, environment fingerprint; `compare_results` returns `improved`, `regressed`, `no_significant_change` or `insufficient_evidence` (Mann-Whitney plus bootstrap, at least 5 successful runs per side) |
| Validation | Exact expected exit code/stdout/stderr checks; truncated output never matches; a clean mismatch is `completed` with `passed: false` | Not semantic equivalence, test discovery, or proof of correctness |
| Evidence | Typed evidence records, source/time/confidence/limitations/hash, local ID-addressable JSON artifacts, atomic writes and streamed file hashing; research sessions with hash-chained entries, evidence created from analyzer results through `session_id`, and a separate hypothesis ledger with content-checked promotion | Optional HMAC-SHA256 session signing is implemented (patch I); Merkle root and public-key detached signatures are not implemented (ROADMAP debt register, R-14); no remote artifact store |
| Safety | `READ_ONLY` by default; `OBSERVE` samples only verified-owned processes; explicit `CONTROLLED_EXECUTION` scoped cgroup-v2 resource-limit API on delegated Linux hierarchies; ownership and identity checks before moving a process; Linux bwrap/unshare sandbox for executed targets when present (R-20 partial) | Windows/macOS hard process quotas and full network/filesystem isolation are not implemented; cgroup availability depends on delegation and permissions; bwrap/unshare only on Linux when the binary is present |
| MCP | stdio JSON-RPC initialize, ping, tools/list, tools/call; protocol revisions through 2025-11-25; tool titles, annotations and output schemas; request cancellation; benchmark suites and research-session tools; prompts and resources methods (`prompts/list`, `prompts/get`, `resources/list`, `resources/read`, patch L); optional Bearer-token HTTP `POST /rpc` (patch K) | No stateless 2026-07-28 protocol era, roots or OAuth; the HTTP transport is optional, localhost by default and not full MCP Streamable HTTP |
| MCP tool documentation | `docs/MCP.md` tool table generated from the `src/mcp-tools*.ts` registry; `npm run docs:mcp:check` gates drift | The human-written protocol and transport sections remain maintained separately |

## Status semantics

- `completed`: the implemented operation completed within its stated scope.
- `partial`: useful data was obtained, but coverage is incomplete or an error occurred.
- `unsupported`: reserved for a recognized operation that cannot be performed on this host/target.
- `failed`: reserved for a future normalized failure path; thrown CLI/MCP errors may currently surface directly.

Do not interpret `coverage.complete: true` as proof of correctness. It only describes the scope implemented by that operation.

## Process safety contract

Process sampling remains read-only. It captures an OS start-time identity token and stops if the token changes between samples, reducing PID-reuse contamination. Ownership can be verified against the current UID on Linux/macOS; Windows ownership is reported as unknown. `withProcessResourceLimits` is an opt-in library API: it requires `CONTROLLED_EXECUTION`, `confirm: true`, verified ownership, a stable identity token, and a delegated Linux cgroup v2 hierarchy. It moves the target into a temporary cgroup for the duration of the supplied callback, then attempts to restore it and remove the cgroup. It does not provide a general sandbox.

## Provider status

**Patches F–H:** Registered opt-in adapters (detect + real invoke when present; never fabricated): `ghidra`, `rizin`, `jadx`, `apktool`, `ghidra-similarity`, `frida`, `gdb`, `perf`, `ebpf`, `etw`, `instruments`, `valgrind`, `simpleperf`. Each probes PATH / install dirs, never fabricates results when absent, and returns a structured `Result`. Dynamic tracing (`trace_execution`) and debugger attach require `CONTROLLED_EXECUTION`. Hotspots (`get_hotspots`) report function-level data only from a real profiler.

## Validation and integrity (patch I)



(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Optimization loop (patch J, completed in 0.5.0-beta.2)



(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Runtime analyzers (patch K, 1.0.0-beta.1)

| Analyzer | Works | Limitation |
|---|---|---|
| JavaScript / Electron | Directory inventory, electron hints | No runtime execution |
| .NET | PE CLI directory detect | No IL decompile |
| WASM | Section inventory | No code validation |
| HTTP MCP | Token-gated POST /rpc | Optional; localhost default |

## Agent integration (1.0.0 / L)

| Capability | Status |
|---|---|
| MCP prompts (research_cycle, hypothesis_discipline, optimization_decision) | ✅ |
| MCP resources `reverse://…` | ✅ local store |
| `reverse setup` dry-run / confirm | ✅ |
| H-09 full evaluation harness | 🚧 later |

## Windows compatibility (patch M, closed at 1.2.0; increments through 1.3.10)

`analyze_legacy_windows` and `analyze_legacy_linux` refuse without a declared authorization (stored in the research session or passed explicitly). The same gate now protects calibration, execution-environment runs, works/fails matrices, behavior observation/capture/replay, preservation reports and migration advice. Their result records carry the declaration as provenance; it is an operator assertion, not legal verification. Static analyzers do not execute targets or upload samples. Open detector and end-to-end items remain in the [Patch M and N …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Hypotheses, similarity and authorization

The hypothesis ledger is implemented in research sessions: hypotheses are tagged `kind: hypothesis`, carry provenance/confidence/status, remain separate from measured and static evidence, and can be promoted only by same-session Validation or Benchmark evidence. The `SimilarityProvider` contract and the `ghidra-similarity` adapter exist (patch F) and no corpus is bundled; further similarity adapters and the ground-truth reference corpus remain planned for O–Q. The initial M authorization record is stored in the research session, gates `analyze_legacy_windows`, and is embedded in its result; it is an operator declaration, not legal verification. See [SECURITY.md](SECURITY.md).

## Remaining product plan (planned, patches O–Q)

The remaining work is one ordered sequence, not parallel capability tracks: M (Windows through 2010), N (old Linux) and **O (Classic Mac / early macOS, closed at 1.4.0)** are closed; **P** delivers legacy Android end-to-end; **Q** extends the workflow to newer generations and unifies compatibility intelligence. Each patch includes the relevant Target Profile, sourced diagnosis, execution, behavior capture/replay, validation and migration reporting. Residual M/N limitations (no function-level equivalence lab, no full environment lifecycle snapshot/restore/trace, unconfigured BSim corpus, small calibration corpora, L0 without oracle) are recorded per row above and in the debt register. See [ROADMAP.md](ROADMAP.md).


## Legacy Linux (Patch N)

| Capability | Status | Notes |
|---|---|---|
| `analyzeLegacyLinux` a.out + ELF32/64 inventory | ✅ | PT_INTERP, DT_NEEDED, RPATH/RUNPATH, PIE/NX/RELRO hints |
| Linux fields on shared Target Profile | ✅ | libcGeneration, compilerAbiGeneration, dynamicInterpreter, threadModel (stub) |
| libc5 / glibc / libstdc++ markers | ✅ | Static string/soname heuristics; not calibrated |
| Linux calibration fixtures + precision/recall harness | ✅ | Crafted a.out/ELF only; operator corpora via hash manifest |
| Sourced Linux libc/libstdc++ diagnosis tables | ✅ | Documentary rows; findings cite table ids |
| GNU symbol-version string hints (GLIBC/GLIBCXX/CXXABI) | ✅ | Bounded string scan; not full verneed graph |
| Package metadata: RPM/DEB/makeself/gzip markers | ✅ | Static head only; never runs scriptlets |
| Opt-in readelf/objdump detect-only providers | ✅ | Unavailable when missing; never simulated |
| qemu-user / chroot-rootfs / oss-shim execution environments | ✅ | Absent rootfs/binary → unavailable, never simulated |
| Desktop/audio sourced tables (X11, GTK1, Qt3, OSS) | ✅ | Documentary diagnosis rows |
| Linux reference trials (diagnose-and-advise + compare-versions) | ✅ | L0 without operator rootfs/oracle |
| Linux behavior capture/replay round-trip helper | ✅ | Shared sandbox pipeline; no rootfs claim |
| Verneed-oriented version summary (max GLIBC/GLIBCXX) | ✅ | String-residue scan; not full SHT_GNU_verneed |
| MCP `analyze_legacy_linux` | ✅ | Session authorization required |
| Opt-in lief detect-only provider | ✅ | Unavailable when missing; never simulated |
| Full SHT_GNU_verneed structure walk, goblin | 🚧 | Residual; string summary covers practical diagnosis |


## Cross-cutting M/N requirements (G-01…G-10, H-03…H-10)



(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## M/N cross-cutting governance and calibration (1.3.7)



(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Patch N carry-over debt closure (1.3.6)



(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Static quality gates and mutation baseline (R-05, R-04, R-01)

`npm run quality:static`, the format check and the own-line size gate (1.3.6) are joined in 1.3.10 by `npm run lint` (Biome, `src` and `tests/*.ts`, warnings are errors), `npm run dup:check` (`jscpd`, 0.83 % baseline, threshold 1.5 %) and `npm run unused:check` (`knip`). Lint and duplication run in the Capabilities workflow static gates step; `knip` runs right after the build (it follows the tests' imports of `dist`); all are in `npm run quality`. `tests/legacy-linux-property.test.ts` adds `fast-check` property tests (fixed seed) for the a.out, ELF and archive parsers and `summarizeVerneed`. …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Classic Mac / early macOS (Patch O, closed at 1.4.0; surface grown through 1.4.2)



(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Patch O closed (1.4.0)

Classic Mac / early macOS static analysis and limited execution adapters are **delivered**. Residual 🚧 items are explicit limitations.

| Capability | Status |
|---|---|
| `analyze_legacy_mac` + authorization | ✅ |
| Mach-O / fat / PEF / AppleDouble / MacBinary / BinHex / HFS | ✅ |
| HFS catalog B-tree (bounded leaf walk) | ✅ |
| PEF imports + fragment graph (best-effort) | ✅ |
| Toolbox A-line traps (named subset) | ✅ |
| Diagnosis tables | ✅ |
| Emulator detect-only + works/fails API | ✅ (unsupported without ROM) |
| Reference trials (2, L0) | ✅ |
| Capture/replay host deterministic | ✅ |
| Emulator input injection / screenshots | 🚧 residual |
| Full PEF export/import symbol tables | 🚧 residual |
| Real ROM boot matrix | 🚧 residual (operator media) |


## Legacy Android (Patch P steps 0–1 and 6, 1.5.0–1.5.7)

Additional delivered surface: build/Play-services path markers; Frida call-frequency script plan; proxy/pcap operator plan (not MITM).

**Accepted residual limitations at P exit:** full ARSC configuration/value tables; full X.509 chain validation; continuous in-process Frida attach; transparent proxy and pcap; multi-API device oracle for L1+ preservation; TEXTREL/bionic deep ELF; resolved Maven/Play-services graphs. These are documented non-claims, not matrix failures.

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether subsystem (internal, optional)

**Implemented and CI-verified:** Python 3.12 package; CoreMemory append/replace and guarded structured memory actions; SQLite archival memory and API budget; top-three salience competition; homeostasis; truth-valued hypergraph and spreading activation; path protection; read-only Reverse adapter; owner-authorized GitHub Issues commands; Gemini-backed free-text replies, guarded structured memory actions, optional sleep reflection and Critic-scored ConsciousHypothesis proposals; memory consolidation; workflow and tests. Aether CI run 47798522386 passed including the existing Reverse npm test.

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## GROUND G2-03 — structural indexer (2.0.98)

Done. Exact-SHA commit `04aaedb607775065cfac96cbd656fef1d8355758` passed Aether CI 48040207907, Capabilities 48040207798, Structure 48040207826 and Supply chain 48040207871. The explicit indexer recursively inventories TypeScript modules and test files, records content hashes and exported names, resolves static relative imports (including `index.ts`), and builds test relationships. Node identities include repository-relative paths, avoiding duplicate-basename collisions. Symlinks and generated/dependency directories are skipped. MCP/CLI registry extraction is deterministic. E1 evidence …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether GROUND G3/G4 foundations — 2.0.101

Implemented in shadow-only mode; exact-SHA acceptance pending. G3 adds deterministic E0–E4 confidence scoring, (`method,input_hash`) deduplication, freshness/coverage decay, the E0 ≤0.30 ceiling, evidence persistence, stale-node queueing, contradiction recording and owner-authorized resolution, coherence scoring, shadow graph evaluation, graph invariant checks and default exclusion of hypothesis edges from spreading activation.

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## G5-10 intrinsic motivation signals — 3.1.3 (verification pending)

A typed MotivationSignal contract accepts only measured/derived signals backed by E1–E4 evidence references. Stale, noisy, future-dated, malformed, hypothesis-only and E0-only inputs fail closed. A provisional deterministic motivation@1 score accounts for knowledge gap, information gain, prediction error, novelty, goal relevance, actionability, evidence quality, resource cost and risk. Ranking is deterministic and shadow-only; it does not change the live pulse attention winner selection, execute research or authorize source mutation. allowlist_mastery is represented separately from …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## GROUND G2/G3/G4 delivery — product 3.1.8 (verification pending)

`aether --mode index` refreshes the structural graph and `--full` includes its full snapshot. `/graph` reports bounded node/edge details including confidence, origin, status and evidence IDs. `/ledger resolve <id> <reason>` requires authenticated owner authorization. Evidence tests cover E0–E4 weights, freshness/age decay, deduplication, E0 cap, stale propagation, graph invariants and contradiction resolution. E3 requires the registry's full `min_runs` count on a single host/repository/code fingerprint. SQLite schema v2 supports 90-day daily compaction; observations linked to evidence are retained with their digest and summary, and compaction reports the 8 MiB size guard. Exact-SHA verification pending.


## 3.1.5 command routing correction (verification pending)

Explicit owner slash commands now route before the default status mode, preserving the authorization gate for manual contradiction resolution. The 3.1.4 Aether test run identified two command-dispatch regressions; the fix is covered by the existing CLI authorization tests and is pending exact-SHA CI.


## G5-11 pre-registered prediction foundation — 3.1.6 (verification pending)

The planner records an M-05 duration forecast before measurement execution. Noise sigma is derived from MAD only when at least seven samples share host, repository SHA and code fingerprint; otherwise the metric registry noise floor applies. After the measurement, the prediction record stores a normalized, noise-aware Prediction Error and evidence IDs. Novelty decays geometrically for repeated target/metric pairs with a 0.05 floor. This remains shadow bookkeeping; it is not evidence, a reward, or action authority.


## G5-12 hierarchical goals — 3.1.7 (verification pending)

Persistent `goal_records` support Owner, System, Development and Research goals. Owner/System creation requires owner authorization; Development requires an Owner/System parent; Research requires a higher-level parent and is proposal-only. Owner approval can accept a proposal but never sets `execution_authorized`. Each record requires rationale, expected value, uncertainty, budget, safe method and stop condition. Ranking is deterministic and hierarchy-first.


## G6-09 structured Reflexion and exact-SHA gate — 3.1.8 (verification pending)

`reflexion@1` stores prediction, observed result, cause hypothesis and uncertainty, lesson, applicability, E1+ evidence IDs, outcome and expiry. Critic uses only active, unexpired lessons matching the exact component/metric, with evidence and uncertainty ≤0.5; open graph contradictions hard-block approval. Remote acceptance now creates a temporary immutable branch at the tested SHA, dispatches required workflows against that ref, then deletes it, avoiding races with nightly state commits.


## G4 M-01 noise-aware sampling — product 3.1.9 (verification pending)

M-01 calibration now requires 21 real observations; the same-code negative control uses two disjoint 14-observation arms. The accelerated runner computes its controlled repetitions from the metric registry. The CV ceiling remains 10%; noisy measurements continue to block acceptance. Exact-SHA Aether CI, Capabilities, Structure, Supply chain and accelerated G3/G4 verification pending.


## G4 M-01 calibration fixture — product 3.1.10 (verification pending)

Corrected the calibration-window test fixture to contain 28 chronological samples (7 noisy historical + 21 stable current) and assert the current 21-sample window. This is test-only; runtime behavior and the 10% CV ceiling are unchanged. Exact-SHA verification pending.


## TRACE T1 cycle readiness — 3.1.14 (verification pending)

- Implemented a deterministic shadow evaluator for seven unique completed run IDs, requiring zero provenance violations and nominal agreement with GROUND. Repeated IDs do not count twice; conflicting duplicates and malformed evidence fail closed.
- The gate separates development readiness from scenario-iteration evidence, which remains operational monitoring. It never enables active mode, blocks runtime or grants evolution authority.
- Exact-SHA Aether CI, Capabilities, Structure and Supply chain checks are pending.


## Product 3.1.15 — G5/G6/G7 and TRACE T1/T2 foundations (verification pending)

- G5 novelty scoring accepts only bounded sequence inputs, caps text at 4 KiB and evaluates the latest 1000 measured anomaly records.
- G6 private Owner Console reports provenance classes, PSI/undetermined claims and A3 coverage diagnostics; Pages deployment passed. Installed-PWA owner acceptance is PASS; automated coverage/trust scenarios remain open.
- G7 nightly telemetry aggregates up to 100 valid storage snapshots and reports SQLite/graph byte deltas without exporting stored content. iteration-based retention/size soak remains open.
- TRACE T1-11 requires seven unique completed runs, …

(Condensed in 4.20; full section: `archive/docs/CAPABILITIES_arch.md`.)

## Aether iteration-readiness migration — 3.1.25

- G3/G5/G7 readiness is evaluated from unique scenario-iteration manifests with exact source SHA, evidence digest, independent Critic and integrity proof.
- G3 requires 7 scenarios; G5 requires 8 including runtime-safety guard; G7 requires 9 including both logical-time and real-infrastructure scenarios.
- LogicalClock supports deterministic virtual-time scenarios; real persistence/recovery scenarios remain explicitly real-time evidence.
- Launch readiness reports pending tasks, remaining iterations and next scenario IDs. No gate is passed by the migration alone.
- `evolution_enabled=false` and separate owner authorization remain unchanged.
