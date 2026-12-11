"""Independent, deterministic candidate review; validation-only and non-authoritative."""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

from aether.core.critic import path_decision
from aether.core.evidence import evidence_for_edge
from aether.core.metrics import load_metric_registry
from aether.core.trace_preregistration import (
    candidate_intent_hash,
    load_prediction_record,
    verify_prediction_ancestor,
    verify_prediction_chain,
)
from aether.core.trace_uncertainty import admission_decision, evaluate_claim_uncertainty

_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")


def evaluate_independent_candidate_gate(
    hypothesis, candidate_commit_sha, prediction_id, evidence_ids, settings, diff_digest=None, repo_root=None
):
    """Re-evaluate the exact candidate without trusting the primary Critic's score."""
    rejected = {
        "status": "rejected",
        "validation_eligible": False,
        "candidate_execution_authorized": False,
        "evolution_authority": False,
    }
    try:
        if not isinstance(candidate_commit_sha, str) or not _SHA40.fullmatch(candidate_commit_sha):
            return {**rejected, "reason": "candidate_sha_invalid"}
        target = hypothesis.target_component
        allowed, reason = path_decision(target, settings)
        if not allowed:
            return {**rejected, "reason": "path_policy_rejected", "path_reason": reason}
        chain = verify_prediction_chain()
        if chain.get("verified") is not True:
            return {**rejected, "reason": "prediction_chain_not_verified"}
        prediction = load_prediction_record(prediction_id)
        if not isinstance(prediction, dict):
            return {**rejected, "reason": "prediction_not_found"}
        if prediction.get("target_path") != target:
            return {**rejected, "reason": "prediction_target_mismatch"}
        if prediction.get("candidate_hash") != candidate_intent_hash(hypothesis):
            return {**rejected, "reason": "prediction_intent_hash_mismatch"}
        ancestry = verify_prediction_ancestor(
            prediction.get("commit_sha"), candidate_commit_sha, repo_root
        )
        if ancestry.get("is_ancestor") is not True:
            return {**rejected, "reason": "preregistration_not_candidate_ancestor",
                    "ancestry": ancestry}
        root = Path(repo_root or Path(__file__).resolve().parents[2])
        parent = subprocess.run(
            ["git", "rev-parse", candidate_commit_sha + "^"], cwd=root,
            capture_output=True, text=True, timeout=10, check=False,
        )
        changed = subprocess.run(
            ["git", "diff", "--name-only", parent.stdout.strip(), candidate_commit_sha],
            cwd=root, capture_output=True, text=True, timeout=10, check=False,
        )
        canonical_diff = subprocess.run(
            ["git", "diff", "--binary", parent.stdout.strip(), candidate_commit_sha, "--", target],
            cwd=root, capture_output=True, text=True, timeout=10, check=False,
        )
        if parent.returncode != 0 or changed.returncode != 0 or canonical_diff.returncode != 0:
            return {**rejected, "reason": "candidate_git_evidence_unavailable"}
        if changed.stdout.splitlines() != [target]:
            return {**rejected, "reason": "candidate_changed_paths_mismatch"}
        expected_diff = "sha256:" + hashlib.sha256(canonical_diff.stdout.encode("utf-8")).hexdigest()
        if diff_digest != expected_diff:
            return {**rejected, "reason": "candidate_diff_digest_mismatch"}
        metric_ids = prediction.get("metric_ids")
        correctness_ids = prediction.get("correctness_metric_ids")
        if not isinstance(metric_ids, list) or not metric_ids:
            return {**rejected, "reason": "registered_metrics_missing"}
        if not isinstance(correctness_ids, list):
            return {**rejected, "reason": "correctness_metrics_invalid"}
        registry = load_metric_registry()
        selected = [registry.get(item) for item in metric_ids]
        correctness = [registry.get(item) for item in correctness_ids]
        if any(item is None for item in selected):
            return {**rejected, "reason": "registered_metric_unavailable"}
        if any(item is None or item.get("kind") != "correctness" for item in correctness):
            return {**rejected, "reason": "correctness_metric_unavailable"}
        if any(item.get("direction") != prediction.get("direction") for item in selected):
            return {**rejected, "reason": "registered_metric_direction_mismatch"}
        if not isinstance(evidence_ids, list) or not evidence_ids or len(evidence_ids) > 128:
            return {**rejected, "reason": "candidate_evidence_missing_or_invalid"}
        if any(not isinstance(item, str) or not item for item in evidence_ids):
            return {**rejected, "reason": "candidate_evidence_invalid"}
        evidence = evidence_for_edge(sorted(set(evidence_ids)))
        if len(evidence) != len(set(evidence_ids)):
            return {**rejected, "reason": "candidate_evidence_not_found"}
        uncertainty = evaluate_claim_uncertainty(evidence)
        claim = {
            "psi": uncertainty["psi"],
            "undetermined": uncertainty["undetermined"],
            "confidence": float(uncertainty["family"]["nominal"]),
            "robustness": 1.0 - max(
                (
                    abs(
                        float(uncertainty["family"]["nominal"])
                        - float(evaluate_claim_uncertainty(
                            [item for item in evidence if item.get("id") != excluded.get("id")]
                        )["family"]["nominal"])
                    )
                    for excluded in evidence
                ),
                default=1.0,
            ),
            "metric_preregistered": True,
        }
        passed = admission_decision(claim)
        return {
            "status": "validation_eligible" if passed else "rejected",
            "validation_eligible": passed,
            "reason": "independent_checks_passed" if passed else "independent_psi_or_robustness_gate_failed",
            "candidate_sha": candidate_commit_sha,
            "prediction_id": prediction_id,
            "prediction_chain_verified": True,
            "preregistration_is_ancestor": True,
            "registered_metric_ids": metric_ids,
            "correctness_metric_ids": correctness_ids,
            "evidence_count": len(evidence),
            "uncertainty": uncertainty,
            "candidate_execution_authorized": False,
            "evolution_authority": False,
        }
    except (TypeError, ValueError, OSError, RuntimeError, KeyError, subprocess.SubprocessError):
        return {**rejected, "reason": "independent_review_input_or_evidence_invalid"}
