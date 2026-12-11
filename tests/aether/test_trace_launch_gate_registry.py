from aether.core.trace_launch_gate_registry import (
    TRACE_LAUNCH_GATE_SCENARIOS,
    validate_trace_launch_gate_registry,
)


def test_all_nine_launch_gates_have_distinct_positive_negative_scenarios():
    result = validate_trace_launch_gate_registry()
    assert result["status"] == "registered"
    assert result["gate_count"] == 9
    assert result["scenario_count"] == 18
    assert result["errors"] == []
    assert result["execution_authorized"] is False
    for number in range(1, 10):
        record = TRACE_LAUNCH_GATE_SCENARIOS[f"ELG-{number}"]
        assert record["positive"] != record["negative"]
        assert record["evidence"]


def test_launch_gate_scenario_registry_never_claims_execution():
    assert all("status" not in record for record in TRACE_LAUNCH_GATE_SCENARIOS.values())
    assert validate_trace_launch_gate_registry()["execution_authorized"] is False
