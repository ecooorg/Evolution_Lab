"""Post-execution publication gate (T2-03-D1, owner-approved 2026-12-11).

Admission (aether/core/trace_uncertainty.admission_decision) only lets a candidate run in a disposable,
non-publishing sandbox. Publishing a candidate to ``main`` additionally requires measured, same-session
evidence about the executed candidate: class E4 evidence, green tests, unchanged correctness metrics,
enough interleaved runs, an effect above both the preregistered minimum and the noise floor, and a passing
same-code control. The gate is pure, deterministic and fail-closed; it grants no authority by itself and
does not change ``evolution_enabled``, the remote required checks or rollback.
"""
import math

from aether.core.trace_uncertainty import evaluate_claim_uncertainty

PUBLICATION_PSI_LIMIT = 0.15
PUBLICATION_ROBUSTNESS_MIN = 0.95
PUBLICATION_CONFIDENCE_MIN = 0.50
MIN_E4_ITEMS = 3
MIN_INTERLEAVED_RUNS = 7
_TOLERANCE = 1e-9


def _rejected(reason, **extra):
    return {
        "status": "rejected",
        "publication_gate_passed": False,
        "reason": reason,
        "candidate_execution_authorized": False,
        "evolution_authority": False,
        **extra,
    }


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def evaluate_publication_gate(evidence_items, measurements):
    """Return a fail-closed publication decision from post-execution evidence and measurements."""
    if not isinstance(measurements, dict) or not isinstance(evidence_items, list) or not evidence_items:
        return _rejected("post_execution_evidence_missing")
    for key in ("candidate_tests_ok", "correctness_unchanged", "same_code_control_ok"):
        if measurements.get(key) is not True:
            return _rejected(f"{key}_not_true")
    runs = measurements.get("interleaved_runs")
    if isinstance(runs, bool) or not isinstance(runs, int) or runs < MIN_INTERLEAVED_RUNS:
        return _rejected("too_few_interleaved_runs")
    effect = _number(measurements.get("effect"))
    min_effect = _number(measurements.get("min_effect"))
    noise_floor = _number(measurements.get("noise_floor"))
    if effect is None or min_effect is None or noise_floor is None or min_effect < 0 or noise_floor < 0:
        return _rejected("effect_inputs_invalid")
    if effect < max(min_effect, noise_floor):
        return _rejected("effect_below_minimum_or_noise")
    if any(not isinstance(item, dict) for item in evidence_items):
        return _rejected("evidence_invalid")
    e4 = [item for item in evidence_items if item.get("class", item.get("evidence_class")) == "E4"]
    if len(e4) < MIN_E4_ITEMS or len(e4) != len(evidence_items):
        return _rejected("requires_only_e4_evidence_with_minimum_count", e4_count=len(e4))
    try:
        uncertainty = evaluate_claim_uncertainty(evidence_items)
        nominal = float(uncertainty["family"]["nominal"])
        deltas = [
            abs(nominal - float(evaluate_claim_uncertainty(
                [item for item in evidence_items if item is not excluded]
            )["family"]["nominal"]))
            for excluded in evidence_items
        ]
    except (TypeError, ValueError, KeyError):
        return _rejected("evidence_uncertainty_unavailable")
    robustness = 1.0 - max(deltas, default=1.0)
    psi = float(uncertainty["psi"])
    if uncertainty["undetermined"] is not False:
        return _rejected("prior_sensitivity_undetermined", psi=psi)
    if psi > PUBLICATION_PSI_LIMIT + _TOLERANCE:
        return _rejected("publication_psi_limit", psi=psi, robustness=robustness)
    if robustness < PUBLICATION_ROBUSTNESS_MIN - _TOLERANCE or nominal <= PUBLICATION_CONFIDENCE_MIN:
        return _rejected("publication_robustness_or_confidence", psi=psi, robustness=robustness)
    return {
        "status": "publication_gate_passed",
        "publication_gate_passed": True,
        "reason": "all_publication_checks_passed",
        "psi": psi,
        "robustness": robustness,
        "confidence": nominal,
        "e4_count": len(e4),
        "candidate_execution_authorized": False,
        "evolution_authority": False,
    }
