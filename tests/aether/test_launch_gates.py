from aether.core.launch_gates import evaluate_launch_gates


def test_launch_gate_report_is_diagnostic_and_never_grants_authority():
    report = evaluate_launch_gates()
    assert report["schema"] == "aether-launch-readiness@2"
    assert report["overall"] == "blocked"
    assert report["evolution_enabled"] is False
    assert report["evolution_authority"] is False
    assert report["candidate_execution_authorized"] is False
    assert report["pending_gates"]
    assert report["readiness_model"] == "evidence_based_iterations"
    assert report["remaining_iterations"] > 0
    assert report["pending_tasks"] >= report["pending_gates"]
    assert report["iteration_inventory_complete"] is False
    assert report["iterations_not_yet_estimated"]
    assert report["gates"]["TRACE-T3"]["evidence"]["iterations_remaining"] is None
    assert isinstance(report["next_iterations"], list)
    assert "TRACE-T1-calendar" not in report["gates"]
    assert report["gates"]["TRACE-T2-03"]["evidence"]["iterations_required"] == 7
    assert report["gates"]["TRACE-T2-04"]["evidence"]["iterations_required"] == 3
    assert len([item for item in report["next_iterations"] if item["gate"] == "TRACE-T2-03"]) == 7
    assert report["gates"]["GROUND-G6-PWA"]["manual_acceptance_required"] is True
    assert report["gates"]["TRACE-T2-03"]["status"] == "pending"



def test_launch_readiness_contract_exposes_consistent_counts_and_no_authority():
    report = evaluate_launch_gates()
    assert isinstance(report["pending_gates"], int)
    assert isinstance(report["pending_tasks"], int)
    assert isinstance(report["remaining_iterations"], int)
    assert report["pending_tasks"] >= report["pending_gates"] >= 0
    assert report["remaining_iterations"] >= 0
    assert report["iteration_inventory_complete"] == (
        len(report["iterations_not_yet_estimated"]) == 0
    )
    assert all(
        isinstance(gate_id, str) and gate_id
        for gate_id in report["pending_gate_ids"]
    )
    assert all(
        isinstance(item, dict) and isinstance(item.get("gate"), str)
        and isinstance(item.get("scenario_id"), str)
        for item in report["next_iterations"]
    )
    assert report["evolution_enabled"] is False
    assert report["evolution_authority"] is False
    assert report["candidate_execution_authorized"] is False
