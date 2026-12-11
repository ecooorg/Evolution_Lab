import itertools

import pytest

from aether.core.evidence import confidence_from_evidence
from aether.core.trace_uncertainty import actionable, evaluate_claim_uncertainty, system_di


def _evidence():
    return [
        {"class": "E1", "origin": "DERIVED", "method": "indexer@2",
         "input_hash": "sha256:" + "a" * 64, "quality": 0.9},
        {"class": "E2", "origin": "ANCHORED", "method": "health@1",
         "input_hash": "sha256:" + "b" * 64, "quality": 0.8},
    ]


def test_nominal_prior_matches_ground_noisy_or_exactly():
    evidence = _evidence()
    expected = confidence_from_evidence(evidence)["confidence"]
    report = evaluate_claim_uncertainty(evidence)
    assert report["family"]["nominal"] == pytest.approx(expected, abs=1e-12)


def test_nominal_prior_preserves_ground_e0_cap():
    evidence = [{
        "class": "E0", "origin": "SIMULATED", "method": "llm@1",
        "input_hash": "sha256:" + "a" * 64, "quality": 1.0,
    }]
    assert evaluate_claim_uncertainty(evidence)["family"]["nominal"] == pytest.approx(0.15)


def test_family_exposes_five_priors_and_bounded_intervals():
    report = evaluate_claim_uncertainty(_evidence())
    assert set(report["family"]) == {"nominal", "conservative", "correlated", "no-model", "logit-pool"}
    assert 0 <= report["confidence_lo"] <= report["confidence_hi"] <= 1
    assert 0 <= report["psi"] <= 1
    assert 0 <= report["di"]["lo"] <= report["di"]["hi"] <= 1
    assert report["mode"] == "shadow"
    assert report["runtime_blocking"] is False
    assert report["evolution_authority"] is False


def test_correlated_prior_is_not_above_nominal_noisy_or():
    report = evaluate_claim_uncertainty(_evidence())
    assert report["family"]["correlated"] <= report["family"]["nominal"]


def test_no_model_prior_excludes_simulated_evidence():
    evidence = _evidence() + [{
        "class": "E0", "origin": "SIMULATED", "method": "llm@1",
        "input_hash": "sha256:" + "c" * 64, "quality": 1.0,
    }]
    report = evaluate_claim_uncertainty(evidence)
    assert report["family"]["no-model"] == pytest.approx(
        evaluate_claim_uncertainty(_evidence())["family"]["nominal"]
    )


def test_adding_independent_anchored_evidence_is_monotone_for_nominal():
    before = evaluate_claim_uncertainty(_evidence())["family"]["nominal"]
    extended = _evidence() + [{
        "class": "E2", "origin": "ANCHORED", "method": "health@2",
        "input_hash": "sha256:" + "d" * 64, "quality": 0.7,
    }]
    assert evaluate_claim_uncertainty(extended)["family"]["nominal"] >= before


def test_evidence_order_is_commutative_and_deterministic():
    evidence = _evidence()
    expected = evaluate_claim_uncertainty(evidence)
    for permutation in itertools.permutations(evidence):
        assert evaluate_claim_uncertainty(list(permutation)) == expected


def test_empty_evidence_is_undetermined_with_maximal_entropy_interval():
    report = evaluate_claim_uncertainty([])
    assert report["undetermined"] is True
    assert report["confidence_lo"] == 0
    assert report["confidence_hi"] == 0
    assert report["di"]["hi"] == 0.0


def test_actionable_stakes_enforce_psi_robustness_and_owner_only_s4():
    low_risk = {"psi": 0.05, "undetermined": False, "confidence": 0.8,
                "robustness": 0.97, "metric_preregistered": True}
    assert actionable(low_risk, "S0") is True
    assert actionable(low_risk, "S1") is True
    assert actionable(low_risk, "S2") is True
    assert actionable(low_risk, "S3") is True
    assert actionable(low_risk, "S4") is False
    assert actionable({**low_risk, "psi": 0.2}, "S2") is False
    assert actionable({**low_risk, "robustness": 0.89}, "S2") is False
    assert actionable({**low_risk, "metric_preregistered": False}, "S3") is False


def test_system_di_reports_high_di_fraction_and_mean_psi():
    report = system_di([evaluate_claim_uncertainty([]), evaluate_claim_uncertainty(_evidence())])
    assert report["claim_count"] == 2
    assert report["high_di_fraction"] == 0.5
    assert 0 <= report["mean_psi"] <= 1


def test_invalid_stakes_and_evidence_shapes_fail_closed():
    with pytest.raises(ValueError):
        actionable({"psi": 0}, "S5")
    with pytest.raises(ValueError):
        evaluate_claim_uncertainty({})
    with pytest.raises(ValueError):
        evaluate_claim_uncertainty([{
            "class": "E1", "origin": "UNKNOWN", "method": "x",
            "input_hash": "sha256:" + "a" * 64, "quality": 1.0,
        }])
    assert actionable({"psi": float("nan")}, "S0") is False


def test_trace_cycle_gate_accepts_seven_unique_completed_verification_iterations():
    from aether.core.trace_uncertainty import evaluate_trace_cycle_gate

    reports = [
        {"run_id": f"run-{index}", "repo_sha": f"{index:040x}",
         "status": "completed", "pv_violations": 0,
         "nominal_matches_ground": True}
        for index in range(1, 8)
    ]
    review = evaluate_trace_cycle_gate(reports)
    assert review["status"] == "ready_for_owner_review"
    assert review["cycle_count"] == 7
    assert review["distinct_run_ids"] == 7
    assert review["cycle_gate_passed"] is True
    assert review["readiness_model"] == "evidence_based_iterations"
    assert review["iterations_required"] == 7
    assert review["iterations_completed"] == 7
    assert review["iterations_remaining"] == 0
    assert review["active_mode_enabled"] is False

    authorized = evaluate_trace_cycle_gate(reports, owner_authorized=True)
    assert authorized["ready_for_owner_commit"] is True
    assert authorized["active_mode_enabled"] is False


def test_trace_cycle_gate_deduplicates_run_ids_and_rejects_conflicting_evidence():
    from aether.core.trace_uncertainty import evaluate_trace_cycle_gate

    reports = [
        {"run_id": f"run-{index}", "repo_sha": f"{index:040x}",
         "status": "completed", "pv_violations": 0,
         "nominal_matches_ground": True}
        for index in range(1, 8)
    ]
    duplicate = [dict(item) for item in reports[:6]] + [dict(reports[0])]
    assert evaluate_trace_cycle_gate(duplicate)["cycle_count"] == 6
    assert evaluate_trace_cycle_gate(duplicate)["status"] == "cycles_pending"

    conflicting = [dict(item) for item in reports]
    conflicting.append({**reports[0], "repo_sha": "f" * 40})
    assert evaluate_trace_cycle_gate(conflicting)["status"] == "undetermined"


def test_trace_cycle_gate_rejects_provenance_violations_and_nominal_drift():
    from aether.core.trace_uncertainty import evaluate_trace_cycle_gate

    reports = [
        {"run_id": f"run-{index}", "repo_sha": f"{index:040x}",
         "status": "completed", "pv_violations": 0,
         "nominal_matches_ground": True}
        for index in range(1, 8)
    ]
    violation = [dict(item) for item in reports]
    violation[2]["pv_violations"] = 1
    assert evaluate_trace_cycle_gate(violation)["status"] == "pv_violation"
    assert evaluate_trace_cycle_gate(violation)["iterations_remaining"] == 1

    drift = [dict(item) for item in reports]
    drift[4]["nominal_matches_ground"] = False
    assert evaluate_trace_cycle_gate(drift)["status"] == "nominal_mismatch"
    assert evaluate_trace_cycle_gate(drift)["iterations_remaining"] == 1


def test_trace_cycle_gate_fails_closed_on_malformed_or_incomplete_records():
    from aether.core.trace_uncertainty import evaluate_trace_cycle_gate

    assert evaluate_trace_cycle_gate([])["status"] == "cycles_pending"
    malformed = [{"run_id": "x"}] * 7
    result = evaluate_trace_cycle_gate(malformed)
    assert result["status"] == "undetermined"
    assert result["active_mode_enabled"] is False

    invalid_count = [
        {"run_id": f"run-{index}", "repo_sha": f"{index:040x}",
         "status": "completed", "pv_violations": False,
         "nominal_matches_ground": True}
        for index in range(1, 8)
    ]
    assert evaluate_trace_cycle_gate(invalid_count)["status"] == "undetermined"
