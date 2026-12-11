# Audit

Working summary. The full original (106 audit sections, newest first) is in [archive/docs/AUDIT_arch.md](../archive/docs/AUDIT_arch.md); read it only when a task needs the exact wording of an old audit. Audit rules of `AGENTS.md` apply: a new audit goes at the top of this file, findings close with `Status: closed in <version>, <patch or phase>`, and every finding id is tracked in the roadmap backlog.

## 4.0 owner-directed evolution budget extension — 2026-12-11

- Production repository: `ecooorg/Aether_Reverse`; isolated experiment repository: `ecooorg/Evolution_Lab`.
- The prior 21-attempt controlled-evolution ceiling remains historical evidence; the new cumulative ceiling is 147 attempts. Per-pulse budgets are 98 Gemini API calls and 84,000 tokens.
- Gemini rotation uses `GEMINI_API_KEY` and `GEMINI_API_KEY_4` through `GEMINI_API_KEY_9`, in deterministic order with duplicate values removed.
- Production evolution remains disabled. The extension does not relax candidate allowlists, one-file change limits, Critic thresholds, sandbox isolation, rollback, or remote-check requirements.

## Audit 97 — 2026-12-10 — M–P reference-trial golden acceptance gap

**Version:** 3.1.71. **Inspection base SHA:** `c24f145b0cb7b64c548b383e0c40184b35c5e1c3`.

- The manual Nightly Full Verification workflow ran the Windows and Linux reference-trial test plus Android L0 trials, but did not assert a unified golden result for all four M–P platform families; classic Mac had no corresponding manual golden-result gate.
- Added `tests/legacy-platform-reference-golden.test.ts` and a machine-readable golden fixture covering the Windows, Linux, classic Mac and Android reference-trial IDs/statuses. The manual Nightly Full Verification job now executes this suite.
- Added explicit negative tests for modern `tasks/get`, `subscriptions/listen` and `completion/complete` dispatch. Unsupported methods fail closed with method-not-found; no unsupported capability is advertised.
- The reference fixtures are crafted, local and L0. They do not establish behavior on licensed OS images, hardware, emulators or operator platforms, nor cross-family behavioral equivalence.
- The official MCP 2026-07-28 specification was re-checked. The product continues to claim only its bounded stateless stdio subset; Streamable HTTP, MRTR, Tasks, subscriptions, pagination, completions and extension negotiation remain explicit limitations.

**Verification:** initial 3.1.69 run Aether CI `48648352551` and Capabilities `48648352225` exposed a missing compiled-test fixture path and canonical-format drift; both were fixed in 3.1.70. Final exact-SHA `4bca52e97a05d77f264f03e799538fc1a38abb7d`: Aether CI `48649505477` PASS (233 Node tests, golden suite test 142, 473 preflight tests); Capabilities `48649505501` PASS (Linux / Node 22); Structure `48649505561` PASS; Supply chain `48649505563` PASS; controlled test evolution `48649505542` PASS with no trial consumed. The manual Nightly Full Verification workflow is workflow_dispatch-only and has not been run.

**Status:** verified in 3.1.71; maintainer acceptance of the bounded MCP limitation and real platform-oracle evidence remain open in Package 6.

---

## Audit 96 — 2026-12-10 — MCP 2026-07-28 stateless stdio compatibility

**Version:** 3.1.59. **Inspection base SHA:** `8d10b22ad69f3d376ac5eb62b8e29449a7a446dd`.

- The MCP 2026-07-28 revision removes the initialize handshake and protocol sessions, carries protocol version/capabilities in per-request `_meta`, adds optional `server/discover`, and adds response identity and cache hints. The existing stdio server supported only the 2025-11-25 handshake era.
- 3.1.59 adds the bounded stateless core over stdio, including `server/discover`, modern request metadata, legacy coexistence, response server identity and conservative private/no-cache hints on cacheable operations.
- This is not full 2026 conformance. Streamable HTTP, MRTR, Tasks, subscriptions, pagination, completions and extension negotiation remain unsupported and are explicitly documented as such. No HTTP or platform support is inferred.

**Verification:** exact-SHA Actions pending.

**Status:** closed in 3.1.68 for the bounded stateless stdio slice; full-protocol and manual golden-trial residuals remain open in Package 6.

---

## Audit 95 — 2026-12-10 — Package 4 bounded compatibility and input-safety review

**Version:** 3.1.58. **Inspection base SHA:** `5843b02d903f40a9b77d05d3dcafe8dad71b84f7`.

- MCP resource reads previously returned persisted target-derived text without the common untrusted marker; prompt target facts used textual delimiters. Package 4 now wraps resource data and prompt facts as JSON data and bounds strings, keys, depth, collection width and total response size.
- O/P/Q parser property coverage was uneven. Added deterministic fast-check coverage for Info.plist, Android binary parsers, newer-generation inventory and compatibility metadata; capped Info.plist extraction, newer-generation header/name processing and Linux package metadata file reads.
- Newer-generation inventory previously accepted no authorization and emitted no source digest. It now requires the shared authorization gate and carries the exact source SHA. Capture/replay now binds the scenario and record digests; replay rejects scenario drift, digest mismatch and missing authorization. Unified compatibility reports reject claims without evidence and out-of-range confidence.
- Added a machine-readable provider/platform/hardening inventory that distinguishes built-in, available, unavailable, unprobed and extension-point providers; current, unverified and unsupported hosts; static indicators, presence-only checks and not-implemented hardening gaps.
- Compatibility records now validate source, license metadata, calendar retrieval dates, scope, confidence, 365-day staleness and contradiction references. The bundled corpus remains small; no external data or legal approval is asserted.
- No new platform support, external provider, corpus, runtime oracle or legal claim is introduced. All changes remain local and READ_ONLY by default.

**Verification:** exact-SHA CI and the owner-triggered Capabilities `os: all` matrix are pending.

**Status:** pending verification in 3.1.58; do not close Package 4 until required final-SHA checks pass.

---

## Audit 94 — 2026-12-10 — Package 1/2 carryover integrity and exact-SHA status reconciliation

**Version:** 3.1.56. **Inspection SHA:** `fd22fbf92b000346162dc8a19a39b32bac6d2d9c`.

- The owner directed that Package 1/2 work not completed in this session be transferred into Package 3. The authoritative transfer inventory is recorded in `NEXT.md` as P3-C1…P3-C16, preserving the original P1/T0/T1/T2/GROUND identifiers and evidence requirements.
- Exact-SHA push workflows on the inspection SHA passed: Aether CI `48594961915`, Capabilities `48594961902`, Structure `48594962115`, Supply chain `48594961966`. These results are not owner-triggered Aether Sleep `workflow_dispatch` or full Capabilities `os: all` matrix acceptance.
- Controlled evolution remains exhausted at 21/21; the final five attempts generated patch content but none produced an applicable candidate. No new attempt is authorized by this audit.
- This audit closes the **documentation/status reconciliation only**. It does not close Packages 1 or 2 and does not claim missing signed GROUND/TRACE evidence as passed.

**Security disposition:** `evolution_enabled=false`; G5 remains shadow; candidate publication to `main` and autonomy promotion remain disabled.

**Status:** closed in 3.1.56, documentation/status reconciliation; technical evidence carryovers remain open in Package 3.

---

## Audit 93 — 2026-12-10 — Owner Console private-chat routing and webhook boundary

**Version:** 3.1.29. **Inspection SHA:** `cdf4a1de4a687918b86d8751312ce7f86738e380`.

- The Worker placed the static asset and `/config.js` routes after the owner-session guard. Anonymous requests to the Worker origin therefore received 401 instead of the PWA/configuration; the frontend saw an empty `AETHER_API_URL` and silently selected the public GitHub Issues fallback.
- The frontend fallback could publish owner messages in the public repository. Removed Issue discovery, Issue links and clipboard-to-Issue sending. A missing API now fails closed and disables sending.
- Moved public static assets and runtime configuration ahead of the session gate while retaining owner authentication for `/api/*`.
- Hardened the workflow callback: missing webhook secrets fail closed, comparisons are constant-time, payload size is bounded, duplicate replies are idempotent, and cookie mutations require an explicit same-origin Origin header. A follow-up review found that requiring Origin on read-only GET requests can reject normal browser fetches; GET now permits a missing Origin while rejecting a foreign one, and POST still requires an explicit matching Origin.
- The Cloudflare Worker deployment now runs on relevant `main` pushes and fails before deployment if any required Cloudflare/GitHub App/encryption/webhook secret is absent. The PWA service-worker cache was bumped.
- Cloudflare Worker deployment and smoke run `48506711446` passed on code SHA `695cd922007f2db3fda44f9d9e54c54282f06b5f`: unauthenticated root and `/config.js` served successfully; `/api/messages` denied access with `401 authentication_required`. Pages redirect deployment `48505858379` also passed. Remaining verification: exact-final-SHA CI, owner OAuth login, private message/reply round trip and proof that no Issue comment is created. Do not claim the live Worker is fixed until deployment and the end-to-end check succeed.

**Security disposition:** public Issues are not an acceptable chat transport. Private chat stays in encrypted KV and encrypted dispatch payloads; G5/evolution authority is unchanged.

---

## Audit 92 — 2026-12-10 — Package 1 G4 rerun, iteration trust and documentation integrity

**Version:** 3.1.28. **Inspection SHA:** `8c9e38e81bb2f649039cf00f8d817cfcefbef112`.

- The latest accelerated G3/G4 run `48490179256` on SHA `585d24ae2a1a122ae373b102f65c2dd23bbbc093` passed G3 7/7 with zero invariant violations, but G4 failed: M-04, M-05 and M-06 were noisy and the same-code no-change gate failed. Earlier run `48489069225` passed G4 controls; the later failure is retained and thresholds are not relaxed.
- Aether Sleep `48490837769` completed on SHA `585d24ae2a1a122ae373b102f65c2dd23bbbc093`, including two same-SHA reproducibility windows and G5 finalization. This does not close the nine G7 scenarios, eight G5 scenarios or seven G3 scenarios.
- The previous `docs/EXECUTION_STATE.md` still named the obsolete `iteration-readiness-migration` branch and base SHA `293de2df503349c1208175796e6cb76ae4bf9513`; it has been replaced with a checkpoint tied to current `main`.
- Found a trust-boundary defect in `evaluate_iteration_manifest`: it trusted caller-supplied `integrity.verified`, `signature_ref` and Critic metadata without cryptographically verifying the signature. Added Ed25519 signing/verification against the pinned `AETHER_ITERATION_TRUSTED_PUBLIC_KEY`, signature binding over scenario/run/SHA/evidence/Critic fields, duplicate scenario/evidence rejection, and positive/negative tests. Missing keys fail closed.
- Added a G7 corrupt-database regression proving the telemetry snapshot reports partial/unavailable state and does not mutate the corrupted database.
- Corrected stale SECURITY and GROUND D-01 claims: Reverse already has Ed25519/Merkle library APIs, but the CLI export/verify and external trust-anchor/key lifecycle remain open.
- Required owner configuration for signed iteration evidence: Actions secret `AETHER_ITERATION_SIGNING_PRIVATE_KEY` and matching Actions variable `AETHER_ITERATION_TRUSTED_PUBLIC_KEY`. No private key is committed or exposed in logs.

**Package 1 remains in progress:** exact-SHA CI for 3.1.28 is pending; G4 long-term baselines and registered iterations remain; G3 7, G5 8 and G7 9 scenario iterations remain; G6 installed-PWA owner acceptance is PASS; automated coverage/trust scenarios remain open; full Capabilities `os: all` and Aether Sleep dispatch must be rerun on the final SHA. Evolution remains disabled and G5 shadow.

---

## Finding register (F, G, R, H ids; one line each, from the original audits)

- F-01, F-04 | Status: closed in 0.2.0-beta.3, patch C
- F-02 median | closed in 0.2.0-beta.2 (`median()` exported and tested for n = 0, 1, 2, 3, 4)
- F-03 byte cap | closed in 0.2.0-beta.2 (`CappedBuffer`, checked with 2-byte characters)
- F-01, F-04 | Status: closed in 0.2.0-beta.3, patch C
- F-05 validation | closed in 0.2.0-beta.2 (truncation fails the check; mismatch is `completed`, `passed:false`). Normalization rules stay in patch I
- F-06 MCP | (a) `-32700`, (b) `isError`, (c) `-32602` closed in 0.2.0-beta.2. (d) newer protocol revisions, `outputSchema`, `title`, annotations and the SDK contract tests remain open (patch D)
- F-28 | Low | Docs | Audit statuses for F-07, F-11, F-12, F-17, R-06 and R-09 were out of date or outside the audit list | Status: closed in 0.2.0-beta.7, A–D closure
- F-08 | Medium | Processes / macOS | Single-PID inspection enumerated the full `ps -ax` table | Status: closed in 1.3.11 — `ps -p <pid>` + `pgrep -P` for children
- F-09 (parser depth) | Medium | Source | Caps done earlier; real comment-aware import extraction | Status: closed in 0.3.0-beta.1, patch E (comment-aware imports; not a full AST)
- F-10 | Medium | Dependencies | Dependency groups and lockfile resolution incomplete | Status: closed in 0.3.0-beta.1, patch E (groups + lockfiles; CVE/size still limitation)
- F-28 | Low | Docs | Audit statuses for F-07, F-11, F-12, F-17, R-06 and R-09 were out of date or outside the audit list | Status: closed in 0.2.0-beta.7, A–D closure
- F-28 | Low | Docs | Audit statuses for F-07, F-11, F-12, F-17, R-06 and R-09 were out of date or outside the audit list | Status: closed in 0.2.0-beta.7, A–D closure
- F-13 | Medium | Binary | Mach-O CPU/fat and PE beyond-buffer handling | Status: closed in 0.3.0-beta.1 / 0.4.1, patch E (CPU map, fat slices, bounds, ELF shdrs re-read)
- F-14 (rest) | Status: closed in 0.2.0-beta.3, patch C (`noUnusedParameters`, `.gitattributes`)
- F-15 | (a) and (b) closed in 0.2.0-beta.2 with a check that compares the planned-tools table with `tools/list`; (c) closed; (d) closed together with F-06
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-28 | Low | Docs | Audit statuses for F-07, F-11, F-12, F-17, R-06 and R-09 were out of date or outside the audit list | Status: closed in 0.2.0-beta.7, A–D closure
- F-18 | Low | Docs | Patch A said "nine environments" next to "(6 environments)" | Status: closed in 0.2.0-beta.7, A–D closure
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-20 | **High** | Safety | `withProcessResourceLimits`: only refusals were tested; moving the process, writing limits and cleanup were not | Status: closed in 0.2.0-beta.7, A–D closure
- F-21 | Medium | Profiling | `detect_resource_anomalies` thresholds had no behavioral tests | Status: closed in 0.2.0-beta.7, A–D closure
- F-22 | Medium | Safety | `OBSERVE` behaved exactly like `READ_ONLY` | Status: closed in 0.2.0-beta.7, A–D closure
- F-23 | Medium | Profiling | Diagnostic and Compare behaved like Monitor and no check covered the modes | Status: closed in 0.2.0-beta.7, A–D closure
- F-24 | Medium | Quality | R-06 closed while 186 lines exceeded 140 characters; the size gate counted lines, not their length | Status: closed in 0.2.0-beta.7, A–D closure
- F-25 | Low | Docs | Unchecked 0.2 checklists contradicted delivered work | Status: closed in 0.2.0-beta.7, A–D closure
- F-26 | Medium | Tests | The Evidence check reported a confirmed gap inside a verified check | Status: closed in 0.2.0-beta.7, A–D closure
- F-27 | Low | Docs | Implemented fact categories were marked planned | Status: closed in 0.2.0-beta.7, A–D closure
- F-28 | Low | Docs | Audit statuses for F-07, F-11, F-12, F-17, R-06 and R-09 were out of date or outside the audit list | Status: closed in 0.2.0-beta.7, A–D closure
- F-29 | **High** | Evidence | A Benchmark record with any measurement promoted a hypothesis; hash and confidence were ignored | Status: closed in 0.2.0-beta.7, A–D closure
- F-30 | Medium | Evidence | Process, Memory, CPU, I/O and Binary evidence existed only as a type name | Status: closed in 0.2.0-beta.7, A–D closure
- F-31 | Medium | Tests | The research-cycle trial used hand-written evidence | Status: closed in 0.2.0-beta.7, A–D closure (real analyzers on fixtures; external applications remain a release gate)
- F-32 | Low | Docs | `docs/MCP.md` repeated a sentence | Status: closed in 0.2.0-beta.7, A–D closure
- R-05 / F-33 (available part)** — Biome, jscpd, knip and quality:static are CI-gated; R-03 check ✅ on all six cells. Status: closed in 1.3.10.
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-35 | Medium | Process | A Windows tree kill started one PowerShell per victim to re-check identity and read the full process table with command lines; seconds per kill | Status: fix in 0.2.0-beta.8,
- F-36 | Medium | Profiling | `inspectProcess` on Windows enumerated every process for one PID (F-08, Windows part), so Monitor and Compare got under one sample per second | Status: fix in 0.2.0-beta.8,
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-38 | Low | CI | The A–D closure workflow printed one result per cell but no single record that could be copied into the documents | Status: closed in 0.2.0-beta.8, A–D closure (`record` job)
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-40 | Low | CI | A closure cell that failed in the static gates or the unit tests wrote no JSON report and no log, and the closure record silently omitted it | Status: closed in 0.2.0-beta.8, A–D clo
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-50 | Low | Docs/CLI | CLI help listed android as package.json dependencies | Status: closed in 0.4.1, A–I-closed
- F-51 | Medium | Providers | Ghidra adapter was import-only without postScript | Status: closed in 0.4.1, A–I-closed (postScript function dump)
- F-52 | Medium | Dynamic | Frida/GDB registered but only trivial probes | Status: closed in 0.4.1, A–I-closed (attach sample / batch attach; still not continuous profiling)
- F-53 | Medium | Optimization | No isolated change application before J | Status: closed in 0.5.0-beta.1, patch J (workspace + confirm gate)
- F-54 | Medium | Optimization | No deterministic accept/rollback decision helper | Status: closed in 0.5.0-beta.1, patch J
- F-55 | Medium | Optimization | No git worktree path for changes | Status: closed in 0.5.0-beta.2, patch J
- F-56 | Medium | Optimization | No adb install/pm clear/snapshot helpers | Status: closed in 0.5.0-beta.2, patch J
- F-57 | Medium | Optimization | No E2E reference-shape trials | Status: closed in 0.5.0-beta.2, patch J (fixtures)
- F-58 | Medium | Runtime | No JS/Electron/.NET/WASM analyzers | Status: closed in 1.0.0-beta.1, patch K
- F-59 | Low | MCP | No optional HTTP transport with auth | Status: closed in 1.0.0-beta.1, patch K
- F-60 | Medium | MCP | No prompts/resources surface for agents | Status: closed in 1.0.0, patch L
- F-61 | Medium | Distribution | No `reverse setup` / skill install | Status: closed in 1.0.0, patch L
- F-62 | Low | Agent | No H-09 prompt scoring | Status: closed in 1.0.1 (lite eval harness)
- F-63 | Medium | Legacy analysis | No deterministic Windows legacy executable header/marker analyzer | Status: initial slice implemented in 1.1.0-beta.1; full M1 detector matrix remains open
- F-64 | High | Authorization | Legacy research session had no recorded declared authorization basis | Status: initial session record and `analyze_legacy_windows` gate implemented in 1.1.0-beta.1; repor
- F-65 | Low | Documentation/release | Initial M slice was not reflected consistently in package metadata and project documentation | Status: closed in 1.1.0-beta.1 (metadata and documentation synchroni
- F-66 | Medium | CI diagnostics | AI summary generator could crash on missing content and did not provide enough structured evidence for diagnosis | Status: closed in 1.1.0-beta.1 maintenance; actual G
- F-67 | Medium | CI diagnostics / contract drift | Capability-suite failures could be mislabeled as formatting failures, obscuring the actual assertion failures | Status: fix in 1.1.0-beta.1 maintenanc
- F-68 | Medium | Legacy analysis | Windows legacy analyzer lacked PE imports and structural framework signatures | Status: closed in 1.1.0-beta.2 (bounded static detectors; ground-truth calibration rem
- F-69 | Medium | Compatibility diagnosis | Runtime/graphics dependency candidates ignored PE import-table evidence | Status: closed in 1.1.0-beta.2 (selected imports; OS API availability tables remain 
- F-70 | High | Authorization | Declared legacy authorization was not copied into the analysis result | Status: closed in 1.1.0-beta.2 (basis, reference, declarant and declaration timestamp embedded)
- F-71 | Medium | Planning/documentation | Future platform and cross-cutting work used overlapping patch classifications, obscuring the next actionable product unit | Status: closed in documentation-onl
- F-72 | Medium | Planning/documentation | ROADMAP structure and status drift: stale A–P dependency table without Q, no working checklist for Patch M, unticked checklists for delivered patches, "closed 
- F-73 | Low | Documentation | Cross-document drift: README tool count, CAPABILITIES header and MCP row, mixed Windows tables, GITHUB.md action pins, duplicated ARCHITECTURE sentence, unstructured MCP.m
- F-74 | Medium | Planning | Approved tasks (R-10, R-11, R-12, R-14, R-15, R-20 and others) stayed assigned to completed patches with no recorded delivery | Status: closed in documentation-only consolid
- Statuses were corrected where the evidence already existed: F-19, F-34…F-37, F-39 and F-41 are closed by the green A–D closure run 42775483864 (Audit 7); F-33 is partly closed (F-16 closed in 1.0.1; R
- F-76 | High | Legacy authorization | M/N execution, capture/replay, preservation, migration and calibration library APIs could be called without the shared legal authorization declaration; some calibr
- F-77 | Medium | Calibration corpus policy | Calibration manifests did not enforce hash/source/license provenance for operator samples and could accept unexpected embedded payload fields | Status: clos
- F-78 | Medium | Roadmap/documentation drift | Architecture still said M was open; N's debt summary implied R-04/R-10/R-11 and all G/H portions were closed despite explicit residuals; no M/N G/H status
- F-79 | Medium | Similarity evidence | `ghidra-similarity` returned a zero score with zero confidence when no BSim database was configured, which could be mistaken for a measured dissimilarity | Status
- F-80** — format gate passes (109 TypeScript files). Status: closed in 1.3.10.
- F-81** — summary regression test and green summary job. Status: closed in 1.3.10.
- F-82 / F-84** — Windows helper protocol and idle-helper unref. Status: closed in 1.3.9 / 1.3.10; final verification on 43172993614.
- F-83 | Medium | CI / Linux Node 22 | Capability suite exited with timeout/cancellation classification; available failure brief does not identify the check | Status: open, not reproduced in the green f
- F-82 / F-84** — Windows helper protocol and idle-helper unref. Status: closed in 1.3.9 / 1.3.10; final verification on 43172993614.
- F-85 | Low | Documentation | Drift after 1.3.10: CAPABILITIES labelled Patch M in progress; ROADMAP debt register had a contradictory G-01…G-10 row; Status at a glance cited superseded run IDs; MCP/AR
- F-86 | Low | Supply chain (dev) | `npm ci` reports 4 moderate advisories in the full tree (minimatch via Stryker, qs via typed-rest-client); production audit (`--omit=dev`) is clean | Status: open; de
- Docs | **F-87** | CAPABILITIES intro still cited 1.3.10 / `78a47fd` — **closed in this audit**
- Process | **F-88** | `os: all` run ID for O close not yet pasted by maintainer — still open
- F-89: `src/index.ts`, `src/legacy-android-behavior.ts` and `tests/legacy-android.test.ts` drifted from the TypeScript printer; the multi-line export/import would print as 190/167-character lines, so t
- F-90: `DOCUMENTED_TOOLS` in `tests/capabilities-suite.ts` omitted `collect_android_device_observations` (position after `analyze_legacy_android`), failing four MCP and Legacy Android checks (64 ≠ 63).
- F-91: the device-text assertions in `tests/legacy-android.test.ts` and `tests/capabilities-suite.ts` required length ≤ 4096, contradicting the documented `wrapUntrusted` marker contract (`tests/untrus
- F-92: the workflow declared no default shell. On Windows runners `run` steps use PowerShell, which cannot parse the bash group redirection, `KNIP_DISABLE_RAW_TRANSFER=1 npm …` prefix or `${!check}` ex
- F-93: the mutation job appended `ci-logs/mutation-report.json` (2.6 MB) to the step summary, which GitHub limits to 1 MiB. It now pipes the Markdown table from `tests/mutation-summary.mjs` into the su
- F-94: `npm run verify` passed `--test-timeout=90000`. Node 22 applies that limit to the test file as a whole, so the cumulative run time counts, not each check. On Windows the suite needs about 92 s (
- F-85 | Low | Documentation | Drift after 1.3.10: CAPABILITIES labelled Patch M in progress; ROADMAP debt register had a contradictory G-01…G-10 row; Status at a glance cited superseded run IDs; MCP/AR
- G-02 | **High** | Old formats and technologies are not recognized | Legacy formats and toolchains in the ordered product patches (see the roadmap) | M
- G/H partial | G-03…G-06, G-10, H-03, H-08, H-09 | Shared M–Q dimensions
- G-04 | **High** | Behavior preservation cannot be shown | Behavior capture and replay: inputs, outputs, files, registry/preferences, network, UI events, time and random control, code coverage, normali
- G-05 | **High** | A rewritten function cannot be checked against the original | Equivalence lab: emulate or run the original function and the replacement on the same large input sets, differential and
- G/H partial | G-03…G-06, G-10, H-03, H-08, H-09 | Shared M–Q dimensions
- G-07 | Medium | No scope and legal policy | Authorized-use policy, handling of copy protection, dongles and licenses, user-supplied OS images; first item of patch M | M
- G-08 | Medium | Platform priority is not encoded | Product patch order is strict: nothing for a later patch starts before the current patch passes its end-to-end trial | M–P
- Closed against P plan (docs 1.5.21):** multi-OS run ID; MCP docs contract; L0 reference trials (R-15 L0 share via capability suite); provider registration; install/clear gates; works/fails matrix; inv
- F-85 | Low | Documentation | Drift after 1.3.10: CAPABILITIES labelled Patch M in progress; ROADMAP debt register had a contradictory G-01…G-10 row; Status at a glance cited superseded run IDs; MCP/AR
- H-01 | **High** | Hypotheses have no storage that keeps them apart from facts | Hypothesis ledger with provenance, confidence, status and the promotion rule | D
- H-02 | **High** | Fact category 3 says hypotheses are not stored; the proposal added a conflicting category | Redefine category 3; `kind: "hypothesis"` in MCP output | D
- G/H partial | G-03…G-06, G-10, H-03, H-08, H-09 | Shared M–Q dimensions
- H-04 | Medium | Deterministic facts presented as analogies | Delphi, MFC, VB6, toolchain and documented-format detectors first; analogy tag with confidence | M
- H-05 / H-10:** the shared authorization gate now protects Windows/Linux calibration, execution-environment runs, works/fails matrices, behavior observation/capture/replay, preservation reports and mig
- H-06:** calibration manifests now reference files only, reject embedded payload fields, constrain relative paths to the manifest directory, and require a valid SHA-256, source and license for every en
- H-07 | **High** | Synthesis of unreadable code cannot be verified | Oracle rule; no level above L0 without an oracle; provenance for generated code | N, P
- G/H partial | G-03…G-06, G-10, H-03, H-08, H-09 | Shared M–Q dimensions
- F-62 | Low | Agent | No H-09 prompt scoring | Status: closed in 1.0.1 (lite eval harness)
- Scope.** Close the remaining M/N governance gap identified while reviewing G-01…G-10 and H-03…H-10, enforce corpus provenance in calibration manifests, add meaningful calibration error metrics, and re
- Not delivered / not claimed.** No function-level equivalence lab; no full environment prepare/snapshot/restore/trace lifecycle; no registry/network/UI/audio/time/randomness capture or original-code co
- R-02 (N/Linux) | Medium | Untrusted content | ELF strings and related Linux analysis metadata were not explicitly wrapped at the library boundary | Status: N/Linux portion closed in 1.3.6; hostile ELF
- R-05 / F-33 (available part)** — Biome, jscpd, knip and quality:static are CI-gated; R-03 check ✅ on all six cells. Status: closed in 1.3.10.
- F-78 | Medium | Roadmap/documentation drift | Architecture still said M was open; N's debt summary implied R-04/R-10/R-11 and all G/H portions were closed despite explicit residuals; no M/N G/H status
- R-05 / F-33 (available part)** — Biome, jscpd, knip and quality:static are CI-gated; R-03 check ✅ on all six cells. Status: closed in 1.3.10.
- F-24 | Medium | Quality | R-06 closed while 186 lines exceeded 140 characters; the size gate counted lines, not their length | Status: closed in 0.2.0-beta.7, A–D closure
- R-07 | Medium | MCP contract | Tool documentation was maintained separately from the registry and could drift | Status: closed in 1.3.6; generated tool table and CI drift check
- R-08 | Medium | Agent integration | MCP prompts/resources and setup | Status: partial in 1.0.0 (core shipped; full H-09 later)
- F-28 | Low | Docs | Audit statuses for F-07, F-11, F-12, F-17, R-06 and R-09 were out of date or outside the audit list | Status: closed in 0.2.0-beta.7, A–D closure
- F-78 | Medium | Roadmap/documentation drift | Architecture still said M was open; N's debt summary implied R-04/R-10/R-11 and all G/H portions were closed despite explicit residuals; no M/N G/H status
- F-78 | Medium | Roadmap/documentation drift | Architecture still said M was open; N's debt summary implied R-04/R-10/R-11 and all G/H portions were closed despite explicit residuals; no M/N G/H status
- F-74 | Medium | Planning | Approved tasks (R-10, R-11, R-12, R-14, R-15, R-20 and others) stayed assigned to completed patches with no recorded delivery | Status: closed in documentation-only consolid
- R-13, R-16, R-17 | Status: closed (R-13 and R-17 in 0.2.0-beta.6, R-16 in 0.2.0-beta.3)
- F-74 | Medium | Planning | Approved tasks (R-10, R-11, R-12, R-14, R-15, R-20 and others) stayed assigned to completed patches with no recorded delivery | Status: closed in documentation-only consolid
- R-15 (N/Linux) | Low | Reference trials | Linux reference trials had no checked-in golden expectations or dedicated manual workflow | Status: N/Linux portion closed in 1.3.6; M/O/P/Q portions remain o
- R-13, R-16, R-17 | Status: closed (R-13 and R-17 in 0.2.0-beta.6, R-16 in 0.2.0-beta.3)
- R-13, R-16, R-17 | Status: closed (R-13 and R-17 in 0.2.0-beta.6, R-16 in 0.2.0-beta.3)
- R-18 | Low | Distribution | server.json / setup path | Status: partial in 1.0.0
- R-19 (macOS) | Medium | Processes / macOS | Sampling forked a full-table `ps` per sample; debt named `libproc` | Status: closed in 1.3.11 for the stated goal (no full-table read on inspect/sample). Tr
- F-74 | Medium | Planning | Approved tasks (R-10, R-11, R-12, R-14, R-15, R-20 and others) stayed assigned to completed patches with no recorded delivery | Status: closed in documentation-only consolid
- Open finding R-21.** A real Gemini-generated candidate, full isolated build/test/metric run, CI-triggered remote revert and post-revert verification remain untested. evolution_enabled remains false.
- R-25 | Low | Docs | ROADMAP/ARCHITECTURE lagged implemented providers and MCP tools | Status: closed in 0.4.1, A–I-closed (doc revision)

## Older audits (titles only; full text in the archive)

- Audit 91 — 2026-12-10 — Package 1 exact-SHA verification and G5 telemetry routing fix
- Audit 90 — 2026-12-10 — Four-package delivery contract and Package 1 verification hardening
- Audit 89 — 2026-12-09 — Patch Q Environment Registry and unified L0–L3 preservation foundation
- Audit 88 — 2026-12-09 — Preparatory TRACE T4 Git-history `/why` adapter
- Audit 87 — 2026-12-09 — Package 1 stabilization and integration review
- Audit 86 — 2026-12-09 — Full exact-SHA matrix, rollback guard and sleep acceptance
- Audit 85 — 2026-12-09 — Structured compatibility contradiction analysis
- Audit 84 — 2026-12-09 — Preparatory TRACE T4-03 Bayesian bisect evaluator
- Audit 83 — 2026-12-09 — TRACE T0-07 preliminary remote-gate cost measurement
- Audit 82 — 2026-12-09 — Preparatory TRACE T4-01 toy-world engine
- Audit 81 — 2026-12-09 — Preflight Pyflakes coverage and CI trigger parity
- Audit 80 — 2026-12-09 — Evidence signature terminal binding
- Audit 79 — 2026-12-09 — TRACE T0-05 status reconciliation and documentation version sync
- Audit 78 — 2026-12-09 — Repeated GROUND G3/G4 accelerated acceptance
- Audit 77 — 2026-12-09 — TRACE T2-03 candidate gate foundation
- Audit 76 — 2026-12-09 — GROUND accelerated G3/G4 exact-SHA acceptance
- Audit 75 — 2026-12-09 — GROUND G2-06 acceptance
- Audit 74 — 2026-12-09 — Package 1 stabilization and Package 2 G2-06 kickoff
- Audit 73 — 2026-12-09 — Aether state, ledger, coverage and delivery hardening
- Audit 72 — 2026-12-09 — Aether state integrity, graph coverage, ledger growth and documentation boundaries
- Audit 71 — 2026-12-09 — M-01 calibration fixture alignment
- Audit 70 — 2026-12-09 — M-01 build-time noise and control-window depth
- Audit 69 — 2026-12-08 — G5-01 budgeted measurement planner
- Audit 68 — 2026-12-08 — Separate same-code control sample floor
- Audit 67 — 2026-12-08 — M-04/M-06 calibration window increase
- Audit 66 — 2026-12-08 — Minimum iteration gates and 20-run G4 negative control
- Audit 65 — 2026-12-08 — Critic v2 shadow implementation (2.0.106)
- Audit 64 — 2026-12-08 — TRACE T0 navigation and path-policy checkpoint
- Audit 63 — 2026-12-08 — TRACE navigation and T0 initiation
- Audit 62 — 2026-12-08 — Autonomous execution continuity and durable checkpoint (2.0.66)
- Audit 61 — 2026-12-07 — Encrypted KV conversation storage (2.0.38)
- Audit 60 — 2026-12-07 — Gemini fallback budget accounting (2.0.37)
- Audit 59 — 2026-12-07 — Private chat security and memory isolation (2.0.36)
- Audit 58 — 2026-12-07 — Cognitive integration tests (2.0.35)
- Audit 57 — 2026-12-07 — Jina Reader source extraction (2.0.34)
- Audit 56 — 2026-12-07 — Chat OAuth scope and CI path coverage (2.0.33)
- Audit 55 — 2026-12-07 — Authenticated private chat transport (2.0.32)
- Audit 54 — 2026-12-07 — Jina Reader SSRF guard (2.0.31)
- Audit 53 — 2026-12-07 — Memory and hypergraph grounding (2.0.30)
- Audit 52 — 2026-12-07 — Gemini cascades and explicit web retrieval (2.0.29)
- Audit 51 — 2026-12-07 — Full chat interface rebuild (2.0.26)
- Audit 50 — 2026-12-07 — Chat readability (2.0.24)
- Audit 49 — 2026-12-07 — Slash-command handling (2.0.23)
- Audit 48 — 2026-12-07 — Owner chat and Gemini key detection (2.0.22)
- Audit 47 — 2026-12-07 — Owner Console popup handoff (2.0.21)
- Audit 46 — 2026-12-07 — Evolution safety test import repair (2.0.21)
- Audit 45 — 2026-12-07 — Aether Owner Console PWA (2.0.20)
- Audit 44 — 2026-12-07 — Dual Gemini API key wiring (2.0.19)
- Audit 43 — 2026-12-07 — Evolution Git safety tests (2.0.18)
- Audit 42 — 2026-12-07 — Isolated Aether evolution safety pipeline (2.0.17)
- Audit 41 — 2026-12-07 — Aether hypothesis planning and config correction (2.0.16)
- Audit 40 — 2026-12-07 — Structured memory actions and sleep reflection (2.0.15)
- Audit 39 — 2026-12-07 — Gemini owner-message integration (2.0.14)
- Audit 38 — 2026-12-07 — Aether cognitive subsystem baseline (2.0.13)
- Audit 37 — 2026-11-13 — Full audit-2.0.5 cleanup (2.0.7)
- Audit 36 — 2026-11-13 — audit-2.0.5 remediation (2.0.6)
- Audit 35 — 2026-11-13 — 2.0.1 repair of red 2.0.0 (compile + format)
- Audit 34 — 2026-11-13 — Patch P closed (1.5.22)
- Audit 33 — 2026-11-13 — Patch P green baseline 1.5.20 / docs close 1.5.21
- Audit 32 — 2026-11-12 — Capability suite timeout on Windows Node 22 (1.5.10)
- Audit 31 — 2026-11-12 — Nightly Full Verification repair, Windows red (1.5.9)
- Audit 30 — 2026-11-12 — CI repair of 1.5.7 (1.5.8)
- Audit 29 — 2026-11-12 — Patch P step 6 MCP integration and manual deep verification (1.5.7)
- Audit 28 — 2026-11-12 — Patch P step 6: bounded Android device observations (1.5.6)
- Audit 27 — 2026-11-12 — Debt register 1.4.2; Patch P steps 0–1 start (1.5.0)
- Audit 26 — 2026-11-12 — Patch O closed; green matrix on 1.4.2 (documentation)
- Audit 25 — 2026-11-12 — O step 0: macOS single-PID process path (1.3.11)
- Audit 24 — 2026-11-12 — Documentation sync after green 1.3.10 matrix (no product code change)
- Audit 23 — 2026-11-11 — Windows helper protocol recovery and Linux Node 22 timeout (1.3.9)
- Audit 22 — 2026-11-11 — CI formatting recovery and failure aggregation (1.3.8)
- Audit 21 — 2026-11-11 — M/N cross-cutting governance and roadmap verification (1.3.7)
- Audit 20 — 2026-11-11 — Patch N carry-over debt increment (1.3.6)
- Audit 19 — 2026-11-11 — Roadmap and documentation consolidation (documentation-only)
- Audit 18 — 2026-11-10 — Product roadmap and architecture coherence (documentation-only)
- Audit 17 — 2026-11-10 — Patch M1 Windows detector expansion (1.1.0-beta.2)
- Audit 16 — 2026-11-10 — Capability/MCP contract drift and CI diagnosis (1.1.0-beta.1 maintenance)
- Audit 15 — 2026-11-10 — CI AI summary reliability and diagnostic depth (1.1.0-beta.1 maintenance)
- Audit 14 — 2026-11-10 — Patch M initial Windows slice (1.1.0-beta.1)
- Audit 13 — 2026-11-10 — Hygiene 1.0.1 (R-03, F-16, R-05 partial, H-09 lite)
- Audit 12 — 2026-11-10 — Release 1.0.0 and Patch L core
- Audit 11 — 2026-11-10 — Patch K (1.0.0-beta.1)
- Audit 10 — 2026-11-10 — Patch J completed (0.5.0-beta.2)
- Audit 9 — 2026-11-10 — Patch J first vertical slice (0.5.0-beta.1)
- Audit 8 — 2026-11-10 — Patches E–I implemented (0.3.0-beta.1 → 0.4.1)
- Audit 7 — 2026-11-10 — A–D closure verified green (0.2.0-beta.8)
- Audit 6 — 2026-11-10 — A–D closure run of 0.2.0-beta.8 (red cells without a report)
- Audit 5 — 2026-11-10 — CI evidence for 0.2.0-beta.7 (A–D closure, Windows)
- Audit 4 — 2026-11-10 — closure review of patches A–D (0.2.0-beta.6)
- Audit 3 — 2026-11-09 — AI hypothesis engine and pattern-based archaeology proposals (design audit)
- Audit 2 — 2026-11-09 — product goal versus roadmap (goal-gap audit)
- Audit 1 — 2026-11-09 — baseline `reverse-0-2-0-green` (0.2.0-beta.1, Patch B done)
- Implementation status after 0.2.0-beta.6
- Maintenance note — full-matrix confirmation (2026-11-11)
- Maintenance note — Patch M release 1.2.0 (2026-11-11)
- Maintenance note — Patch N release 1.3.5 (2026-11-11)
- Maintenance note — release 1.3.10 (2026-11-12)
- Maintenance note — release 1.3.10 verification (2026-11-12)
- Audit 51 — Mobile owner chat usability (2026-12-07)
