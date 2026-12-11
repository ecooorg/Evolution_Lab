- Manual M–P reference-trial golden acceptance now covers Windows, Linux, classic Mac and Android crafted fixtures in the Nightly Full Verification workflow; this is deterministic L0/static regression coverage only, not a platform oracle or behavioral-equivalence claim.
- MCP 2026-07-28 stateless stdio core: `server/discover`, per-request protocol-version metadata, response server identity and conservative private/no-cache hints are implemented alongside legacy initialize-based revisions. Streamable HTTP, MRTR, Tasks, subscriptions, pagination and extension negotiation remain unsupported; see [MCP](MCP.md).
- Offline TRACE candidate ingestion normalizes documented Gemini response wrappers and unified diffs; malformed hunks, ambiguous/multi-file paths and unsafe patch forms fail closed. Detached-worktree application is checked before write and rolled back on failure. T2-03 requires unique registered evidence IDs. ELG-1…ELG-9 static manifests are validated for authorization, exact SHA, evidence freshness/integrity, independent Critic, rollback, ring, rate-limit, incident and emergency-off contracts. These are offline implementation capabilities only; exact-SHA Aether CI `48613480497` PASS on `f72f1a139d85d835338e88add10555ce1ad08477` (473 preflight tests); no launch authority.
- Gemini direct transport now supports a deterministic seven-key credential carousel (primary plus six project fallbacks), model fallback per key, sanitized diagnostics, and a 98-request / 84,000-token per-pulse budget (`runtime.max_api_calls_per_pulse` and `runtime.max_tokens_per_pulse` in `aether/config/settings.yaml`, raised sevenfold in 4.0; a full seven-key, two-model traversal needs 14 requests); owner pulse, sleep, smoke and isolated evolution workflows receive all seven secrets; the candidate sandbox is explicitly verified to receive none. Live provider health remains dependent on the configured Actions secrets.
## Package execution protocol — 3.1.58
- Package 4 implementation: untrusted prompt/resource JSON envelopes and bounded keys/depth/collections; deterministic O/P/Q parser and metadata property tests; exact authorization/scenario/source-SHA provenance; machine-readable provider/platform/hardening support inventory; compatibility record source/license/date/scope/confidence/staleness/contradiction validation. Exact-SHA CI and manual full `os: all` matrix verification are pending.
- The support inventory explicitly reports `unavailable`, `not_probed` and `extension_point` providers; non-current host platforms as `not_verified` (or `unsupported` for an unrecognized host); and hardening as static indicator, presence-only or not implemented. It does not imply runtime enforcement or compatibility.

- The authoritative five-package queue is root `NEXT.md`; package execution and exact-SHA closure rules are in `AGENTS.md`.
- Accepted code SHA `53d00bc2390b3817f4ae461289bbc090ce0c7f8d`: Aether CI 48489069242, Capabilities 48489069177, full platform matrix 48489263340, Structure 48489069220, Supply chain 48489069144, Aether measurement 48489069305, accelerated G3/G4 48489069225 and exact Aether Sleep dispatch 48489687358 all passed. G4 remains provisionally accepted pending long-term baselines and registered iteration evidence.
- No green check from a different SHA closes the active package; Aether Sleep push run 48483579831 was cancelled and is not evidence.
- Later accelerated rerun `48490179256` on SHA `585d24ae2a1a122ae373b102f65c2dd23bbbc093` failed G4 because of noisy M-04/M-05/M-06; it was superseded by pinned-runner G3/G4 run `48518198484` on SHA `6a0ba6bac0731b7eb499422dea9ffa7589bf6bff`, which passed G3 7/7, all eight G4 calibrations and the same-code control with `max_cv=0.10` unchanged.
- Ed25519 iteration-manifest verification requires the pinned `AETHER_ITERATION_TRUSTED_PUBLIC_KEY`; missing or invalid signatures fail closed. Owner reports the key pair is configured; signed scenario evidence and exact-SHA CI remain pending.
- The private Owner Console now boots public static assets/runtime config before session auth, has no GitHub Issues fallback, and requires explicit same-origin cookie mutations. Worker deployment `48511531099` and Pages deployment `48511531273` succeeded on SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`; the owner separately confirmed OAuth and private send/reply acceptance as PASS.
- Exact-SHA Package 1 checks on `6a0ba6bac0731b7eb499422dea9ffa7589bf6bff`: Aether CI `48518198504` (391 tests), Structure `48518198416`, Capabilities default job `48518198328`, Supply chain `48518198509` and accelerated G3/G4 `48518198484` passed. Full Capabilities matrix and Aether Sleep dispatch remain for the final acceptance commit.
- G5 remains shadow and `evolution_enabled=false`.
- Package 1 also includes P1.3 G7 real recovery evidence, P1.4 owner-confirmed PWA acceptance (PASS), P1.5 documentation parity, P1.6 signed scenario evidence (owner reports Ed25519 keys configured) and P1.7 private chat delivery. Regression foundations are present; signed scenario evidence and owner actions remain open.

## Aether safety and readiness increment — 3.1.24

- T2-03 is integrated into the isolated candidate pipeline: canonical preregistered intent, exact prepared candidate SHA, immutable prediction-chain/metric checks, S3 PSI and independent Critic run before candidate sandbox validation. Safety Ledger transitions bind the patch digest and candidate SHA. Exact-SHA positive/negative acceptance is pending.
- T0-07 phase timings cover generation, baseline validation, candidate validation and exact-SHA remote checks. `--mode verification-cost` summarizes only observed complete cycles; no complete cycle is claimed while `evolution_enabled=false`.
- `--mode launch-gates` aggregates available GROUND/TRACE evidence and reports manual/owner/iteration gates as pending. It is read-only and never grants launch authority.
- `compatibility-knowledge` aggregates built-in Windows/Linux/Mac/Android sourced tables. Structured contradictions use explicit claim/scope/value metadata only.
- Evidence Integrity adds domain-separated Merkle roots and Ed25519 sign/verify APIs alongside HMAC. Independent Critic rechecks candidates without trusting the primary Critic score.
- The PWA Evolution Readiness dashboard displays public Actions, roadmap and the `evolution_enabled` invariant; it does not read private SQLite state or secrets.

## TRACE T4 preparation — 3.1.22

- Read-only `/why <path>` / `--mode retrodict` inventories up to 64 matching Git commits in chronological order and feeds a change-size prior into the Bayesian bisect evaluator.
- Without registered benchmark observations, the result is explicitly `undetermined`; change-size-derived probe costs are labelled proxies, not measured runtime. The adapter does not run benchmarks, modify the worktree, block runtime or grant evolution authority. T4 remains not started; T4-02, measured-history integration and calibration remain open.


## Signed residual register (Audit 37 / audit-2.0.5) — why not now

These items are **explicit non-claims**. Green Capabilities **43426001819** does not prove them.

| ID | Item | Why it cannot move now without new scope |
|---|---|---|
| N-03 / R-14 | `reverse export` / `verify` CLI, trusted-key lifecycle and external key anchoring | Domain-separated Merkle root and Ed25519 sign/verify APIs are implemented with tamper tests; CLI export/verify, trust-store UX, key rotation/revocation and exact-SHA acceptance remain open. |
| N-04 / R-08,R-18,H-09 | Full live-agent harness + single-file binary | Large packaging and eval-corpus work; lite `evaluateAgentPrompts` only. |
| N-02 | Full MCP parity (Windows/Linux/Mac preservation/capture tools) | Library exports exist for many helpers; duplicating every Android-style MCP tool is product scope, not a bugfix. |
| Q full checklist | KB contradiction engine, env registry, unified L0–L3 report, stability policy | Four-family sourced-table aggregator and explicit structured-claim contradiction analysis are implemented; Environment Registry and conservative unified L0–L3 report exist. Exact-SHA verification of this increment is pending. Full fact coverage, stability policy, persistent environment lifecycle, image-content provenance and family-complete oracle trials remain open. Q is **partial**. |
| Matrix limitations | No disassembler, no CVE DB, Windows CPU%, Validation limits, Merkle/signatures, macOS hard limits, optional providers | OS/API or missing corpus; documented as 🚧 in the matrix, not ❌. |
| D-04 residual | bwrap runtime effectiveness | Binary presence is detected; full user-namespace self-test for bwrap is best-effort and host-dependent. |

**Maintainer sign-off:** residual rows above are accepted for 2.0.7 so documentation matches code (audit-2.0.5). Deepening requires an explicit new task, not silent checkbox ticks.


# Capabilities

## Aether GROUND implementation status — 2026-12-10 / product 3.1.25

- Structural graph: `indexer@3` emits E1-backed nodes and hyperedges, maps compiled test imports to source modules, discovers MCP tools from registry files and timestamps structural evidence; unchanged indexing is a no-op. Each verification iteration evaluates the real graph in shadow mode and reports invariant/confidence checks.
- Evidence and metrics: E0–E4 evidence engine, contradiction ledger, M-01…M-08 registry, host/code-fingerprint-scoped calibration, and a fail-closed controlled runner are implemented.
- Acceptance remains open: the registered scenario iterations and repeated per-metric baselines are accumulating; the first quality-gate result is `insufficient_data`; the real 20+20 seeded positive control detected a +32.3% M-03 regression (run 48088689459); false-positive-rate validation and repeated baselines remain pending. No claim of G3/G4 phase closure is made.
- G5-06/07: independent replay-based determinism, unique pulse run IDs, selection/drive deltas, ≤5 s overhead, seven distinct shadow scenario iterations with independent Critic and signed evidence are instrumented. The state journal currently has no verified owner-comment permalink, so authorization is false and mode remains `shadow`; the workflow requires both the verifiable owner approval and the full iteration gate before any transition. Safety remains unchanged: `evolution_enabled=false`; autonomous source evolution disabled.
- G6-05 Owner Console foundation: private chat renders a structured coverage/trust envelope with separate measured/derived/hypothesis counts, stale counts, open contradictions and up to five blind modules. UI parser checks passed on exact SHA 71ff5f59a09efd442a1ebac40be1880439161627 (Capabilities 48199293188, Structure 48199293282, Supply chain 48199293403); the private `/coverage` response contract is now connected; installed-PWA owner acceptance is PASS; automated coverage/trust scenarios remain open.
- G7-03 storage-growth foundation: read-only SQLite/WAL/SHM and graph size/count snapshot, bounded graph parsing, aggregate-only privacy contract. Exact-SHA checks passed on c2a1f7a104da5075fd85a472f367ba4ecc033973: Aether CI 48198813281, Capabilities 48198813183, Structure 48198813421, Supply chain 48198813356. Nightly snapshot collection/persistence is wired after telemetry compaction and SQLite checkpoint; the retention/recovery scenario iterations and storage-growth acceptance remain open.



## Aether assessment remediation — 3.1.12 (merged PR #55; exact-SHA verified)

- Test isolation: session-scoped pytest setup redirects SQLite, graph, workspace and drive paths into temporary storage; teardown verifies checked-in memory/state hashes are unchanged; Aether CI repeats the protection with a git diff gate.
- Structural graph: indexer v3 maps compiled test imports back to source modules, discovers real MCP definitions in registry files, and records evidence-derived verification timestamps. Contract tests compare the live count with the 78-tool MCP documentation and require tested_by edges.
- Ledger: SQLite schema v11 deduplicates historical identical reflections using SHA-256 content hashes and enforces uniqueness for future writes. Telemetry is stored in its dedicated table by the existing v8 migration; daily compaction remains idempotent.
- Workflow boundary: push-triggered sleep/measurement runs remain checks without persistent state writes; static tests protect that contract. The six-hour digest no longer queries the private ecooorg/Evolution_Lab repository.
- TRACE: T0-02…T0-05 decisions and the bounded 200-history runner-cost measurement are recorded (T0-05 complete); T0-07 verification-cycle cost, T0-08/09 and full T0 acceptance remain open. Preparatory T4-01 toy-world generation and exact posterior enumeration are implemented and exact-SHA verified by Aether CI 48371910949 on `2e8a576e593ebb83ae3935eaf9c7b52e0965ac15`; T4-03 Bayesian-bisect shadow evaluator is also implemented and exact-SHA verified by Aether CI 48373259249 on `aa16df2f006c4f745a5d0359aee94ed988e53f08`; T4 as a phase remains not started. Reverse's structured contradiction analyzer and regression tests also passed Aether CI 48375770642 and Capabilities 48375770422 on code SHA `092e37706768454603fedd1609ba0d404baabcc4`. Historical exact-SHA acceptance for the earlier stabilization increment passed on PR #55; do not treat it as verification of the current documentation HEAD.
- Safety: `evolution_enabled=false`; no allowlist, protected-path, Critic-threshold or autonomy-level changes.




## Historical product status snapshot (2.0.97)

Aether private chat is deployed and owner-verified end to end: GitHub OAuth sign-in, protected message exchange, assistant response, and conversation-history persistence after page reload. Live Gemini direct authentication and the configured model cascade passed Actions smoke run **47848371504**. Reverse Doctor reported healthy runtime, memory/orchestration and 26 registered analysis providers. Autonomous source evolution remains disabled. A networkless Docker candidate sandbox, explicit remote CI dispatch/wait and an idempotent rollback script are implemented and covered by tests; Aether CI 47871161040 passed the Docker sandbox smoke test and 60 Aether/Reverse tests; the real workflow-token child probe 47871433766 passed. The four-workflow exact-SHA acceptance passed on commit `8cb0bb7ee192d02dfb825f7a5d6a626ac5efd3d9` (Aether CI 47872128813, Capabilities 47872135169, Structure 47872141040, Supply chain 47872146525). The manual GitHub rollback workflow's non-evolution refusal path passed under wrapper run 47874202217; the child workflow rejected the SHA and main remained unchanged. A real GitHub workflow-run revert after a deliberately failing evolution check passed in the isolated `reverse-evolution-test` repository (rollback run 48019109786; revert commit `4ddffbfdcd02a15bb35c47ab84893c7c51d5c8c8`). A live model-generated evolution trial remains pending and production autonomous evolution is not claimed.

## Aether GROUND G0 — verified

G0 is **done** on commit `577c219edb22b38d487f15f60cb55ebf2b0a3c49`. The four required Linux workflows passed on that exact SHA: Aether CI **47971783788**, Capabilities **47971783810**, Structure **47971784010**, Supply chain **47971783822**.

- **Docker controlled execution:** the real benchmark and golden validation both passed in the network-disabled Docker sandbox. Benchmark: 10/10 successful repetitions. Validation: exit code 0, exact stdout `GROUND_SANDBOX_OK\n`, empty stderr.
- **Isolation probes:** the candidate sandbox accepted writes only in its bounded workspace, rejected writes to the read-only input mount, denied network access and did not expose host credentials. The image is credential-free. This is Linux container evidence; containers share the host kernel and this does not establish equivalent hard isolation on macOS/Windows.
- **Nested tooling:** the temporary nested source/test fixture passed the repository TypeScript, Biome, Knip, size, format and structure gates; no nested product source was added. The real checkout remains backward compatible with the flat layout.
- **Runner-noise sample:** two Actions runs each completed 10/10 fixed-corpus repetitions. CVs were 8.55 % and 3.02 %; pooled CV was 6.46 %. Both runs set the host high-load flag, so these are provisional observations, not production baselines. G4 must calibrate noise by metric.
- **Not delivered by G0:** the measurement ledger, structural evidence graph, calibrated metric registry, live codelets/drives and Critic v2. These remain G1–G7 work. `grounding.enabled: true` is restricted to `mode: shadow`; `evolution_enabled: false`; no model candidate was generated.

**GROUND G1 progress (2.1.0).** G1-01…G1-12 are complete: versioned SQLite ledger, strict Observation/Evidence/Profile contracts, fixed profiles, bounded read-only measurement bridge, CLI measure/ledger, deterministic nested corpus, untrusted-output boundary, owner `/ledger`, shadow-only settings and nightly post-persistence ledger acceptance. Three completed observations for exact SHA `09e255fae8a04c086ae043522eba4dc962d81ab4` were verified with runner class `gh-linux-x64-ubuntu26-20261129.15.1`. T2-07 rollback parity was pulled forward and a real remote workflow-run rollback passed in the isolated test repository (run 48019109786). G2-01 graph-v2 Pydantic contracts are implemented and accepted on exact SHA `b05af8d8a954c626eb9905cee63b78e87697edb2`: Aether CI 48034577954, Capabilities 48034577921, Structure 48034577946, Supply chain 48034577890 all passed. Node types, relation vocabulary, provenance, status, evidence IDs and content hashes are bounded; legacy v1 nodes and hyperedges remain valid. G2-02 is accepted on exact SHA `61a2de5fc85f21da8daa1ecc4a2ec4043a3fb086`: Aether CI 48036479335, Capabilities 48036479324, Structure 48036479082, Supply chain 48036479305 all passed. It upgrades v1 to v2 in memory, persists v2 on first write, preserves legacy `concept`/`focuses_on`/`prefers` data, uses deterministic edge IDs and atomic replace, and enforces a 2 MiB cap. Structural indexing and E1 evidence generation are not claimed; G2-03…G2-09 and G3–G7 remain planned. Controlled execution and autonomous evolution remain disabled.

**Q is partial (Audit 36 / audit-2.0.5).** Delivered: unified report envelope, knowledge query, newer-gen inventory, MCP+CLI entrypoints and an advisory analyzer for explicitly structured same-scope exclusive claims. Delivered in 3.1.23: privacy-preserving read-only Environment Registry snapshot and a unified L0–L3 preservation aggregator that caps the result at the weakest of Windows/Linux/Mac/Android. Not delivered: full multi-family KB contradiction coverage (only four initial built-in facts have structured claim keys), persistent environment lifecycle and image-content provenance, Merkle/Ed25519 export-verify, full live-agent harness, single-file binary, full modern-OS oracles. Green matrix: Capabilities **43426001819**.

## Product status 2.0.0

Patches **A–P** are complete; Patch **Q remains partial**. Reverse covers legacy Windows/Linux/Mac/Android analysis plus a **unified compatibility report envelope**, a bounded newer-generation inventory (PE mitigations, ELF/Mach-O markers, AAB/MSIX paths), and an advisory structured contradiction-analysis foundation.

### Signed-off residual limitations (Q exit / debt register)

These are **not** matrix defects; they remain out of claim until future maintainer-approved work:

- Stateless MCP protocol era (F-06): not implemented; stateful eras through 2025-11-25 only.
- R-14 Merkle roots, Ed25519 detached signatures, `reverse export` / `reverse verify` as public-key tools.
- R-08 / R-18 / H-09 full live-agent evaluation corpus harness and optional single-file binary.
- Optional providers not wired: `goblin`, `syft`, `osv-scanner`, `cargo-auditable` (detect-only extension points may exist elsewhere).
- Full modern OS execution oracles (Windows 10/11 images, current Linux/macOS/Android device farms).
- Full profile format ingestion suite (perf/pprof/Speedscope/ETW/network I/O) beyond existing Android detect-only and host profilers.
- Full CFG/decompilation/BSim without an operator corpus (provider-backed only).
- Deep Play-services/Maven graphs, full ARSC values, full cert chains, continuous Frida attach, MITM/pcap (P residuals).

Green multi-OS baseline from P: Capabilities **43410508116**.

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

| Capability | Works when | Limitation |
|---|---|---|
| Exact stdout/stderr/exit validation | Always (caller-supplied expected) | Not semantic equivalence |
| Normalization | `normalize.whitespace` / `timestamps` / `sortLines` | Optional; off by default |
| Fixture directory runner | `run_validation_fixtures` / CLI `fixtures` | JSON cases only; no jest/pytest discovery |
| Evidence hash-chain verify | Research sessions | Detects edits to stored chain; optional HMAC verification now requires the signed terminal hash to equal the recomputed chain head and refuses signing invalid chains |
| Optional HMAC signature | `REVERSE_EVIDENCE_KEY` set | Not public-key / Merkle |
| Change report | `generate_change_report` | Aggregates caller evidence; does not invent metrics |

## Optimization loop (patch J, completed in 0.5.0-beta.2)

| Capability | Works when | Limitation |
|---|---|---|
| Isolated change workspace | CONTROLLED_EXECUTION + confirm; directory copy, or git worktree (0.5.0-beta.2) | Original is never written |
| Apply source/config/dep/runtime changes | Active workspace | Closed binary code patch not supported |
| Rollback / accept | confirm | Accept never auto-writes original |
| Decision rules | Caller supplies verdict + validation | Does not re-run benchmarks |
| APK rebuild pipeline | apktool present + confirm | Signing needs REVERSE_APK_KEYSTORE; the pipeline does not install by itself |
| ADB install / pm clear / emulator snapshot (`adb_install`, `adb_pm_clear`, `adb_emu_snapshot_load`) | ✅ when adb is present; confirm + CONTROLLED_EXECUTION; test device only | Not run automatically by the APK pipeline |
| Reference-shape E2E trials | ✅ fixture-based (small source app, dependency-bearing source app, closed binary) | External licensed reference applications are optional operator data, not bundled |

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

| Capability | Since | Status | Limitation |
|---|---|---|---|
| DOS MZ / Windows NE / LE / LX / PE header recognition | beta.1 | ✅ | Static recognition only; does not prove executability or identify every extender/loader |
| Machine, PE bitness and subsystem extraction | beta.1 | ✅ | Limited to fields present in the bounded header window; unusual/short headers may be partial |
| Selected Borland/Delphi, VB6, MFC, Visual C++, DirectX and Glide string markers | beta.1 | ✅ | Bounded string scan (8 MiB); indicators, not proof of runtime use; no reference-corpus precision/recall calibration |
| PE imported libraries and named functions | beta.2 | ✅ | Bounded PE import-table parsing; delay imports, bound imports and malformed/out-of-window tables may be absent |
| Static framework signatures: Delphi form/RTTI-style, VB6 metadata, MFC class/message-map; VB6/MFC runtime imports | beta.2 | ✅ | Static indicators with explicit confidence; not calibrated classifications; not proof of runtime use |
| Compatibility candidates from legacy headers, PE runtime and graphics imports | beta.1, beta.2 | ✅ | Findings cite sourced table entry ids (G-01); execution confirmation still required where marked |
| Sourced Windows runtime/API tables (VB6, MFC, DirectX, Glide, Win16, LE/LX, DEP/ASLR) | step 4 | ✅ | Documentary tables only; host runtime presence is not probed; missing rows never invent availability |
| PE hardening flags (ASLR, DEP, CFG, SEH) from DllCharacteristics | step 3 | ✅ | Link-time flags only; host policy not evaluated |
| Delay-load import libraries | step 3 | ✅ | Bound imports and out-of-window tables still limited |
| Packer/protector heuristics (stubs + high-entropy sections) | step 3 | ✅ | Not a substitute for diec/yara-x/capa |
| Opt-in detect-only providers `diec`, `yara-x`, `capa` | step 3 | 🚧 | Registered; report `unsupported` when absent — never simulated |
| Sandbox for executed targets (R-20): scratch dir, timeout, process-group kill; bwrap/unshare on Linux when present | step 5 | ✅ | No network by default only when bwrap/unshare available; Windows/macOS hard isolation not wired; requires CONTROLLED_EXECUTION + confirm |
| ExecutionEnvironment contract + Wine / DOSBox / QEMU adapters | step 5 | ✅ | Detect-only when binary absent; never simulated; works/fails matrix from real runs |
| Behavior capture and replay (scenario, normalize, compare) | step 6 | ✅ | Requires CONTROLLED_EXECUTION; duration not compared; nondeterminism must be listed in volatileFields |
| Preservation report L0–L3 + migration advisor with evidenced options | step 7 | ✅ | Without oracle level is L0 and cannot be raised; options always cite evidence |
| Reference trials: diagnose-and-advise + compare-versions on crafted fixtures | step 8 | ✅ | No licensed oracle — L0 limitations always recorded; not a claim of full M/1.2.0 closure |
| Target Profile envelope (per-field evidence/confidence/coverage) | step 1 | ✅ | Installer field null until detectors land; confidence uncalibrated |
| Calibration harness (crafted fixtures + operator hash manifests) | step 2 | ✅ | Precision/recall, Brier score and five-bin ECE; crafted corpus is small and descriptive, not statistically representative; operator samples require SHA-256, source and license |
| Legacy authorization and provenance across analyzers, calibration, execution, capture/replay, preservation and migration | 1.3.8 | ✅ | Explicit authorization or authorized session is required; reports carry the declaration; legal status and referenced license/consent are not verified |

### Target-platform and era support matrix (G-09)

| Format / era detector | Registered | Capability check |
|---|---|---|
| DOS MZ | yes (`analyze_legacy_windows`) | must recognize MZ without PE/NE/LE/LX |
| Windows NE (16-bit) | yes | must report bitness 16 |
| Windows LE / LX | yes | must report format LE or LX |
| Windows PE 32/64 | yes | must report bitness from optional header |
| Delphi / VB6 / MFC markers | yes | structural detectors or toolchain markers |
| PE imports / delay imports | yes | libraries list when table in window |
| PE hardening flags | yes | DllCharacteristics mapped |
| diec / yara-x / capa | registered adapters | available only when binary on PATH |
| Linux a.out (OMAGIC/NMAGIC/ZMAGIC/QMAGIC) | yes (`analyze_legacy_linux`) | must report a.out and architecture/bitness where header permits |
| Linux ELF32 / ELF64 | yes (`analyze_legacy_linux`) | must report class, endianness, machine and type where header permits |
| ELF PT_INTERP / DT_NEEDED / RPATH / RUNPATH | yes | bounded parser; incomplete or malformed tables remain partial |
| Linux libc5 / glibc / libstdc++ markers | yes | static string/soname indicators; not calibrated to production corpora |
| RPM / DEB / makeself / tar markers | yes | bounded static metadata inspection; scriptlets/payloads are never executed |
| readelf / objdump / lief | registered detect-only adapters | available only when executable is detected; `goblin` remains open |

`analyze_legacy_windows` and `analyze_legacy_linux` refuse without a declared authorization (stored in the research session or passed explicitly). The same gate now protects calibration, execution-environment runs, works/fails matrices, behavior observation/capture/replay, preservation reports and migration advice. Their result records carry the declaration as provenance; it is an operator assertion, not legal verification. Static analyzers do not execute targets or upload samples. Open detector and end-to-end items remain in the [Patch M and N plans](ROADMAP.md#active-work-product-patches-mq).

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

| Requirement | Current M/N implementation | Residual limitation |
|---|---|---|
| G-01 compatibility diagnosis | Windows and Linux sourced tables; findings include table IDs and target evidence | Tables cover selected runtime/format indicators, not complete OS/API/device availability |
| G-02 legacy formats | Bounded DOS/Windows and a.out/ELF inventory | Remaining installer, package, architecture and era families stay as listed in the M/N plans |
| G-03 execution environments | Detected Wine/DOSBox/QEMU/chroot/QEMU-user/OSS-shim adapters, sandboxed runs and works/fails matrix | No general prepare/snapshot/restore/trace lifecycle; unavailable engines remain unsupported; kernel faults need VM |
| G-04 behavior capture/replay | Normalized stdout/stderr, exit/signal and output-file hashes; controlled execution; capture/replay comparison | No registry/preferences, network, UI/audio event capture, clock/random control or original-code coverage |
| G-05 equivalence lab | Oracle-aware preservation report consumes replay comparisons | No function-level equivalence harness or broad property/fuzz corpus |
| G-06 migration advisor | Evidence-backed ranked runtime/environment/hardening options | Not a complete strategy search over wrappers, source ports, rebuilds and rewrites |
| G-07 legal policy | Policy documented; shared authorization gate enforced on M/N legacy APIs | Operator declarations are not legal verification |
| G-08 platform order | M → N → O → P → Q is the only product sequence | O remains not started |
| G-09 support matrix | Windows and Linux format rows are checked against detector/table tests | Coverage is limited to the rows listed; not every format in the plans is implemented |
| G-10 preservation | L0–L3 report; no available oracle forces L0 | No L2/L3 claim for the current bundled M/N reference fixtures |
| H-03 similarity | SimilarityProvider contract and Ghidra BSim extension point | No configured BSim corpus or computed similarity score; further adapters remain open |
| H-04 deterministic-first | Static detections are emitted as facts; analogy tags require confidence and deterministic basis | No legacy analogy tag is currently emitted |
| H-05 authorization | Shared gate required for static analysis, calibration, execution, capture/replay, preservation and migration APIs | Declaration content is not independently verified |
| H-06 corpus policy | Calibration manifests reference files; operator entries require hash, source and license; embedded payload fields are rejected | Operator samples remain local and are not included in the repository |
| H-07 oracle rule | Preservation report enforces L0 without an available oracle | Oracle quality and declared scope remain operator responsibilities |
| H-08 calibration | Precision/recall, Brier score and five-bin ECE reported per detector | Crafted corpus is too small for production calibration; larger operator corpus remains optional |
| H-10 provenance | Authorization included in analysis, calibration, execution, capture/replay, preservation and migration results | Legal basis is self-declared, not verified |

## M/N cross-cutting governance and calibration (1.3.7)

| Capability | Status | Notes |
|---|---|---|
| Shared authorization gate on M/N analyzers, calibration, execution, capture/replay, preservation and migration | ✅ | Requires explicit authorization or a session declaration; outputs retain provenance; declaration is not legal verification |
| Calibration manifest provenance | ✅ | Every entry references a file and requires SHA-256, source and license; relative paths cannot escape manifest directory; embedded payload fields rejected |
| Calibration error metrics | ✅ | Precision/recall, Brier score and five-bin expected calibration error; small crafted corpora are descriptive, not production calibration |
| G-01…G-10 / H-03…H-10 status audit | ✅ | `ROADMAP.md` and this file distinguish current M/N subsets from residual/open scope |

## Patch N carry-over debt closure (1.3.6)

| Debt | Status | Evidence |
|---|---|---|
| R-07 MCP contract-first documentation | ✅ | Generated table from the same built tool registry used by `tools/list`; check runs in `npm run verify` and Capabilities CI |
| R-19 Windows persistent helper | ✅ | One PowerShell process serves CIM inventory, single-PID inspection, process-tree snapshots and benchmark samples; 1.3.9 fixed script/stdout newline framing (UTF-16LE EncodedCommand), 1.3.10 detaches the idle helper from the event loop (F-84); the lifecycle passes in the full matrix on commit `f85200e` |
| R-02 Linux untrusted text | ✅ | `analyzeLegacyLinux` applies `wrapUntrusted` at its library boundary; adversarial ELF PT_INTERP fixture verifies marker and truncation |
| R-15 Linux golden trials | ✅ | Golden manifest and legacy reference golden tests are included in the manual `Nightly Full Verification` workflow; fixture trials remain L0 without an oracle |


## Static quality gates and mutation baseline (R-05, R-04, R-01)

`npm run quality:static`, the format check and the own-line size gate (1.3.6) are joined in 1.3.10 by `npm run lint` (Biome, `src` and `tests/*.ts`, warnings are errors), `npm run dup:check` (`jscpd`, 0.83 % baseline, threshold 1.5 %) and `npm run unused:check` (`knip`). Lint and duplication run in the Capabilities workflow static gates step; `knip` runs right after the build (it follows the tests' imports of `dist`); all are in `npm run quality`. `tests/legacy-linux-property.test.ts` adds `fast-check` property tests (fixed seed) for the a.out, ELF and archive parsers and `summarizeVerneed`. `npm run mutation` and the manual `Mutation testing` workflow run Stryker on four pure modules; Stryker baseline (Linux, Node 22, command runner, 679 mutants in `benchmark-stats`, `process-parse`, `legacy-linux-symver` and `legacy-linux-packages`): **47.72 %** (316 killed, 8 timed out, 355 survived); per module 67.95 / 22.27 / 65.09 / 31.07 %. Floor `thresholds.break` = 45. The same 47.72 % was reproduced by the manual workflow in CI. The score is a recorded baseline, not a quality claim: two modules (`process-parse`, `legacy-linux-packages`) have many surviving mutants. The `.mjs` CI helpers are outside the lint scope.


## Classic Mac / early macOS (Patch O, closed at 1.4.0; surface grown through 1.4.2)

| Capability | Status | Notes |
|---|---|---|
| `analyzeLegacyMac` Mach-O / fat recognition | ✅ | Reuses bounded Mach-O load-command walk; dylibs, min OS, code-signature presence |
| PEF/CFM magic (`Joy!`) | ✅ | Architecture from header fourcc (`pwpc` / `m68k`) |
| AppleDouble resource-fork container | ✅ | Finder type/creator; scanned resource type fourccs when present |
| Mac Target Profile fields | ✅ | `codeModel`, `endianness`, `resourceInventory`, `creatorType`, `bundleLayout` (null), `rosettaOr32BitDependence` |
| MCP `analyze_legacy_mac` | ✅ | Session authorization required |
| 68k CODE deep parser, HFS images, `.app` / Info.plist | partial | Info.plist + CODE candidates + HFS leaf walk delivered; full segment loader residual |
| Calibration corpus + precision/recall | ✅ | Crafted fixtures (1.3.14); operator hash manifests |
| MacBinary II / BinHex 4.0 | ✅ | Header recognition |
| HFS / HFS+ volume signature at offset 1024 | ✅ | Bounded catalog leaf walk (`hfs-catalog-btree`) |
| StuffIt / disk-image container markers | ✅ | Detection only |
| Info.plist CFBundle* summary | ✅ | When path basename is Info.plist |
| Mach-O MH_PIE flag | ✅ | R-11 Mach-O partial |
| Hostile-input property tests (R-04 Mac) | ✅ | fast-check; fixed seed |
| 68k CODE deep parser, PEF fragment graph, HFS catalog | 🚧 | Remaining step 3 |

### Compatibility diagnosis (O step 4, 1.3.16)

| Table / rule | Status |
|---|---|
| `mac-code-models` (68k, PEF/CFM, PowerPC/Rosetta, 32-bit Intel, Classic removed) | ✅ |
| `mac-resource-filesystem` (resource-fork loss, creator/type, HFS names, BinHex) | ✅ |
| `mac-runtime-frameworks` (Carbon, QuickTime, codesign/notarization) | ✅ |
| `diagnoseMacFromTables` → `compatibilityFindings` with table ids | ✅ |
| Host runtime probe / emulator execution | 🚧 | O step 5 |

### Environments (O step 5, 1.3.17)

| Engine | Status |
|---|---|
| Basilisk II | ✅ detect-only (PATH) |
| Mini vMac | ✅ detect-only |
| SheepShaver | ✅ detect-only |
| qemu-system-ppc / ppc64 | ✅ detect-only |
| Operator ROM/image fingerprint | 🚧 | recorded limitation until hashed |
| Works/fails matrix with real runs | 🚧 | needs operator-supplied media |

### Inventory depth (O step 3 residual, 1.3.17)

| Item | Status |
|---|---|
| PEF section count | ✅ |
| CODE resource id scan | ✅ best-effort |
| HFS MDB allocation block size | ✅ |
| Full HFS catalog B-tree | 🚧 |
| PEF loader string / fragment graph | 🚧 |


### Capture / replay (O step 6, 1.3.21)

| Item | Status |
|---|---|
| Shared capture/replay round-trip (host deterministic scenario) | ✅ |
| Mac emulator fingerprints in trial limitations | ✅ |
| Operator ROM/image local SHA-256 | ✅ (never uploaded) |
| Emulator input injection / screenshot norm | 🚧 |
| Disk-image snapshot diffs | 🚧 |
| Toolbox trap tracing | 🚧 |


### Inventory residual (1.3.22)

| Item | Status |
|---|---|
| PEF loader string scan | ✅ best-effort |
| HFS volume name (Pascal) | ✅ |
| HFS catalog first extent | ✅ |
| HFS catalog B-tree walk | 🚧 |
| PEF fragment / import graph | 🚧 |


### Toolbox traps (1.3.23)

| Item | Status |
|---|---|
| A-line trap word scan (0xA000–0xA7FF) | ✅ best-effort detector `toolbox-traps` |
| Named trap inventory / dispatch table | 🚧 |


### O residual max (1.3.24)

| Item | Status |
|---|---|
| HFS catalog B-tree leaf walk (bounded) | ✅ `hfs-catalog-btree` |
| Named Toolbox traps (selected table) | ✅ |
| CODE segment candidates | ✅ `code-segments` |
| PEF import string detector | ✅ `pef-imports` |
| Mac reference trials (2 scenarios, L0) | ✅ |
| Disk-image hash diff (operator trees) | ✅ |
| Full PEF fragment/import graph | ✅ best-effort `pef-fragment-graph` |
| Emulator works/fails with operator ROM | 🚧 residual (operator media) |
| Patch O closed at 1.4.0 | ✅ |


### Size gate & works/fails (1.3.25)

| Item | Status |
|---|---|
| `legacy-mac.ts` ≤1000 lines via `legacy-mac-parsers.ts` | ✅ |
| Mac works/fails matrix API | ✅ (unsupported without ROM/emulator) |
| Real boot under Basilisk/SheepShaver | 🚧 operator ROM required |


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

| Capability | Status | Notes |
|---|---|---|
| `analyze_legacy_android` + authorization gate | ✅ | Session or explicit declaration |
| DEX magic / APK ZIP inventory reuse | ✅ | Via `analysis-android` |
| Target Profile (family Android, ABI, bitness, codeModel) | ✅ | minSdk not decoded |
| Signing scheme v1 hint | ✅ | META-INF; v2/v3 not parsed |
| AXML minSdk/targetSdk hints | ✅ | Best-effort scan (1.5.1) |
| Full AXML / resources.arsc decode | 🚧 | later P |
| Emulator / adb execution | 🚧 | P later steps |


### P step 3 (1.5.2)

| Item | Status |
|---|---|
| `android-api-behavior` table | ✅ |
| `android-runtime-models` table | ✅ |
| `diagnoseAndroidFromTables` | ✅ |
| Device/emulator execution | 🚧 |


### P step 4 (1.5.3)

| Item | Status |
|---|---|
| `adb` / `emulator` ExecutionEnvironment | ✅ detect-only |
| `runAndroidWorksFailsMatrix` | ✅ unsupported without SERIAL/AVD |
| Automated install/run | 🚧 operator confirm path |


### P step 5 (1.5.4)

| Item | Status |
|---|---|
| `planAndroidControlledInstall` | ✅ gated (mode + confirm + serial) |
| `collect_android_device_observations` MCP tool | ✅ session authorization, controlled mode, confirmation, bounded read-only adb; no serial returns unsupported |
| Host `runAndroidBehaviorRoundTrip` | ✅ via shared capture/replay |
| Device logcat/uiautomator capture | 🚧 |


### P step 6 (1.5.5–1.5.6)

| Item | Status | Notes |
|---|---|---|
| `runAndroidReferenceTrials` (L0) | ✅ | Crafted DEX + diagnosis + authorization provenance |
| `collectAndroidDeviceObservations` | ✅ | Library API only (not MCP-exposed); read-only `adb logcat` + `dumpsys activity activities`; authorization, controlled mode, confirm and serial required |
| Operator APK oracle / higher L | 🚧 | No original-API oracle automation |
| UI hierarchy / screenshots / seeded input replay | 🚧 | Remaining P step 6 |
| Network / persisted-state diff, Frida and profiler ingestion | 🚧 | Remaining P step 6 |


### Patch P closed (1.5.22)

Additional delivered surface: build/Play-services path markers; Frida call-frequency script plan; proxy/pcap operator plan (not MITM).

**Accepted residual limitations at P exit:** full ARSC configuration/value tables; full X.509 chain validation; continuous in-process Frida attach; transparent proxy and pcap; multi-API device oracle for L1+ preservation; TEXTREL/bionic deep ELF; resolved Maven/Play-services graphs. These are documented non-claims, not matrix failures.

### Stryker config (N-07)

`stryker.config.json` sets `tsconfigFile` to `stryker-no-tsconfig.json` on purpose. Pointing Stryker at the real `tsconfig.json` under TypeScript 7 makes the preprocessor call `ts.parseConfigFileTextToJson`, which is not available in that API surface and crashes mutation CI. Mutation targets are already compiled `dist/*.js` files; a project tsconfig is not required. The stub name is retained for compatibility with the existing config key.



## Aether subsystem (internal, optional)

**Implemented and CI-verified:** Python 3.12 package; CoreMemory append/replace and guarded structured memory actions; SQLite archival memory and API budget; top-three salience competition; homeostasis; truth-valued hypergraph and spreading activation; path protection; read-only Reverse adapter; owner-authorized GitHub Issues commands; Gemini-backed free-text replies, guarded structured memory actions, optional sleep reflection and Critic-scored ConsciousHypothesis proposals; memory consolidation; workflow and tests. Aether CI run 47798522386 passed including the existing Reverse npm test.

**Explicit limitations:** Gemini-backed owner responses and sleep reflection require GEMINI_API_KEY; status/command paths work without a model. Memory actions are limited to owner_context and active_focus; persona edits are not exposed. Codelet novelty and anomaly detection are baseline heuristics; the sleep cycle does not generate source patches. The isolated worktree, baseline/candidate build/test, runtime guard, direct fast-forward push and CI-triggered revert pipeline is implemented but disabled by default (R-21). Unit tests exercise a local bare-remote fast-forward push and stale-main rejection; no live model-generated candidate has been applied. The /experiment command proposes and scores a hypothesis only; it does not modify source. Aether is not yet a self-modifying agent.


GROUND G1-08: raw Reverse CLI output is wrapped in an explicit `<untrusted_data>` block in Gemini prompts; only bounded status enum and numeric exit code appear outside that block. Prompt-injection regression test added. Free text remains untrusted model context, not verified facts.

GROUND G1-09: authenticated owner `/ledger` returns a bounded (1–100 rows), read-only observation report. Invalid limits fail closed; raw measurement output remains excluded by the ledger decoder.

GROUND G1-10: configuration includes `grounding.enabled: true` with `mode: shadow`; `grounding_settings()` rejects active/unknown modes and returns disabled for legacy configurations missing the section. No runtime activation path is wired by this settings-only increment.

GROUND G1-11: accepted by sleep dispatch 48019937221 and exact-SHA Aether CI 48019704508. The workflow records health, corpus and nested mini-project observations, persists before the final gate, and reads the SQLite ledger afterward. Three completed observations for SHA `09e255fae8a04c086ae043522eba4dc962d81ab4` and runner class `gh-linux-x64-ubuntu26-20261129.15.1` were verified.


## GROUND G2-03 — structural indexer (2.0.98)

Done. Exact-SHA commit `04aaedb607775065cfac96cbd656fef1d8355758` passed Aether CI 48040207907, Capabilities 48040207798, Structure 48040207826 and Supply chain 48040207871. The explicit indexer recursively inventories TypeScript modules and test files, records content hashes and exported names, resolves static relative imports (including `index.ts`), and builds test relationships. Node identities include repository-relative paths, avoiding duplicate-basename collisions. Symlinks and generated/dependency directories are skipped. MCP/CLI registry extraction is deterministic. E1 evidence attachment, incremental no-op indexing, per-iteration integration, measured performance and calibrated confidence are not claimed; those remain G2-04 onward. Indexing is not part of the pulse path. Evolution remains disabled.


## Aether GROUND G3/G4 foundations — 2.0.101

Implemented in shadow-only mode; exact-SHA acceptance pending. G3 adds deterministic E0–E4 confidence scoring, (`method,input_hash`) deduplication, freshness/coverage decay, the E0 ≤0.30 ceiling, evidence persistence, stale-node queueing, contradiction recording and owner-authorized resolution, coherence scoring, shadow graph evaluation, graph invariant checks and default exclusion of hypothesis edges from spreading activation.

G4 adds the M-01…M-08 registry, deterministic median/MAD/95% interval/CV summaries, interleaved A/B validation, directional regression detection, an informational fail-closed quality gate, metric-sample persistence and SHA/host-scoped baselines.

Not yet proven or enabled: G2-04 indexer-to-E1 attachment, G3 CI invariant wiring and scenario-iteration shadow reports, Docker-controlled profile execution in the production measurement bridge, scheduled measurement workflow, zero-run calibration, real seeded regression, retention and automatic E3 creation. No evolution candidate is generated or applied; `evolution_enabled=false`.


### G3/G4 fix-forward 2.0.102

The first Aether CI run on 2.0.101 reported 135 passing and four failures. Legacy cognitive-pipeline fixtures were updated to identify externally measured provenance explicitly; high-confidence contradiction testing now starts from a measured edge rather than allowing an LLM-style hypothesis to create one. Missing pytest imports were added. The implementation's E0 ceiling and default hypothesis exclusion remain intact. Exact-SHA acceptance on `158ce7661c66e88d2755cfe731121fe97a1e5551`: Aether CI 48075548740 (139 Aether/Reverse tests passed; Docker benchmark/validate and isolated sandbox passed), Capabilities 48075548676, Structure 48075548903, Supply chain 48075548712 — all success.


### G4 controlled measurement runner — 2.0.104

Added `aether/bridge/controlled.py` and routed the fixed `bench_cli`/ `validate_golden` profiles through the existing credential-free, networkless Docker sandbox. The runner accepts no arbitrary target or argv, records two provenance-bound Observations, stores M-03 and M-07 samples, deduplicates E2 evidence by repository/target/profile hash, and only creates E3 M-03 evidence plus a SHA/host baseline after seven same-host observations meet the registered CV ceiling. Added weekly/manual `.github/workflows/aether_measure.yml` with 30-day artifact retention and SQLite ledger persistence. The runner passed exact-SHA CI: Exact-SHA acceptance on `5f6b301ab4c032b8c449f9d8bd97f80fd138de72`: Aether CI 48078138704 (143 tests passed; Docker benchmark/validate and isolated candidate sandbox passed), Capabilities 48078138666, Structure 48078138507, Supply chain 48078138613 — all success. The weekly/manual workflow has not yet been manually dispatched; no real scheduled measurement run or E3 calibration is claimed.


### G6 Critic v2 shadow foundation — 2.0.106

Experiment hypotheses now require a registered metric ID. Critic v2 checks for a fresh (≤scenario-iteration), non-noisy baseline scoped to the current source fingerprint and runner class, structural graph context, dependent modules, `tested_by`, `regressed_by`, open contradictions, and exact structured prior-failure keys. It logs score components and evidence references. The mode is explicitly `shadow`; the legacy critic remains authoritative until G6 acceptance. No candidate is applied or published, and autonomous evolution remains disabled. Exact-SHA verification is pending.

### G4 calibration-window correction — 2.0.108

The 20-observation same-code no-change control is split into two disjoint 10-sample arms; the seeded positive control remains 20+20. The first 20-sample run (48134790322) showed M-04/M-06 still noisy when calibrated on the default 7-sample window. Their per-metric `min_runs` is therefore raised to 21 (`metrics@2`), using the latest 21 real observations. `max_cv=0.10`, noise thresholds and regression thresholds remain unchanged. Exact-SHA rerun pending. To keep the 20-run negative control valid without weakening live candidate evaluation, `control_min_runs=10` applies only to same-code 10+10 controls; the baseline still requires 21 observations and real candidate comparisons still require 21 per arm.

### G5-01 budgeted measurement planner — 2.0.110

Implemented `aether/core/planner.py` and `python -m aether.main --mode measure --plan`. The planner ranks active structural source modules using the specified weighted score (staleness, confidence gap, STI, graph centrality and cost efficiency), applies deterministic node-id tie-breaking, respects run/time budgets, skips queued/running nodes, persists `planned_json` and queue entries, and executes only read-only `source_inventory` profiles. `--dry-run` previews without persistence or execution. Exact-SHA verification pending.

### G4 20-run acceptance result — 2.0.109

Accelerated run `48138960773` passed with 20 controlled repetitions, all eight baselines calibrated, 20 same-code no-change observations split 10+10, and a seeded 20+20 positive control that detected regression. M-04/M-06 use 21-sample baseline calibration and 10-per-arm only for same-code negative control; real candidate comparisons retain 21 per arm. `max_cv=0.10` and all noise/regression thresholds are unchanged. G4 remains PROVISIONALLY_ACCEPTED while long-term baselines continue.

### G4 accelerated acceptance and measurement semantics — 2.0.105

The accelerated workflow runs seven independent G3 real-graph shadow evaluations and a repeated G4 suite with 20 controlled observations, 20 CI test measurements, five unrecorded warmups per read-only profile, 27 measured repetitions for M-04/M-05/M-06, trailing-window same-code 10+10 negative controls (20 real no-change observations per metric), and a seeded 20+20 M-03 positive control. It uses an isolated SQLite ledger and read-only GitHub token permissions. Accelerated runs are explicitly not counted as scenario-iteration evidence days. G3's limited transition gate requires seven unique graph-verification scenario iterations. Only signed manifests with independent Critic approval count; repeated workflow triggers do not add scenario coverage.locking. G7's retention scenario-iteration and TRACE T3's scenario-iteration gates are unchanged. M-08 compares normalized semantic source-inventory output rather than volatile raw JSON. G4 acceptance remains blocked if any metric is noisy or incomplete; the M-04 timer now measures only the bounded analyzer subprocess.


**Verified accelerated acceptance — run 48108610623 (code SHA 286cd198519191640b1a6a2d3096a449ba968823).** G3 passed 7/7 independent shadow evaluations with 162/162 structural nodes E1-backed, 390/390 evidence-backed edges, coherence 1.0 and zero invariant findings. G4 passed with all eight baselines calibrated, all eight trailing-window same-code controls stable, and the seeded 20+20 M-03 positive control detecting a +30.2% regression without noise. Artifact 16189332646. Exact-SHA CI: Aether CI 48108610626 (153 Python + 193 Node tests), Capabilities 48108610755, Structure 48108610573, Supply chain 48108610532, measurement 48108610641 and sleep 48108610656 — all successful. This is accelerated/provisional acceptance only; iteration-based acceptance and separate evolution launch gates remain open.


## G5-10 intrinsic motivation signals — 3.1.3 (verification pending)

A typed MotivationSignal contract accepts only measured/derived signals backed by E1–E4 evidence references. Stale, noisy, future-dated, malformed, hypothesis-only and E0-only inputs fail closed. A provisional deterministic motivation@1 score accounts for knowledge gap, information gain, prediction error, novelty, goal relevance, actionability, evidence quality, resource cost and risk. Ranking is deterministic and shadow-only; it does not change the live pulse attention winner selection, execute research or authorize source mutation. allowlist_mastery is represented separately from reverse_mastery. Exact-SHA Aether CI, Capabilities and Supply chain verification are pending; 3.1.3 restores the locked dependency version after the 3.1.1 ETARGET failure.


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
- TRACE T1-11 requires seven unique completed runs, zero PV violations and nominal agreement with GROUND; iteration-based T1-09 remains separate.
- TRACE T2-01/02 safety tables and immutable SHA-256 prediction preregistration with PR-2 ancestry check are implemented. T2-03 is integrated into the isolated candidate pipeline with exact prepared SHA, S3 PSI, independent Critic and Safety Ledger binding; end-to-end acceptance remains pending and evolution remains disabled.
- Aether CI passed 333 tests on the implementation SHA; final release SHA verification pending.


## Aether iteration-readiness migration — 3.1.25

- G3/G5/G7 readiness is evaluated from unique scenario-iteration manifests with exact source SHA, evidence digest, independent Critic and integrity proof.
- G3 requires 7 scenarios; G5 requires 8 including runtime-safety guard; G7 requires 9 including both logical-time and real-infrastructure scenarios.
- LogicalClock supports deterministic virtual-time scenarios; real persistence/recovery scenarios remain explicitly real-time evidence.
- Launch readiness reports pending tasks, remaining iterations and next scenario IDs. No gate is passed by the migration alone.
- `evolution_enabled=false` and separate owner authorization remain unchanged.
