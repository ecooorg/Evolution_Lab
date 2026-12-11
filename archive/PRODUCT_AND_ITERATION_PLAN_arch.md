# Product and Verification Iteration Plan

**Repository:** `ecooorg/Aether_Reverse`  
**Delivery branch:** `main`  
**Authoritative queue:** [root NEXT.md](../NEXT.md)  
**Product scope:** Reverse maintenance and Patch Q residuals; Aether GROUND and TRACE.  
**Safety baseline:** global `evolution_enabled=false`; G5 remains shadow; owner-authorized test candidate execution is confined to disposable refs and verified cleanup; production/mainline candidate publication and autonomy promotion remain disabled.

## Package execution contract

Development is delivered in six ordered packages defined by `NEXT.md`. Within the active package, implement all planned product-code changes and run the maximum feasible number of independent verification iterations in parallel. Continue safe work while CI runs; do not exit or close the package while executable tasks, feasible iterations, documentation or exact-SHA CI remain open. Product changes go directly to `main`; branches are only for isolated tests and experiments. New tasks are appended to the end of `NEXT.md`.

A package closes only after all executable tasks and feasible iterations are complete, documentation/version/changelog are synchronized, and required CI is green on the exact final SHA. Manual owner actions and explicit owner decisions are external blockers; never infer or fabricate them.

## Current delivery health

Latest mainline delivery checkpoint (SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`; documentation reconciliation continues in subsequent commits):
- Structure `48511531235`, Capabilities `48511531300`, Supply chain `48511531470`: success.
- Owner Console Pages `48511531273` and private chat Worker deploy `48511531099`: success. The Worker deploy job completed successfully, including deployment/configuration. The owner subsequently confirmed installed-PWA OAuth and private send/reply acceptance as PASS; deployment evidence and owner acceptance are tracked separately.
- The PWA chat polling fix is live: sequential 10-second polling, stable-ID/signature incremental DOM reconciliation, scroll-position preservation and explicit jump-to-new-messages control.
- Aether CI, Aether measurement, Aether Sleep/dispatch and accelerated G3/G4 have not yet been shown green on this exact final documentation SHA. The most recent accelerated G3/G4 run `48490179256` passed 7/7 graph evaluations but failed G4 noise/same-code controls for M-04/M-05/M-06; thresholds remain CV ≤ 0.10.
- G3 registered signed/Critic-reviewed scenario iterations, G5 eight scenarios, G7 nine scenarios, G6 installed-PWA acceptance is owner-confirmed PASS (OAuth, private send/reply, history/scroll and no public Issue/comment fallback); Ed25519 keypair configuration is owner-reported complete, while signed scenario evidence remains open.

A green workflow on a different SHA does not close a current exact-SHA gate. Do not relax thresholds or infer owner approval.

## Seven Priority 1 execution streams

| ID | Deliverable | Required verification | Safety boundary |
|---|---|---|---|
| P1.1 | Typed/stable launch-readiness contract; malformed, empty, partial and complete inventory behavior | Unit tests for gate shape, counts, unestimated work, next iterations and diagnostic-only fields | Read-only; no authority |
| P1.2 | G5 report lifecycle keyed to exact workflow run and SHA | G5/G6/G7 iteration outcomes now route to telemetry; exact run/SHA lookup tests added; missing/duplicate report, upstream failure, push skip and exact-SHA dispatch rerun required | Shadow only |
| P1.3 | G7 retention and real recovery evidence | Reopen, restart, WAL/crash, backup restore, corruption/tamper, growth and replay fixtures; subprocess WAL-recovery, SQLite backup/restore and telemetry persistence regressions are now added | Read-only |
| P1.4 | Privacy-safe accessible G6 dashboard and browser acceptance | Deterministic browser-contract harness is added to preflight/Aether CI; owner-recorded installed-PWA acceptance is PASS | No inferred owner approval |
| P1.5 | Documentation parity across roadmap, capability, architecture, stage and operational docs | Structure/link/capability checks and exact run references | No authority change |
| P1.6 | Ed25519 iteration manifest signing and pinned trust-anchor verification | Positive/negative signature tests; owner-provisioned Actions secret/variable; exact-SHA signed scenario run | No embedded trust anchors; no private key in Git |
| P1.7 | Private Worker chat transport and stable PWA chat experience | Worker/Pages deploy smoke; exact-SHA CI; owner OAuth and private send/reply acceptance | No public Issues fallback; private messages remain private |

These seven streams and P0.6 exact-SHA stabilization are Package 1 work in `NEXT.md`.

## Remaining task inventory

The complete task-level inventory is maintained in [NEXT.md](../NEXT.md):
1. Package 1 — mainline reliability, P1.1–P1.5, P0.6 and GROUND G3–G7 iterations.
2. Package 2 — TRACE T0–T2 evidence, T1/T2 iterations, probation and T3 launch prerequisites.
3. Package 3 — TRACE T3–T8 research, calibration, safety and phase acceptance.
4. Package 4 — Reverse Patch Q residuals, platform oracles and carry-over debt.

Iteration counts are only assigned to registered scenarios. G4, T0-08/09, T2-04+ and T3–T8 remain unestimated until their scenario inventories are registered. Scheduled workflow frequency is not a readiness unit.

## Definition of done for each package

1. Every executable product task is implemented with a regression that fails without the behavior.
2. All feasible independent verification iterations are executed; scenario evidence binds a unique ID, run ID, exact source SHA, evidence digest, independent Critic and integrity proof where required.
3. Required exact-SHA CI is green. Failed and skipped checks remain visible and cannot count as passed.
4. Product docs, `NEXT.md`, roadmap, capabilities, architecture, changelog and version metadata agree.
5. No protected path, allowlist, Critic threshold, owner authorization rule or autonomy level is relaxed.
6. Manual owner actions are recorded as external blockers until the owner supplies verifiable evidence; no package is marked complete on an inferred acceptance.


## Package 1 current blockers and delivered foundations — 2026-12-10

- P1.1 and P1.2 implementation and regression contracts are already present; exact-SHA rerun is still required after the final package changes.
- P1.3 has unit/regression coverage for WAL crash recovery, backup/restore, telemetry persistence, corruption fail-closed behavior and storage integrity. It does not yet have the nine unique signed/Critic-reviewed G7 scenario records or a completed measured growth/tamper evidence run.
- P1.4 automated privacy/accessibility/browser-contract coverage is present. Installed-PWA owner acceptance is recorded as PASS by the owner; automated coverage/trust scenarios and exact-SHA CI remain separate gates.
- P1.5 documentation reconciliation now includes SECURITY, AETHER_OPERATIONS, AETHER_ARCHITECTURE, ARCHITECTURE and the GROUND phase journal; remaining TRACE/operational stale-claim review and exact-SHA docs checks are still required.
- P1.6 Ed25519 verifier/signer and positive/negative unit tests exist. Owner reports the paired Actions secret `AETHER_ITERATION_SIGNING_PRIVATE_KEY` and variable `AETHER_ITERATION_TRUSTED_PUBLIC_KEY` configured; source workflows still need real scenario artifact producers and exact-SHA signed-manifest acceptance.
- P1.7 private Worker and Pages deployments succeeded on SHA `42ffbdbf7ba4bf399060b7907dc48a78306638a3`. The owner-confirmed OAuth and private send/reply round-trip is PASS; exact-SHA CI remains a separate gate.
- `evolution_enabled=false`; G5 remains shadow. No deployment, dashboard, or manifest verifier grants authority.


## Pinned-runner G4 acceptance checkpoint — 2026-12-10

On code SHA `6a0ba6bac0731b7eb499422dea9ffa7589bf6bff`, accelerated acceptance `48518198484` passed G3 7/7, calibrated all eight G4 metrics and passed the same-code no-change control. The G4 workflow now pins `ubuntu-24.04`; `max_cv=0.10` and all metric thresholds are unchanged. Aether CI `48518198504` passed 391 tests; Structure `48518198416`, Capabilities default job `48518198328` and Supply chain `48518198509` passed. Full `os: all` matrix and exact-SHA Aether Sleep dispatch remain for final acceptance.


## Owner decision update — 2026-12-10

The owner explicitly confirmed in chat that all previously discussed owner confirmations and decisions are approved and unlocked, including commencement of controlled test evolution and Package 2. This is not a request to enable production autonomy: global `evolution_enabled=false`, G5 shadow, no candidate publication to `main`, and no autonomy promotion remain hard safety constraints. Controlled test evolution must use a separate isolated lane and produce auditable candidate, validation, Critic, remote-check and rollback evidence.


## Owner authorization and controlled test-evolution update — 2026-12-10

The owner explicitly confirmed in chat that all previously discussed approval stages and decisions are approved/unlocked, including commencement of controlled test evolution and Package 2. This authorization is recorded as a project decision; it does not need to be requested again.

A separate test-only switch `test_evolution_enabled=true` now routes approved hypotheses through the isolated evolution lane while global `evolution_enabled=false` remains unchanged. Candidates are published only to disposable `aether-test-evolution/<uuid>` refs, validated in the networkless sandbox, checked by the independent Critic and four exact-SHA remote workflows, then deleted with verified cleanup. A bounded scheduled runner records up to three attempts. No candidate is published to `main`, no G5 authority is changed, and no autonomous/production evolution is enabled. The first real test result remains pending.


## Previous-session failure reconciliation — 2026-12-10

Aether CI `48526083532` failed two assertions on SHA `b5b9cd04b6af29a0f28f30cbdda6683eb14357ca` because the tests still expected the owner-only signing workflow to be absent and PWA acceptance to remain unrecorded. The tests have since been updated to match the existing signing workflow and the owner's explicit PWA PASS. The first Aether CI run on the current documentation SHA is still required; the current SHA's successful Capabilities, Structure and Supply chain runs do not substitute for it.
