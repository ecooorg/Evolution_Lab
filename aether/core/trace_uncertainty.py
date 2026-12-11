"""TRACE T1 uncertainty family and DI proxies; shadow-only, no action authority."""
import math
from aether.core.evidence import WEIGHTS, confidence_from_evidence, score_evidence

TRACE_ORIGINS = {"ANCHORED", "DERIVED", "SIMULATED", "COUNTERFACTUAL"}
STAKES_PSI_LIMITS = {"S0": 0.50, "S1": 0.30, "S2": 0.15, "S3": 0.10, "S4": 0.0}


def _origin(item):
    origin = item.get("origin")
    if origin is not None:
        return origin
    klass = item.get("class", item.get("evidence_class", "E0"))
    return "SIMULATED" if klass == "E0" else ("DERIVED" if klass == "E1" else "ANCHORED")


def _deduplicate(items):
    ordered = sorted(items, key=lambda item: (
        str(item.get("method", "")),
        str(item.get("input_hash", "")),
        -WEIGHTS.get(item.get("class", item.get("evidence_class", "E0")), 0),
        -float(item.get("quality", 0) or 0),
        str(item.get("created_at", "")),
    ))
    selected = {}
    for item in ordered:
        selected.setdefault((str(item.get("method", "")), str(item.get("input_hash", ""))), item)
    return [selected[key] for key in sorted(selected)]


def _noisy_or(values):
    residual = 1.0
    for value in values:
        residual *= 1.0 - max(0.0, min(1.0, float(value)))
    return max(0.0, min(1.0, 1.0 - residual))


def _entropy(probability):
    p = max(0.0, min(1.0, float(probability)))
    if p in (0.0, 1.0):
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def _logit_pool(values):
    if not values:
        return 0.0
    total = 0.0
    for value in values:
        p = max(0.01, min(0.99, float(value)))
        total += math.log(p / (1.0 - p))
    return 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, total))))


def evaluate_claim_uncertainty(evidence_items, now=None):
    """Return five prior-family estimates, confidence/PSI and normalized DI intervals."""
    if not isinstance(evidence_items, list):
        raise ValueError("evidence_items_must_be_list")
    for item in evidence_items:
        if not isinstance(item, dict):
            raise ValueError("evidence_item_must_be_object")
        if _origin(item) not in TRACE_ORIGINS:
            raise ValueError("unknown_trace_origin")
    evidence_items = _deduplicate(evidence_items)
    scored = []
    for item in evidence_items:
        origin = _origin(item)
        score = score_evidence(item, now=now)
        klass = item.get("class", item.get("evidence_class", "E0"))
        if klass not in WEIGHTS:
            raise ValueError("unknown_evidence_class")
        freshness = max(0.35, 0.4 if score["stale"] else score["freshness"])
        q_conservative = max(0.0, min(1.0, score["quality"] * freshness * score["coverage"]))
        scored.append({
            "origin": origin,
            "nominal": score["contribution"],
            "conservative": min(0.90, WEIGHTS[klass] * 0.75) * q_conservative,
            "correlated": score["contribution"],
            "no_model": 0.0 if origin in {"SIMULATED", "COUNTERFACTUAL"} else score["contribution"],
        })

    nominal = confidence_from_evidence(evidence_items, now=now)["confidence"]
    conservative = _noisy_or(item["conservative"] for item in scored)
    correlated = max((item["correlated"] for item in scored), default=0.0)
    no_model = _noisy_or(item["no_model"] for item in scored)
    logit_pool = _logit_pool([item["nominal"] for item in scored])
    family = {
        "nominal": nominal,
        "conservative": conservative,
        "correlated": correlated,
        "no-model": no_model,
        "logit-pool": logit_pool,
    }
    values = list(family.values())
    entropies = [_entropy(value) for value in values]
    confidence_lo = min(values, default=0.0)
    confidence_hi = max(values, default=0.0)
    psi = max(values, default=0.0) - min(values, default=0.0)
    di_lo = min(entropies, default=0.0)
    di_hi = max(entropies, default=1.0 if not scored else 0.0)
    return {
        "family": family, "confidence_lo": confidence_lo, "confidence_hi": confidence_hi,
        "psi": psi, "di": {"lo": di_lo, "hi": di_hi},
        "undetermined": not scored or psi > STAKES_PSI_LIMITS["S0"],
        "evidence_count": len(scored), "mode": "shadow",
        "runtime_blocking": False, "evolution_authority": False,
    }


def system_di(claims):
    """Aggregate the share of claims with high DI and mean prior sensitivity."""
    if not isinstance(claims, list):
        raise ValueError("claims_must_be_list")
    reports = [item if "di" in item and "psi" in item else evaluate_claim_uncertainty(item) for item in claims]
    if not reports:
        return {"high_di_fraction": 0.0, "mean_psi": 0.0, "claim_count": 0}
    high_di = sum((item.get("di") or {}).get("hi", 0.0) > 0.8 for item in reports)
    return {
        "high_di_fraction": high_di / len(reports),
        "mean_psi": sum(float(item.get("psi", 0.0)) for item in reports) / len(reports),
        "claim_count": len(reports), "mode": "shadow",
    }


# T2-03-D1 (owner-approved 2026-12-11): a candidate is first ADMITTED to execution in a disposable,
# non-publishing sandbox under these limits, and may be PUBLISHED only after the separate
# post-execution gate in aether/core/publication_gate.py. The S0-S4 table above is unchanged.
ADMISSION_PSI_LIMIT = 0.30
ADMISSION_ROBUSTNESS_MIN = 0.90
ADMISSION_CONFIDENCE_MIN = 0.50
_TOLERANCE = 1e-9


def _unit_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) and 0.0 <= value <= 1.0 else None


def admission_decision(claim):
    """Fail-closed pre-execution admission: PSI <= 0.30, robustness >= 0.90, confidence > 0.5."""
    if not isinstance(claim, dict) or claim.get("undetermined") is not False:
        return False
    psi = _unit_number(claim.get("psi"))
    confidence = _unit_number(claim.get("confidence"))
    robustness = _unit_number(claim.get("robustness"))
    if psi is None or confidence is None or robustness is None:
        return False
    if claim.get("metric_preregistered") is not True:
        return False
    return (
        psi <= ADMISSION_PSI_LIMIT + _TOLERANCE
        and robustness >= ADMISSION_ROBUSTNESS_MIN - _TOLERANCE
        and confidence > ADMISSION_CONFIDENCE_MIN
    )


def actionable(claim, stakes):
    """Evaluate a claim against TRACE stake limits; S4 is never automated."""
    if stakes not in STAKES_PSI_LIMITS:
        raise ValueError("unknown_stakes_class")
    if stakes == "S4" or not isinstance(claim, dict):
        return False
    psi = claim.get("psi")
    if isinstance(psi, bool) or not isinstance(psi, (int, float)):
        return False
    if not math.isfinite(float(psi)) or not 0 <= float(psi) <= 1:
        return False
    if claim.get("undetermined") is True or float(psi) > STAKES_PSI_LIMITS[stakes]:
        return False
    if stakes in {"S2", "S3"}:
        confidence, robustness = claim.get("confidence"), claim.get("robustness")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            return False
        if isinstance(robustness, bool) or not isinstance(robustness, (int, float)):
            return False
        if not math.isfinite(float(confidence)) or not 0 <= confidence <= 1:
            return False
        if not math.isfinite(float(robustness)) or not 0 <= robustness <= 1:
            return False
        if confidence <= 0.5 or robustness < (0.90 if stakes == "S2" else 0.95):
            return False
    if stakes == "S3" and claim.get("metric_preregistered") is not True:
        return False
    return True


def evaluate_trace_cycle_gate(cycle_reports, owner_authorized=False):
    """Evaluate seven unique completed cycles; never enables active mode."""
    if not isinstance(cycle_reports, list):
        raise ValueError("cycle_reports_must_be_list")
    parsed = {}
    malformed = False
    for report in cycle_reports:
        if not isinstance(report, dict):
            malformed = True
            continue
        run_id = report.get("run_id")
        repo_sha = report.get("repo_sha")
        status = report.get("status")
        violations = report.get("pv_violations")
        nominal_matches = report.get("nominal_matches_ground")
        if (
            not isinstance(run_id, str) or not run_id or len(run_id) > 128
            or not isinstance(repo_sha, str) or len(repo_sha) != 40
            or any(char not in "0123456789abcdef" for char in repo_sha.lower())
            or status != "completed"
            or isinstance(violations, bool) or not isinstance(violations, int) or violations < 0
            or not isinstance(nominal_matches, bool)
        ):
            malformed = True
            continue
        normalized = {
            "repo_sha": repo_sha.lower(),
            "pv_violations": violations,
            "nominal_matches_ground": nominal_matches,
        }
        previous = parsed.get(run_id)
        if previous is not None and previous != normalized:
            malformed = True
            continue
        parsed[run_id] = normalized

    cycles = list(parsed.values())
    count = len(parsed)
    pv_violations = sum(item["pv_violations"] for item in cycles)
    nominal_matches = bool(cycles) and all(
        item["nominal_matches_ground"] for item in cycles
    )
    passed = not malformed and count >= 7 and pv_violations == 0 and nominal_matches
    if malformed:
        status = "undetermined"
    elif count < 7:
        status = "cycles_pending"
    elif pv_violations:
        status = "pv_violation"
    elif not nominal_matches:
        status = "nominal_mismatch"
    elif owner_authorized is True:
        status = "ready_for_owner_commit"
    else:
        status = "ready_for_owner_review"
    missing_cycles = max(0, 7 - count)
    corrective_iteration = bool(malformed or (cycles and (pv_violations or not nominal_matches)))
    iterations_remaining = missing_cycles + int(corrective_iteration)
    next_iterations = [
        {"scenario_id": f"trace_cycle_{index}", "time_model": "real"}
        for index in range(count + 1, 8)
    ]
    if corrective_iteration:
        next_iterations.append({"scenario_id": "trace_cycle_remediation", "time_model": "real"})
    return {
        "status": status,
        "cycle_count": count,
        "iterations_required": 7,
        "iterations_completed": min(count, 7),
        "iterations_remaining": iterations_remaining,
        "next_iterations": next_iterations,
        "readiness_model": "evidence_based_iterations",
        "distinct_run_ids": count,
        "distinct_repo_shas": len({item["repo_sha"] for item in cycles}),
        "pv_violations": pv_violations,
        "nominal_matches_ground": nominal_matches,
        "cycle_gate_passed": passed,
        "owner_authorized": owner_authorized is True,
        "ready_for_owner_commit": passed and owner_authorized is True,
        "active_mode_enabled": False,
        "mode": "shadow",
        "runtime_blocking": False,
        "evolution_authority": False,
    }
