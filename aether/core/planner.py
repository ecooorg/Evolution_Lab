"""Budgeted, deterministic planning and execution of read-only source measurements."""
from __future__ import annotations

import json
import math
import os
import time
import uuid
from datetime import datetime, timezone
from statistics import median
from pathlib import Path

from aether.bridge.measurement import ROOT, _repo_sha, code_fingerprint, run_profile
from aether.core.metrics import load_metric_registry
from aether.core.prediction import estimate_noise, normalized_prediction_error, novelty_decay
from aether.core.hypergraph import load_graph
from aether.storage.db import connect


WEIGHTS = {
    "staleness": 0.30,
    "confidence_gap": 0.20,
    "sti": 0.20,
    "centrality": 0.10,
    "cost_efficiency": 0.10,
    "novelty": 0.10,
}
DEFAULT_ESTIMATED_SECONDS = 45.0
PROFILE_NAME = "source_inventory"


def _clamp01(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(number):
        return 0.0
    return max(0.0, min(1.0, number))


def _parse_datetime(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _node_confidence(node, db):
    explicit = node.get("confidence")
    if explicit is not None:
        return _clamp01(explicit)
    evidence_ids = [str(value) for value in node.get("evidence_ids", []) if value]
    qualities = []
    for offset in range(0, len(evidence_ids), 900):
        batch = evidence_ids[offset:offset + 900]
        placeholders = ",".join("?" for _ in batch)
        rows = db.execute(
            f"SELECT quality FROM evidence WHERE id IN ({placeholders})",
            batch,
        ).fetchall()
        qualities.extend(
            _clamp01(row["quality"]) for row in rows if row["quality"] is not None
        )
    return round(sum(qualities) / len(qualities), 6) if qualities else 0.0


def _node_staleness(node, now):
    verified = (
        _parse_datetime(node.get("last_verified"))
        or _parse_datetime(node.get("updated_at"))
        or _parse_datetime(node.get("first_seen"))
    )
    if verified is None:
        return 1.0
    age_days = max(0.0, (now - verified).total_seconds() / 86400.0)
    return _clamp01(age_days / 30.0)


def _graph_centrality(graph):
    degree = {node["id"]: 0 for node in graph.get("nodes", []) if node.get("id")}
    for edge in graph.get("hyperedges", []):
        if edge.get("status", "active") != "active" or edge.get("origin") == "hypothesis":
            continue
        for node_id in set(edge.get("sources", []) + edge.get("targets", [])):
            if node_id in degree:
                degree[node_id] += 1
    maximum = max(degree.values(), default=0)
    if maximum <= 0:
        return {node_id: 0.0 for node_id in degree}
    return {node_id: degree_value / maximum for node_id, degree_value in degree.items()}


def _estimated_seconds(node, db):
    target = node.get("path") or node.get("id", "").removeprefix("module:")
    rows = db.execute(
        """SELECT duration_ms FROM observations
           WHERE profile=? AND target=? AND status='completed' AND duration_ms>0
           ORDER BY started_at DESC LIMIT 20""",
        (PROFILE_NAME, target),
    ).fetchall()
    if not rows:
        rows = db.execute(
            """SELECT duration_ms FROM observations
               WHERE profile=? AND status='completed' AND duration_ms>0
               ORDER BY started_at DESC LIMIT 20""",
            (PROFILE_NAME,),
        ).fetchall()
    values = [max(0.0, float(row["duration_ms"])) / 1000.0 for row in rows]
    return round(float(median(values)), 3) if values else DEFAULT_ESTIMATED_SECONDS


def _prediction_metadata(node, db, estimated_seconds, repo_sha, fingerprint, metric):
    target = node.get("path") or node.get("id", "").removeprefix("module:")
    rows = db.execute(
        """SELECT duration_ms,host_json,repo_sha,summary_json FROM observations
           WHERE profile=? AND target=? AND status='completed' AND duration_ms>0
           ORDER BY started_at DESC LIMIT 50""",
        (PROFILE_NAME, target),
    ).fetchall()
    current_host = None
    if rows:
        try:
            current_host = json.loads(rows[0]["host_json"] or "{}").get("host_class")
        except (TypeError, ValueError):
            current_host = None
    samples = []
    for row in rows:
        try:
            host = json.loads(row["host_json"] or "{}")
            summary = json.loads(row["summary_json"] or "{}")
        except (TypeError, ValueError):
            continue
        if (
            row["repo_sha"] == repo_sha
            and current_host
            and host.get("host_class") == current_host
            and summary.get("code_fingerprint") == fingerprint
        ):
            samples.append(row["duration_ms"])
    predicted_value = max(0.0, float(estimated_seconds) * 1000.0)
    noise = estimate_noise(
        predicted_value,
        samples,
        threshold=float(metric.get("noise_threshold", 0.10)),
        min_samples=int(metric.get("min_runs", 7)),
    )
    return {
        "metric_id": "M-05",
        "predicted_value": round(predicted_value, 3),
        "predicted_sigma": noise["predicted_sigma"],
        "noise_floor": noise["noise_floor"],
        "noise_source": noise["noise_source"],
        "sample_count": noise["sample_count"],
        "source_fingerprint": fingerprint,
    }


def _priority_components(node, db, centrality, now, budget_seconds, repeat_count=0, weights=None):
    confidence = _node_confidence(node, db)
    staleness = _node_staleness(node, now)
    sti = _clamp01(node.get("sti", 0.0))
    graph_centrality = _clamp01(centrality.get(node["id"], 0.0))
    estimated_seconds = _estimated_seconds(node, db)
    cost_efficiency = 1.0 - min(1.0, estimated_seconds / budget_seconds)
    components = {
        "staleness": round(staleness, 6),
        "confidence_gap": round(1.0 - confidence, 6),
        "sti": round(sti, 6),
        "centrality": round(graph_centrality, 6),
        "cost_efficiency": round(_clamp01(cost_efficiency), 6),
        "novelty": novelty_decay(repeat_count),
    }
    selected_weights = weights or WEIGHTS
    priority = sum(selected_weights[key] * components[key] for key in selected_weights)
    return round(priority, 6), components, estimated_seconds


def _effective_score_weights(candidates):
    """Drop constant ranking signals and renormalize the remaining terms."""
    weights = dict(WEIGHTS)
    for key in WEIGHTS:
        values = [float(item.get("score_components", {}).get(key, 0.0)) for item in candidates]
        if not values or max(values) - min(values) <= 1e-9:
            weights[key] = 0.0
    total = sum(weights.values())
    if total <= 0:
        return {key: 0.0 for key in weights}
    return {key: round(value / total, 6) for key, value in weights.items()}


def _reason(components):
    signals = []
    if components["staleness"] >= 0.5:
        signals.append("stale")
    if components["confidence_gap"] >= 0.5:
        signals.append("low_confidence")
    if components["sti"] >= 0.5:
        signals.append("high_sti")
    if components["centrality"] >= 0.5:
        signals.append("high_centrality")
    if components.get("novelty", 1.0) < 0.5:
        signals.append("repeated_target")
    return ",".join(signals) if signals else "scheduled_baseline_measurement"


def _trace_eig_shadow(candidates, metric):
    """Calculate EIG/cost only when measurement accuracy is calibrated; never reorder runtime."""
    runtime_order = [item["node_id"] for item in candidates]
    sensitivity = metric.get("sensitivity") if isinstance(metric, dict) else None
    specificity = metric.get("specificity") if isinstance(metric, dict) else None
    if (
        isinstance(sensitivity, bool) or not isinstance(sensitivity, (int, float))
        or isinstance(specificity, bool) or not isinstance(specificity, (int, float))
        or not math.isfinite(float(sensitivity)) or not math.isfinite(float(specificity))
        or not 0.0 <= float(sensitivity) <= 1.0
        or not 0.0 <= float(specificity) <= 1.0
    ):
        return {
            "status": "undetermined",
            "reason": "measurement_accuracy_not_calibrated",
            "legacy_order": runtime_order,
            "eig_order": [],
            "runtime_order": runtime_order,
            "would_change_order": False,
            "mode": "shadow",
            "runtime_blocking": False,
            "evolution_authority": False,
        }
    from aether.core.trace_planner import shadow_plan_report
    trace_candidates = [
        {
            "id": item["node_id"],
            "confidence": _clamp01(1.0 - item["score_components"].get("confidence_gap", 1.0)),
            "sensitivity": float(sensitivity),
            "specificity": float(specificity),
            "cost": max(0.001, float(item.get("estimated_seconds", DEFAULT_ESTIMATED_SECONDS))),
            "legacy_priority": float(item.get("priority", 0.0)),
        }
        for item in candidates
    ]
    report = shadow_plan_report(trace_candidates)
    report["status"] = "computed"
    return report


def build_plan(budget_runs=5, budget_seconds=1200, now=None):
    """Build a deterministic read-only source-inventory plan; do not execute it."""
    if isinstance(budget_runs, bool) or not isinstance(budget_runs, int) or not 1 <= budget_runs <= 100:
        raise ValueError("invalid_budget_runs")
    if (
        isinstance(budget_seconds, bool)
        or not isinstance(budget_seconds, (int, float))
        or not 1 <= float(budget_seconds) <= 7200
    ):
        raise ValueError("invalid_budget_seconds")

    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    graph = load_graph()
    centrality = _graph_centrality(graph)
    candidate_groups = {}
    queued_ids = set()
    repo_sha = _repo_sha(ROOT) or os.getenv("GITHUB_SHA", "unknown")
    fingerprint = code_fingerprint()
    metric = load_metric_registry().get("M-05", {})

    with connect() as db:
        queued_ids = {
            row["node_id"] for row in db.execute(
                "SELECT node_id FROM measure_queue WHERE status IN ('queued','running')"
            ).fetchall()
        }
        queued_targets = {
            Path(node.get("path") or node.get("id", "").removeprefix("module:")).parent.as_posix()
            for node in graph.get("nodes", []) if node.get("id") in queued_ids
        }
        for node in graph.get("nodes", []):
            node_id = node.get("id", "")
            path = node.get("path") or node_id.removeprefix("module:")
            if (
                node.get("type") not in {"module", "function"}
                or node.get("origin") not in {"structural", "measured"}
                or node.get("status", "active") != "active"
                or not path.startswith("src/")
                or node_id in queued_ids
            ):
                continue
            repeat_count = db.execute(
                """SELECT COUNT(*) FROM (
                       SELECT 1 FROM prediction_records
                       WHERE node_id=? ORDER BY registered_at DESC LIMIT 7
                   )""",
                (node_id,),
            ).fetchone()[0]
            measurement_target = Path(path).parent.as_posix()
            if measurement_target in queued_targets:
                continue
            measurement_node = {**node, "path": measurement_target}
            priority, components, estimated_seconds = _priority_components(
                measurement_node, db, centrality, now, float(budget_seconds), repeat_count
            )
            prediction = _prediction_metadata(
                measurement_node, db, estimated_seconds, repo_sha, fingerprint, metric
            )
            candidate = {
                "node_id": node_id,
                "member_node_ids": [node_id],
                "member_count": 1,
                "target": measurement_target,
                "profile": PROFILE_NAME,
                "priority": priority,
                "score_components": components,
                "estimated_seconds": estimated_seconds,
                "reason": _reason(components),
                "repeat_count": repeat_count,
                "prediction": prediction,
            }
            existing = candidate_groups.get(measurement_target)
            if existing is None:
                candidate_groups[measurement_target] = candidate
            else:
                members = existing["member_node_ids"] + [node_id]
                if candidate["priority"] > existing["priority"]:
                    candidate["member_node_ids"] = members
                    candidate["member_count"] = len(members)
                    candidate_groups[measurement_target] = candidate
                else:
                    existing["member_node_ids"] = members
                    existing["member_count"] = len(members)

    candidates = list(candidate_groups.values())
    effective_weights = _effective_score_weights(candidates)
    for item in candidates:
        item["priority"] = round(sum(effective_weights[key] * item["score_components"][key] for key in effective_weights), 6)
    candidates.sort(key=lambda item: (-item["priority"], item["target"], item["node_id"]))
    selected = []
    deferred = []
    spent = 0.0
    for item in candidates:
        if len(selected) >= budget_runs:
            deferred.append({**item, "deferred_reason": "run_budget"})
        elif spent + item["estimated_seconds"] > float(budget_seconds):
            deferred.append({**item, "deferred_reason": "time_budget"})
        else:
            selected.append(item)
            spent += item["estimated_seconds"]

    return {
        "status": "planned",
        "plan_id": "plan_" + uuid.uuid4().hex[:16],
        "created_at": now.isoformat(),
        "repo_sha": repo_sha,
        "graph_schema_version": graph.get("schema_version", 1),
        "score_weights": WEIGHTS,
        "effective_score_weights": effective_weights,
        "budget": {"max_runs": budget_runs, "max_seconds": float(budget_seconds)},
        "summary": {
            "eligible_candidates": len(candidates),
            "selected_runs": len(selected),
            "deferred_runs": len(deferred),
            "estimated_seconds": round(spent, 3),
        },
        "selected": selected,
        "deferred": deferred,
        "trace_eig_shadow": _trace_eig_shadow(selected, metric),
    }


def _save_plan(db, plan):
    db.execute(
        "UPDATE measurement_runs SET planned_json=? WHERE run_id=?",
        (json.dumps(plan, ensure_ascii=False, sort_keys=True), plan["plan_id"]),
    )


def persist_plan(plan):
    """Persist the plan and enqueue its selected, read-only measurements."""
    created = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        db.execute(
            """INSERT INTO measurement_runs(
                run_id,trigger,repo_sha,started_at,planned_json,status
            ) VALUES(?,?,?,?,?,'planned')""",
            (
                plan["plan_id"], "measure --plan", plan["repo_sha"], created,
                json.dumps(plan, ensure_ascii=False, sort_keys=True),
            ),
        )
        for item in plan["selected"]:
            existing = db.execute(
                "SELECT id FROM measure_queue WHERE node_id=? AND status IN ('queued','running') LIMIT 1",
                (item["node_id"],),
            ).fetchone()
            if existing:
                item["queue_status"] = "already_queued"
                continue
            prediction = item["prediction"]
            prediction_id = "pred_" + uuid.uuid4().hex[:16]
            item["prediction_id"] = prediction_id
            db.execute(
                """INSERT INTO prediction_records(
                    id,plan_id,node_id,target,metric_id,predicted_value,predicted_sigma,
                    noise_floor,noise_source,source_fingerprint,registered_at,status
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?,'registered')""",
                (
                    prediction_id, plan["plan_id"], item["node_id"], item["target"],
                    prediction["metric_id"], prediction["predicted_value"],
                    prediction["predicted_sigma"], prediction["noise_floor"],
                    prediction["noise_source"], prediction["source_fingerprint"], created,
                ),
            )
            cursor = db.execute(
                """INSERT INTO measure_queue(node_id,reason,priority,status,enqueued_at)
                   VALUES(?,?,?,'queued',?)""",
                (item["node_id"], item["reason"], item["priority"], created),
            )
            item["queue_id"] = cursor.lastrowid
            item["queue_status"] = "queued"
        _save_plan(db, plan)
    return plan


def execute_plan(plan, budget_seconds=1200):
    """Execute only planned source_inventory reads, stopping at the time budget."""
    started = time.monotonic()
    completed = 0
    failed = 0
    deferred = 0
    with connect() as db:
        db.execute(
            "UPDATE measurement_runs SET status='running' WHERE run_id=?",
            (plan["plan_id"],),
        )

    for item in plan["selected"]:
        elapsed = time.monotonic() - started
        remaining = float(budget_seconds) - elapsed
        if item.get("queue_status") == "already_queued":
            item["execution"] = {"status": "skipped", "reason": "already_queued"}
            deferred += 1
            continue
        if remaining < min(item["estimated_seconds"], 45.0):
            item["execution"] = {"status": "deferred", "reason": "time_budget"}
            deferred += 1
            continue

        queue_id = item.get("queue_id")
        now = datetime.now(timezone.utc).isoformat()
        with connect() as db:
            db.execute(
                "UPDATE measure_queue SET status='running',started_at=? WHERE id=?",
                (now, queue_id),
            )
        try:
            result = run_profile(item["profile"], target=item["target"])
        except Exception:
            result = {"status": "unavailable", "errors": ["profile_execution_failed"]}

        observation = result.get("observation") or {}
        execution_status = result.get("status", "unavailable")
        prediction_result = None
        prediction_id = item.get("prediction_id")
        if prediction_id:
            observed_value = observation.get("duration_ms")
            observed_at = datetime.now(timezone.utc).isoformat()
            with connect() as db:
                if execution_status == "completed" and observed_value is not None:
                    prediction = db.execute(
                        "SELECT predicted_value,predicted_sigma,noise_floor FROM prediction_records WHERE id=? AND status='registered'",
                        (prediction_id,),
                    ).fetchone()
                    evidence_ids = []
                    observation_id = observation.get("id")
                    if observation_id:
                        evidence_ids = [
                            row["id"] for row in db.execute(
                                "SELECT id FROM evidence WHERE observation_id=? ORDER BY id",
                                (observation_id,),
                            ).fetchall()
                        ]
                    if prediction:
                        error = normalized_prediction_error(
                            prediction["predicted_value"], observed_value,
                            prediction["predicted_sigma"], prediction["noise_floor"],
                        )
                        db.execute(
                            """UPDATE prediction_records SET observed_value=?,observed_at=?,
                               prediction_error=?,status='resolved',evidence_ids_json=? WHERE id=?""",
                            (float(observed_value), observed_at, error,
                             json.dumps(evidence_ids), prediction_id),
                        )
                        prediction_result = {
                            "prediction_id": prediction_id,
                            "prediction_error": error,
                            "noise_aware": True,
                            "evidence_ids": evidence_ids,
                        }
                else:
                    db.execute(
                        "UPDATE prediction_records SET status='unavailable',observed_at=? WHERE id=? AND status='registered'",
                        (observed_at, prediction_id),
                    )
        item["prediction_result"] = prediction_result
        item["execution"] = {
            "status": execution_status,
            "observation_id": observation.get("id"),
            "errors": result.get("errors", []),
        }
        finished = datetime.now(timezone.utc).isoformat()
        queue_status = "completed" if execution_status == "completed" else "failed"
        with connect() as db:
            db.execute(
                "UPDATE measure_queue SET status=?,finished_at=? WHERE id=?",
                (queue_status, finished, queue_id),
            )
            _save_plan(db, plan)
        if queue_status == "completed":
            completed += 1
        else:
            failed += 1
        if time.monotonic() - started >= float(budget_seconds):
            break

    for item in plan["selected"]:
        if "execution" not in item:
            item["execution"] = {"status": "deferred", "reason": "time_budget"}
            deferred += 1

    plan["summary"].update({
        "completed_runs": completed,
        "failed_runs": failed,
        "deferred_execution_runs": deferred,
        "elapsed_seconds": round(time.monotonic() - started, 3),
    })
    if failed and not completed:
        plan["status"] = "failed"
    elif deferred or failed:
        plan["status"] = "partial"
    else:
        plan["status"] = "completed"

    with connect() as db:
        db.execute(
            "UPDATE measurement_runs SET status=?,finished_at=?,planned_json=? WHERE run_id=?",
            (
                plan["status"], datetime.now(timezone.utc).isoformat(),
                json.dumps(plan, ensure_ascii=False, sort_keys=True), plan["plan_id"],
            ),
        )
    return plan


def plan_measurements(budget_runs=5, budget_seconds=1200, dry_run=False):
    """Build, persist and execute a budgeted measurement plan; dry-run is read-only."""
    plan = build_plan(budget_runs=budget_runs, budget_seconds=budget_seconds)
    if dry_run:
        plan["status"] = "dry_run"
        return plan
    persist_plan(plan)
    return execute_plan(plan, budget_seconds=budget_seconds)
