"""TRACE T1 leave-one-evidence-out Critic gate; shadow-only and non-authoritative."""
from aether.core.metrics import load_metric_registry
from aether.core.trace_preregistration import (
    load_prediction_record,
    verify_prediction_ancestor,
    verify_prediction_chain,
)
from aether.core.evidence import evidence_for_edge
from aether.core.trace_uncertainty import actionable, admission_decision, evaluate_claim_uncertainty


def evaluate_critic_trace_gate(evidence_ids, stakes="S2", metric_preregistered=False, gate="stake"):
    """Report PSI and leave-one-source-out robustness without changing Critic decisions."""
    ids = sorted({item for item in evidence_ids if isinstance(item, str)})
    try:
        evidence = evidence_for_edge(ids)
        uncertainty = evaluate_claim_uncertainty(evidence)
        baseline = float(uncertainty["family"]["nominal"])
        leave_one_out = []
        for item in evidence:
            reduced = [candidate for candidate in evidence if candidate.get("id") != item.get("id")]
            report = evaluate_claim_uncertainty(reduced)
            delta = abs(baseline - float(report["family"]["nominal"]))
            leave_one_out.append({
                "excluded_evidence_id": item.get("id"),
                "nominal_delta": delta,
                "undetermined_without_source": report["undetermined"],
            })
        max_delta = max((item["nominal_delta"] for item in leave_one_out), default=1.0)
        robustness = max(0.0, min(1.0, 1.0 - max_delta))
        claim = {
            "psi": uncertainty["psi"],
            "undetermined": uncertainty["undetermined"],
            "confidence": baseline,
            "robustness": robustness,
            "metric_preregistered": metric_preregistered is True,
        }
        allowed = admission_decision(claim) if gate == "admission" else actionable(claim, stakes)
        if not evidence:
            reason = "no_evidence"
        elif uncertainty["undetermined"]:
            reason = "prior_sensitivity_undetermined"
        elif not allowed:
            reason = "admission_psi_or_robustness_gate" if gate == "admission" else "stake_or_leave_one_out_gate"
        else:
            reason = "shadow_gate_passed"
        return {
            "status": "shadow",
            "gate": gate,
            "stakes": stakes,
            "actionable": allowed,
            "reason": reason,
            "uncertainty": uncertainty,
            "robustness": robustness,
            "leave_one_out": leave_one_out,
            "evidence_count": len(evidence),
            "runtime_blocking": False,
            "evolution_authority": False,
        }
    except (TypeError, ValueError, OSError, RuntimeError):
        return {
            "status": "undetermined",
            "stakes": stakes,
            "actionable": False,
            "reason": "trace_evidence_unavailable_or_invalid",
            "runtime_blocking": False,
            "evolution_authority": False,
        }


def evaluate_preregistered_candidate_gate(
    prediction_id, candidate_commit_sha, evidence_ids, repo_root=None
):
    """Evaluate T2-03 prerequisites without applying or authorizing a candidate."""
    rejected = {
        "status": "rejected",
        "candidate_gate_passed": False,
        "candidate_execution_authorized": False,
        "evolution_authority": False,
    }
    try:
        chain = verify_prediction_chain()
        if chain.get("verified") is not True:
            return {**rejected, "reason": "prediction_chain_not_verified"}
        prediction = load_prediction_record(prediction_id)
        if not isinstance(prediction, dict):
            return {**rejected, "reason": "prediction_not_found"}
        metric_ids = prediction.get("metric_ids")
        correctness_ids = prediction.get("correctness_metric_ids")
        if not isinstance(metric_ids, list) or not metric_ids:
            return {**rejected, "reason": "prediction_metrics_invalid"}
        if not isinstance(correctness_ids, list):
            return {**rejected, "reason": "prediction_correctness_metrics_invalid"}
        registry = load_metric_registry()
        selected = [registry.get(metric_id) for metric_id in metric_ids]
        correctness = [registry.get(metric_id) for metric_id in correctness_ids]
        if any(item is None for item in selected):
            return {**rejected, "reason": "preregistered_metric_unavailable"}
        if any(item is None or item.get("kind") != "correctness" for item in correctness):
            return {**rejected, "reason": "preregistered_correctness_metric_unavailable"}
        if any(item.get("direction") != prediction.get("direction") for item in selected):
            return {**rejected, "reason": "preregistered_metric_direction_changed"}
        ancestry = verify_prediction_ancestor(
            prediction.get("commit_sha"), candidate_commit_sha, repo_root
        )
        if ancestry.get("is_ancestor") is not True:
            return {
                **rejected,
                "reason": "preregistration_not_candidate_ancestor",
                "ancestry": ancestry,
            }
        if not isinstance(evidence_ids, list) or not evidence_ids:
            return {**rejected, "reason": "candidate_evidence_missing"}
        if (
            len(evidence_ids) > 128
            or any(not isinstance(item, str) or not item for item in evidence_ids)
            or len(set(evidence_ids)) != len(evidence_ids)
        ):
            return {**rejected, "reason": "candidate_evidence_ids_invalid"}
        registered_evidence = evidence_for_edge(sorted(evidence_ids))
        if len(registered_evidence) != len(evidence_ids):
            return {**rejected, "reason": "candidate_evidence_not_registered"}
        trace = evaluate_critic_trace_gate(
            evidence_ids, stakes="S3", metric_preregistered=True, gate="admission"
        )
        passed = trace.get("actionable") is True
        return {
            "status": "candidate_gate_passed" if passed else "rejected",
            "candidate_gate_passed": passed,
            "reason": "all_t2_03_checks_passed" if passed else trace.get("reason", "trace_psi_gate_failed"),
            "prediction_id": prediction_id,
            "metric_ids": metric_ids,
            "correctness_metric_ids": correctness_ids,
            "prediction_chain_verified": True,
            "preregistration_is_ancestor": True,
            "trace_gate": trace,
            "candidate_execution_authorized": False,
            "evolution_authority": False,
        }
    except (TypeError, ValueError, OSError, RuntimeError, KeyError):
        return {**rejected, "reason": "candidate_gate_input_or_evidence_invalid"}
