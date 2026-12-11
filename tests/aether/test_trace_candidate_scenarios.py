from aether.core.trace_candidate_scenarios import (
    T2_03_SCENARIO_TESTS,
    validate_t2_03_scenario_registry,
)


def test_all_seven_t2_03_scenarios_map_to_real_positive_negative_tests():
    result = validate_t2_03_scenario_registry()
    assert result["status"] == "registered"
    assert result["scenario_count"] == 7
    assert result["errors"] == []
    assert result["candidate_execution_authorized"] is False
    assert result["evolution_authority"] is False
    assert set(T2_03_SCENARIO_TESTS) == {
        "valid_candidate",
        "missing_preregistration",
        "altered_intent",
        "changed_base_sha",
        "missing_evidence",
        "incorrect_metric",
        "critic_rejection",
    }
