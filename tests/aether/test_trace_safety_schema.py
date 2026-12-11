import sqlite3

import pytest

from aether.storage import db


def test_trace_t2_v7_creates_safety_ledgers_with_l0_default(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-t2-v7.db")
    with db.connect() as connection:
        tables = {
            row["name"] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert {
            "predictions", "evolution_ledger", "incidents",
            "autonomy_state", "taint", "audit_findings",
        } <= tables
        assert connection.execute(
            "SELECT version FROM schema_version WHERE id=1"
        ).fetchone()[0] == 11
        autonomy = connection.execute(
            "SELECT level,reason FROM autonomy_state WHERE id=1"
        ).fetchone()
        assert autonomy["level"] == "L0"
        assert autonomy["reason"] == "schema_v7_default"

    with db.connect() as connection:
        assert connection.execute(
            "SELECT COUNT(*) FROM autonomy_state"
        ).fetchone()[0] == 1


def test_trace_t2_ledgers_enforce_prediction_and_status_constraints(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-t2-constraints.db")
    with db.connect() as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO evolution_ledger(
                    id,prediction_id,candidate_hash,target_path,diff_digest,level,status,created_at
                ) VALUES('ev-1','missing','hash','src/a.py','diff','L0','proposed','2026-12-09T00:00:00Z')"""
            )
        connection.execute(
            """INSERT INTO predictions(
                id,candidate_hash,target_path,direction,stop_rule,created_at,commit_sha,hash
            ) VALUES('pred-1','candidate','src/a.py','non_regression','rollback on regression',
                     '2026-12-09T00:00:00Z','a','b')"""
        )
        with pytest.raises(sqlite3.IntegrityError, match="predictions_immutable"):
            connection.execute("UPDATE predictions SET stop_rule='changed' WHERE id='pred-1'")
        with pytest.raises(sqlite3.IntegrityError, match="predictions_immutable"):
            connection.execute("DELETE FROM predictions WHERE id='pred-1'")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO evolution_ledger(
                    id,prediction_id,candidate_hash,target_path,diff_digest,level,status,created_at
                ) VALUES('ev-invalid','pred-1','hash','src/a.py','diff','L0','unknown','2026-12-09T00:00:00Z')"""
            )
        connection.execute(
            """INSERT INTO evolution_ledger(
                id,prediction_id,candidate_hash,target_path,diff_digest,level,status,created_at
            ) VALUES('ev-1','pred-1','hash','src/a.py','diff','L0','proposed','2026-12-09T00:00:00Z')"""
        )
        connection.execute(
            """INSERT INTO incidents(id,kind,severity,evolution_id,opened_at)
               VALUES('inc-1','test','medium','ev-1','2026-12-09T00:00:00Z')"""
        )
        connection.execute(
            """INSERT INTO taint(id,evolution_id,object_type,object_id,created_at)
               VALUES('taint-1','ev-1','file','src/a.py','2026-12-09T00:00:00Z')"""
        )
        connection.execute(
            """INSERT INTO audit_findings(id,run_id,kind,severity,created_at)
               VALUES('audit-1','run-1','missing_evidence','warning','2026-12-09T00:00:00Z')"""
        )
        assert connection.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM taint").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM audit_findings").fetchone()[0] == 1


def test_trace_t2_migration_from_v6_preserves_existing_evidence(tmp_path, monkeypatch):
    database = tmp_path / "trace-t2-from-v6.db"
    legacy = sqlite3.connect(database)
    legacy.execute(
        "CREATE TABLE schema_version (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, applied_at TEXT)"
    )
    legacy.execute("INSERT INTO schema_version(id,version) VALUES(1,6)")
    legacy.execute("""CREATE TABLE evidence (
        id TEXT PRIMARY KEY, class TEXT, trace_origin TEXT,
        parent_evidence_ids_json TEXT NOT NULL DEFAULT '[]'
    )""")
    legacy.execute(
        "INSERT INTO evidence(id,class,trace_origin,parent_evidence_ids_json) VALUES(?,?,?,?)",
        ("ev-keep", "E1", "DERIVED", "[]"),
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(db, "DB_PATH", database)
    with db.connect() as connection:
        assert connection.execute(
            "SELECT version FROM schema_version WHERE id=1"
        ).fetchone()[0] == 11
        row = connection.execute("SELECT trace_origin FROM evidence WHERE id='ev-keep'").fetchone()
        assert row["trace_origin"] == "DERIVED"
        assert connection.execute("SELECT level FROM autonomy_state WHERE id=1").fetchone()[0] == "L0"
