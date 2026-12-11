"""TRACE T1 expected-information-gain planner signal; shadow-only."""
import math


def _probability(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("invalid_" + name)
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError("invalid_" + name)
    return value


def _entropy(probability):
    p = _probability(probability, "probability")
    if p in (0.0, 1.0):
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def expected_information_gain(confidence, sensitivity, specificity):
    """Binary expected information gain in bits for a fixed measurement profile."""
    confidence = _probability(confidence, "confidence")
    sensitivity = _probability(sensitivity, "sensitivity")
    specificity = _probability(specificity, "specificity")
    positive_probability = (
        sensitivity * confidence + (1.0 - specificity) * (1.0 - confidence)
    )
    negative_probability = 1.0 - positive_probability
    posterior_positive = (
        sensitivity * confidence / positive_probability
        if positive_probability > 0 else 0.0
    )
    posterior_negative = (
        (1.0 - sensitivity) * confidence / negative_probability
        if negative_probability > 0 else 0.0
    )
    expected_posterior_entropy = (
        positive_probability * _entropy(posterior_positive)
        + negative_probability * _entropy(posterior_negative)
    )
    prior_entropy = _entropy(confidence)
    gain = prior_entropy - expected_posterior_entropy
    return max(0.0, min(prior_entropy, gain))


def shadow_plan_report(candidates):
    """Compare legacy priority with EIG/cost without changing the supplied plan order."""
    if not isinstance(candidates, list):
        raise ValueError("candidates_must_be_list")
    rows = []
    seen = set()
    for index, item in enumerate(candidates):
        if not isinstance(item, dict):
            raise ValueError("candidate_must_be_object")
        candidate_id = item.get("id")
        if not isinstance(candidate_id, str) or not candidate_id or candidate_id in seen:
            raise ValueError("candidate_id_missing_or_duplicate")
        seen.add(candidate_id)
        cost = item.get("cost")
        if isinstance(cost, bool) or not isinstance(cost, (int, float)):
            raise ValueError("invalid_cost")
        cost = float(cost)
        if not math.isfinite(cost) or cost <= 0:
            raise ValueError("invalid_cost")
        legacy_priority = item.get("legacy_priority", 0.0)
        if isinstance(legacy_priority, bool) or not isinstance(legacy_priority, (int, float)):
            raise ValueError("invalid_legacy_priority")
        eig = expected_information_gain(
            item.get("confidence"),
            item.get("sensitivity"),
            item.get("specificity"),
        )
        rows.append({
            "id": candidate_id,
            "legacy_priority": float(legacy_priority),
            "eig_bits": eig,
            "cost": cost,
            "eig_per_cost": eig / cost,
            "input_index": index,
        })
    legacy_order = [
        row["id"] for row in sorted(
            rows, key=lambda row: (-row["legacy_priority"], row["input_index"])
        )
    ]
    eig_order = [
        row["id"] for row in sorted(
            rows, key=lambda row: (-row["eig_per_cost"], row["input_index"])
        )
    ]
    return {
        "mode": "shadow",
        "legacy_order": legacy_order,
        "eig_order": eig_order,
        "runtime_order": legacy_order,
        "would_change_order": legacy_order != eig_order,
        "candidates": [
            {key: value for key, value in row.items() if key != "input_index"}
            for row in rows
        ],
        "runtime_blocking": False,
        "evolution_authority": False,
    }
