"""Bounded drive estimates derived from fresh, evidence-backed system state."""
from datetime import datetime, timedelta, timezone
import fnmatch
import math

DRIVES = ("curiosity", "coherence", "efficiency", "reverse_mastery")
COMPETENCIES = ("allowlist_mastery",)


def _bounded(value, default=0.5):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(number):
        return default
    return max(0.0, min(1.0, number))


def update_drives(state, idle=False, contradiction=False, tests_passed=None,
                  token_cost=None, indexed_ratio=None, allowlist_ratio=None):
    """Legacy bounded update retained until the G5 activation gate is accepted."""
    result = {key: _bounded((state or {}).get(key, .5)) for key in DRIVES}
    result["allowlist_mastery"] = _bounded((state or {}).get("allowlist_mastery", 0.0), 0.0)
    if allowlist_ratio is not None:
        result["allowlist_mastery"] = _bounded(allowlist_ratio, result["allowlist_mastery"])
    if idle:
        result["curiosity"] += .08
    if contradiction:
        result["coherence"] -= .15
    if tests_passed is False:
        result["coherence"] -= .2
    elif tests_passed is True:
        result["coherence"] += .03
    if token_cost is not None:
        try:
            cost = max(0.0, float(token_cost))
            if math.isfinite(cost):
                result["efficiency"] = .8 * result["efficiency"] + .2 * (1 - min(1, cost / 12000))
        except (TypeError, ValueError):
            pass
    if indexed_ratio is not None:
        result["reverse_mastery"] = _bounded(indexed_ratio, result["reverse_mastery"])
    for key in DRIVES:
        result[key] = _bounded(result[key])
    result["updated_at"] = datetime.now(timezone.utc).isoformat()
    return result


def _fresh(timestamp, now, max_days=30):
    if not timestamp:
        return False
    try:
        parsed = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    age = now - parsed.astimezone(timezone.utc)
    return timedelta(0) <= age <= timedelta(days=max_days)


def _has_e1(node, evidence_by_id, now):
    if node.get("origin") != "structural" or not node.get("evidence_ids"):
        return False
    return any(
        evidence_by_id.get(evidence_id, {}).get("class") == "E1"
        and _fresh(evidence_by_id.get(evidence_id, {}).get("created_at"), now)
        for evidence_id in node.get("evidence_ids", [])
    )


def _has_behavioral_evidence(node, graph, evidence_by_id, now):
    for evidence_id in node.get("evidence_ids", []):
        item = evidence_by_id.get(evidence_id, {})
        if item.get("class") in {"E2", "E3", "E4"} and _fresh(item.get("created_at"), now):
            return True
    node_id = node.get("id")
    return any(
        edge.get("relation") == "tested_by"
        and node_id in edge.get("sources", [])
        and edge.get("status", "active") == "active"
        and float(edge.get("strength", 0.0)) >= 0.5
        and edge.get("origin") != "hypothesis"
        and _fresh(edge.get("updated_at"), now)
        for edge in graph.get("hyperedges", [])
    )



def compare_drive_estimates(legacy_state, shadow_state):
    """Return numeric deltas between legacy and shadow drives without changing either."""
    keys = ("curiosity", "coherence", "efficiency", "reverse_mastery", "allowlist_mastery")
    deltas = {}
    for key in keys:
        try:
            legacy = float((legacy_state or {}).get(key))
            shadow = float((shadow_state or {}).get(key))
        except (TypeError, ValueError):
            continue
        if math.isfinite(legacy) and math.isfinite(shadow):
            deltas[key] = round(shadow - legacy, 6)
    return {
        "status": "compared" if deltas else "insufficient_data",
        "deltas": deltas,
        "mean_absolute_delta": round(
            sum(abs(value) for value in deltas.values()) / len(deltas), 6
        ) if deltas else None,
        "selection_authority": "legacy",
    }


def derive_drives(observations=None, graph=None, allowlist_ratio=None,
                  evidence_by_id=None, allowlist_paths=None, previous_state=None,
                  token_cost=0, measurement_budget_seconds=1200, idle=False,
                  now=None):
    """Derive G5 drives from fresh E1 structure, behavioral evidence, queue and budget."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    observations = [item for item in (observations or []) if isinstance(item, dict)
                    and item.get("provenance", "measured") == "measured"]
    graph = graph if isinstance(graph, dict) else {}
    evidence_by_id = evidence_by_id if isinstance(evidence_by_id, dict) else {}
    modules = [node for node in graph.get("nodes", []) if node.get("type") == "module"]
    mastered = [
        node for node in modules
        if _has_e1(node, evidence_by_id, now)
        and _has_behavioral_evidence(node, graph, evidence_by_id, now)
    ]
    reverse_mastery = len(mastered) / max(1, len(modules))
    if not modules and graph.get("indexed_ratio") is not None:
        reverse_mastery = _bounded(graph.get("indexed_ratio"))
    patterns = list(allowlist_paths or [])
    allowlisted = [
        node for node in modules if node.get("path")
        and any(fnmatch.fnmatchcase(node["path"], pattern) for pattern in patterns)
    ]
    directly_tested_ids = {source for edge in graph.get("hyperedges", [])
        if edge.get("relation") == "tested_by" and edge.get("status", "active") == "active" and edge.get("evidence_ids")
        for source in edge.get("sources", [])}
    transitively_exercised_ids = {source for edge in graph.get("hyperedges", [])
        if edge.get("relation") == "exercised_by" and edge.get("status", "active") == "active" and edge.get("evidence_ids")
        for source in edge.get("sources", [])}
    allowlisted_coverage = [(node, 1.0 if node.get("id") in directly_tested_ids else
        0.5 if node.get("id") in transitively_exercised_ids else 0.0)
        for node in allowlisted if _has_e1(node, evidence_by_id, now)]
    computed_allowlist = sum(weight for _node, weight in allowlisted_coverage) / max(1, len(allowlisted))
    allowlisted_mastered = [node for node in allowlisted if _has_e1(node, evidence_by_id, now)
        and _has_behavioral_evidence(node, graph, evidence_by_id, now)]
    if allowlist_ratio is not None:
        computed_allowlist = _bounded(allowlist_ratio, computed_allowlist)

    contradictions = graph.get("open_contradictions", [])
    if isinstance(contradictions, int):
        contradiction_count = max(0, contradictions)
    else:
        contradiction_count = sum(
            item.get("status", "open") == "open" and item.get("origin") != "hypothesis"
            for item in contradictions if isinstance(item, dict)
        )
    high_confidence_edges = sum(
        edge.get("status", "active") == "active"
        and float(edge.get("confidence", 0.0)) > 0.5
        for edge in graph.get("hyperedges", [])
    )
    coherence = 1.0 - contradiction_count / max(1, high_confidence_edges)

    try:
        tokens = max(0.0, float(token_cost))
    except (TypeError, ValueError):
        tokens = 0.0
    if not math.isfinite(tokens):
        tokens = 0.0
    duration_seconds = sum(
        max(0.0, float(item.get("duration_ms", 0) or 0)) / 1000.0
        for item in observations
        if isinstance(item.get("duration_ms", 0), (int, float))
        and _fresh(item.get("started_at"), now, max_days=1)
    )
    budget = max(1.0, float(measurement_budget_seconds))
    efficiency = 1.0 - .5 * min(1.0, tokens / 12000.0) - .5 * min(1.0, duration_seconds / budget)
    if observations:
        completed_ratio = sum(item.get("status") == "completed" for item in observations) / len(observations)
        efficiency = min(efficiency, completed_ratio)

    queue = graph.get("queue", [])
    queue_length = len(queue) if isinstance(queue, list) else max(0, int(queue or 0))
    raw_curiosity = min(1.0, queue_length / 20.0)
    previous = _bounded((previous_state or {}).get("curiosity", raw_curiosity))
    curiosity = .8 * previous + .2 * raw_curiosity
    if idle:
        curiosity += .05

    return {
        "curiosity": round(_bounded(curiosity), 6),
        "coherence": round(_bounded(coherence), 6),
        "efficiency": round(_bounded(efficiency), 6),
        "reverse_mastery": round(_bounded(reverse_mastery), 6),
        "allowlist_mastery": round(_bounded(computed_allowlist), 6),
        "source": "fresh_e1_plus_behavioral_evidence_and_measured_ledger",
        "mode": "shadow",
        "sample_counts": {
            "modules": len(modules), "mastered_modules": len(mastered),
            "allowlisted_modules": len(allowlisted),
            "allowlisted_mastered_modules": len(allowlisted_mastered),
            "allowlisted_direct_tested_modules": sum(node.get("id") in directly_tested_ids for node in allowlisted),
            "allowlisted_transitively_exercised_modules": sum(node.get("id") not in directly_tested_ids and node.get("id") in transitively_exercised_ids for node in allowlisted),
            "allowlisted_weighted_coverage": round(computed_allowlist, 6),
            "open_contradictions": contradiction_count,
            "high_confidence_edges": high_confidence_edges,
            "queued_tasks": queue_length, "recent_observations": len(observations),
        },
    }
