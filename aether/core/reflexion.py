"""Structured, evidence-linked Reflexion records for the Critic."""
from __future__ import annotations

import json
import hashlib
import math
from datetime import datetime, timedelta, timezone

from aether.storage.db import connect


FAILURE_OUTCOMES = {"failed", "regression", "regressed", "rolled_back"}


def record_reflexion(
    target_component,
    metric_id,
    prediction,
    observed_result,
    cause_hypothesis,
    cause_uncertainty,
    lesson,
    evidence_ids,
    outcome,
    applicability=None,
    expires_days=90,
):
    if not isinstance(target_component, str) or not target_component.strip():
        raise ValueError("target_component_required")
    if not isinstance(metric_id, str) or not metric_id.strip():
        raise ValueError("metric_id_required")
    if not isinstance(cause_hypothesis, str) or not cause_hypothesis.strip():
        raise ValueError("cause_hypothesis_required")
    if not isinstance(lesson, str) or not lesson.strip():
        raise ValueError("lesson_required")
    try:
        uncertainty = float(cause_uncertainty)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid_cause_uncertainty") from exc
    if isinstance(cause_uncertainty, bool) or not math.isfinite(uncertainty) or not 0 <= uncertainty <= 1:
        raise ValueError("invalid_cause_uncertainty")
    if outcome not in FAILURE_OUTCOMES | {"succeeded", "neutral"}:
        raise ValueError("invalid_reflexion_outcome")
    if isinstance(expires_days, bool) or not isinstance(expires_days, int) or not 1 <= expires_days <= 3650:
        raise ValueError("invalid_reflexion_expiry")
    refs = list(dict.fromkeys(evidence_ids or []))
    if not refs or any(not isinstance(item, str) or not item for item in refs):
        raise ValueError("evidence_link_required")
    try:
        json.dumps(prediction, ensure_ascii=False)
        json.dumps(observed_result, ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("prediction_and_result_must_be_json_serializable") from exc
    scope = applicability or {
        "target_component": target_component.strip(),
        "metric_id": metric_id.strip(),
        "scope": "same_component_metric",
    }
    if not isinstance(scope, dict):
        raise ValueError("invalid_reflexion_applicability")
    if scope.get("target_component", target_component) not in {target_component, "*"}:
        raise ValueError("reflexion_applicability_target_mismatch")
    if scope.get("metric_id", metric_id) not in {metric_id, "*"}:
        raise ValueError("reflexion_applicability_metric_mismatch")
    now = datetime.now(timezone.utc)
    record = {
        "schema": "reflexion@1",
        "target_component": target_component.strip(),
        "metric_id": metric_id.strip(),
        "prediction": prediction,
        "observed_result": observed_result,
        "cause_hypothesis": cause_hypothesis.strip(),
        "cause_uncertainty": round(uncertainty, 6),
        "lesson": lesson.strip(),
        "applicability": scope,
        "evidence_ids": refs,
        "outcome": outcome,
        "status": "active",
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(days=expires_days)).isoformat(),
    }
    with connect() as db:
        marks = ",".join("?" for _ in refs)
        found = db.execute(
            f"SELECT id,class FROM evidence WHERE id IN ({marks})", refs
        ).fetchall()
        if {row["id"] for row in found} != set(refs):
            raise ValueError("unknown_reflexion_evidence")
        if any(row["class"] == "E0" for row in found):
            raise ValueError("reflexion_requires_evidence_class_e1_or_higher")
        content = json.dumps(record, ensure_ascii=False, sort_keys=True)
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        cursor = db.execute(
            "INSERT OR IGNORE INTO reflections(content,outcome,content_hash) VALUES(?,?,?)",
            (content, "reflexion_lesson", content_hash),
        )
        if cursor.rowcount == 0:
            existing = db.execute(
                "SELECT id FROM reflections WHERE outcome=? AND content_hash=?",
                ("reflexion_lesson", content_hash),
            ).fetchone()
            return {"id": existing["id"] if existing else None, "record": record, "status": "duplicate"}
        reflection_id = cursor.lastrowid
    return {"id": reflection_id, "record": record}


def retrieve_lessons(target_component, metric_id, max_uncertainty=0.5, limit=10, now=None):
    """Return only active, relevant, unexpired, evidence-backed lessons."""
    threshold = float(max_uncertainty)
    if not 0 <= threshold <= 1:
        raise ValueError("invalid_max_uncertainty")
    bounded_limit = max(1, min(int(limit), 50))
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    with connect() as db:
        rows = db.execute(
            """SELECT id,content,outcome,created_at FROM reflections
               WHERE outcome='reflexion_lesson' ORDER BY id DESC LIMIT 200"""
        ).fetchall()
    results = []
    for row in rows:
        try:
            record = json.loads(row["content"] or "{}")
            expires = datetime.fromisoformat(record["expires_at"].replace("Z", "+00:00"))
            uncertainty = float(record["cause_uncertainty"])
        except (TypeError, ValueError, KeyError, json.JSONDecodeError):
            continue
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        applicability = record.get("applicability") or {}
        if not isinstance(applicability, dict):
            continue
        applicable_target = applicability.get("target_component", target_component)
        applicable_metric = applicability.get("metric_id", metric_id)
        if (
            record.get("schema") != "reflexion@1"
            or record.get("status") != "active"
            or expires <= current
            or uncertainty > threshold
            or not record.get("evidence_ids")
            or record.get("target_component") != target_component
            or record.get("metric_id") != metric_id
            or applicable_target not in {target_component, "*"}
            or applicable_metric not in {metric_id, "*"}
        ):
            continue
        results.append({
            "id": row["id"],
            "content": row["content"],
            "outcome": row["outcome"],
            "created_at": row["created_at"],
        })
        if len(results) >= bounded_limit:
            break
    return results
