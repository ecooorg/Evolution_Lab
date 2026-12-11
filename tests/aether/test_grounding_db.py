import json
import sqlite3

import pytest

from aether.storage import db as storage_db


def test_grounding_schema_migrates_existing_database_without_losing_legacy_rows(
    tmp_path, monkeypatch
):
    database = tmp_path / "existing-memory.db"
    legacy = sqlite3.connect(database)
    legacy.execute(
        "CREATE TABLE episodes (id INTEGER PRIMARY KEY, content TEXT NOT NULL, "
        "source TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    legacy.execute(
        "INSERT INTO episodes(content, source) VALUES(?, ?)",
        ("preserve this memory", "legacy-test"),
    )
    legacy.execute(
        "CREATE TABLE reflections (id INTEGER PRIMARY KEY, content TEXT NOT NULL, "
        "outcome TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)

    with storage_db.connect() as connection:
        version = connection.execute(
            "SELECT version FROM schema_version WHERE id = 1"
        ).fetchone()["version"]
        memory = connection.execute(
            "SELECT content, source FROM episodes WHERE id = 1"
        ).fetchone()
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

    assert version == 11
    assert tuple(memory) == ("preserve this memory", "legacy-test")
    assert {
        "episodes",
        "reflections",
        "issue_conversations",
        "evolution_log",
        "budget",
        "schema_version",
        "measurement_runs",
        "observations",
        "metric_samples",
        "baselines",
        "evidence",
        "contradictions",
        "measure_queue",
        "daily_observation_summaries",
        "prediction_records",
        "goal_records",
        "telemetry_reports",
        "daily_telemetry_summaries",
        "prior_family", "predictions", "evolution_ledger", "incidents",
        "autonomy_state", "taint", "audit_findings", "retrodictions", "scorecard",
    } <= tables


def test_grounding_migration_is_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")

    for _ in range(3):
        with storage_db.connect() as connection:
            versions = connection.execute(
                "SELECT version FROM schema_version WHERE id = 1"
            ).fetchall()
            connection.execute(
                "INSERT OR IGNORE INTO measurement_runs(run_id, status) "
                "VALUES('run-idempotent', 'planned')"
            )

    assert len(versions) == 1
    assert versions[0]["version"] == 11
    with storage_db.connect() as connection:
        assert connection.execute(
            "SELECT COUNT(*) AS n FROM measurement_runs WHERE run_id = ?",
            ("run-idempotent",),
        ).fetchone()["n"] == 1


def test_grounding_foreign_keys_reject_orphan_observations(tmp_path, monkeypatch):
    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")

    with storage_db.connect() as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO observations(id, run_id, status) VALUES(?, ?, ?)",
                ("orphan-observation", "missing-run", "completed"),
            )

 
def test_measurement_ledger_compaction_aggregates_and_preserves_evidence(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")
    old_time = "2026-01-10T12:00:00+00:00"
    with storage_db.connect() as connection:
        for index, duration in enumerate((100, 200)):
            run_id = f"old-run-{index}"
            observation_id = f"old-observation-{index}"
            connection.execute(
                "INSERT INTO measurement_runs(run_id,status,started_at) VALUES(?,?,?)",
                (run_id, "completed", old_time),
            )
            connection.execute(
                """INSERT INTO observations(
                       id,run_id,profile,repo_sha,host_json,started_at,duration_ms,status,payload_digest
                   ) VALUES(?,?,?,?,?,?,?,?,?)""",
                (
                    observation_id, run_id, "health", "a" * 40,
                    json.dumps({"host_class": "linux-x64"}), old_time, duration,
                    "completed", "sha256:" + str(index) * 64,
                ),
            )
            connection.execute(
                """INSERT INTO metric_samples(observation_id,metric_id,value,unit,run_index,arm)
                   VALUES(?,?,?,?,?,?)""",
                (observation_id, "M-01", duration, "ms", 0, "single"),
            )
        connection.execute(
            """INSERT INTO evidence(id,observation_id,class,method,input_hash,quality,created_at)
               VALUES(?,?,?,?,?,?,?)""",
            ("ev-preserve", "old-observation-1", "E1", "indexer@2",
             "sha256:" + "f" * 64, 1.0, old_time),
        )

    result = storage_db.compact_measurement_ledger(
        retention_days=90,
        max_db_bytes=8 * 1024 * 1024,
        now=datetime(2026, 12, 8, tzinfo=timezone.utc),
    )
    assert result["status"] == "compacted"
    assert result["aggregated_observations"] == 2
    assert result["daily_summaries"] == 1
    assert result["deleted_observations"] == 1
    assert result["preserved_evidence_observations"] == 1

    with storage_db.connect() as connection:
        summary = connection.execute(
            "SELECT * FROM daily_observation_summaries"
        ).fetchone()
        observations = connection.execute(
            "SELECT id,compacted_at FROM observations"
        ).fetchall()
        samples = connection.execute(
            "SELECT observation_id FROM metric_samples"
        ).fetchall()
    assert summary["observation_count"] == 2
    assert summary["completed_count"] == 2
    assert summary["duration_sum_ms"] == 300
    assert summary["duration_min_ms"] == 100
    assert summary["duration_max_ms"] == 200
    assert json.loads(summary["status_counts_json"]) == {"completed": 2}
    assert [row["id"] for row in observations] == ["old-observation-1"]
    assert observations[0]["compacted_at"]
    assert [row["observation_id"] for row in samples] == ["old-observation-1"]

    repeated = storage_db.compact_measurement_ledger(
        retention_days=90,
        max_db_bytes=8 * 1024 * 1024,
        now=datetime(2026, 12, 8, tzinfo=timezone.utc),
    )
    assert repeated["aggregated_observations"] == 0
    with storage_db.connect() as connection:
        assert connection.execute(
            "SELECT observation_count FROM daily_observation_summaries"
        ).fetchone()[0] == 2


def test_measurement_ledger_compaction_reports_size_limit(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")
    result = storage_db.compact_measurement_ledger(
        retention_days=90,
        max_db_bytes=1,
        now=datetime(2026, 12, 8, tzinfo=timezone.utc),
    )
    assert result["status"] == "size_limit_exceeded"
    assert result["db_size_bytes"] > result["max_db_bytes"]


def test_trace_origin_migration_maps_existing_evidence_and_is_immutable(tmp_path, monkeypatch):
    database = tmp_path / "v4-evidence.db"
    legacy = sqlite3.connect(database)
    legacy.execute("CREATE TABLE schema_version (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, applied_at TEXT)")
    legacy.execute("INSERT INTO schema_version(id,version) VALUES(1,4)")
    legacy.execute("""CREATE TABLE evidence (
        id TEXT PRIMARY KEY, observation_id TEXT, class TEXT, method TEXT,
        input_hash TEXT, quality REAL, session_id TEXT, created_at TEXT
    )""")
    legacy.executemany(
        "INSERT INTO evidence(id,class,method,input_hash,quality) VALUES(?,?,?,?,?)",
        [
            ("ev-e0", "E0", "llm@1", "sha256:" + "a" * 64, 0.2),
            ("ev-e1", "E1", "indexer@2", "sha256:" + "b" * 64, 0.8),
            ("ev-e2", "E2", "reverse@1", "sha256:" + "c" * 64, 0.9),
        ],
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)

    with storage_db.connect() as connection:
        rows = connection.execute("SELECT id,trace_origin FROM evidence ORDER BY id").fetchall()
        assert connection.execute("SELECT version FROM schema_version WHERE id=1").fetchone()[0] == 11
        with pytest.raises(sqlite3.IntegrityError, match="trace_origin_immutable"):
            connection.execute("UPDATE evidence SET trace_origin='ANCHORED' WHERE id='ev-e0'")
        with pytest.raises(sqlite3.IntegrityError, match="trace_origin_immutable"):
            connection.execute("UPDATE evidence SET trace_origin=trace_origin WHERE id='ev-e1'")
    assert [(row["id"], row["trace_origin"]) for row in rows] == [
        ("ev-e0", "SIMULATED"), ("ev-e1", "DERIVED"), ("ev-e2", "ANCHORED")
    ]


def test_trace_parent_migration_adds_empty_immutable_parent_lists(tmp_path, monkeypatch):
    database = tmp_path / "v5-evidence.db"
    legacy = sqlite3.connect(database)
    legacy.execute("CREATE TABLE schema_version (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, applied_at TEXT)")
    legacy.execute("INSERT INTO schema_version(id,version) VALUES(1,5)")
    legacy.execute("""CREATE TABLE evidence (
        id TEXT PRIMARY KEY, observation_id TEXT, class TEXT, method TEXT,
        input_hash TEXT, quality REAL, session_id TEXT, created_at TEXT,
        trace_origin TEXT NOT NULL DEFAULT 'SIMULATED'
    )""")
    legacy.execute(
        "INSERT INTO evidence(id,class,method,input_hash,quality,trace_origin) VALUES(?,?,?,?,?,?)",
        ("ev-parent-v5", "E1", "indexer@2", "sha256:" + "a" * 64, 0.8, "DERIVED"),
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)
    with storage_db.connect() as connection:
        row = connection.execute(
            "SELECT parent_evidence_ids_json FROM evidence WHERE id='ev-parent-v5'"
        ).fetchone()
        assert connection.execute("SELECT version FROM schema_version WHERE id=1").fetchone()[0] == 11
        with pytest.raises(sqlite3.IntegrityError, match="parent_evidence_ids_immutable"):
            connection.execute(
                "UPDATE evidence SET parent_evidence_ids_json='[]' WHERE id='ev-parent-v5'"
            )
    assert row["parent_evidence_ids_json"] == "[]"



def test_schema_v8_moves_legacy_telemetry_out_of_reflections(tmp_path, monkeypatch):
    database = tmp_path / "schema-v6.db"
    legacy = sqlite3.connect(database)
    legacy.execute("CREATE TABLE schema_version (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, applied_at TEXT)")
    legacy.execute("INSERT INTO schema_version(id,version) VALUES(1,6)")
    legacy.execute("CREATE TABLE reflections (id INTEGER PRIMARY KEY, content TEXT NOT NULL, outcome TEXT, created_at TEXT)")
    legacy.execute("INSERT INTO reflections(content,outcome,created_at) VALUES(?,?,?)",
                   ('{"status":"ok"}', "g7_storage_nightly_report", "2026-12-08T03:00:00Z"))
    legacy.execute("INSERT INTO reflections(content,outcome,created_at) VALUES(?,?,?)",
                   ("durable lesson", "sleep_reflection", "2026-12-08T03:00:00Z"))
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)

    with storage_db.connect() as connection:
        telemetry = connection.execute("SELECT outcome,content FROM telemetry_reports").fetchall()
        reflections = connection.execute("SELECT outcome,content FROM reflections").fetchall()
        version = connection.execute("SELECT version FROM schema_version WHERE id=1").fetchone()["version"]

    assert version == 11
    assert [(row["outcome"], row["content"]) for row in telemetry] == [
        ("g7_storage_nightly_report", '{"status":"ok"}')
    ]
    assert [(row["outcome"], row["content"]) for row in reflections] == [
        ("sleep_reflection", "durable lesson")
    ]


def test_reflect_routes_telemetry_and_deduplicates_identical_reflections(tmp_path, monkeypatch):
    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "telemetry.db")
    storage_db.reflect('{"run":1}', "g7_reproducibility_run")
    storage_db.reflect('{"run":1}', "g7_reproducibility_run")
    storage_db.reflect("same durable lesson", "sleep_reflection")
    duplicate = storage_db.reflect("same durable lesson", "sleep_reflection")

    assert len(storage_db.recent_telemetry("g7_reproducibility_run", 10)) == 2
    assert duplicate["status"] == "duplicate"
    with storage_db.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM reflections").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM telemetry_reports").fetchone()[0] == 2


def test_schema_v9_deduplicates_legacy_reflections_and_enforces_uniqueness(tmp_path, monkeypatch):
    database = tmp_path / "duplicate-reflections.db"
    legacy = sqlite3.connect(database)
    legacy.execute("CREATE TABLE schema_version (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, applied_at TEXT)")
    legacy.execute("INSERT INTO schema_version(id,version) VALUES(1,8)")
    legacy.execute("CREATE TABLE reflections (id INTEGER PRIMARY KEY, content TEXT NOT NULL, outcome TEXT, created_at TEXT)")
    legacy.executemany(
        "INSERT INTO reflections(content,outcome) VALUES(?,?)",
        [
            ("Sleep consolidation indexed 130 Reverse source files", "consolidated"),
            ("Sleep consolidation indexed 130 Reverse source files", "consolidated"),
            ("Sleep consolidation indexed 130 Reverse source files", "consolidated"),
            ('{"nodes":162}', "g3_shadow_report"),
        ],
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)

    with storage_db.connect() as connection:
        assert connection.execute("SELECT version FROM schema_version WHERE id=1").fetchone()[0] == 11
        rows = connection.execute("SELECT content,outcome FROM reflections").fetchall()
        assert len(rows) == 2
        with pytest.raises(sqlite3.IntegrityError, match="reflection_content_hash_required"):
            connection.execute(
                "INSERT INTO reflections(content,outcome) VALUES(?,?)",
                ("Sleep consolidation indexed 130 Reverse source files", "consolidated"),
            )
    duplicate = storage_db.reflect(
        "Sleep consolidation indexed 130 Reverse source files", "consolidated"
    )
    assert duplicate["status"] == "duplicate"



def test_reflection_content_hash_index_and_telemetry_retention(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")
    with storage_db.connect() as db:
        for index in range(14):
            db.execute(
                "INSERT INTO telemetry_reports(content,outcome,created_at) VALUES(?,?,?)",
                (f"report-{index}", "g5_codelet_shadow_nightly_report",
                 f"2026-12-0{index % 8 + 1}T03:00:00Z"),
            )
    old_reflection = storage_db.reflect("old lesson", "lesson")
    assert old_reflection["status"] == "recorded"
    result = storage_db.reflect("same lesson", "lesson")
    assert result["status"] == "recorded"
    with storage_db.connect() as db:
        assert db.execute(
            "SELECT length(content_hash) FROM reflections WHERE content='same lesson'"
        ).fetchone()[0] == 64
    compacted = storage_db.compact_telemetry_reports(
        retain_per_outcome=5, now=datetime(2026, 12, 9, tzinfo=timezone.utc)
    )
    assert compacted["deleted_reports"] == 9
    with storage_db.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM telemetry_reports").fetchone()[0] == 5
        assert db.execute("SELECT SUM(report_count) FROM daily_telemetry_summaries").fetchone()[0] == 9
        indexes = {row["name"] for row in db.execute("PRAGMA index_list(reflections)")}
    assert "idx_reflections_outcome_content_hash" in indexes
    assert "idx_reflections_outcome_content" not in indexes



def test_schema_v11_adds_hash_guard_to_existing_v10_database(tmp_path, monkeypatch):
    database = tmp_path / "schema-v10.db"
    legacy = sqlite3.connect(database)
    legacy.execute("CREATE TABLE schema_version (id INTEGER PRIMARY KEY, version INTEGER NOT NULL, applied_at TEXT)")
    legacy.execute("INSERT INTO schema_version(id,version) VALUES(1,10)")
    legacy.execute(
        "CREATE TABLE reflections (id INTEGER PRIMARY KEY, content TEXT NOT NULL, outcome TEXT, created_at TEXT, content_hash TEXT)"
    )
    digest = __import__("hashlib").sha256(b"existing lesson").hexdigest()
    legacy.execute(
        "INSERT INTO reflections(content,outcome,content_hash) VALUES(?,?,?)",
        ("existing lesson", "consolidated", digest),
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)

    with storage_db.connect() as connection:
        assert connection.execute(
            "SELECT version FROM schema_version WHERE id=1"
        ).fetchone()[0] == 11
        assert connection.execute(
            "SELECT content_hash FROM reflections WHERE content='existing lesson'"
        ).fetchone()[0] == digest
        with pytest.raises(sqlite3.IntegrityError, match="reflection_content_hash_required"):
            connection.execute(
                "INSERT INTO reflections(content,outcome) VALUES(?,?)",
                ("missing hash", "consolidated"),
            )


def test_compaction_preserves_measurement_runs_referenced_by_prediction_records(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "prediction-retention.db")
    old_time = "2026-01-10T12:00:00+00:00"
    with storage_db.connect() as connection:
        connection.execute(
            "INSERT INTO measurement_runs(run_id,status,started_at) VALUES(?,?,?)",
            ("prediction-plan", "completed", old_time),
        )
        connection.execute(
            """INSERT INTO prediction_records(
                   id,plan_id,node_id,target,metric_id,predicted_value,predicted_sigma,
                   noise_floor,noise_source,source_fingerprint,registered_at
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            ("prediction-retained", "prediction-plan", "node-1", "src/analysis-demo.ts",
             "M-01", 1.0, 0.1, 0.01, "calibrated", "a" * 64, old_time),
        )
    result = storage_db.compact_measurement_ledger(
        retention_days=90, max_db_bytes=8 * 1024 * 1024,
        now=datetime(2026, 12, 8, tzinfo=timezone.utc),
    )
    assert result["status"] == "current"
    with storage_db.connect() as connection:
        run = connection.execute(
            "SELECT run_id FROM measurement_runs WHERE run_id='prediction-plan'"
        ).fetchone()
        prediction = connection.execute(
            "SELECT plan_id FROM prediction_records WHERE id='prediction-retained'"
        ).fetchone()
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
    assert run["run_id"] == "prediction-plan"
    assert prediction["plan_id"] == "prediction-plan"
    assert violations == []
