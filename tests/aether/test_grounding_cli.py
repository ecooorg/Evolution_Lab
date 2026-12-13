import json
import sqlite3
import sys

from aether import main as aether_main
from aether.storage import db as storage_db


def test_measure_mode_dry_run_does_not_execute_or_write(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["aether", "--mode", "measure", "--profile", "health", "--dry-run"],
    )
    monkeypatch.setattr(
        aether_main,
        "run_profile",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not execute")),
    )

    assert aether_main.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "dry_run"
    assert result["executed"] is False
    assert result["profile"]["name"] == "health"


def test_measure_mode_runs_only_the_selected_fixed_profile(monkeypatch, capsys):
    captured = {}
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--profile", "health"])

    def fake_run(profile, target=None):
        captured["profile"] = profile
        captured["target"] = target
        return {"status": "completed", "observation": {"id": "obs-test"}, "errors": []}

    monkeypatch.setattr(aether_main, "run_profile", fake_run)
    assert aether_main.main() == 0
    assert captured["profile"] == "health"
    assert json.loads(capsys.readouterr().out)["observation"]["id"] == "obs-test"


def test_measure_mode_rejects_missing_and_unknown_profiles(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure"])
    assert aether_main.main() == 2
    assert json.loads(capsys.readouterr().out)["errors"] == ["profile_required"]

    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--profile", "shell"])
    assert aether_main.main() == 2
    assert json.loads(capsys.readouterr().out)["errors"] == ["unknown_profile"]


def test_ledger_mode_is_a_read_only_bounded_report(monkeypatch, capsys):
    captured = {}
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "ledger", "--limit", "7"])

    def fake_ledger(limit):
        captured["limit"] = limit
        return [{"id": "obs-1", "status": "completed"}]

    monkeypatch.setattr(aether_main, "read_measurement_ledger", fake_ledger)
    assert aether_main.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert captured["limit"] == 7
    assert result["count"] == 1
    assert result["observations"][0]["id"] == "obs-1"


def test_read_measurement_ledger_uses_read_only_connection_and_clamps_limit(tmp_path, monkeypatch):
    database = tmp_path / "ledger.db"
    legacy = sqlite3.connect(database)
    legacy.execute(
        """CREATE TABLE observations (
            id TEXT, run_id TEXT, profile TEXT, target TEXT, target_hash TEXT,
            repo_sha TEXT, reverse_version TEXT, host_json TEXT, started_at TEXT,
            duration_ms INTEGER, status TEXT, exit_code INTEGER, payload_digest TEXT,
            summary_json TEXT, coverage_json TEXT, limitations_json TEXT
        )"""
    )
    legacy.executemany(
        "INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            ("obs-1", "run-1", "health", None, None, "a" * 40, "2.0.72", "{}", "2026-12-08T00:00:00+00:00", 5, "completed", 0, "sha256:" + "1" * 64, "{}", "{}", "[]"),
            ("obs-2", "run-2", "analyzers", None, None, "b" * 40, "2.0.72", "{}", "2026-12-08T00:00:01+00:00", 6, "completed", 0, "sha256:" + "2" * 64, "{}", "{}", "[]"),
        ],
    )
    legacy.commit()
    legacy.close()
    monkeypatch.setattr(storage_db, "DB_PATH", database)

    rows = storage_db.read_measurement_ledger(0)
    assert len(rows) == 1
    assert rows[0]["id"] == "obs-2"
    assert rows[0]["host"] == {}
    assert rows[0]["summary"] == {}
    assert rows[0]["limitations"] == []
    with sqlite3.connect(database) as check:
        tables = {row[0] for row in check.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "schema_version" not in tables


def test_read_measurement_ledger_returns_empty_for_missing_database(tmp_path, monkeypatch):
    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "missing.db")
    assert storage_db.read_measurement_ledger(20) == []

 
def test_ledger_report_clamps_limit_and_returns_read_only_contract(monkeypatch):
    captured = {}
    def fake_ledger(limit):
        captured["limit"] = limit
        return [{"id": "obs-1"}]
    monkeypatch.setattr(aether_main, "read_measurement_ledger", fake_ledger)
    result = aether_main.ledger_report(500)
    assert captured["limit"] == 100
    assert result["status"] == "completed"
    assert result["limit"] == 100
    assert result["count"] == 1
    assert result["observations"][0]["id"] == "obs-1"


def test_measure_mode_passes_explicit_repository_target(monkeypatch, capsys):
    captured = {}
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--profile", "source_inventory", "--target", "tests/aether/corpus"])
    def fake_run(profile, target=None):
        captured.update(profile=profile, target=target)
        return {"status": "completed", "observation": {"id": "obs-corpus"}}
    monkeypatch.setattr(aether_main, "run_profile", fake_run)
    assert aether_main.main() == 0
    assert captured == {"profile": "source_inventory", "target": "tests/aether/corpus"}
    assert json.loads(capsys.readouterr().out)["observation"]["id"] == "obs-corpus"


def test_controlled_measurement_profile_routes_only_to_fixed_sandbox_suite(monkeypatch, capsys):
    captured = {}
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--profile", "bench_cli"])
    def fake_suite():
        captured["called"] = True
        return {"status": "completed", "run_id": "run-controlled"}
    monkeypatch.setattr(aether_main, "run_controlled_suite", fake_suite)
    monkeypatch.setattr(aether_main, "run_profile", lambda *args, **kwargs: (_ for _ in ()).throw(
        AssertionError("controlled profile must not use read-only subprocess bridge")))
    assert aether_main.main() == 0
    assert captured["called"]
    assert json.loads(capsys.readouterr().out)["run_id"] == "run-controlled"


def test_controlled_measurement_profile_rejects_user_target(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--profile", "bench_cli",
                                      "--target", "arbitrary/path"])
    monkeypatch.setattr(aether_main, "run_controlled_suite", lambda: (_ for _ in ()).throw(
        AssertionError("user target must be rejected before sandbox")))
    assert aether_main.main() == 2
    assert json.loads(capsys.readouterr().out)["errors"] == ["controlled_profile_target_not_allowed"]


def test_index_mode_returns_summary_and_full_mode_includes_graph(monkeypatch, capsys):
    captured = {}

    def fake_index():
        captured["called"] = True
        return {
            "indexer": "indexer@2",
            "nodes": 3,
            "modules": 2,
            "tests": 1,
            "hyperedges": 4,
            "coverage": 1.0,
            "changed": False,
            "graph": {"schema_version": 2, "nodes": [], "hyperedges": []},
        }

    monkeypatch.setattr(aether_main, "index_repository", fake_index)
    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "index"])
    assert aether_main.main() == 0
    summary = json.loads(capsys.readouterr().out)
    assert captured["called"] is True
    assert summary["total"] == 3
    assert summary["graph_included"] is False
    assert "graph" not in summary

    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "index", "--full"])
    assert aether_main.main() == 0
    full = json.loads(capsys.readouterr().out)
    assert full["graph_included"] is True
    assert full["graph"]["schema_version"] == 2


def test_graph_report_exposes_confidence_origin_and_evidence(monkeypatch):
    graph = {
        "schema_version": 2,
        "nodes": [{
            "id": "module:src/alpha.ts",
            "type": "module",
            "name": "alpha.ts",
            "path": "src/alpha.ts",
            "origin": "structural",
            "status": "active",
            "evidence_ids": ["ev-node"],
            "content_hash": "sha256:" + "a" * 64,
        }],
        "hyperedges": [{
            "id": "edge-alpha",
            "sources": ["module:src/alpha.ts"],
            "relation": "tested_by",
            "targets": ["test:alpha"],
            "confidence": 0.82,
            "origin": "structural",
            "status": "active",
            "evidence_ids": ["ev-edge"],
        }],
    }
    monkeypatch.setattr(aether_main, "load_graph", lambda: graph)
    result = aether_main.graph_report("alpha")
    assert result["status"] == "completed"
    assert result["nodes"][0]["confidence"] == 0.82
    assert result["nodes"][0]["origin"] == "structural"
    assert result["nodes"][0]["evidence_ids"] == ["ev-node"]
    assert result["edges"][0]["confidence"] == 0.82
    assert result["edges"][0]["evidence_ids"] == ["ev-edge"]


def test_ledger_contradiction_resolution_requires_owner(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", [
        "aether", "--owner-message", "--stimulus", "/ledger resolve 7 reviewed"
    ])
    monkeypatch.setattr(aether_main, "authorized", lambda *_args: False)
    monkeypatch.setattr(
        aether_main, "resolve_contradiction",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must reject")),
    )
    assert aether_main.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "rejected"
    assert result["errors"] == ["owner_authorization_required"]


def test_ledger_contradiction_resolution_uses_owner_authorization(monkeypatch, capsys):
    captured = {}
    monkeypatch.setattr(sys, "argv", [
        "aether", "--owner-message", "--stimulus", "/ledger resolve 7 reviewed"
    ])
    monkeypatch.setattr(aether_main, "authorized", lambda *_args: True)

    def fake_resolve(identifier, reason, owner_authorized=False):
        captured.update(identifier=identifier, reason=reason, owner_authorized=owner_authorized)
        return {"status": "resolved", "id": identifier}

    monkeypatch.setattr(aether_main, "resolve_contradiction", fake_resolve)
    assert aether_main.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert captured == {
        "identifier": 7, "reason": "reviewed", "owner_authorized": True
    }
    assert result["status"] == "resolved"
    assert result["owner_response"] == "Contradiction 7 is closed."


def test_graph_owner_command_dispatches_bounded_provenance_report(monkeypatch, capsys):
    captured = {}

    def fake_graph_report(query, limit):
        captured.update(query=query, limit=limit)
        return {
            "status": "completed",
            "nodes": [{
                "id": "module:src/alpha.ts",
                "confidence": 0.82,
                "origin": "structural",
                "evidence_ids": ["ev-alpha"],
            }],
            "edges": [],
            "trace_uncertainty": {"mode": "shadow"},
        }

    monkeypatch.setattr(aether_main, "graph_report", fake_graph_report)
    monkeypatch.setattr(aether_main, "parse_command", lambda _value: ("/graph", "alpha"))
    monkeypatch.setattr(sys, "argv", [
        "aether", "--owner-message", "--stimulus", "/graph alpha", "--limit", "7"
    ])

    assert aether_main.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert captured == {"query": "alpha", "limit": 7}
    assert result["nodes"][0]["confidence"] == 0.82
    assert result["nodes"][0]["origin"] == "structural"
    assert result["nodes"][0]["evidence_ids"] == ["ev-alpha"]
    assert result["trace_uncertainty"]["mode"] == "shadow"
