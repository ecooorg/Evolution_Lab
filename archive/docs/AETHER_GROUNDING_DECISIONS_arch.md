# Aether Grounding decisions (G0-06)

Date: 2026-12-07  
Baseline: Reverse / Aether 2.0.45; G0 closure increment: 2.0.62  
Status: accepted technical decisions for GROUND; implementation remains staged and evolution remains disabled.

## D-01 — Reverse evidence interoperability (Q-1)

- Reverse has no dedicated CLI command to export or verify a research session.
- The MCP surface exposes get_research_session, verify_evidence_integrity, and session/evidence resources under reverse://.
- Research sessions contain append-only SHA-256 hash-linked entries. Evidence records are individually hashed and matched to their hash-chained entries.
- The TypeScript library now provides optional HMAC-SHA256 plus Ed25519 signing/verification and domain-separated Merkle roots. Ed25519 verification checks the signature against the public key carried by the session; callers still need an independently pinned trust anchor and key lifecycle. No dedicated CLI export/verify command or complete trust-store UX is claimed.
- Decision: Aether keeps its own ledger. Reverse references are stored as external_ref with repository commit, session_id, evidence_id, evidence hash and verification result. An external reference alone never upgrades evidence class or confidence.

## D-02 — Evidence weights, confidence and thresholds

| Class | Weight |
|---|---:|
| E0 — LLM hypothesis | 0.15 |
| E1 — deterministic source index | 0.80 |
| E2 — one completed, schema-valid Reverse observation | 0.60 |
| E3 — replicated interleaved measurement | 0.85 |
| E4 — same-session validate/benchmark confirmation | 0.90 |

- E0-only confidence is capped at 0.30.
- Confidence is 1 - product(1 - weight × freshness × coverage).
- Duplicate evidence is deduplicated by (method, input_hash); identical repeated runs do not inflate confidence.
- E3 requires at least three interleaved replications and CV within the metric threshold.
- The metric registry default is seven runs per arm for baseline/regression decisions; this is stricter than the minimum E3 replication count.
- Default relative noise threshold is 10 %, subject to G4 calibration. A noisy metric is explicitly excluded from a pass claim, never silently treated as green.
- No edge above 0.50 without E1-or-better evidence; I-1…I-7 remain hard invariants.

## D-03 — Initial G1 measurement profile allowlist (G0-08)

Read-only: health -> doctor; analyzers -> analyzers; source_inventory -> source <dir>; dependencies -> dependencies <dir>; binary_header -> binary <file> on generated corpus files only; compare_runs -> compare <before.json> <after.json>.

Sandbox-only controlled execution:
- bench_cli: fixed node executable and script from the corpus; no caller-supplied executable, shell, arbitrary args, or external cwd.
- validate_golden: fixed node executable, corpus script and expected JSON.

Explicit exclusions:
- hotspots: G0-01 returned partial in normal mode and reported a CONTROLLED_EXECUTION requirement for host process profiling. It depends on a live host process, not a stable corpus target.
- fixtures: generic JSON fixtures can specify arbitrary commands. The narrow validate_golden profile replaces this need.
- processes, process, profile, device and legacy-target commands remain outside this stage.

All paths must be canonicalized and confined to the repository or tests/aether/corpus/; symlinks escaping those roots are rejected. Controlled profiles use Docker with --network=none, read-only input, bounded tmpfs/resources and no host credentials. The exact command allowlist is enforced by the Aether profile layer, not trusted merely because an environment variable is present.

## D-04 — Corpus

- Canonical location: tests/aether/corpus/.
- Text corpus: tiny deterministic TS/JS sources, package manifest and fixed relative imports, including nested paths, ../, index.ts and duplicate basenames in different directories.
- Binary corpus: generated at test time from fixed bytes; no binary payloads are committed.
- Benchmark corpus: deterministic CPU/startup scripts with bounded runtime and fixed stdout.
- Validation corpus: expected JSON committed beside the script. No discovery of arbitrary project test commands.
- Corpus changes require updating schemas/goldens and this decision log in the same increment.

## D-05 — Artifacts and retention

- Raw CLI probe outputs and full run logs stay in GitHub Actions artifacts for 30 days.
- Only normalized, reviewed golden samples and schemas are committed to Git.
- Golden comparisons omit volatile UUIDs, timestamps, absolute runner paths, host CPU/RAM facts and timing values; these remain in the expiring artifact.
- Long-lived ledger, graph and metric baselines remain versioned in the repository within specified size limits. No owner/chat content or secrets enter the ledger.

## D-06 — Probe findings and limitations

- G0-01 run 47907750608 succeeded and uploaded artifact 16100115483 (13 files).
- doctor, source, dependencies, binary, benchmark, validate, fixtures and compare returned parseable JSON. analyzers returned a JSON array, not the standard Result envelope.
- The hotspots sample was partial; excluded from the G1 profile list.
- Three benchmark repetitions per arm produced insufficient_evidence for comparison (the CLI currently requires at least five for its verdict; the GROUND metric registry will use seven). A single timing delta is descriptive only.
- Initial benchmark/validate/fixtures samples ran in a Docker container with network disabled, read-only workspace, bounded resources and no host secrets. The full G0-04 acceptance is now complete: on Aether CI 47971783788 (and repeat 47971220087), the controlled Docker benchmark completed 10/10 runs and `validate` matched exact exit code/stdout/stderr; the sandbox probe also confirmed network denial, read-only `/input`, bounded writable workspace and absence of host secrets. This is Linux Docker evidence, not proof of cross-kernel isolation on macOS/Windows.

## D-07 — Safe defaults and dependencies

- `grounding.enabled: true` is accepted only with `mode: shadow`; the measurement bridge fails closed unless both conditions hold. Legacy configurations without the block remain disabled.
- `evolution_enabled: false` throughout GROUND; GROUND completion alone never enables evolution.
- No new npm runtime dependency. No new Python dependency is required for JSON schema checks; tests use the standard library.
- New measurement work must not add LLM calls to the pulse; LLM is limited to explanations/hypotheses under existing budgets.


## D-08 — Nested tooling inventory (G0-11)

| Tool / gate | Finding | Decision |
|---|---|---|
| TypeScript | tsconfig.json used src/*.ts | Changed to src/**/*.ts; nested fixture compiles with the same glob. |
| Knip | entry and project used flat globs | Changed to recursive src/**/*.ts and tests/**/*.ts. |
| Biome | files.includes used flat globs | Changed to direct plus recursive source/test globs; temporary fixture is created under the real src/ and tests/ roots, so it exercises the repository's actual Biome/TypeScript configs and VCS context. Its Knip project globs are scoped to those temporary subtrees and preserve the repository's intentional dependency/binary ignores. |
| Structure checker | Flat import enumeration and depth restriction | Recursively checks source files; resolves imports from each file; permits ../ only while inside src; skips symlinks. |
| Size gate | Top-level readdir only | Changed to recursive source/test walk. |
| Format gate | Top-level readdir only | Changed to recursive source/test walk; supports a temporary root for fixture verification. |
| Static hygiene / jscpd | Recursive walk / source-root path | No flat source glob; retained. |
| MCP docs generator | Reads built dist/mcp-tools.js | No source-tree glob; retained. |
| Capability suite | Exercises built dist and temporary fixtures | No flat source-tree glob; retained. |
| Stryker | Explicit compiled dist mutation targets | Not a source-discovery gate; targets remain intentionally explicit. |
| Docker evolution sandbox | Copies the complete candidate workspace | No flat source glob; retained. |

G0-12 uses a disposable fixture with nested src/ and tests/, a nested index.ts, an internal ../ import, duplicate basenames, and a symlink cycle. Aether CI and Linux Capabilities run the full TypeScript/Biome/Knip/size/format/structure toolchain; Structure independently runs the recursive structure fixture. No nested product source file is added before these checks pass.


## G0 closure evidence — 2026-12-08

- Exact accepted SHA: `577c219edb22b38d487f15f60cb55ebf2b0a3c49`.
- Required green workflows on that SHA: Aether CI 47971783788; Capabilities 47971783810; Structure 47971784010; Supply chain 47971783822.
- G0-05 zero-run series used the same fixed corpus command (`node stable-output.mjs`), ten successful repetitions per Actions run:
  - Aether CI 47971220087: mean 29.8618 ms, standard deviation 2.5536 ms, CV 8.55 %.
  - Aether CI 47971783788: mean 29.0573 ms, standard deviation 0.8765 ms, CV 3.02 %.
  - Pooled sample: mean 29.4596 ms, standard deviation 1.9034 ms, CV 6.46 %.
  - Both runs reported `environmentNoiseDetected=true` (runner high-load signal). CV is below the provisional 10 % threshold, but G4 must calibrate each metric independently and must not treat these samples as stable production baselines.
- Nested-tooling acceptance passed in Aether CI 47971783788; the complete required CI set passed on the same SHA. No nested product source files were added.
- Scope exclusions remain: `hotspots` is not a G1 profile because it depends on live host-process profiling; generic `fixtures` is excluded because fixtures may specify arbitrary commands. Evidence interoperability remains MCP-only; no CLI export is claimed.
