# AETHER Iteration Readiness

## Purpose

Replace elapsed-time-based development readiness with evidence-backed Verification Iterations. Progress is communicated as remaining tasks and remaining iterations. No assistant should report an elapsed-time countdown for development completion or gate closure.

## Package execution rule

All R&A work is delivered in six packages defined by root [NEXT.md](../NEXT.md). Within a package, assistants implement all planned product-code changes and run the maximum feasible number of independent verification iterations in parallel. They continue safe work while CI runs and do not close the package or end the work while executable tasks, feasible iterations or exact-SHA CI remain open. Product changes land directly on `main`; branches are only for isolated tests and experiments. New tasks are appended to the end of `NEXT.md`. A package closes only with complete task/iteration evidence and green required CI on the exact final SHA; manual owner acceptance remains an explicit external blocker.

## Seven architectural decisions

1. **No elapsed-time countdowns.** Elapsed-time units and cron frequency are not development completion units.
2. **Verification Iteration is the unit of work.** Each iteration is a named scenario with a unique iteration ID and run ID, pinned source SHA, expected outcome, evidence IDs and canonical evidence digest.
3. **Gate completion is evidence-driven.** A scenario counts only when it passed, the independent Critic approved it, the evidence integrity proof verifies, and its source/evidence bindings are valid. Duplicate IDs, malformed records, missing evidence and conflicting outcomes fail closed.
4. **Logical time accelerates only simulatable behavior.** Timer, expiry and schedule logic can use a deterministic virtual clock. The evidence record must say time_model=logical.
5. **Real time is retained only as a test property, not a countdown.** Storage reopen, process restart, crash/WAL recovery and backup/restore are tested against real infrastructure. They count as completed scenarios, never as elapsed days.
6. **Adaptive iteration planning.** Each gate publishes missing scenario IDs, next recommended iterations, completed/required counts and iterations remaining. The plan is recomputed from current evidence; no arbitrary duration estimates.
7. **Safety remains independent.** The iteration engine and dashboard cannot change autonomy, enable candidate execution or grant owner authority. evolution_enabled=false stays in force until all launch gates pass and the owner separately authorizes activation.

## Verification Iteration contract

A manifest uses schema aether-iteration-manifest@1 and contains:

- gate: gate ID bound into the manifest.
- iterations[]: one record per scenario execution.
- iteration_id and run_id: unique identifiers.
- scenario_id: one of the gate's registered scenarios.
- status=passed: only passed iterations count.
- base_sha: exact 40-character source commit SHA.
- evidence_ids[] and evidence_sha256: evidence references and 64-character digest.
- critic: status=passed, independent=true, a Critic identity, and its own distinct successful run ID bound to the same source SHA and evidence digest. A Critic run may not be the scenario run or the manifest-collector run.
- integrity: verified Ed25519 or HMAC-SHA256 proof, signer fingerprint and signature reference.
- time_model: logical or real, according to the scenario contract.

G7 additionally requires owner_verified=true and a verifiable run_ref.

## Initial scenario catalogs

| Gate | Required unique scenario iterations | Required count |
|---|---|---:|
| G3 | graph invariant replay; structural evidence coverage; confidence drift detection; contradiction detection; stale-node handling; independent graph rebuild; same-SHA reproducibility | 7 |
| G5 | shadow selection determinism; selection-authority isolation; owner-priority safety; shadow overhead bound; capacity/overlap; drive-comparison replay; pipeline-failure refusal; live runtime-safety guard | 8 |
| G7 | logical-time retention expiry; real storage reopen; process restart recovery; crash/WAL recovery; backup restore; corruption detection; evidence tamper detection; storage-growth bound; same-SHA replay reproducibility | 9 |
| TRACE T2-03 | valid candidate; missing preregistration; altered intent; changed base SHA; missing evidence; incorrect metric; Critic rejection | 7 |
| TRACE T2-04 | three probation cycles, each pinned to a distinct source SHA | 3 |

The G7 real-infrastructure scenarios require time_model=real. Logical-time expiry requires time_model=logical. Passing simulated expiry cannot close any real-storage scenario.

## Implementation and reporting

- Evaluator: aether/core/iteration_verification.py.
- Gate integration: aether/core/launch_gates.py.
- CLI report: aether --mode launch-gates.
- State manifests: aether/state/g3_iteration_acceptance.json, g5_iteration_acceptance.json, and g7_iteration_acceptance.json.
- Report fields: pending_tasks, pending_gates, remaining_iterations, iterations_not_yet_estimated, iteration_inventory_complete, tasks_remaining, iterations_required, iterations_completed, iterations_remaining, missing_scenarios, and next_iterations. `remaining_iterations` is the exact sum of registered missing scenarios; un-decomposed work is listed in `iterations_not_yet_estimated` and must never be shown as zero iterations. The assistant reports both values and the tasks needed to define the missing scenario inventory.

For gates whose scenario inventory is not yet defined, first create the task/scenario breakdown. Do not invent a numeric iteration estimate. Until that breakdown exists, the report counts the open task separately and leaves its iteration estimate unassigned.

## Reporting rule for all AI assistants

Use formulations such as:

- "Осталось закрыть 6 задач и выполнить 14 verification iterations."
- "G7: выполнено 3 из 9 итераций; осталось 6."
- "Следующая итерация: backup_restore с реальным восстановлением из резервной копии."

Never give a time-based development countdown; state the remaining tasks and verification iterations. When a real infrastructure test has a time-dependent behavior, describe the scenario to execute and its evidence requirements, not a elapsed-time countdown.


## Owner decision and test-evolution boundary — 2026-12-10

The owner has explicitly authorized all previously discussed approval stages and commencement of controlled test evolution. The authorization is recorded in `NEXT.md` and does not authorize production autonomy. The isolated test lane uses `test_evolution_enabled=true` while global `evolution_enabled=false`; candidate refs are disposable, exact-SHA remote checks are required, and cleanup must be verified. A T0-07 sample counts only with successful candidate publication, independent Critic evidence, all four successful remote checks, verified ref cleanup, and proof that the candidate did not enter `main`.

The installed PWA manual acceptance was explicitly reported PASS by the owner; this does not substitute for G6 automated scenarios or exact-SHA CI.
