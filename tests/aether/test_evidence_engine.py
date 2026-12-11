import pytest

"""Deterministic evidence scoring and contradiction ledger (shadow-only)."""
import hashlib
import json
from datetime import datetime, timezone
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
    stale = bool(current_input_hash and item.get("input_hash")
                 and current_input_hash != item["input_hash"])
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
    unique, scored = set(), []
    for item in items:
        key = (str(item.get("method", "")), str(item.get("input_hash", "")))
        if key in unique:
            continue
        unique.add(key)
        scored.append(score_evidence(item, current_input_hash, now))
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
                    session_id=None, observation_ids=None):
    if evidence_class not in WEIGHTS:
        raise ValueError("unknown_evidence_class")
    if not isinstance(method, str) or not method or len(method) > 128:
        raise ValueError("invalid_evidence_method")
    if not isinstance(input_hash, str) or len(input_hash) != 71 or not input_hash.startswith("sha256:"):
        raise ValueError("invalid_input_hash")
    if isinstance(quality, bool) or not isinstance(quality, (int, float)) or not 0 <= quality <= 1:
        raise ValueError("invalid_evidence_quality")
    if evidence_class == "E1" and not method.startswith("indexer@"):
        raise ValueError("E1_requires_versioned_indexer_method")
    with connect() as db:
        source = None
        if evidence_class != "E1":
            source = db.execute("SELECT status, host_json FROM observations WHERE id=?",
                                (observation_id,)).fetchone()
            if not source or source["status"] != "completed":
                raise ValueError("evidence_requires_completed_observation")
        if evidence_class == "E3":
            ids = sorted(set(observation_ids or []) | ({observation_id} if observation_id else set()))
            if len(ids) < 3:
                raise ValueError("E3_requires_three_completed_same_host_observations")
            marks = ",".join("?" for _ in ids)
            rows = db.execute(f"SELECT id,status,host_json FROM observations WHERE id IN ({marks})", ids).fetchall()
            hosts = {json.loads(row["host_json"]).get("host_class") for row in rows}
            if len(rows) != len(ids) or any(row["status"] != "completed" for row in rows) or len(hosts) != 1:
                raise ValueError("E3_requires_three_completed_same_host_observations")
        duplicate = db.execute("SELECT id FROM evidence WHERE method=? AND input_hash=? LIMIT 1",
                               (method, input_hash)).fetchone()
        if duplicate:
            return {"status": "duplicate", "id": duplicate["id"]}
        identity = "|".join((evidence_class, method, input_hash, observation_id or "structural"))
        evidence_id = "ev_" + hashlib.sha256(identity.encode()).hexdigest()[:24]
        db.execute("""INSERT INTO evidence(id,observation_id,class,method,input_hash,quality,session_id,created_at)
                      VALUES(?,?,?,?,?,?,?,?)""",
                   (evidence_id, observation_id, evidence_class, method, input_hash,
                    float(quality), session_id, _time().isoformat()))
    return {"status": "recorded", "id": evidence_id}


def evidence_for_edge(evidence_ids):
    ids = sorted(set(x for x in evidence_ids if isinstance(x, str)))
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    with connect() as db:
        rows = db.execute(f"""SELECT e.id,e.class,e.method,e.input_hash,e.quality,e.created_at,o.coverage_json
                              FROM evidence e LEFT JOIN observations o ON o.id=e.observation_id
                              WHERE e.id IN ({marks})""", ids).fetchall()
    return [{"id": r["id"], "class": r["class"], "method": r["method"],
             "input_hash": r["input_hash"], "quality": r["quality"],
             "created_at": r["created_at"],
             "coverage": json.loads(r["coverage_json"]) if r["coverage_json"] else {}}
            for r in rows]


def coherence_score(graph, open_contradictions=None):
    if open_contradictions is None:
        with connect() as db:
            open_contradictions = db.execute("SELECT COUNT(*) n FROM contradictions WHERE status='open'").fetchone()["n"]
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
        hashes = {current_hashes[n] for n in edge.get("sources", []) + edge.get("targets", []) if n in current_hashes}
        current = next(iter(hashes)) if len(hashes) == 1 else None
        score = confidence_from_evidence(evidence, current, now)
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
    if not isinstance(new_hash, str) or len(new_hash) != 71 or not new_hash.startswith("sha256:"):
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
        for node_id in edge.get("sources", []) + edge.get("targets", []):
            if node_id not in nodes:
                errors.append("I-5:missing_node:" + str(edge.get("id")))
    return {"valid": not errors, "errors": errors, "count": len(errors)}


def test_e1_can_be_persisted_without_observation_and_is_deduplicated(tmp_path, monkeypatch):
    from aether.core.evidence import record_evidence
    from aether.storage import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    digest = "sha256:" + "c" * 64
    first = record_evidence(None, "E1", "indexer@1", digest)
    second = record_evidence(None, "E1", "indexer@1", digest)
    assert first["status"] == "recorded"
    assert second == {"status": "duplicate", "id": first["id"]}


def test_e3_requires_metric_minimum_same_host_and_code_fingerprint(tmp_path, monkeypatch):
    import json
    from aether.core.evidence import record_evidence
    from aether.storage import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    with db.connect() as connection:
        for index in range(7):
            run = f"run-{index}"
            observation = f"obs-{index}"
            connection.execute(
                "INSERT INTO measurement_runs(run_id,status) VALUES(?,?)",
                (run, "completed"),
            )
            connection.execute(
                """INSERT INTO observations(id,run_id,status,host_json,repo_sha,summary_json)
                   VALUES(?,?,?,?,?,?)""",
                (
                    observation, run, "completed",
                    json.dumps({"host_class": "runner-A"}),
                    "a" * 40,
                    json.dumps({"code_fingerprint": "f" * 40}),
                ),
            )
    with pytest.raises(ValueError, match="metric_min_runs"):
        record_evidence(
            "obs-2", "E3", "bench_cli@1", "sha256:" + "d" * 64,
            observation_ids=["obs-0", "obs-1"], metric_id="M-03", cv=.05,
        )
    result = record_evidence(
        "obs-6", "E3", "bench_cli@1", "sha256:" + "e" * 64,
        observation_ids=[f"obs-{index}" for index in range(6)],
        metric_id="M-03", cv=.05,
    )
    assert result["status"] == "recorded"
    with pytest.raises(ValueError, match="cv_within"):
        record_evidence(
            "obs-6", "E3", "bench_cli@2", "sha256:" + "f" * 64,
            observation_ids=[f"obs-{index}" for index in range(6)],
            metric_id="M-03", cv=.5,
        )


def test_e3_rejects_mixed_host_or_code_fingerprint(tmp_path, monkeypatch):
    import json
    from aether.core.evidence import record_evidence
    from aether.storage import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    with db.connect() as connection:
        for index in range(7):
            run = f"run-{index}"
            observation = f"obs-{index}"
            connection.execute(
                "INSERT INTO measurement_runs(run_id,status) VALUES(?,?)",
                (run, "completed"),
            )
            connection.execute(
                """INSERT INTO observations(id,run_id,status,host_json,repo_sha,summary_json)
                   VALUES(?,?,?,?,?,?)""",
                (
                    observation, run, "completed",
                    json.dumps({"host_class": "runner-B" if index == 6 else "runner-A"}),
                    "b" * 40,
                    json.dumps({"code_fingerprint": ("c" if index == 6 else "f") * 40}),
                ),
            )
    with pytest.raises(ValueError, match="same_host_repo_and_code_fingerprint"):
        record_evidence(
            "obs-6", "E3", "bench_cli@3", "sha256:" + "1" * 64,
            observation_ids=[f"obs-{index}" for index in range(6)],
            metric_id="M-03", cv=.05,
        )


def test_measurement_contradiction_is_deduplicated_and_queues_nodes(tmp_path, monkeypatch):
    from aether.core.evidence import detect_measurement_contradiction
    from aether.storage import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    edge = {"sources": ["module:a"], "relation": "measured_as", "targets": ["metric:M-03"],
            "strength": .8, "confidence": .9}
    baseline = {"median": 100, "ci_low": 99, "ci_high": 101}
    first = detect_measurement_contradiction(edge, 150, baseline, .1)
    second = detect_measurement_contradiction(edge, 150, baseline, .1)
    assert first == second
    with db.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM contradictions WHERE status='open'").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM measure_queue WHERE status='queued'").fetchone()[0] == 2
