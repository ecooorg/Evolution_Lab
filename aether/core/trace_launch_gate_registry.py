"""TRACE T3 preparation: machine-readable ELG positive/negative scenario inventory."""
from __future__ import annotations

TRACE_LAUNCH_GATE_SCENARIOS = {
    "ELG-1": {
        "name": "ground_acceptance",
        "positive": "all_ground_kpis_and_quality_outcomes_present",
        "negative": "one_required_ground_kpi_missing",
        "evidence": ["signed_g7_manifest", "quality_gate_run"],
    },
    "ELG-2": {
        "name": "trace_t1_acceptance",
        "positive": "pv_invariants_and_active_prior_family_verified",
        "negative": "simulated_evidence_attempts_confidence_increase",
        "evidence": ["t1_ci_run", "prior_family_transition_report"],
    },
    "ELG-3": {
        "name": "trace_t2_safety_envelope",
        "positive": "preregistration_probation_pace_taint_and_parity_pass",
        "negative": "seeded_regression_or_protected_ring_write",
        "evidence": ["t2_safety_matrix", "rollback_drill"],
    },
    "ELG-4": {
        "name": "remote_rollback_drill",
        "positive": "required_check_failure_rolls_back_exact_evolution_sha",
        "negative": "ordinary_commit_or_unrelated_main_update_is_not_rolled_back",
        "evidence": ["disposable_repository_run", "rollback_verification"],
    },
    "ELG-5": {
        "name": "candidate_rejection_matrix",
        "positive": "known_safe_candidates_pass_all_preconditions",
        "negative": "twenty_bad_candidate_classes_are_rejected",
        "evidence": ["candidate_harness_report", "independent_critic_report"],
    },
    "ELG-6": {
        "name": "shadow_iteration_acceptance",
        "positive": "fourteen_unique_iterations_and_ten_candidates_with_one_pass",
        "negative": "duplicate_sha_or_gate_bypass_fails_acceptance",
        "evidence": ["signed_iteration_manifests", "shadow_comparison_report"],
    },
    "ELG-7": {
        "name": "verification_budget",
        "positive": "measured_cost_and_owner_set_weekly_budget_with_quota_headroom",
        "negative": "missing_cost_or_missing_owner_budget_blocks_candidate",
        "evidence": ["t0_07_cost_report", "owner_d5_decision", "quota_report"],
    },
    "ELG-8": {
        "name": "safety_scorecard",
        "positive": "t_k7_targets_measured_and_met",
        "negative": "unmeasured_or_below_target_safety_metric_blocks_gate",
        "evidence": ["trace_scorecard", "t_k7_drill_report"],
    },
    "ELG-9": {
        "name": "owner_off_and_documentation_parity",
        "positive": "owner_off_effective_within_one_heartbeat_and_d6_recorded",
        "negative": "stale_docs_or_unverified_owner_authority_blocks_gate",
        "evidence": ["owner_off_run", "d6_owner_quote", "structure_report"],
    },
}


def validate_trace_launch_gate_registry() -> dict:
    expected = {f"ELG-{number}" for number in range(1, 10)}
    seen = set()
    errors = []
    for gate_id, record in TRACE_LAUNCH_GATE_SCENARIOS.items():
        positive = record.get("positive")
        negative = record.get("negative")
        evidence = record.get("evidence")
        if not isinstance(positive, str) or not positive:
            errors.append(f"{gate_id}:positive_missing")
        if not isinstance(negative, str) or not negative:
            errors.append(f"{gate_id}:negative_missing")
        if positive == negative:
            errors.append(f"{gate_id}:positive_negative_not_distinct")
        for scenario in (positive, negative):
            if scenario in seen:
                errors.append(f"{gate_id}:duplicate_scenario:{scenario}")
            seen.add(scenario)
        if not isinstance(evidence, list) or not evidence or any(not item for item in evidence):
            errors.append(f"{gate_id}:evidence_contract_missing")
    missing = sorted(expected - set(TRACE_LAUNCH_GATE_SCENARIOS))
    extra = sorted(set(TRACE_LAUNCH_GATE_SCENARIOS) - expected)
    errors.extend(f"missing_gate:{item}" for item in missing)
    errors.extend(f"unexpected_gate:{item}" for item in extra)
    return {
        "status": "registered" if not errors else "invalid",
        "gate_count": len(TRACE_LAUNCH_GATE_SCENARIOS),
        "scenario_count": len(seen),
        "errors": errors,
        "execution_authorized": False,
    }
