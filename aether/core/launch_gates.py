"""Read-only, fail-closed GROUND/TRACE launch-gate aggregator."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from aether.config_loader import load_settings
from aether.core.metrics import load_metric_registry
from aether.core.iteration_verification import (
    G3_SCENARIOS, G7_SCENARIOS, T2_03_SCENARIOS, T2_04_SCENARIOS, load_iteration_manifest,
)
from aether.core.trace_preregistration import verify_prediction_chain
from aether.core.trace_uncertainty import evaluate_trace_cycle_gate
from aether.storage.db import connect

ROOT = Path(__file__).resolve().parents[2]


def _item(status, reason, evidence=None, manual=False):
    return {
        "status": status,
        "reason": reason,
        "evidence": evidence or {},
        "manual_acceptance_required": manual,
    }


def evaluate_launch_gates(repo_root=None):
    """Evaluate available acceptance evidence without changing modes or granting authority."""
    root = Path(repo_root or ROOT).resolve()
    settings = load_settings()
    gates = {
        "GROUND-G0": _item("documented", "baseline safety contracts are tracked in the stage roadmap"),
        "GROUND-G1": _item("documented", "read-only measurement and ledger acceptance is tracked in the stage roadmap"),
        "GROUND-G2": _item("documented", "graph schema and structural indexing acceptance is tracked in the stage roadmap"),
    }
    try:
        from aether.core.sleep_engine import _g5_codelet_iteration_status, _g6_quality_gate_report
        g3 = load_iteration_manifest(root, "g3", G3_SCENARIOS)
        gates["GROUND-G3"] = _item(
            g3["status"], "independent graph-verification scenario coverage", g3,
        )
        g5 = _g5_codelet_iteration_status(root)
        gates["GROUND-G5"] = _item(
            g5["status"], "independent shadow-selection scenarios and runtime safety evidence", g5,
        )
        quality = _g6_quality_gate_report()
        registry = load_metric_registry()
        required = sorted(registry)
        with connect() as db:
            baseline_rows = db.execute(
                """SELECT metric_id,n,noisy,created_at FROM baselines
                   ORDER BY created_at DESC"""
            ).fetchall()
        latest = {}
        for row in baseline_rows:
            latest.setdefault(row["metric_id"], dict(row))
        missing = [
            metric_id for metric_id in required
            if metric_id not in latest
            or int(latest[metric_id].get("n") or 0) < int(registry[metric_id].get("min_runs", 1))
            or int(latest[metric_id].get("noisy") or 0) != 0
        ]
        g4_passed = not missing and quality.get("status") in {"passed", "pass", "completed"}
        gates["GROUND-G4"] = _item(
            "passed" if g4_passed else "pending",
            "fresh calibrated baselines and quality gate" if g4_passed
            else "one or more metric baselines or quality-gate evidence are missing",
            {"quality_gate": quality, "missing_or_noisy_metrics": missing,
             "tasks_remaining": len(missing) if not g4_passed else 0,
             "iterations_remaining": max(1, len(missing)) if not g4_passed else 0},
        )
    except Exception as exc:
        gates["GROUND-G3/G4/G5"] = _item("undetermined", type(exc).__name__)

    # Manual acceptance is never inferred from a CI run or a static page load.
    pwa_path = root / "aether" / "state" / "g6_pwa_acceptance.json"
    pwa = {}
    try:
        pwa = json.loads(pwa_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pwa = {}
    pwa_passed = (
        isinstance(pwa, dict)
        and pwa.get("manual_acceptance") is True
        and pwa.get("owner_verified") is True
        and isinstance(pwa.get("run_ref"), str)
        and bool(pwa.get("run_ref"))
    )
    gates["GROUND-G6-PWA"] = _item(
        "passed" if pwa_passed else "pending",
        "owner-recorded manual PWA acceptance" if pwa_passed else "manual owner PWA acceptance record is absent",
        {"record_present": bool(pwa), "run_ref": pwa.get("run_ref") if isinstance(pwa, dict) else None,
         "tasks_remaining": 0 if pwa_passed else 1,
         "iterations_required": 1, "iterations_completed": 1 if pwa_passed else 0,
         "iterations_remaining": 0 if pwa_passed else 1,
         "next_iterations": [] if pwa_passed else [{"scenario_id": "manual_pwa_acceptance", "time_model": "real"}]},
        manual=True,
    )

    g7 = load_iteration_manifest(root, "g7", G7_SCENARIOS, owner_required=True)
    gates["GROUND-G7-RETENTION"] = _item(
        g7["status"],
        "logical-time retention plus real storage/recovery scenario coverage",
        g7,
        manual=True,
    )

    try:
        chain = verify_prediction_chain()
    except Exception:
        chain = {"verified": False, "reason": "prediction_chain_unavailable"}
    for phase in ("TRACE-T0-01", "TRACE-T0-02", "TRACE-T0-03", "TRACE-T0-04"):
        gates[phase] = _item("documented", "historical T0 acceptance is recorded in the stage roadmap")
    gates["TRACE-T2-01/02"] = _item(
        "passed" if chain.get("verified") is True else "pending",
        "immutable preregistration and Safety Ledger chain verifies" if chain.get("verified") is True
        else "prediction chain missing or invalid",
        chain,
    )
    gates["TRACE-T2-03"] = _item(
        "pending",
        "requires exact candidate SHA, registered intent, evidence IDs, S3 PSI and independent Critic result",
        {"pipeline_integration": "implemented_fail_closed", "candidate_trials": "not_yet_recorded",
         "tasks_remaining": 1,
         "iterations_required": len(T2_03_SCENARIOS), "iterations_completed": 0,
         "iterations_remaining": len(T2_03_SCENARIOS),
         "missing_scenarios": list(T2_03_SCENARIOS),
         "next_iterations": [
             {"scenario_id": scenario, "time_model": "real"} for scenario in T2_03_SCENARIOS
         ]},
    )

    try:
        with connect() as db:
            trace_rows = db.execute(
                """SELECT content FROM telemetry_reports
                   WHERE outcome='trace_cycle_readiness' ORDER BY created_at DESC LIMIT 100"""
            ).fetchall()
    except Exception:
        trace_rows = []
    cycle_reports = []
    for row in trace_rows:
        try:
            value = json.loads(row["content"] or "{}")
            if isinstance(value, dict):
                cycle_reports.append(value)
        except (TypeError, ValueError):
            continue
    try:
        trace_t1 = evaluate_trace_cycle_gate(cycle_reports)
    except (TypeError, ValueError):
        trace_t1 = {"status": "undetermined", "cycle_gate_passed": False}
    gates["TRACE-T1"] = _item(
        "passed" if trace_t1.get("cycle_gate_passed") is True else "pending",
        "seven unique complete cycles with zero PV violations and GROUND agreement"
        if trace_t1.get("cycle_gate_passed") is True else "TRACE T1 cycle evidence is incomplete",
        trace_t1,
    )
    gates["TRACE-T0-05"] = _item(
        "documented", "seeded-history enumeration probe has a prior exact-SHA measurement; it is not a full candidate-cycle measurement",
        {"historical_run": "48351150085"},
    )
    try:
        from aether.core.verification_cost import verification_cycle_cost_report
        cost_report = verification_cycle_cost_report()
    except Exception:
        cost_report = {"status": "undetermined", "sample_count": 0}
    cost_passed = cost_report.get("status") == "measured"
    cost_report.update({
        "tasks_remaining": 0 if cost_passed else 1,
        "iterations_required": 1,
        "iterations_completed": 1 if cost_passed else 0,
        "iterations_remaining": 0 if cost_passed else 1,
        "next_iterations": [] if cost_passed else [
            {"scenario_id": "full_candidate_verification_cycle", "time_model": "real"}
        ],
    })
    gates["TRACE-T0-07"] = _item(
        "passed" if cost_passed else "pending",
        "at least one complete candidate verification cycle has been measured"
        if cost_passed
        else "full candidate-cycle cost requires an observed end-to-end candidate cycle",
        cost_report,
    )
    gates["TRACE-T0-08"] = _item("not_started", "full verification-cost budget decision remains open",
        {"tasks_remaining": 1, "iterations_remaining": None, "iteration_inventory_defined": False})
    gates["TRACE-T0-09"] = _item("not_started", "verification-run policy and owner budget decision remain open",
        {"tasks_remaining": 1, "iterations_remaining": None, "iteration_inventory_defined": False})
    gates["TRACE-T2-04"] = _item(
        "pending", "three probation iterations on three distinct source SHAs are required",
        {"tasks_remaining": 1, "iterations_required": len(T2_04_SCENARIOS),
         "iterations_completed": 0, "iterations_remaining": len(T2_04_SCENARIOS),
         "next_iterations": [
             {"scenario_id": scenario, "time_model": "real"} for scenario in T2_04_SCENARIOS
         ]},
    )
    gates["TRACE-T2-04+"] = _item("not_started", "remaining T2 safety-envelope tasks are not accepted",
        {"tasks_remaining": 1, "iterations_remaining": None, "iteration_inventory_defined": False})
    gates["TRACE-T3"] = _item("not_started", "Evolution Launch Gates phase acceptance is not complete", {"tasks_remaining": 1, "iterations_remaining": None, "iteration_inventory_defined": False})
    gates["TRACE-T4"] = _item(
        "not_started", "T4-01/T4-03 are preparatory components only; retrodiction benchmarks and full /why acceptance remain open",
        {"tasks_remaining": 1, "iterations_remaining": None, "iteration_inventory_defined": False},
    )
    for phase in ("TRACE-T5", "TRACE-T6", "TRACE-T7", "TRACE-T8"):
        gates[phase] = _item("not_started", "phase-specific acceptance harness and scenario iterations are not yet registered", {"tasks_remaining": 1, "iterations_remaining": None, "iteration_inventory_defined": False})

    evolution_enabled = settings.get("security", {}).get("evolution_enabled") is True
    passed = [key for key, value in gates.items() if value["status"] == "passed"]
    pending = [key for key, value in gates.items() if value["status"] != "passed"]
    pending_gates = len(pending)
    pending_tasks = sum(
        max(1, int(gates[gate_id].get("evidence", {}).get("tasks_remaining", 0)))
        for gate_id in pending
    )
    remaining_iterations = sum(
        max(0, int(value["evidence"]["iterations_remaining"]))
        for value in gates.values()
        if value["status"] != "passed"
        and isinstance(value.get("evidence", {}).get("iterations_remaining"), int)
        and not isinstance(value.get("evidence", {}).get("iterations_remaining"), bool)
    )
    iterations_not_yet_estimated = [
        gate_id for gate_id, value in gates.items()
        if value["status"] != "passed"
        and value.get("evidence", {}).get("iterations_remaining") is None
    ]
    next_iterations = [
        {"gate": gate_id, **iteration}
        for gate_id, value in gates.items()
        for iteration in value.get("evidence", {}).get("next_iterations", [])
    ]
    return {
        "schema": "aether-launch-readiness@2",
        "readiness_model": "evidence_based_iterations",
        "pending_gates": pending_gates,
        "pending_tasks": pending_tasks,
        "remaining_iterations": remaining_iterations,
        "iterations_not_yet_estimated": iterations_not_yet_estimated,
        "iteration_inventory_complete": not iterations_not_yet_estimated,
        "next_iterations": next_iterations,
        "iteration_count_basis": "only explicitly registered missing scenarios; open tasks without a defined scenario inventory are reported separately",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overall": "blocked" if pending or not evolution_enabled else "ready_for_owner_decision",
        "launch_gates_passed": len(passed),
        "launch_gates_total": len(gates),
        "pending_gate_ids": pending,
        "gates": gates,
        "evolution_enabled": evolution_enabled,
        "evolution_authority": False,
        "candidate_execution_authorized": False,
        "note": "This report is diagnostic only. It never changes configuration, autonomy level or launch authority.",
    }
