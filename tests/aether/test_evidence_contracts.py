import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from aether.core import evidence


def test_evidence_formula_uses_quality_freshness_and_coverage():
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    digest = "sha256:" + "a" * 64
    item = {
        "class": "E1",
        "method": "indexer@2",
        "input_hash": digest,
        "quality": 0.5,
        "coverage": {"ratio": 0.8},
        "created_at": now.isoformat(),
    }
    scored = evidence.score_evidence(item, current_input_hash=digest, now=now)
    assert scored["q"] == pytest.approx(0.4)
    assert scored["contribution"] == pytest.approx(0.32)
    stale = evidence.score_evidence(
        item, current_input_hash="sha256:" + "b" * 64, now=now
    )
    assert stale["stale"] is True
    assert stale["freshness"] == pytest.approx(0.5)


def test_evidence_age_decay_and_deduplication_are_deterministic():
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    digest = "sha256:" + "c" * 64
    item = {
        "class": "E1",
        "method": "indexer@2",
        "input_hash": digest,
        "quality": 1.0,
        "created_at": (now - timedelta(days=180)).isoformat(),
    }
    aged = evidence.score_evidence(item, current_input_hash=digest, now=now)
    assert aged["freshness"] == pytest.approx(0.5)
    result = evidence.confidence_from_evidence(
        [dict(item, quality=0.2), item],
        current_input_hash=digest,
        now=now,
    )
    assert result["evidence_count"] == 1
    assert result["confidence"] == pytest.approx(0.4)


def test_e0_only_graph_edges_remain_below_confidence_cap(monkeypatch):
    monkeypatch.setattr(evidence, "_open_contradiction_count", lambda: 0)
    graph = {
        "schema_version": 2,
        "nodes": [{"id": "concept:hypothesis", "type": "concept", "name": "hypothesis",
                   "origin": "hypothesis", "status": "active", "evidence_ids": []}],
        "hyperedges": [{
            "id": "edge-hypothesis", "sources": ["concept:hypothesis"],
            "relation": "suggests", "targets": ["concept:unknown"],
            "confidence": 0.95, "origin": "hypothesis", "status": "active",
            "evidence_ids": [],
        }],
    }
    result = evidence.evaluate_graph(graph)
    assert result["mode"] == "shadow"
    assert result["graph"]["hyperedges"][0]["confidence"] == evidence.E0_CAP
    assert graph["hyperedges"][0]["confidence"] == 0.95


def test_changed_content_hash_marks_node_and_incident_edges_stale(monkeypatch):
    queued = []
    monkeypatch.setattr(
        evidence, "enqueue_measurement",
        lambda node_id, reason, priority: queued.append((node_id, reason, priority)),
    )
    old_hash = "sha256:" + "d" * 64
    new_hash = "sha256:" + "e" * 64
    graph = {
        "schema_version": 2,
        "nodes": [{"id": "module:a", "type": "module", "name": "a",
                   "content_hash": old_hash, "status": "active"}],
        "hyperedges": [{"id": "edge-a", "sources": ["module:a"],
                        "relation": "imports", "targets": ["module:b"],
                        "status": "active"}],
    }
    result = evidence.mark_node_stale(graph, "module:a", new_hash)
    assert result["changed"] is True
    assert result["queued"] is True
    assert result["graph"]["nodes"][0]["status"] == "stale"
    assert result["graph"]["hyperedges"][0]["status"] == "stale"
    assert queued == [("module:a", "content_hash_changed", 1.0)]
    assert graph["nodes"][0]["status"] == "active"


def test_manual_contradiction_resolution_requires_owner_authorization(tmp_path, monkeypatch):
    from aether.storage import db

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    edge = {
        "sources": ["module:a"], "relation": "imports", "targets": ["module:b"],
        "strength": 0.8, "confidence": 0.9,
    }
    contradiction_id = evidence.record_contradiction(edge, {"confidence": 0.2})
    with pytest.raises(PermissionError, match="owner_authorization_required"):
        evidence.resolve_contradiction(contradiction_id, "accepted")
    result = evidence.resolve_contradiction(
        contradiction_id, "owner reviewed the evidence", owner_authorized=True
    )
    assert result == {"status": "resolved", "id": contradiction_id}
    with db.connect() as connection:
        row = connection.execute(
            "SELECT status,resolution FROM contradictions WHERE id=?",
            (contradiction_id,),
        ).fetchone()
    assert row["status"] == "resolved"
    assert row["resolution"] == "owner reviewed the evidence"


def test_graph_invariants_report_missing_evidence_and_nodes():
    graph = {
        "schema_version": 2,
        "nodes": [{"id": "module:a", "type": "module", "name": "a",
                   "origin": "structural", "status": "active", "sti": 0.0}],
        "hyperedges": [{
            "id": "edge-invalid", "sources": ["module:a"], "relation": "imports",
            "targets": ["module:missing"], "confidence": 0.9, "strength": 0.8,
            "origin": "structural", "status": "active", "evidence_ids": [],
        }],
    }
    result = evidence.check_graph_invariants(graph)
    assert result["valid"] is False
    assert any(error.startswith("I-1:") for error in result["errors"])
    assert any(error.startswith("I-2:") for error in result["errors"])
    assert any(error.startswith("I-5:") for error in result["errors"])
    assert any(error.startswith("I-6:") for error in result["errors"])


def test_record_evidence_persists_immutable_trace_origin(tmp_path, monkeypatch):
    from aether.storage import db
    from aether.core import evidence

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-origin.db")
    digest = "sha256:" + "e" * 64
    recorded = evidence.record_evidence(
        None, "E1", "indexer@2", digest, quality=0.9
    )
    assert recorded["status"] == "recorded"
    rows = evidence.evidence_for_edge([recorded["id"]])
    assert rows[0]["origin"] == "DERIVED"
    assert rows[0]["class"] == "E1"
    with db.connect() as connection:
        with pytest.raises(sqlite3.IntegrityError, match="trace_origin_immutable"):
            connection.execute(
                "UPDATE evidence SET trace_origin='ANCHORED' WHERE id=?",
                (recorded["id"],),
            )
    with pytest.raises(ValueError, match="unknown_trace_origin"):
        evidence.record_evidence(
            None, "E1", "indexer@2", "sha256:" + "f" * 64,
            trace_origin="UNKNOWN",
        )


def test_derived_evidence_inherits_parent_origin_and_cannot_upgrade_simulated_sources(tmp_path, monkeypatch):
    from aether.storage import db
    from aether.core import evidence

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-parent.db")
    simulated = evidence.record_evidence(
        None, "E1", "indexer@simulated", "sha256:" + "1" * 64,
        trace_origin="SIMULATED",
    )
    derived = evidence.record_evidence(
        None, "E1", "indexer@derived", "sha256:" + "2" * 64,
        parent_evidence_ids=[simulated["id"]],
    )
    row = evidence.evidence_for_edge([derived["id"]])[0]
    assert row["origin"] == "SIMULATED"
    assert row["parent_evidence_ids"] == [simulated["id"]]

    with pytest.raises(ValueError, match="trace_origin_inheritance_violation"):
        evidence.record_evidence(
            None, "E1", "indexer@upgrade", "sha256:" + "3" * 64,
            trace_origin="ANCHORED", parent_evidence_ids=[simulated["id"]],
        )


def test_derived_evidence_from_anchored_parent_is_derived(tmp_path, monkeypatch):
    from aether.storage import db
    from aether.core import evidence

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-parent-anchored.db")
    with db.connect() as connection:
        connection.execute(
            "INSERT INTO measurement_runs(run_id,status) VALUES(?,?)",
            ("run-parent", "completed"),
        )
        connection.execute(
            "INSERT INTO observations(id,run_id,status,host_json) VALUES(?,?,?,?)",
            ("obs-parent", "run-parent", "completed", "{}"),
        )
    anchored = evidence.record_evidence(
        "obs-parent", "E2", "reverse@anchored", "sha256:" + "4" * 64,
        trace_origin="ANCHORED",
    )
    derived = evidence.record_evidence(
        None, "E1", "indexer@derived-from-anchor", "sha256:" + "5" * 64,
        parent_evidence_ids=[anchored["id"]],
    )
    assert evidence.evidence_for_edge([derived["id"]])[0]["origin"] == "DERIVED"
