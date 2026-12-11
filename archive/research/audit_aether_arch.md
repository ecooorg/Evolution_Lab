> **Non-normative research material.** This file is retained for historical context. It is not a specification, requirement, owner decision or source of status. Normative contracts are in `docs/AETHER_MOTIVATION.md`, `docs/AETHER_TRACE_SPEC.md` and `docs/ROADMAP.md`.

# Aether audit — current state as of 2026-12-08

## Summary

- Production version **2.0.97**; GROUND G1 milestone **2.1.0** complete; G2 is in progress; G2-01 schema contracts are accepted on exact SHA `b05af8d8a954c626eb9905cee63b78e87697edb2` (Aether CI 48034577954, Capabilities 48034577921, Structure 48034577946, Supply chain 48034577890). G2-01 and G2-02 are done. G2-02 exact SHA `61a2de5fc85f21da8daa1ecc4a2ec4043a3fb086`: Aether CI 48036479335, Capabilities 48036479324, Structure 48036479082, Supply chain 48036479305 all passed. G2-03…G2-09 and G3–G7 remain open.
- TRACE T0–T8 have not started, except T2-07, which was moved to G1-12 and completed early under the owner's explicit authorization.
- `grounding.enabled: true` applies only in `mode: shadow`; `evolution_enabled: false`. No live evolution candidate has been created.
- All original audit findings were fixed and verified by tests, exact-SHA CI, the post-persistence ledger and an isolated real rollback drill.

## Findings and disposition

### 1. Rollback parity — fixed and verified

`aether/config/settings.yaml` is the sole source of `security.allowed_evolution_paths` and `max_changed_files`. Critic and `scripts/aether-evolution-path-policy.sh` use identical segment-aware `**` semantics; the separate Bash allowlist was removed. The regression corpus covers allowed, nested and forbidden paths. A real workflow-run rollback in `ecooorg/reverse-evolution-test` succeeded: candidate `64cc1ade59a49625dc5cd57e2e07580e48e5cbc9`, rollback run `48019109786`, revert commit `4ddffbfdcd02a15bb35c47ab84893c7c51d5c8c8`. Absence of the candidate file on remote main was verified.

### 2. Runner identity — fixed and confirmed by data

`_host()` reads `RUNNER_OS`, `RUNNER_ARCH`, `ImageOS` and `ImageVersion`; the override is retained and the local fallback is `local`. The observation contract was not expanded. The real ledger contains `gh-linux-x64-ubuntu26-20261129.15.1`.

### 3. Nightly sleep and state loss — fixed and verified

Measurements are independent; persistence and reporting occur before the final acceptance gate. After persistence, a read-only `--mode ledger` verifies three completed observations for the current SHA, expected profiles/goals and runner class. Sleep dispatch `48019937221` passed on SHA `09e255fae8a04c086ae043522eba4dc962d81ab4`; Aether CI `48019704508`, Capabilities `48019704437`, Structure `48019704400`, Supply chain `48019704471` all succeeded. IDs: `obs_742dd051eaa942e29fb2807073a4d75a`, `obs_dbcc9e5d4f6d4546aa37eebd40cefd97`, `obs_bbbe26d8a08d45b79dd4332356edee62`.

**03:00 UTC schedule:** the workflow is active and cron `0 3 * * *` is present, but Actions history contains no `schedule` event; explicit `workflow_dispatch` runs are visible. The cause has not been established. The exact-SHA dispatch-and-wait acceptance path works.

### 4. Premature authorization for live evolution — removed

`EXECUTION_STATE.md` no longer claims that advance authorization exists. D-6 requires a fresh explicit owner instruction at the final gate after ELG-1…ELG-9 and mandatory drills. Production `evolution_enabled` remains false.

### 5. Documentation drift — resolved

README points to ROADMAP; AGENTS §5 is aligned with nested tooling; D-07 records the shadow default; Architecture, Capabilities, GROUND/TRACE roadmaps, audit and execution checkpoint are synchronized. Version 2.1.0 closes G1-12.

## Owner decisions confirmed on 2026-12-08

- D-1: `Ring-Change = warn`.
- D-4: defer T7.
- D-5: preliminary ceiling — 2 candidate-verification runs/week; set the Actions-minutes budget after measurement in T0. Until then, live evolution is prohibited.
- D-6: no advance authorization for live evolution; a fresh explicit instruction is required after all launch gates.

## Next phases

1. G2-03 structural indexer: deterministic recursive TS import/export and MCP/CLI registration graph.
2. G3–G7 according to dependencies; G4 calibrates each metric's noise over repeated series, and G7 requires KPI evidence and at least 14 nights.
3. TRACE T0 after G6 (in parallel with G7); T4-01…03 may be completed earlier if their dependencies remain satisfied.
4. T3 shadow — 14 days; T8 soak — 28 days. Calendar gates cannot be replaced by code or a single CI run.

## Not claimed

- GROUND/TRACE are fully complete.
- Production autonomous evolution is enabled or authorized.
- The cause of the missing scheduled run at 03:00 UTC is known.
