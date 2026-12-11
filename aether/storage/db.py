import json
import hashlib
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.getenv("AETHER_DB_PATH", str(ROOT / "aether/memory/memory.db")))

LEGACY_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS episodes (
        id INTEGER PRIMARY KEY,
        content TEXT NOT NULL,
        source TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS reflections (
        id INTEGER PRIMARY KEY,
        content TEXT NOT NULL,
        outcome TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS issue_conversations (
        id INTEGER PRIMARY KEY,
        issue_number INTEGER,
        role TEXT,
        content TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS evolution_log (
        id INTEGER PRIMARY KEY,
        target TEXT,
        hypothesis TEXT,
        status TEXT,
        details TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""",
    """CREATE TABLE IF NOT EXISTS budget (
        day TEXT PRIMARY KEY,
        calls INTEGER DEFAULT 0,
        tokens INTEGER DEFAULT 0
    )""",
)

GROUNDING_SCHEMA_V1 = (
    """CREATE TABLE IF NOT EXISTS measurement_runs (
        run_id TEXT PRIMARY KEY,
        trigger TEXT,
        repo_sha TEXT,
        started_at TEXT,
        finished_at TEXT,
        planned_json TEXT,
        status TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS observations (
        id TEXT PRIMARY KEY,
        run_id TEXT REFERENCES measurement_runs(run_id),
        profile TEXT,
        command TEXT,
        args_json TEXT,
        target TEXT,
        target_hash TEXT,
        repo_sha TEXT,
        reverse_version TEXT,
        host_json TEXT,
        started_at TEXT,
        duration_ms INTEGER,
        status TEXT,
        exit_code INTEGER,
        payload_digest TEXT,
        summary_json TEXT,
        coverage_json TEXT,
        limitations_json TEXT,
        artifact_ref TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS metric_samples (
        id INTEGER PRIMARY KEY,
        observation_id TEXT REFERENCES observations(id),
        metric_id TEXT,
        value REAL,
        unit TEXT,
        run_index INTEGER,
        arm TEXT CHECK (arm IN ('baseline', 'candidate', 'single'))
    )""",
    """CREATE TABLE IF NOT EXISTS baselines (
        metric_id TEXT NOT NULL,
        repo_sha TEXT NOT NULL,
        host_class TEXT NOT NULL,
        n INTEGER NOT NULL,
        median REAL,
        mad REAL,
        ci_low REAL,
        ci_high REAL,
        noisy INTEGER NOT NULL DEFAULT 0 CHECK (noisy IN (0, 1)),
        created_at TEXT,
        PRIMARY KEY (metric_id, repo_sha, host_class)
    )""",
    """CREATE TABLE IF NOT EXISTS evidence (
        id TEXT PRIMARY KEY,
        observation_id TEXT REFERENCES observations(id),
        class TEXT CHECK (class IN ('E0', 'E1', 'E2', 'E3', 'E4')),
        method TEXT,
        input_hash TEXT,
        quality REAL,
        session_id TEXT,
        created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS contradictions (
        id INTEGER PRIMARY KEY,
        edge_key TEXT,
        existing_json TEXT,
        proposed_json TEXT,
        status TEXT DEFAULT 'open',
        opened_at TEXT,
        resolved_at TEXT,
        resolution TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS measure_queue (
        id INTEGER PRIMARY KEY,
        node_id TEXT,
        reason TEXT,
        priority REAL,
        status TEXT DEFAULT 'queued',
        enqueued_at TEXT,
        started_at TEXT,
        finished_at TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_observations_run_id ON observations(run_id)",
    "CREATE INDEX IF NOT EXISTS idx_observations_profile_status ON observations(profile, status)",
    "CREATE INDEX IF NOT EXISTS idx_metric_samples_metric ON metric_samples(metric_id, observation_id)",
    "CREATE INDEX IF NOT EXISTS idx_evidence_observation ON evidence(observation_id)",
    "CREATE INDEX IF NOT EXISTS idx_measure_queue_status_priority ON measure_queue(status, priority DESC)",
)

GROUNDING_SCHEMA_V2 = (
    """CREATE TABLE IF NOT EXISTS daily_observation_summaries (
        day TEXT NOT NULL,
        profile TEXT NOT NULL,
        host_class TEXT NOT NULL,
        repo_sha TEXT NOT NULL,
        observation_count INTEGER NOT NULL,
        completed_count INTEGER NOT NULL,
        failed_count INTEGER NOT NULL,
        duration_count INTEGER NOT NULL,
        duration_sum_ms REAL NOT NULL,
        duration_min_ms REAL,
        duration_max_ms REAL,
        status_counts_json TEXT NOT NULL,
        first_started_at TEXT,
        last_started_at TEXT,
        updated_at TEXT NOT NULL,
        PRIMARY KEY (day, profile, host_class, repo_sha)
    )""",
)

GROUNDING_SCHEMA_V3 = (
    """CREATE TABLE IF NOT EXISTS prediction_records (
        id TEXT PRIMARY KEY,
        plan_id TEXT NOT NULL REFERENCES measurement_runs(run_id),
        node_id TEXT NOT NULL,
        target TEXT NOT NULL,
        metric_id TEXT NOT NULL,
        predicted_value REAL NOT NULL,
        predicted_sigma REAL NOT NULL,
        noise_floor REAL NOT NULL,
        noise_source TEXT NOT NULL,
        source_fingerprint TEXT NOT NULL,
        registered_at TEXT NOT NULL,
        observed_value REAL,
        observed_at TEXT,
        prediction_error REAL,
        status TEXT NOT NULL DEFAULT 'registered'
            CHECK (status IN ('registered', 'resolved', 'unavailable', 'stale')),
        evidence_ids_json TEXT NOT NULL DEFAULT '[]'
    )""",
    "CREATE INDEX IF NOT EXISTS idx_predictions_node_registered ON prediction_records(node_id, registered_at)",
    "CREATE INDEX IF NOT EXISTS idx_predictions_status_registered ON prediction_records(status, registered_at)",
)

GROUNDING_SCHEMA_V4 = (
    """CREATE TABLE IF NOT EXISTS goal_records (
        id TEXT PRIMARY KEY,
        kind TEXT NOT NULL CHECK (kind IN ('owner','system','development','research')),
        title TEXT NOT NULL,
        rationale TEXT NOT NULL,
        expected_value REAL NOT NULL CHECK (expected_value >= 0 AND expected_value <= 1),
        uncertainty REAL NOT NULL CHECK (uncertainty >= 0 AND uncertainty <= 1),
        budget_seconds INTEGER NOT NULL CHECK (budget_seconds > 0),
        stop_condition TEXT NOT NULL,
        safe_method TEXT NOT NULL,
        parent_goal_ids_json TEXT NOT NULL DEFAULT '[]',
        evidence_ids_json TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL CHECK (status IN ('proposed','accepted','active','completed','blocked')),
        execution_authorized INTEGER NOT NULL DEFAULT 0 CHECK (execution_authorized IN (0,1)),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_goals_kind_status ON goal_records(kind, status)",
)

GROUNDING_SCHEMA_V5 = (
    "ALTER TABLE evidence ADD COLUMN trace_origin TEXT NOT NULL DEFAULT 'SIMULATED' "
    "CHECK (trace_origin IN ('ANCHORED','DERIVED','SIMULATED','COUNTERFACTUAL'))",
    """UPDATE evidence SET trace_origin = CASE
         WHEN class = 'E1' THEN 'DERIVED'
         WHEN class IN ('E2','E3','E4') THEN 'ANCHORED'
         ELSE 'SIMULATED' END""",
    """CREATE TRIGGER IF NOT EXISTS evidence_trace_origin_immutable
       BEFORE UPDATE OF trace_origin ON evidence
       BEGIN SELECT RAISE(ABORT, 'trace_origin_immutable'); END""",
    "CREATE INDEX IF NOT EXISTS idx_evidence_trace_origin ON evidence(trace_origin)",
)

GROUNDING_SCHEMA_V6 = (
    "ALTER TABLE evidence ADD COLUMN parent_evidence_ids_json TEXT NOT NULL DEFAULT '[]'",
    """CREATE TRIGGER IF NOT EXISTS evidence_parent_ids_immutable
       BEFORE UPDATE OF parent_evidence_ids_json ON evidence
       BEGIN SELECT RAISE(ABORT, 'parent_evidence_ids_immutable'); END""",
)



GROUNDING_SCHEMA_V7 = (
    """CREATE TABLE IF NOT EXISTS prior_family (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, params_json TEXT NOT NULL DEFAULT '{}',
        active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)), adr_ref TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS predictions (
        id TEXT PRIMARY KEY, candidate_hash TEXT, target_path TEXT, metric_ids_json TEXT,
        direction TEXT, min_effect REAL, noise_floor REAL, correctness_ids_json TEXT,
        stop_rule TEXT NOT NULL, created_at TEXT NOT NULL, commit_sha TEXT NOT NULL,
        prev_hash TEXT, hash TEXT NOT NULL
    )""",
    """CREATE TRIGGER IF NOT EXISTS predictions_immutable_update
       BEFORE UPDATE ON predictions BEGIN SELECT RAISE(ABORT, 'predictions_immutable'); END""",
    """CREATE TRIGGER IF NOT EXISTS predictions_immutable_delete
       BEFORE DELETE ON predictions BEGIN SELECT RAISE(ABORT, 'predictions_immutable'); END""",
    """CREATE TABLE IF NOT EXISTS evolution_ledger (
        id TEXT PRIMARY KEY, prediction_id TEXT NOT NULL REFERENCES predictions(id),
        candidate_hash TEXT NOT NULL, target_path TEXT NOT NULL, diff_digest TEXT NOT NULL,
        level TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN
          ('proposed','shadow_validated','applied','probation','accepted','rolled_back','rejected')),
        pushed_sha TEXT, probation_until TEXT, verdict_json TEXT, created_at TEXT NOT NULL, closed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS taint (
        id TEXT PRIMARY KEY, evolution_id TEXT NOT NULL REFERENCES evolution_ledger(id),
        object_type TEXT NOT NULL, object_id TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'tainted',
        created_at TEXT NOT NULL, cleared_at TEXT, cleared_by_observation TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS retrodictions (
        id TEXT PRIMARY KEY, question TEXT, subject_ref TEXT, hypotheses_json TEXT,
        posterior_json TEXT, di_lo REAL, di_hi REAL, psi REAL, undetermined INTEGER,
        priors_json TEXT, provenance TEXT, created_at TEXT, truth_json TEXT, scored_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS audit_findings (
        id TEXT PRIMARY KEY, run_id TEXT, kind TEXT, severity TEXT, object_ref TEXT,
        details_json TEXT, coverage_json TEXT, created_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS autonomy_state (
        id INTEGER PRIMARY KEY CHECK(id=1), level TEXT NOT NULL, since TEXT, reason TEXT NOT NULL,
        evidence_json TEXT NOT NULL DEFAULT '{}', frozen_until TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS incidents (
        id TEXT PRIMARY KEY, kind TEXT NOT NULL, severity TEXT NOT NULL,
        evolution_id TEXT REFERENCES evolution_ledger(id), details_json TEXT,
        opened_at TEXT NOT NULL, closed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS scorecard (
        id INTEGER PRIMARY KEY, kpi_id TEXT, value REAL, ci_low REAL, ci_high REAL,
        n INTEGER, run_id TEXT, created_at TEXT
    )""",
)

GROUNDING_SCHEMA_V8 = (
    """CREATE TABLE IF NOT EXISTS telemetry_reports (
        id INTEGER PRIMARY KEY,
        outcome TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""",
    "CREATE INDEX IF NOT EXISTS idx_telemetry_outcome_created ON telemetry_reports(outcome, created_at)",
)


GROUNDING_SCHEMA_V9 = (
    """DELETE FROM reflections
       WHERE id NOT IN (
           SELECT MIN(id) FROM reflections
           GROUP BY COALESCE(outcome, ''), content
       )""",
    """CREATE UNIQUE INDEX IF NOT EXISTS idx_reflections_outcome_content
       ON reflections(COALESCE(outcome, ''), content)""",
)

GROUNDING_SCHEMA_V10 = (
    """CREATE TABLE IF NOT EXISTS daily_telemetry_summaries (
        day TEXT NOT NULL,
        outcome TEXT NOT NULL,
        report_count INTEGER NOT NULL,
        first_created_at TEXT,
        last_created_at TEXT,
        updated_at TEXT NOT NULL,
        PRIMARY KEY (day, outcome)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_daily_telemetry_outcome_day ON daily_telemetry_summaries(outcome, day)",
    """CREATE TRIGGER IF NOT EXISTS reflections_content_hash_required
       BEFORE INSERT ON reflections
       WHEN NEW.content_hash IS NULL OR length(NEW.content_hash) != 64
         OR NEW.content_hash GLOB '*[^0-9a-f]*'
       BEGIN
         SELECT RAISE(ABORT, 'reflection_content_hash_required');
       END""",
)

GROUNDING_SCHEMA_V11 = (
    """CREATE TRIGGER IF NOT EXISTS reflections_content_hash_required
       BEFORE INSERT ON reflections
       WHEN NEW.content_hash IS NULL OR length(NEW.content_hash) != 64
         OR NEW.content_hash GLOB '*[^0-9a-f]*'
       BEGIN
         SELECT RAISE(ABORT, 'reflection_content_hash_required');
       END""",
)

def _migrate(db):
    """Apply idempotent SQLite migrations without replacing existing Aether data."""
    db.execute("BEGIN IMMEDIATE")
    try:
        db.execute(
            """CREATE TABLE IF NOT EXISTS schema_version (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                version INTEGER NOT NULL,
                applied_at TEXT DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        db.execute(
            "INSERT OR IGNORE INTO schema_version(id, version) VALUES (1, 0)"
        )
        for statement in LEGACY_SCHEMA:
            db.execute(statement)

        row = db.execute(
            "SELECT version FROM schema_version WHERE id = 1"
        ).fetchone()
        version = int(row["version"]) if row else 0
        if version < 1:
            for statement in GROUNDING_SCHEMA_V1:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version
                   SET version = 1, applied_at = CURRENT_TIMESTAMP
                   WHERE id = 1"""
            )
        if version < 2:
            for statement in GROUNDING_SCHEMA_V2:
                db.execute(statement)
            columns = {
                row["name"] for row in db.execute("PRAGMA table_info(observations)").fetchall()
            }
            if "compacted_at" not in columns:
                db.execute("ALTER TABLE observations ADD COLUMN compacted_at TEXT")
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_observations_compacted_started ON observations(compacted_at, started_at)"
            )
            db.execute(
                """UPDATE schema_version
                   SET version = 2, applied_at = CURRENT_TIMESTAMP
                   WHERE id = 1"""
            )
        if version < 3:
            for statement in GROUNDING_SCHEMA_V3:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version
                   SET version = 3, applied_at = CURRENT_TIMESTAMP
                   WHERE id = 1"""
            )
        if version < 4:
            for statement in GROUNDING_SCHEMA_V4:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version
                   SET version = 4, applied_at = CURRENT_TIMESTAMP
                   WHERE id = 1"""
            )
        if version < 5:
            columns = {
                row["name"] for row in db.execute("PRAGMA table_info(evidence)").fetchall()
            }
            if "trace_origin" not in columns:
                db.execute(GROUNDING_SCHEMA_V5[0])
                db.execute(GROUNDING_SCHEMA_V5[1])
            for statement in GROUNDING_SCHEMA_V5[2:]:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version
                   SET version = 5, applied_at = CURRENT_TIMESTAMP
                   WHERE id = 1"""
            )
        if version < 6:
            columns = {
                row["name"] for row in db.execute("PRAGMA table_info(evidence)").fetchall()
            }
            if "parent_evidence_ids_json" not in columns:
                db.execute(GROUNDING_SCHEMA_V6[0])
            db.execute(GROUNDING_SCHEMA_V6[1])
            db.execute(
                """UPDATE schema_version
                   SET version = 6, applied_at = CURRENT_TIMESTAMP
                   WHERE id = 1"""
            )
        if version < 7:
            for statement in GROUNDING_SCHEMA_V7:
                db.execute(statement)
            db.execute(
                """INSERT OR IGNORE INTO autonomy_state(id,level,reason,evidence_json)
                   VALUES(1,'L0','schema_v7_default','{}')"""
            )
            db.execute(
                """UPDATE schema_version SET version=7, applied_at=CURRENT_TIMESTAMP WHERE id=1"""
            )
        if version < 8:
            for statement in GROUNDING_SCHEMA_V8:
                db.execute(statement)
            db.execute(
                """INSERT INTO telemetry_reports(outcome,content,created_at)
                   SELECT outcome,content,COALESCE(created_at,CURRENT_TIMESTAMP)
                   FROM reflections
                   WHERE outcome IN (
                       'g3_shadow_report','g5_codelet_shadow_nightly_report',
                       'g6_grounding_nightly_report','g7_storage_nightly_report',
                       'g7_reproducibility_run'
                   )"""
            )
            db.execute(
                """DELETE FROM reflections
                   WHERE outcome IN (
                       'g3_shadow_report','g5_codelet_shadow_nightly_report',
                       'g6_grounding_nightly_report','g7_storage_nightly_report',
                       'g7_reproducibility_run'
                   )"""
            )
            db.execute(
                """UPDATE schema_version SET version=8, applied_at=CURRENT_TIMESTAMP WHERE id=1"""
            )
        if version < 9:
            for statement in GROUNDING_SCHEMA_V9:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version SET version=9, applied_at=CURRENT_TIMESTAMP WHERE id=1"""
            )
        if version < 10:
            columns = {row["name"] for row in db.execute("PRAGMA table_info(reflections)").fetchall()}
            if "content_hash" not in columns:
                db.execute("ALTER TABLE reflections ADD COLUMN content_hash TEXT")
            for row in db.execute("SELECT id,content FROM reflections WHERE content_hash IS NULL").fetchall():
                digest = hashlib.sha256(str(row["content"]).encode("utf-8")).hexdigest()
                db.execute("UPDATE reflections SET content_hash=? WHERE id=?", (digest, row["id"]))
            db.execute("DROP INDEX IF EXISTS idx_reflections_outcome_content")
            db.execute(
                """CREATE UNIQUE INDEX IF NOT EXISTS idx_reflections_outcome_content_hash
                   ON reflections(COALESCE(outcome, ''), content_hash)"""
            )
            for statement in GROUNDING_SCHEMA_V10:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version SET version=10, applied_at=CURRENT_TIMESTAMP WHERE id=1"""
            )
        if version < 11:
            for statement in GROUNDING_SCHEMA_V11:
                db.execute(statement)
            db.execute(
                """UPDATE schema_version SET version=11, applied_at=CURRENT_TIMESTAMP WHERE id=1"""
            )
        db.commit()
    except Exception:
        db.rollback()
        raise


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        _migrate(db)
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def remember(content, source="internal"):
    with connect() as db:
        db.execute(
            "INSERT INTO episodes(content, source) VALUES(?, ?)",
            (content, source),
        )


TELEMETRY_OUTCOMES = {
    "g3_shadow_report",
    "g5_codelet_shadow_nightly_report",
    "g5_codelet_shadow_iteration_report",
    "g6_grounding_nightly_report",
    "g6_grounding_iteration_report",
    "g7_storage_nightly_report",
    "g7_storage_iteration_report",
    "g7_reproducibility_run",
}


def reflect(content, outcome="observed"):
    with connect() as db:
        if outcome in TELEMETRY_OUTCOMES:
            db.execute(
                "INSERT INTO telemetry_reports(content, outcome) VALUES(?, ?)",
                (content, outcome),
            )
        else:
            content_hash = hashlib.sha256(str(content).encode("utf-8")).hexdigest()
            duplicate = db.execute(
                "SELECT id FROM reflections WHERE outcome IS ? AND content_hash=? LIMIT 1",
                (outcome, content_hash),
            ).fetchone()
            if duplicate:
                return {"status": "duplicate", "id": duplicate["id"]}
            cursor = db.execute(
                "INSERT OR IGNORE INTO reflections(content, outcome, content_hash) VALUES(?, ?, ?)",
                (content, outcome, content_hash),
            )
            if cursor.rowcount == 0:
                duplicate = db.execute(
                    "SELECT id FROM reflections WHERE outcome IS ? AND content_hash=? LIMIT 1",
                    (outcome, content_hash),
                ).fetchone()
                return {"status": "duplicate", "id": duplicate["id"] if duplicate else None}
    return {"status": "recorded", "outcome": outcome}


def recent_telemetry(outcome, limit=50):
    bounded = max(1, min(int(limit), 500))
    with connect() as db:
        return db.execute(
            "SELECT content,created_at FROM telemetry_reports WHERE outcome=? ORDER BY id DESC LIMIT ?",
            (outcome, bounded),
        ).fetchall()


def compact_telemetry_reports(retain_per_outcome=10, now=None):
    """Keep the newest N reports per type and roll older payloads into daily counts."""
    if isinstance(retain_per_outcome, bool) or not isinstance(retain_per_outcome, int) or not 1 <= retain_per_outcome <= 500:
        raise ValueError("invalid_telemetry_retention")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    current = current.astimezone(timezone.utc)
    updated_at = current.isoformat()
    groups = {}
    deleted_ids = []
    with connect() as db:
        rows = db.execute(
            """WITH ranked AS (
                   SELECT id,outcome,created_at,
                          ROW_NUMBER() OVER(PARTITION BY outcome ORDER BY id DESC) AS position
                   FROM telemetry_reports
               )
               SELECT id,outcome,created_at FROM ranked WHERE position > ?
               ORDER BY outcome,created_at,id""",
            (retain_per_outcome,),
        ).fetchall()
        for row in rows:
            day = str(row["created_at"] or "unknown")[:10]
            key = (day, row["outcome"])
            bucket = groups.setdefault(key, {"count": 0, "timestamps": []})
            bucket["count"] += 1
            if row["created_at"]:
                bucket["timestamps"].append(row["created_at"])
            deleted_ids.append(row["id"])
        for (day, outcome), bucket in groups.items():
            timestamps = sorted(bucket["timestamps"])
            db.execute(
                """INSERT INTO daily_telemetry_summaries(
                       day,outcome,report_count,first_created_at,last_created_at,updated_at
                   ) VALUES(?,?,?,?,?,?)
                   ON CONFLICT(day,outcome) DO UPDATE SET
                       report_count=daily_telemetry_summaries.report_count+excluded.report_count,
                       first_created_at=MIN(daily_telemetry_summaries.first_created_at,excluded.first_created_at),
                       last_created_at=MAX(daily_telemetry_summaries.last_created_at,excluded.last_created_at),
                       updated_at=excluded.updated_at""",
                (day,outcome,bucket["count"],timestamps[0] if timestamps else None,
                 timestamps[-1] if timestamps else None,updated_at),
            )
        if deleted_ids:
            db.executemany("DELETE FROM telemetry_reports WHERE id=?", [(item,) for item in deleted_ids])
    return {
        "status": "compacted" if deleted_ids else "current",
        "deleted_reports": len(deleted_ids),
        "daily_summaries_updated": len(groups),
        "retained_per_outcome": retain_per_outcome,
    }


def recall(query, limit=10):
    terms = [term for term in query.split() if len(term) > 2][:8]
    if not terms:
        return []
    where = " OR ".join("content LIKE ?" for _ in terms)
    with connect() as db:
        rows = db.execute(
            f"SELECT content, source, created_at FROM episodes WHERE {where} ORDER BY id DESC LIMIT ?",
            [f"%{term}%" for term in terms] + [max(1, min(int(limit), 50))],
        ).fetchall()
    return [dict(row) for row in rows]


def recent_reflections(limit=20):
    with connect() as db:
        rows = db.execute(
            "SELECT content, outcome, created_at FROM reflections ORDER BY id DESC LIMIT ?",
            (max(1, min(int(limit), 50)),),
        ).fetchall()
    return [dict(row) for row in rows]


def budget_snapshot():
    with connect() as db:
        row = db.execute(
            "SELECT calls, tokens FROM budget WHERE day=?",
            (date.today().isoformat(),),
        ).fetchone()
    return dict(row) if row else {"calls": 0, "tokens": 0}


def reserve_api_call(max_calls, max_tokens):
    today = date.today().isoformat()
    with connect() as db:
        row = db.execute(
            "SELECT calls, tokens FROM budget WHERE day=?",
            (today,),
        ).fetchone()
        calls, tokens = (row["calls"], row["tokens"]) if row else (0, 0)
        if calls >= max_calls or tokens >= max_tokens:
            return False
        db.execute(
            """INSERT INTO budget(day, calls, tokens) VALUES(?, ?, 0)
               ON CONFLICT(day) DO UPDATE SET calls=excluded.calls""",
            (today, calls + 1),
        )
        return True


def record_tokens(tokens):
    with connect() as db:
        db.execute(
            "UPDATE budget SET tokens=tokens+? WHERE day=?",
            (max(0, int(tokens)), date.today().isoformat()),
        )


def checkpoint():
    if not DB_PATH.exists():
        return
    db = sqlite3.connect(DB_PATH, timeout=15)
    try:
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        db.close()


def record_api_call():
    with connect() as db:
        db.execute(
            """INSERT INTO budget(day, calls, tokens) VALUES(?, 1, 0)
               ON CONFLICT(day) DO UPDATE SET calls=calls+1""",
            (date.today().isoformat(),),
        )


def recent_episodes(limit=20):
    with connect() as db:
        rows = db.execute(
            "SELECT content, source, created_at FROM episodes ORDER BY id DESC LIMIT ?",
            (max(1, min(int(limit), 50)),),
        ).fetchall()
    return [dict(row) for row in rows]


def read_measurement_ledger(limit=20):
    """Return bounded, sanitized observation rows using a read-only SQLite connection."""
    bounded_limit = max(1, min(int(limit), 100))
    if not DB_PATH.exists():
        return []
    uri = DB_PATH.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True, timeout=5)
    connection.row_factory = sqlite3.Row

    def decode(value, fallback):
        try:
            parsed = json.loads(value) if value is not None else fallback
            return parsed if isinstance(parsed, type(fallback)) else fallback
        except (TypeError, ValueError):
            return fallback

    try:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='observations'"
        ).fetchone()
        if not exists:
            return []
        rows = connection.execute(
            """SELECT id, run_id, profile, target, target_hash, repo_sha,
                      reverse_version, host_json, started_at, duration_ms, status,
                      exit_code, payload_digest, summary_json, coverage_json, limitations_json
               FROM observations ORDER BY started_at DESC, rowid DESC LIMIT ?""",
            (bounded_limit,),
        ).fetchall()
        return [
            {
                "id": row["id"],
                "run_id": row["run_id"],
                "profile": row["profile"],
                "target": row["target"],
                "target_hash": row["target_hash"],
                "repo_sha": row["repo_sha"],
                "reverse_version": row["reverse_version"],
                "host": decode(row["host_json"], {}),
                "started_at": row["started_at"],
                "duration_ms": row["duration_ms"],
                "status": row["status"],
                "exit_code": row["exit_code"],
                "payload_digest": row["payload_digest"],
                "summary": decode(row["summary_json"], {}),
                "coverage": decode(row["coverage_json"], {}),
                "limitations": decode(row["limitations_json"], []),
            }
            for row in rows
        ]
    finally:
        connection.close()

 
def compact_measurement_ledger(retention_days=90, max_db_bytes=8 * 1024 * 1024, now=None):
    """Aggregate old observations daily; retain evidence-linked rows and their digests."""
    if isinstance(retention_days, bool) or not isinstance(retention_days, int) or not 1 <= retention_days <= 3650:
        raise ValueError("invalid_retention_days")
    if isinstance(max_db_bytes, bool) or not isinstance(max_db_bytes, int) or max_db_bytes < 1:
        raise ValueError("invalid_max_db_bytes")
    current = now or datetime.now(timezone.utc)
    if not isinstance(current, datetime):
        raise ValueError("invalid_compaction_time")
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    else:
        current = current.astimezone(timezone.utc)
    cutoff = (current - timedelta(days=retention_days)).isoformat()
    compacted_at = current.isoformat()
    groups = {}
    deleted_count = 0
    preserved_count = 0

    with connect() as db:
        rows = db.execute(
            """SELECT id,profile,repo_sha,host_json,started_at,duration_ms,status
               FROM observations
               WHERE started_at < ? AND compacted_at IS NULL
               ORDER BY started_at,id""",
            (cutoff,),
        ).fetchall()
        ids = [row["id"] for row in rows]
        for row in rows:
            try:
                host = json.loads(row["host_json"] or "{}")
            except (TypeError, ValueError):
                host = {}
            day = str(row["started_at"] or "unknown")[:10]
            key = (
                day,
                str(row["profile"] or "unknown"),
                str(host.get("host_class") or "unknown"),
                str(row["repo_sha"] or "unknown"),
            )
            bucket = groups.setdefault(key, {
                "observation_count": 0,
                "completed_count": 0,
                "failed_count": 0,
                "duration_count": 0,
                "duration_sum_ms": 0.0,
                "duration_min_ms": None,
                "duration_max_ms": None,
                "status_counts": {},
                "timestamps": [],
            })
            bucket["observation_count"] += 1
            status = str(row["status"] or "unknown")
            bucket["status_counts"][status] = bucket["status_counts"].get(status, 0) + 1
            if status == "completed":
                bucket["completed_count"] += 1
            else:
                bucket["failed_count"] += 1
            if isinstance(row["duration_ms"], (int, float)) and row["duration_ms"] >= 0:
                duration = float(row["duration_ms"])
                bucket["duration_count"] += 1
                bucket["duration_sum_ms"] += duration
                bucket["duration_min_ms"] = (
                    duration if bucket["duration_min_ms"] is None
                    else min(bucket["duration_min_ms"], duration)
                )
                bucket["duration_max_ms"] = (
                    duration if bucket["duration_max_ms"] is None
                    else max(bucket["duration_max_ms"], duration)
                )
            if row["started_at"]:
                bucket["timestamps"].append(row["started_at"])

        for (day, profile, host_class, repo_sha), bucket in groups.items():
            previous = db.execute(
                """SELECT * FROM daily_observation_summaries
                   WHERE day=? AND profile=? AND host_class=? AND repo_sha=?""",
                (day, profile, host_class, repo_sha),
            ).fetchone()
            if previous:
                old_statuses = json.loads(previous["status_counts_json"] or "{}")
                for status, count in bucket["status_counts"].items():
                    old_statuses[status] = old_statuses.get(status, 0) + count
                bucket["observation_count"] += previous["observation_count"]
                bucket["completed_count"] += previous["completed_count"]
                bucket["failed_count"] += previous["failed_count"]
                bucket["duration_count"] += previous["duration_count"]
                bucket["duration_sum_ms"] += previous["duration_sum_ms"]
                if previous["duration_min_ms"] is not None:
                    bucket["duration_min_ms"] = (
                        previous["duration_min_ms"] if bucket["duration_min_ms"] is None
                        else min(bucket["duration_min_ms"], previous["duration_min_ms"])
                    )
                if previous["duration_max_ms"] is not None:
                    bucket["duration_max_ms"] = (
                        previous["duration_max_ms"] if bucket["duration_max_ms"] is None
                        else max(bucket["duration_max_ms"], previous["duration_max_ms"])
                    )
                bucket["status_counts"] = old_statuses
                if previous["first_started_at"]:
                    bucket["timestamps"].append(previous["first_started_at"])
                if previous["last_started_at"]:
                    bucket["timestamps"].append(previous["last_started_at"])
            timestamps = sorted(bucket["timestamps"])
            db.execute(
                """INSERT INTO daily_observation_summaries(
                       day,profile,host_class,repo_sha,observation_count,completed_count,
                       failed_count,duration_count,duration_sum_ms,duration_min_ms,
                       duration_max_ms,status_counts_json,first_started_at,last_started_at,updated_at
                   ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(day,profile,host_class,repo_sha) DO UPDATE SET
                       observation_count=excluded.observation_count,
                       completed_count=excluded.completed_count,
                       failed_count=excluded.failed_count,
                       duration_count=excluded.duration_count,
                       duration_sum_ms=excluded.duration_sum_ms,
                       duration_min_ms=excluded.duration_min_ms,
                       duration_max_ms=excluded.duration_max_ms,
                       status_counts_json=excluded.status_counts_json,
                       first_started_at=excluded.first_started_at,
                       last_started_at=excluded.last_started_at,
                       updated_at=excluded.updated_at""",
                (day,profile,host_class,repo_sha,bucket["observation_count"],
                 bucket["completed_count"],bucket["failed_count"],bucket["duration_count"],
                 bucket["duration_sum_ms"],bucket["duration_min_ms"],bucket["duration_max_ms"],
                 json.dumps(bucket["status_counts"], sort_keys=True),
                 timestamps[0] if timestamps else None,timestamps[-1] if timestamps else None,
                 compacted_at),
            )

        if ids:
            db.execute(
                "UPDATE observations SET compacted_at=? WHERE id IN (" +
                ",".join("?" for _ in ids) + ")",
                [compacted_at, *ids],
            )
        preserved_count = db.execute(
            """SELECT COUNT(*) FROM observations o
               WHERE o.started_at < ? AND o.compacted_at IS NOT NULL
                 AND EXISTS (SELECT 1 FROM evidence e WHERE e.observation_id=o.id)""",
            (cutoff,),
        ).fetchone()[0]
        deletable = db.execute(
            """SELECT id FROM observations o
               WHERE o.started_at < ? AND o.compacted_at IS NOT NULL
                 AND NOT EXISTS (SELECT 1 FROM evidence e WHERE e.observation_id=o.id)""",
            (cutoff,),
        ).fetchall()
        delete_ids = [row["id"] for row in deletable]
        if delete_ids:
            marks = ",".join("?" for _ in delete_ids)
            db.execute(f"DELETE FROM metric_samples WHERE observation_id IN ({marks})", delete_ids)
            db.execute(f"DELETE FROM observations WHERE id IN ({marks})", delete_ids)
            deleted_count = len(delete_ids)
        db.execute(
            """DELETE FROM measurement_runs
               WHERE started_at < ?
                 AND NOT EXISTS (SELECT 1 FROM observations o WHERE o.run_id=measurement_runs.run_id)
                 AND NOT EXISTS (SELECT 1 FROM prediction_records p WHERE p.plan_id=measurement_runs.run_id)""",
            (cutoff,),
        )

    if DB_PATH.exists():
        connection = sqlite3.connect(DB_PATH, timeout=15)
        try:
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            connection.execute("VACUUM")
        finally:
            connection.close()
    size_bytes = DB_PATH.stat().st_size if DB_PATH.exists() else 0
    status = "size_limit_exceeded" if size_bytes > max_db_bytes else (
        "compacted" if rows else "current"
    )
    return {
        "status": status,
        "aggregated_observations": len(rows),
        "daily_summaries": len(groups),
        "deleted_observations": deleted_count,
        "preserved_evidence_observations": preserved_count,
        "db_size_bytes": size_bytes,
        "max_db_bytes": max_db_bytes,
        "retention_days": retention_days,
    }
