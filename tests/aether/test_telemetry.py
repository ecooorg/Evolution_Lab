import json
from datetime import datetime, timezone

from aether.core.telemetry import collect_storage_snapshot, MAX_GRAPH_BYTES
from aether.storage import db as db_module


def test_storage_snapshot_reports_aggregate_sizes_and_counts_without_content(tmp_path, monkeypatch):
    db_path = tmp_path / "memory.db"
    graph_path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    with db_module.connect() as db:
        db.execute("INSERT INTO episodes(content, source) VALUES(?, ?)", ("private text must not escape", "test"))
    graph_path.write_text(json.dumps({
        "nodes": [{"id": "n1"}, {"id": "n2"}],
        "hyperedges": [{"id": "e1"}],
    }), encoding="utf-8")
    snapshot = collect_storage_snapshot(
        db_path, graph_path, repo_sha="a" * 40,
        now=datetime(2026, 12, 9, tzinfo=timezone.utc),
    )
    assert snapshot["schema"] == "aether_storage_snapshot@1"
    assert snapshot["mode"] == "read_only"
    assert snapshot["repo_sha"] == "a" * 40
    assert snapshot["database"]["status"] == "available"
    assert snapshot["database"]["tables"]["episodes"] == 1
    assert snapshot["database"]["total_bytes"] >= snapshot["database"]["main_bytes"] > 0
    assert snapshot["graph"] == {
        "status": "available",
        "bytes": graph_path.stat().st_size,
        "nodes": 2,
        "hyperedges": 1,
    }
    assert "private text must not escape" not in json.dumps(snapshot)


def test_storage_snapshot_handles_missing_files_without_creating_them(tmp_path):
    db_path = tmp_path / "missing.db"
    graph_path = tmp_path / "missing.json"
    snapshot = collect_storage_snapshot(db_path, graph_path)
    assert snapshot["database"]["status"] == "unavailable"
    assert snapshot["graph"]["status"] == "unavailable"
    assert not db_path.exists()
    assert not graph_path.exists()


def test_storage_snapshot_bounds_graph_parsing(tmp_path, monkeypatch):
    graph_path = tmp_path / "large.json"
    graph_path.write_text(" " * (MAX_GRAPH_BYTES + 1), encoding="utf-8")
    snapshot = collect_storage_snapshot(tmp_path / "missing.db", graph_path)
    assert snapshot["graph"]["status"] == "too_large"
    assert snapshot["graph"]["nodes"] == 0



def test_nightly_storage_report_uses_post_compaction_checkpointed_snapshot():
    import inspect
    from aether.core.sleep_engine import sleep_cycle

    source = inspect.getsource(sleep_cycle)
    compact = source.index("compact_telemetry_reports")
    checkpoint = source.index("checkpoint()", compact)
    snapshot = source.index("collect_storage_snapshot()", checkpoint)
    persist = source.index('reflect(json.dumps(g7_storage_snapshot, sort_keys=True), "g7_storage_iteration_report")', snapshot)
    assert compact < checkpoint < snapshot < persist



def test_storage_growth_aggregates_only_valid_bounded_same_sha_snapshots():
    from aether.core.telemetry import summarize_storage_growth

    first = {
        "schema": "aether_storage_snapshot@1",
        "created_at": "2026-12-08T00:00:00+00:00",
        "repo_sha": "a" * 40,
        "database": {"status": "available", "total_bytes": 1000},
        "graph": {"status": "available", "bytes": 500},
    }
    second = {
        **first,
        "created_at": "2026-12-09T00:00:00+00:00",
        "database": {"status": "available", "total_bytes": 1250},
        "graph": {"status": "available", "bytes": 600},
    }
    report = summarize_storage_growth([first, {"private_content": "must not escape"}, second])
    assert report["status"] == "measured"
    assert report["sample_count"] == 2
    assert report["window_hours"] == 24.0
    assert report["same_repo_sha"] is True
    assert report["database_delta_bytes"] == 250
    assert report["database_delta_percent"] == 25.0
    assert report["graph_delta_bytes"] == 100
    assert report["total_delta_bytes"] == 350
    assert "private_content" not in json.dumps(report)


def test_storage_growth_fails_closed_on_missing_or_malformed_snapshots():
    from aether.core.telemetry import summarize_storage_growth

    assert summarize_storage_growth([])["status"] == "insufficient_data"
    malformed = [{
        "schema": "aether_storage_snapshot@1",
        "created_at": "not-a-date",
        "database": {"status": "available", "total_bytes": 100},
        "graph": {"status": "available", "bytes": 50},
    }] * 2
    assert summarize_storage_growth(malformed)["sample_count"] == 0



def test_storage_snapshot_does_not_modify_database_or_graph(tmp_path, monkeypatch):
    import hashlib

    db_path = tmp_path / "memory.db"
    graph_path = tmp_path / "knowledge_graph.json"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO episodes(content, source) VALUES(?, ?)",
            ("private fixture", "g7-read-only-test"),
        )
    graph_path.write_text(
        json.dumps({"nodes": [{"id": "n1"}], "hyperedges": []}),
        encoding="utf-8",
    )
    before_db = hashlib.sha256(db_path.read_bytes()).hexdigest()
    before_graph = hashlib.sha256(graph_path.read_bytes()).hexdigest()

    snapshot = collect_storage_snapshot(db_path, graph_path, repo_sha="b" * 40)

    assert snapshot["mode"] == "read_only"
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before_db
    assert hashlib.sha256(graph_path.read_bytes()).hexdigest() == before_graph




def test_storage_snapshot_detects_corrupt_database_without_mutating_it(tmp_path):
    import hashlib

    db_path = tmp_path / "corrupt.db"
    graph_path = tmp_path / "missing-graph.json"
    payload = b"this is not a SQLite database"
    db_path.write_bytes(payload)
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()

    snapshot = collect_storage_snapshot(
        db_path, graph_path, repo_sha="c" * 40
    )

    assert snapshot["database"]["status"] == "partial"
    assert snapshot["database"]["main_bytes"] == len(payload)
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before
    assert not graph_path.exists()



def test_g7_recovers_committed_wal_data_after_process_exit(tmp_path, monkeypatch):
    import os
    import subprocess
    import sys

    db_path = tmp_path / "memory.db"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO episodes(content, source) VALUES(?, ?)",
            ("before-crash", "g7-recovery-test"),
        )

    script = """
import os
from aether.storage.db import connect
manager = connect()
db = manager.__enter__()
db.execute(
    "INSERT INTO episodes(content, source) VALUES(?, ?)",
    ("committed-before-process-exit", "g7-wal-recovery"),
)
db.commit()
os._exit(0)
"""
    environment = dict(os.environ)
    environment["AETHER_DB_PATH"] = str(db_path)
    environment["PYTHONPATH"] = str(db_module.ROOT)
    subprocess.run(
        [sys.executable, "-c", script],
        cwd=db_module.ROOT,
        env=environment,
        check=True,
        timeout=20,
    )

    with db_module.connect() as db:
        rows = db.execute(
            "SELECT content FROM episodes WHERE source='g7-wal-recovery'"
        ).fetchall()
    assert [row["content"] for row in rows] == ["committed-before-process-exit"]


def test_g7_sqlite_backup_can_be_restored_and_verified(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "memory.db"
    backup_path = tmp_path / "memory.backup.db"
    restored_path = tmp_path / "memory.restored.db"
    monkeypatch.setattr(db_module, "DB_PATH", db_path)
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO episodes(content, source) VALUES(?, ?)",
            ("backup-recovery-record", "g7-backup-test"),
        )

    source = sqlite3.connect(db_path)
    backup = sqlite3.connect(backup_path)
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()

    backup_source = sqlite3.connect(backup_path)
    restored = sqlite3.connect(restored_path)
    try:
        backup_source.backup(restored)
        integrity = restored.execute("PRAGMA integrity_check").fetchone()[0]
        row = restored.execute(
            "SELECT content FROM episodes WHERE source='g7-backup-test'"
        ).fetchone()
    finally:
        restored.close()
        backup_source.close()

    assert integrity == "ok"
    assert row == ("backup-recovery-record",)



def test_g5_g6_g7_iteration_reports_are_persisted_as_telemetry(tmp_path, monkeypatch):
    import json

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")
    reports = {
        "g5_codelet_shadow_iteration_report": {
            "run_id": "workflow-123",
            "repo_sha": "a" * 40,
            "pipeline_success": False,
        },
        "g6_grounding_iteration_report": {"status": "read_only"},
        "g7_storage_iteration_report": {"mode": "read_only", "repo_sha": "a" * 40},
    }
    for outcome, payload in reports.items():
        result = db_module.reflect(json.dumps(payload, sort_keys=True), outcome)
        assert result["status"] == "recorded"

    for outcome, payload in reports.items():
        rows = db_module.recent_telemetry(outcome, limit=5)
        assert rows
        assert json.loads(rows[0]["content"]) == payload

    with db_module.connect() as db:
        legacy_reflections = db.execute(
            "SELECT COUNT(*) AS n FROM reflections WHERE outcome IN (?, ?, ?)",
            tuple(reports),
        ).fetchone()["n"]
    assert legacy_reflections == 0


def test_g5_report_is_queryable_by_exact_workflow_run_and_sha(tmp_path, monkeypatch):
    import json

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")
    expected = {"run_id": "workflow-456", "repo_sha": "b" * 40}
    db_module.reflect(
        json.dumps(expected, sort_keys=True),
        "g5_codelet_shadow_iteration_report",
    )
    with db_module.connect() as db:
        rows = db.execute(
            "SELECT id,content FROM telemetry_reports WHERE outcome=?",
            ("g5_codelet_shadow_iteration_report",),
        ).fetchall()
    matches = [
        json.loads(row["content"]) for row in rows
        if json.loads(row["content"]).get("run_id") == expected["run_id"]
    ]
    assert matches == [expected]
    assert matches[0]["repo_sha"] == expected["repo_sha"]
