import fnmatch
import json
from datetime import datetime, timezone

from aether.storage.db import connect
from aether.core.reflexion import retrieve_lessons
from aether.core.metrics import load_metric_registry


def _valid_relative_path(path):
    if not isinstance(path, str) or not path or "\\" in path:
        return None
    normalized = path.removeprefix("./")
    parts = normalized.split("/")
    if normalized.startswith("/") or any(part in ("", ".", "..") for part in parts):
        return None
    return normalized


def _glob_match(path, pattern):
    """Match path segments; '*' stays within one segment and '**' spans directories."""
    path_parts = path.split("/")
    pattern_parts = pattern.split("/")

    def match(path_index, pattern_index):
        if pattern_index == len(pattern_parts):
            return path_index == len(path_parts)
        token = pattern_parts[pattern_index]
        if token == "**":
            return any(
                match(index, pattern_index + 1)
                for index in range(path_index, len(path_parts) + 1)
            )
        return (
            path_index < len(path_parts)
            and fnmatch.fnmatchcase(path_parts[path_index], token)
            and match(path_index + 1, pattern_index + 1)
        )

    return match(0, 0)


def path_decision(path, settings):
    normalized = _valid_relative_path(path)
    if normalized is None:
        return False, "invalid relative path"

    security = settings["security"]
    for prefix in security["protected_paths"]:
        prefix = prefix.rstrip("/")
        if normalized == prefix or normalized.startswith(prefix + "/"):
            return False, f"protected path: {prefix}"
    if normalized == ".github/workflows" or normalized.startswith(".github/workflows/"):
        return False, "all GitHub workflow files are protected"

    patterns = security["allowed_evolution_paths"]
    if not any(_glob_match(normalized, pattern) for pattern in patterns):
        return False, "outside allowed_evolution_paths"
    return True, "allowlisted"


def mental_simulation(hypothesis, settings, reflections=None):
    """Legacy, non-measurement Critic retained for backward compatibility."""
    allowed, reason = path_decision(hypothesis.target_component, settings)
    prior = [str(x.get("content", "")).lower() for x in (reflections or [])]
    overlap = sum(
        any(risk.lower() in old for old in prior)
        for risk in hypothesis.risk_factors if risk.strip()
    )
    score = (0.9 if allowed else 0) - min(0.4, overlap * 0.15)
    if not hypothesis.expected_effect.strip():
        score -= 0.3
    return {
        "approved": bool(allowed and score >= 0.7),
        "approval_score": max(0, min(1, score)),
        "path_check": reason,
        "matched_prior_failures": overlap,
        "simulation": "Static counterfactual risk scan only; no files changed.",
    }


def _fresh_metric_baseline(metric_id):
    """Return a current-source, same-host, sample-complete, non-noisy baseline."""
    from aether.bridge.measurement import code_fingerprint
    metric = load_metric_registry().get(metric_id)
    if not metric:
        return None
    fingerprint = code_fingerprint()
    with connect() as db:
        host = db.execute(
            "SELECT json_extract(host_json, '$.host_class') AS host_class "
            "FROM observations WHERE status='completed' ORDER BY started_at DESC LIMIT 1"
        ).fetchone()
        if not host or not host["host_class"]:
            return None
        row = db.execute(
            """SELECT n, median, ci_low, ci_high, created_at
               FROM baselines
               WHERE metric_id=? AND repo_sha=? AND host_class=? AND noisy=0
               ORDER BY created_at DESC LIMIT 1""",
            (metric_id, fingerprint, host["host_class"]),
        ).fetchone()
        if not row or int(row["n"]) < int(metric["min_runs"]):
            return None
        evidence_rows = db.execute(
            """SELECT DISTINCT e.id
               FROM metric_samples AS sample
               JOIN evidence AS e ON e.observation_id=sample.observation_id
               WHERE sample.metric_id=? AND sample.arm='single'
               ORDER BY e.created_at DESC LIMIT 20""",
            (metric_id,),
        ).fetchall()
    return {
        "n": int(row["n"]),
        "median": row["median"],
        "ci_low": row["ci_low"],
        "ci_high": row["ci_high"],
        "created_at": row["created_at"],
        "host_class": host["host_class"],
        "evidence_ids": [item["id"] for item in evidence_rows],
    }


def _value_references_target(raw_value, target_refs):
    if not isinstance(raw_value, str) or not raw_value:
        return False
    try:
        value = json.loads(raw_value)
    except (TypeError, ValueError):
        return raw_value in target_refs

    def walk(item):
        if isinstance(item, str):
            return item in target_refs
        if isinstance(item, list):
            return any(walk(child) for child in item)
        if isinstance(item, dict):
            return any(walk(child) for child in item.values())
        return False

    return walk(value)


def _graph_context(target_component):
    from aether.core.hypergraph import load_graph

    graph = load_graph()
    node_id = "module:" + target_component
    node = next((item for item in graph["nodes"] if item.get("id") == node_id), None)
    edges = graph["hyperedges"]
    dependent_edges = [
        edge for edge in edges
        if edge.get("relation") == "depends_on" and node_id in edge.get("targets", [])
    ]
    tested_edges = [
        edge for edge in edges
        if edge.get("relation") == "tested_by" and node_id in edge.get("sources", [])
    ]
    regression_edges = [
        edge for edge in edges
        if edge.get("relation") == "regressed_by"
        and node_id in edge.get("sources", []) + edge.get("targets", [])
    ]
    with connect() as db:
        contradictions = db.execute(
            "SELECT edge_key, existing_json, proposed_json FROM contradictions WHERE status='open'"
        ).fetchall()
    target_refs = {node_id, target_component}
    open_contradictions = sum(
        1 for row in contradictions
        if any(_value_references_target(row[key], target_refs)
               for key in ("edge_key", "existing_json", "proposed_json"))
    )
    dependent_count = len(dependent_edges)
    tested_strength = max((float(edge.get("strength", 0)) for edge in tested_edges), default=0.0)
    regression_count = len(regression_edges)
    if node is None:
        graph_risk = 1.0
    else:
        dependency_risk = min(1.0, dependent_count / 10.0)
        test_gap = 1.0 - min(1.0, tested_strength)
        regression_risk = min(1.0, regression_count / 2.0)
        contradiction_risk = min(1.0, open_contradictions / 2.0)
        graph_risk = (
            0.20 * dependency_risk
            + 0.30 * test_gap
            + 0.30 * regression_risk
            + 0.20 * contradiction_risk
        )
    evidence_ids = set(node.get("evidence_ids", []) if node else [])
    for edge in dependent_edges + tested_edges + regression_edges:
        evidence_ids.update(edge.get("evidence_ids", []))
    return {
        "node_present": node is not None,
        "dependent_modules": dependent_count,
        "tested_by_strength": tested_strength,
        "regressed_by_count": regression_count,
        "open_contradictions": open_contradictions,
        "graph_risk": round(graph_risk, 4),
        "evidence_ids": sorted(item for item in evidence_ids if isinstance(item, str)),
    }


def _matching_prior_failures(hypothesis, reflections):
    failures = []
    target = hypothesis.target_component
    metric_id = getattr(hypothesis, "metric_id", None)
    failure_outcomes = {"failed", "regression", "regressed", "rolled_back"}
    for item in reflections or []:
        content = item.get("content") if isinstance(item, dict) else None
        if not isinstance(content, str):
            continue
        try:
            record = json.loads(content)
        except (TypeError, ValueError):
            continue
        if not isinstance(record, dict):
            continue
        try:
            expires = datetime.fromisoformat(
                str(record.get("expires_at", "")).replace("Z", "+00:00")
            )
            uncertainty = float(record.get("cause_uncertainty", 1.0))
        except (TypeError, ValueError):
            continue
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        applicability = record.get("applicability") or {}
        if not isinstance(applicability, dict):
            continue
        applicable_target = applicability.get("target_component", target)
        applicable_metric = applicability.get("metric_id", metric_id)
        if (
            record.get("schema") == "reflexion@1"
            and record.get("status") == "active"
            and expires > datetime.now(timezone.utc)
            and 0.0 <= uncertainty <= 0.5
            and bool(record.get("evidence_ids"))
            and record.get("target_component") == target
            and record.get("metric_id") == metric_id
            and applicable_target in {target, "*"}
            and applicable_metric in {metric_id, "*"}
            and record.get("outcome") in failure_outcomes
        ):
            failures.append({
                "target_component": target,
                "metric_id": metric_id,
                "outcome": record["outcome"],
                "cause_hypothesis": record.get("cause_hypothesis"),
                "cause_uncertainty": uncertainty,
                "lesson": record.get("lesson"),
                "evidence_ids": list(record.get("evidence_ids", [])),
            })
    return failures


def _record_critic_decision(hypothesis, result):
    with connect() as db:
        db.execute(
            """INSERT INTO evolution_log(target, hypothesis, status, details)
               VALUES(?, ?, ?, ?)""",
            (
                hypothesis.target_component,
                json.dumps(hypothesis.model_dump(), ensure_ascii=False, sort_keys=True),
                "critic_v2_approved" if result["approved"] else "critic_v2_rejected",
                json.dumps(result, ensure_ascii=False, sort_keys=True),
            ),
        )


def critic_v2(hypothesis, settings, reflections=None):
    """Evidence-backed Critic v2. Callers may run it in shadow without changing decisions."""
    metric_id = getattr(hypothesis, "metric_id", None)
    registry = load_metric_registry()
    metric = registry.get(metric_id) if isinstance(metric_id, str) else None
    allowed, path_reason = path_decision(hypothesis.target_component, settings)

    try:
        baseline = _fresh_metric_baseline(metric_id) if metric else None
    except Exception:
        baseline = None
    try:
        graph = _graph_context(hypothesis.target_component)
    except Exception:
        graph = {
            "node_present": False,
            "dependent_modules": 0,
            "tested_by_strength": 0.0,
            "regressed_by_count": 0,
            "open_contradictions": 0,
            "graph_risk": 1.0,
            "evidence_ids": [],
        }
        graph_unavailable = True
    else:
        graph_unavailable = False

    if reflections is None:
        try:
            reflections = retrieve_lessons(hypothesis.target_component, metric_id)
        except Exception:
            reflections = []
    prior_failures = _matching_prior_failures(hypothesis, reflections)
    components = {
        "path_safety": 1.0 if allowed else 0.0,
        "fresh_baseline": 1.0 if baseline else 0.0,
        "graph_safety": max(0.0, 1.0 - float(graph["graph_risk"])),
        "prior_outcomes": 0.0 if prior_failures else 1.0,
    }
    score = round(
        0.20 * components["path_safety"]
        + 0.20 * components["fresh_baseline"]
        + 0.40 * components["graph_safety"]
        + 0.20 * components["prior_outcomes"],
        4,
    )
    minimum = float(settings["security"].get("critic_min_score", 0.70))
    hard_reasons = []
    if not allowed:
        hard_reasons.append("path_rejected")
    if not metric:
        hard_reasons.append("no_registered_metric")
    if not baseline:
        hard_reasons.append("no_baseline")
    if graph_unavailable or not graph["node_present"]:
        hard_reasons.append("graph_unavailable" if graph_unavailable else "no_graph_node")
    if int(graph.get("open_contradictions", 0)) > 0:
        hard_reasons.append("open_contradiction")
    if prior_failures:
        hard_reasons.append("matching_prior_failure")
    if not hypothesis.expected_effect.strip():
        hard_reasons.append("missing_expected_effect")

    approved = not hard_reasons and score >= minimum
    reason = hard_reasons[0] if hard_reasons else (
        "approved" if approved else "below_critic_min_score"
    )
    evidence_refs = set(graph["evidence_ids"])
    if baseline:
        evidence_refs.update(baseline.get("evidence_ids", []))
    result = {
        "critic_version": "critic@2",
        "approved": approved,
        "approval_score": score,
        "minimum_score": minimum,
        "reason": reason,
        "metric_id": metric_id,
        "baseline": (
            {key: baseline[key] for key in ("n", "created_at", "host_class")}
            if baseline else None
        ),
        "graph": {key: value for key, value in graph.items() if key != "evidence_ids"},
        "components": components,
        "matching_prior_failures": prior_failures,
        "evidence_refs": sorted(item for item in evidence_refs if isinstance(item, str)),
    }
    try:
        from aether.core.trace_critic import evaluate_critic_trace_gate
        result["trace_gate"] = evaluate_critic_trace_gate(
            result["evidence_refs"], stakes="S2",
            metric_preregistered=bool(metric_id),
        )
    except Exception:
        result["trace_gate"] = {
            "status": "undetermined",
            "actionable": False,
            "reason": "trace_gate_unavailable",
            "runtime_blocking": False,
            "evolution_authority": False,
        }
    result["trace_mode"] = "shadow"
    result["trace_gate_runtime_blocking"] = False
    try:
        _record_critic_decision(hypothesis, result)
    except Exception:
        result["approved"] = False
        result["reason"] = "critic_log_unavailable"
    return result
