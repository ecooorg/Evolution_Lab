"""Deterministic evidence scoring and contradiction ledger (shadow-only)."""
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from aether.storage import db as storage_db
from aether.storage.db import connect

WEIGHTS = {"E0": 0.15, "E1": 0.80, "E2": 0.60, "E3": 0.85, "E4": 0.90}
E0_CAP = 0.30
ENGINE_VERSION = "evidence-engine@1"


def _time(value=None):
    if value is None:
        return datetime.now(timezone.utc)
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def _coverage(value):
    if not isinstance(value, dict):
        return 1.0
    for key in ("ratio", "fraction", "coverage_ratio"):
        number = value.get(key)
        if isinstance(number, (int, float)) and not isinstance(number, bool):
            return max(0.0, min(1.0, float(number)))
    seen, total = value.get("files_seen"), value.get("files_total")
    if isinstance(seen, (int, float)) and isinstance(total, (int, float)) and total > 0:
        return max(0.0, min(1.0, float(seen) / float(total)))
    return 0.5 if value.get("complete") is False else 1.0


def score_evidence(item, current_input_hash=None, now=None):
    klass = item.get("class", item.get("evidence_class", "E0"))
    if klass not in WEIGHTS:
        raise ValueError("unknown_evidence_class")
    quality = item.get("quality", 1.0)
    if isinstance(quality, bool) or not isinstance(quality, (int, float)):
        raise ValueError("invalid_evidence_quality")
    quality = max(0.0, min(1.0, float(quality)))
    expected_hash = item.get("current_input_hash", current_input_hash)
    stale = bool(expected_hash and item.get("input_hash") and expected_hash != item["input_hash"])
    freshness = 0.5 if stale else 1.0
    if item.get("created_at"):
        age = max(0.0, (_time(now) - _time(item["created_at"])).total_seconds() / 86400)
        freshness *= max(0.5, 1.0 - age / 180.0)
    coverage = _coverage(item.get("coverage", {}))
    q = quality * freshness * coverage
    return {"class": klass, "weight": WEIGHTS[klass], "quality": quality,
            "freshness": freshness, "coverage": coverage, "q": q,
            "contribution": WEIGHTS[klass] * q, "stale": stale}


def confidence_from_evidence(items, current_input_hash=None, now=None):
    selected = {}
    ordered = sorted(items, key=lambda item: (
        str(item.get("method", "")), str(item.get("input_hash", "")),
        -WEIGHTS.get(item.get("class", item.get("evidence_class", "E0")), 0),
        -float(item.get("quality", 0) or 0), str(item.get("created_at", "")),
    ))
    for item in ordered:
        key = (str(item.get("method", "")), str(item.get("input_hash", "")))
        selected.setdefault(key, item)
    scored = [score_evidence(item, current_input_hash, now) for _, item in sorted(selected.items())]
    residual = 1.0
    for item in scored:
        residual *= 1.0 - item["contribution"]
    confidence = 1.0 - residual
    classes = {item["class"] for item in scored}
    if classes and classes <= {"E0"}:
        confidence = min(confidence, E0_CAP)
    return {"confidence": max(0.0, min(1.0, confidence)),
            "evidence_count": len(scored),
            "has_external_evidence": bool(classes - {"E0"}),
            "stale": any(item["stale"] for item in scored),
            "contributions": scored}


def edge_key(edge):
    identity = {key: edge.get(key) for key in ("sources", "relation", "targets")}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def record_evidence(observation_id, evidence_class, method, input_hash, quality=1.0,
                    session_id=None, observation_ids=None, metric_id=None, cv=None,
                    session_verified=False, trace_origin=None, parent_evidence_ids=None, include_timestamp=False):
    if evidence_class not in WEIGHTS:
        raise ValueError("unknown_evidence_class")
    inferred_origin = (
        "SIMULATED" if evidence_class == "E0"
        else "DERIVED" if evidence_class == "E1"
        else "ANCHORED"
    )
    allowed_origins = {"ANCHORED", "DERIVED", "SIMULATED", "COUNTERFACTUAL"}
    if trace_origin is not None and (
        not isinstance(trace_origin, str) or trace_origin not in allowed_origins
    ):
        raise ValueError("unknown_trace_origin")
    raw_parent_ids = parent_evidence_ids or []
    if not isinstance(raw_parent_ids, (list, tuple, set)):
        raise ValueError("invalid_parent_evidence_ids")
    if any(not isinstance(item, str) or not item or len(item) > 128 for item in raw_parent_ids):
        raise ValueError("invalid_parent_evidence_ids")
    parent_ids = sorted(set(raw_parent_ids))
    if len(parent_ids) > 128:
        raise ValueError("invalid_parent_evidence_ids")
    if not isinstance(method, str) or not method or len(method) > 128:
        raise ValueError("invalid_evidence_method")
    if not isinstance(input_hash, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", input_hash):
        raise ValueError("invalid_input_hash")
    if isinstance(quality, bool) or not isinstance(quality, (int, float)) or not 0 <= quality <= 1:
        raise ValueError("invalid_evidence_quality")
    if evidence_class == "E1" and not method.startswith("indexer@"):
        raise ValueError("E1_requires_versioned_indexer_method")
    if evidence_class == "E4" and (not isinstance(session_id, str) or not session_id or session_verified is not True):
        raise ValueError("E4_requires_verified_hash_chain_session")
    if evidence_class == "E3":
        from aether.core.metrics import load_metric_registry
        metric = load_metric_registry().get(metric_id)
        if not metric or metric["kind"] != "perf":
            raise ValueError("E3_requires_registered_performance_metric")
        if isinstance(cv, bool) or not isinstance(cv, (int, float)) or cv < 0 or cv > metric["max_cv"]:
            raise ValueError("E3_requires_cv_within_metric_threshold")
    with connect() as db:
        if parent_ids:
            marks = ",".join("?" for _ in parent_ids)
            parents = db.execute(
                f"SELECT id,trace_origin FROM evidence WHERE id IN ({marks})",
                parent_ids,
            ).fetchall()
            if len(parents) != len(parent_ids):
                raise ValueError("parent_evidence_not_found")
            trust = {"ANCHORED": 0, "DERIVED": 1, "SIMULATED": 2, "COUNTERFACTUAL": 3}
            inherited_origin = max(
                (row["trace_origin"] for row in parents),
                key=lambda origin: trust.get(origin, 3),
            )
            inherited_origin = max((inherited_origin, "DERIVED"), key=lambda origin: trust[origin])
            if trace_origin is None:
                trace_origin = inherited_origin
            elif trust[trace_origin] < trust[inherited_origin]:
                raise ValueError("trace_origin_inheritance_violation")
        elif trace_origin is None:
            trace_origin = inferred_origin
        source = None
        if evidence_class != "E1":
            source = db.execute("SELECT status, host_json FROM observations WHERE id=?",
                                (observation_id,)).fetchone()
            if not source or source["status"] != "completed":
                raise ValueError("evidence_requires_completed_observation")
        if evidence_class == "E3":
            required = int(metric["min_runs"])
            ids = sorted(set(observation_ids or []) | ({observation_id} if observation_id else set()))
            if len(ids) < required:
                raise ValueError("E3_requires_metric_min_runs_same_host_code_fingerprint")
            marks = ",".join("?" for _ in ids)
            rows = db.execute(
                f"SELECT id,status,host_json,repo_sha,summary_json FROM observations WHERE id IN ({marks})",
                ids,
            ).fetchall()
            hosts = set()
            repo_shas = set()
            fingerprints = set()
            for row in rows:
                try:
                    host = json.loads(row["host_json"] or "{}")
                    summary = json.loads(row["summary_json"] or "{}")
                except (TypeError, ValueError):
                    host, summary = {}, {}
                hosts.add(host.get("host_class"))
                repo_shas.add(row["repo_sha"])
                fingerprints.add(summary.get("code_fingerprint"))
            if (
                len(rows) != len(ids)
                or any(row["status"] != "completed" for row in rows)
                or len(hosts) != 1
                or None in hosts
                or len(repo_shas) != 1
                or None in repo_shas
                or len(fingerprints) != 1
                or None in fingerprints
            ):
                raise ValueError("E3_requires_same_host_repo_and_code_fingerprint")
        duplicate = db.execute("SELECT id,created_at FROM evidence WHERE method=? AND input_hash=? LIMIT 1",
                               (method, input_hash)).fetchone()
        if duplicate:
            result = {"status": "duplicate", "id": duplicate["id"]}
            if include_timestamp:
                result["created_at"] = duplicate["created_at"]
            return result
        identity = "|".join((evidence_class, method, input_hash, observation_id or "structural"))
        evidence_id = "ev_" + hashlib.sha256(identity.encode()).hexdigest()[:24]
        created_at = _time().isoformat()
        db.execute("""INSERT INTO evidence(
                          id,observation_id,class,method,input_hash,quality,session_id,created_at,
                          trace_origin,parent_evidence_ids_json
                      ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                   (evidence_id, observation_id, evidence_class, method, input_hash,
                    float(quality), session_id, created_at, trace_origin,
                    json.dumps(parent_ids, separators=(",", ":"))))
    result = {"status": "recorded", "id": evidence_id}
    if include_timestamp:
        result["created_at"] = created_at
    return result


def evidence_for_edge(evidence_ids):
    ids = sorted(set(x for x in evidence_ids if isinstance(x, str)))
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    with connect() as db:
        rows = db.execute(f"""SELECT e.id,e.class,e.trace_origin,e.parent_evidence_ids_json,e.method,e.input_hash,e.quality,e.created_at,o.coverage_json
                              FROM evidence e LEFT JOIN observations o ON o.id=e.observation_id
                              WHERE e.id IN ({marks})""", ids).fetchall()
    return [{"id": r["id"], "class": r["class"], "origin": r["trace_origin"], "parent_evidence_ids": json.loads(r["parent_evidence_ids_json"] or "[]"), "method": r["method"],
             "input_hash": r["input_hash"], "quality": r["quality"],
             "created_at": r["created_at"],
             "coverage": json.loads(r["coverage_json"]) if r["coverage_json"] else {}}
            for r in rows]


def _open_contradiction_count():
    path = storage_db.DB_PATH
    if not path.exists():
        return 0
    uri = path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True, timeout=3)
    try:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='contradictions'"
        ).fetchone()
        if not exists:
            return 0
        return connection.execute(
            "SELECT COUNT(*) FROM contradictions WHERE status='open'"
        ).fetchone()[0]
    finally:
        connection.close()


def coherence_score(graph, open_contradictions=None):
    if open_contradictions is None:
        open_contradictions = _open_contradiction_count()
    active = sum(e.get("status", "active") == "active" for e in graph.get("hyperedges", []))
    return (1.0 if not open_contradictions else 0.0) if not active else max(0.0, 1.0 - open_contradictions / active)


def evaluate_graph(graph, current_hashes=None, now=None):
    """Compute a proposed graph snapshot without mutating or persisting graph state."""
    proposed = json.loads(json.dumps(graph))
    current_hashes = current_hashes or {}
    reports = []
    for edge in proposed.get("hyperedges", []):
        if edge.get("origin") == "hypothesis":
            edge["confidence"] = min(float(edge.get("confidence", 0)), E0_CAP)
            reports.append({"edge_id": edge.get("id"), "confidence": edge["confidence"], "reason": "e0_cap"})
            continue
        evidence = evidence_for_edge(edge.get("evidence_ids", []))
        current_hash_values = set(current_hashes.values())
        if current_hash_values:
            for item in evidence:
                item["current_input_hash"] = (
                    item["input_hash"] if item["input_hash"] in current_hash_values
                    else "sha256:" + ("0" * 64)
                )
        score = confidence_from_evidence(evidence, now=now)
        edge["confidence"], edge["evidence_count"] = score["confidence"], score["evidence_count"]
        if score["stale"]:
            edge["status"] = "stale"
        reports.append({"edge_id": edge.get("id"), **score})
    return {"mode": "shadow", "graph": proposed, "edges": reports,
            "coherence": coherence_score(proposed)}


def enqueue_measurement(node_id, reason, priority=1.0):
    if not isinstance(node_id, str) or not node_id or len(node_id) > 1024:
        raise ValueError("invalid_measure_queue_node")
    if isinstance(priority, bool) or not isinstance(priority, (int, float)) or not 0 <= priority <= 1:
        raise ValueError("invalid_measure_queue_priority")
    with connect() as db:
        row = db.execute("SELECT id FROM measure_queue WHERE node_id=? AND reason=? AND status='queued'",
                         (node_id, str(reason)[:256])).fetchone()
        if row:
            db.execute("UPDATE measure_queue SET priority=MAX(priority,?) WHERE id=?",
                       (float(priority), row["id"]))
            return row["id"]
        cursor = db.execute("""INSERT INTO measure_queue(node_id,reason,priority,status,enqueued_at)
                               VALUES(?,?,?,'queued',?)""",
                            (node_id, str(reason)[:256], float(priority), _time().isoformat()))
        return cursor.lastrowid


def record_contradiction(existing, proposed, reason="strength_delta"):
    key = edge_key(existing)
    with connect() as db:
        row = db.execute("SELECT id FROM contradictions WHERE edge_key=? AND status='open'", (key,)).fetchone()
        if row:
            return row["id"]
        cursor = db.execute("""INSERT INTO contradictions(edge_key,existing_json,proposed_json,status,opened_at)
                               VALUES(?,?,?,'open',?)""",
                            (key, json.dumps(existing, sort_keys=True),
                             json.dumps({"reason": reason, **proposed}, sort_keys=True), _time().isoformat()))
        contradiction_id = cursor.lastrowid
    for node_id in existing.get("sources", []) + existing.get("targets", []):
        enqueue_measurement(node_id, "open_contradiction", 1.0)
    return contradiction_id


def resolve_contradiction(contradiction_id, resolution, owner_authorized=False):
    if not owner_authorized:
        raise PermissionError("owner_authorization_required")
    if not isinstance(resolution, str) or not resolution.strip() or len(resolution) > 512:
        raise ValueError("resolution_required")
    with connect() as db:
        cursor = db.execute("""UPDATE contradictions SET status='resolved',resolved_at=?,resolution=?
                               WHERE id=? AND status='open'""",
                            (_time().isoformat(), resolution.strip(), int(contradiction_id)))
        if cursor.rowcount != 1:
            raise ValueError("open_contradiction_not_found")
    return {"status": "resolved", "id": int(contradiction_id)}


def mark_node_stale(graph, node_id, new_hash):
    if not isinstance(new_hash, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", new_hash):
        raise ValueError("invalid_content_hash")
    proposed = json.loads(json.dumps(graph))
    node = next((n for n in proposed.get("nodes", []) if n.get("id") == node_id), None)
    if node is None:
        raise ValueError("graph_node_not_found")
    if node.get("content_hash") == new_hash:
        return {"changed": False, "graph": proposed, "queued": False}
    node["content_hash"], node["status"] = new_hash, "stale"
    for edge in proposed.get("hyperedges", []):
        if node_id in edge.get("sources", []) + edge.get("targets", []):
            edge["status"] = "stale"
            edge["stale_since"] = _time().isoformat()
    enqueue_measurement(node_id, "content_hash_changed", 1.0)
    return {"changed": True, "graph": proposed, "queued": True}


def check_graph_invariants(graph, evidence_lookup=None):
    errors = []
    nodes = {n.get("id"): n for n in graph.get("nodes", [])}
    for node in graph.get("nodes", []):
        if not 0 <= float(node.get("sti", 0)) <= 1:
            errors.append("I-7:node_sti:" + str(node.get("id")))
        if node.get("type") == "module" and not node.get("content_hash"):
            errors.append("I-6:module_missing_content_hash:" + str(node.get("id")))
    for edge in graph.get("hyperedges", []):
        conf, strength = float(edge.get("confidence", 0)), float(edge.get("strength", 0))
        if not 0 <= conf <= 1 or not 0 <= strength <= 1:
            errors.append("I-7:edge_range:" + str(edge.get("id")))
        if edge.get("origin") != "hypothesis" and not edge.get("evidence_ids"):
            errors.append("I-2:missing_evidence:" + str(edge.get("id")))
        classes = {x.get("class", x.get("evidence_class"))
                   for x in (evidence_lookup or {}).get(edge.get("id"), [])}
        if conf > .5 and not classes.intersection({"E1", "E2", "E3", "E4"}):
            errors.append("I-1:confidence_without_external_evidence:" + str(edge.get("id")))
        known_evidence = (evidence_lookup or {}).get(edge.get("id"), [])
        known_ids = {item.get("id") for item in known_evidence}
        if evidence_lookup is not None:
            for evidence_id in edge.get("evidence_ids", []):
                if evidence_id not in known_ids:
                    errors.append("I-5:missing_evidence:" + str(evidence_id))
        for node_id in edge.get("sources", []) + edge.get("targets", []):
            if node_id not in nodes:
                errors.append("I-5:missing_node:" + str(edge.get("id")))
    return {"valid": not errors, "errors": errors, "count": len(errors)}


def detect_measurement_contradiction(edge, observed_value, baseline, noise_threshold):
    """Open a contradiction only when a value clears the baseline CI by 3 noise bands."""
    if not isinstance(baseline, dict) or baseline.get("median") is None:
        return None
    if isinstance(observed_value, bool) or not isinstance(observed_value, (int, float)):
        raise ValueError("invalid_observed_metric")
    if isinstance(noise_threshold, bool) or not isinstance(noise_threshold, (int, float)) or not 0 <= noise_threshold <= 1:
        raise ValueError("invalid_noise_threshold")
    median = float(baseline["median"])
    band = abs(median) * float(noise_threshold) * 3.0
    low = float(baseline.get("ci_low", median)) - band
    high = float(baseline.get("ci_high", median)) + band
    if low <= float(observed_value) <= high:
        return None
    proposed = dict(edge)
    proposed["measurement"] = {"value": float(observed_value), "baseline": baseline,
                               "reason": "outside_three_noise_bands"}
    return record_contradiction(edge, proposed, "measurement_outside_baseline_ci")
