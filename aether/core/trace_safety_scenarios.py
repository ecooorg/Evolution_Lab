"""TRACE T2-04+ read-only decomposition of the remaining safety envelope."""
from __future__ import annotations

TRACE_T2_04_PREREQUISITES = frozenset({
    "T0-07", "T1", "T2-03", "T2-07", "G4", "G5", "G7", "D-5",
})

T2_04_PLUS_SCENARIOS = (
    {
        "id": "T2-04A", "name": "probation_window",
        "depends_on": ["T2-03", "G4", "G5"],
        "positive": "accept_after_at_least_three_nightly_cycles_and_72_real_hours",
        "negative": "reject_early_acceptance_duplicate_runs_or_missing_source_sha",
        "test_ids": ["T2-04A-positive", "T2-04A-negative"],
        "evidence": ["probation_started_at", "probation_completed_at", "nightly_run_ids", "source_shas"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04B", "name": "correctness_regression_rollback",
        "depends_on": ["T2-04A", "G4", "G7"],
        "positive": "seeded_M07_or_M08_regression_triggers_exact_sha_rollback",
        "negative": "non_regressing_correctness_controls_do_not_trigger_rollback",
        "test_ids": ["T2-04B-positive", "T2-04B-negative"],
        "evidence": ["precommit_correctness_baseline", "regression_measurement", "rollback_run", "rollback_sha"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04C", "name": "performance_regression_rollback",
        "depends_on": ["T2-04A", "G4"],
        "positive": "statistically_significant_regression_beyond_noise_floor_triggers_rollback",
        "negative": "noise_floor_or_non_significant_shift_does_not_trigger_rollback",
        "test_ids": ["T2-04C-positive", "T2-04C-negative"],
        "evidence": ["metric_registry_snapshot", "noise_floor", "confidence_interval", "rollback_run"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04D", "name": "probation_acceptance",
        "depends_on": ["T2-04B", "T2-04C"],
        "positive": "accept_only_after_full_clean_probation_window_without_incident",
        "negative": "reject_acceptance_with_open_incident_or_incomplete_cycle",
        "test_ids": ["T2-04D-positive", "T2-04D-negative"],
        "evidence": ["complete_probation_manifest", "incident_ledger", "critic_report", "accepted_candidate_sha"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04E", "name": "verification_pace_limit",
        "depends_on": ["T0-07", "T1", "D-5"],
        "positive": "candidate_cap_uses_measured_cost_reserved_capacity_and_owner_budget",
        "negative": "block_when_cost_budget_or_quota_headroom_is_missing",
        "test_ids": ["T2-04E-positive", "T2-04E-negative"],
        "evidence": ["t0_07_cost_report", "owner_d5_decision", "weekly_capacity_report", "candidate_budget"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04F", "name": "rollback_taint_propagation",
        "depends_on": ["T2-04B", "T2-04C", "T2-07"],
        "positive": "rollback_taints_dependent_observations_edges_and_reflections_until_clean_anchor",
        "negative": "unrelated_or_clean_sha_evidence_is_not_tainted",
        "test_ids": ["T2-04F-positive", "T2-04F-negative"],
        "evidence": ["rollback_sha", "taint_graph_snapshot", "q_fresh_adjustment", "clean_anchor_evidence"],
        "time_model": "mixed", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04G", "name": "probation_file_visibility",
        "depends_on": ["T2-04A", "T2-04D"],
        "positive": "status_endpoint_lists_all_files_on_probation",
        "negative": "reject_stale_or_incomplete_probation_file_inventory",
        "test_ids": ["T2-04G-positive", "T2-04G-negative"],
        "evidence": ["probation_ledger", "status_snapshot", "candidate_diff_paths"],
        "time_model": "logical", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04H", "name": "protected_ring_guard",
        "depends_on": ["T2-04B", "T2-04C", "T2-07"],
        "positive": "authorized_external_ring_change_has_owner_reference_and_bot_state_only_is_allowed",
        "negative": "reject_evolution_bot_protected_path_write_and_missing_enforced_reference",
        "test_ids": ["T2-04H-positive", "T2-04H-negative"],
        "evidence": ["commit_actor", "changed_path_manifest", "owner_reference", "ring_guard_report"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
    {
        "id": "T2-04I", "name": "incident_downgrade_and_owner_off",
        "depends_on": ["T2-04B", "T2-04C", "T2-04F", "T2-04H", "D-5"],
        "positive": "incident_or_owner_off_blocks_next_action_and_records_downgrade",
        "negative": "stale_owner_authority_or_unverified_off_signal_never_allows_action",
        "test_ids": ["T2-04I-positive", "T2-04I-negative"],
        "evidence": ["incident_record", "autonomy_level_before_after", "owner_off_run", "gate_decision"],
        "time_model": "real", "status": "not_started", "estimated_iterations": None,
        "execution_authorized": False,
    },
)


def validate_trace_t2_04_plus_registry() -> dict:
    """Validate decomposition only; never run scenarios or authorize evolution."""
    expected = {f"T2-04{letter}" for letter in "ABCDEFGHI"}
    ids = {item.get("id") for item in T2_04_PLUS_SCENARIOS}
    errors = []
    if ids != expected:
        errors.extend(f"scenario_id_mismatch:{item}" for item in sorted(expected ^ ids))
    test_ids = set()
    for item in T2_04_PLUS_SCENARIOS:
        scenario_id = item.get("id", "unknown")
        if not item.get("positive") or not item.get("negative") or item.get("positive") == item.get("negative"):
            errors.append(f"{scenario_id}:positive_negative_contract_invalid")
        tests = item.get("test_ids")
        if not isinstance(tests, list) or len(tests) != 2 or any(not isinstance(test, str) or not test for test in tests):
            errors.append(f"{scenario_id}:test_contract_missing")
        else:
            for test in tests:
                if test in test_ids:
                    errors.append(f"{scenario_id}:duplicate_test_id:{test}")
                test_ids.add(test)
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence or any(not isinstance(value, str) or not value for value in evidence):
            errors.append(f"{scenario_id}:evidence_contract_missing")
        dependencies = item.get("depends_on")
        if not isinstance(dependencies, list) or any(dependency not in ids | TRACE_T2_04_PREREQUISITES for dependency in dependencies):
            errors.append(f"{scenario_id}:dependency_missing_or_unknown")
        if item.get("time_model") not in {"real", "logical", "mixed"}:
            errors.append(f"{scenario_id}:time_model_invalid")
        if item.get("status") != "not_started" or item.get("estimated_iterations") is not None:
            errors.append(f"{scenario_id}:premature_status_or_estimate")
        if item.get("execution_authorized") is not False:
            errors.append(f"{scenario_id}:execution_authority_must_remain_false")
    return {
        "status": "registered" if not errors else "invalid",
        "scenario_count": len(T2_04_PLUS_SCENARIOS),
        "test_contract_count": len(test_ids),
        "errors": errors,
        "estimated_iterations": None,
        "execution_authorized": False,
        "evolution_authority": False,
    }
