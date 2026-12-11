"""TRACE T2-03 positive/negative candidate scenario-to-test registry."""
from __future__ import annotations

from pathlib import Path

from aether.core.iteration_verification import T2_03_SCENARIOS

ROOT = Path(__file__).resolve().parents[2]

T2_03_SCENARIO_TESTS = {
    "valid_candidate": "tests/aether/test_trace_critic.py::test_t2_03_candidate_gate_requires_verified_preregistration_and_ancestor",
    "missing_preregistration": "tests/aether/test_evolution.py::test_evolution_refuses_missing_t2_preregistration_before_model_generation",
    "altered_intent": "tests/aether/test_evolution.py::test_evolution_rejects_altered_intent_before_candidate_generation",
    "changed_base_sha": "tests/aether/test_trace_preregistration.py::test_t2_pr2_requires_preregistration_commit_to_be_candidate_ancestor",
    "missing_evidence": "tests/aether/test_trace_critic.py::test_t2_03_candidate_gate_rejects_missing_evidence",
    "incorrect_metric": "tests/aether/test_trace_critic.py::test_t2_03_candidate_gate_fails_closed_on_unverified_chain_or_bad_metric",
    "critic_rejection": "tests/aether/test_trace_critic.py::test_t2_03_candidate_gate_rejects_non_ancestor_and_psi_failure",
}


def validate_t2_03_scenario_registry() -> dict:
    errors = []
    if set(T2_03_SCENARIO_TESTS) != set(T2_03_SCENARIOS):
        errors.append("scenario_inventory_mismatch")
    for scenario, node_id in T2_03_SCENARIO_TESTS.items():
        try:
            relative_path, function_name = node_id.split("::", 1)
            source = (ROOT / relative_path).read_text(encoding="utf-8")
        except (OSError, ValueError):
            errors.append(f"{scenario}:test_source_missing")
            continue
        if f"def {function_name}(" not in source:
            errors.append(f"{scenario}:test_function_missing")
    return {
        "status": "registered" if not errors else "invalid",
        "scenario_count": len(T2_03_SCENARIO_TESTS),
        "errors": errors,
        "candidate_execution_authorized": False,
        "evolution_authority": False,
    }
