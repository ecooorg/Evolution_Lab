import json
from datetime import datetime, timedelta, timezone

from aether.storage import db as db_module


def _shadow_report(trigger="schedule", valid=True):
    return {
        "trigger": trigger,
        "invariants": {"valid": valid},
        "confidence_discrepancies": 0,
        "structural_nodes": 10,
        "e1_backed_structural_nodes": 10,
    }


def test_g6_grounding_report_surfaces_measured_stale_contradictions_and_blind_modules(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(sleep_engine, "load_graph", lambda: {
        "nodes": [
            {"id": "module:blind", "type": "module", "path": "src/blind.ts",
             "origin": "structural", "status": "active", "evidence_ids": []},
            {"id": "module:tested", "type": "module", "path": "src/tested.ts",
             "origin": "structural", "status": "active", "evidence_ids": ["ev-1"]},
            {"id": "idea", "type": "concept", "origin": "hypothesis", "status": "stale",
             "evidence_ids": []},
        ],
        "hyperedges": [
            {"id": "edge", "sources": ["module:tested"], "targets": ["test:x"],
             "relation": "tested_by", "origin": "measured", "status": "active",
             "evidence_ids": ["ev-1"]},
        ],
    })
    monkeypatch.setattr(
        "aether.storage.db.read_measurement_ledger",
        lambda limit: [{"id": "obs-1", "status": "completed"},
                       {"id": "obs-2", "status": "failed"}],
    )
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO contradictions(edge_key,existing_json,proposed_json,status) VALUES(?,?,?,'open')",
            ("edge", "{}", "{}"),
        )
    report = sleep_engine._g6_grounding_report()
    assert report["measured"] == {"observations": 2, "completed": 1, "failed": 1}
    assert report["stale"]["nodes"] == 1
    assert report["open_contradictions"] == 1
    assert report["blind_modules"][0]["id"] == "module:blind"
    assert report["provenance_categories"]["hypothesis"] == 1


def test_sleep_cycle_includes_read_only_g7_storage_snapshot(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "sleep.db")
    with db_module.connect():
        pass
    snapshot = {
        "schema": "aether_storage_snapshot@1",
        "mode": "read_only",
        "database": {"total_bytes": 1234},
        "graph": {"bytes": 567, "nodes": 12, "hyperedges": 20},
    }
    monkeypatch.setattr(sleep_engine, "_g3_iteration_status", lambda: {})
    monkeypatch.setattr(sleep_engine, "_g5_codelet_iteration_status", lambda: {})
    monkeypatch.setattr(sleep_engine, "_g6_grounding_report", lambda: {})
    monkeypatch.setattr(sleep_engine, "collect_storage_snapshot", lambda: snapshot)
    monkeypatch.setattr(sleep_engine, "spreading_activation", lambda _seeds: [])
    report = sleep_engine.sleep_cycle(dry_run=True)
    assert report["g7_storage_snapshot"] == snapshot
    assert report["g7_storage_growth"]["status"] == "insufficient_data"
    assert report["g7_storage_growth"]["mode"] == "read_only"


def test_g6_quality_gate_is_report_only_and_does_not_block_runtime(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "quality-gate.db")
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO observations(id,host_json,status,started_at) VALUES(?,?,?,?)",
            ("obs-quality", json.dumps({"host_class": "gh-linux-x64"}), "completed",
             datetime.now(timezone.utc).isoformat()),
        )
    monkeypatch.setattr(sleep_engine, "code_fingerprint", lambda: "a" * 40)
    monkeypatch.setattr(sleep_engine, "evaluate_quality_gate", lambda *_args: {
        "gate": {
            "status": "not_passed",
            "blocking_regressions": ["M-03"],
            "noisy_metrics": ["M-04"],
            "insufficient_metrics": ["M-06"],
            "missing_correctness_metrics": [],
            "evolution_blocking": True,
        }
    })
    report = sleep_engine._g6_quality_gate_report()
    assert report["status"] == "not_passed"
    assert report["blocking_regressions"] == ["M-03"]
    assert report["noisy_metrics"] == ["M-04"]
    assert report["mode"] == "report_only"
    assert report["runtime_blocking"] is False
    assert report["evolution_authority"] is False


def test_g6_quality_gate_reports_undetermined_without_measurements(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "quality-empty.db")
    with db_module.connect():
        pass
    report = sleep_engine._g6_quality_gate_report()
    assert report["status"] == "not_evaluated"
    assert report["runtime_blocking"] is False



def test_g7_reproducibility_waits_for_independent_same_sha_run(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "g7-repro.db")
    monkeypatch.setattr(sleep_engine, "code_fingerprint", lambda: "b" * 40)
    monkeypatch.setattr(sleep_engine, "_g3_shadow_report", lambda: {
        "nodes": 12, "hyperedges": 20, "e1_backed_structural_nodes": 12,
        "evidence_backed_edges": 20, "confidence_discrepancies": 0,
        "invariants": {"valid": True},
    })
    now = datetime.now(timezone.utc)
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setenv("GITHUB_RUN_ID", "run-g7-1")
    monkeypatch.setenv("AETHER_G7_RUN_STARTED_AT", (now - timedelta(minutes=5)).isoformat())
    observations = [
        {"repo_sha": "a" * 40, "profile": profile, "target": target,
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-" + profile + str(target), "limitations": [],
         "host": {"host_class": "gh-linux-x64"}}
        for profile, target in (
            ("health", None),
            ("source_inventory", "tests/aether/corpus"),
            ("source_inventory", "tests/aether/corpus/mini-project"),
            ("dependencies", None),
            ("binary_header", "tests/aether/corpus/generated/sample.elf"),
        )
    ]
    monkeypatch.setattr(db_module, "read_measurement_ledger", lambda _limit: observations)
    first = sleep_engine.g7_reproducibility_report()
    assert first["status"] == "awaiting_independent_run"
    assert first["comparison"]["evolution_authority"] is False
    assert first["runtime_blocking"] is False

    monkeypatch.setenv("GITHUB_RUN_ID", "run-g7-2")
    second = sleep_engine.g7_reproducibility_report()
    assert second["status"] == "reproducible"
    assert second["prior_run_id"] == "run-g7-1"
    assert second["comparison"]["differences"] == []
    assert second["evolution_authority"] is False


def test_g7_reproducibility_rejects_incomplete_measurement_coverage(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "g7-incomplete.db")
    monkeypatch.setattr(sleep_engine, "code_fingerprint", lambda: "b" * 40)
    monkeypatch.setattr(sleep_engine, "_g3_shadow_report", lambda: {
        "nodes": 1, "hyperedges": 0, "e1_backed_structural_nodes": 1,
        "evidence_backed_edges": 0, "confidence_discrepancies": 0,
        "invariants": {"valid": True},
    })
    now = datetime.now(timezone.utc)
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setenv("GITHUB_RUN_ID", "run-g7-incomplete")
    monkeypatch.setenv("AETHER_G7_RUN_STARTED_AT", (now - timedelta(minutes=5)).isoformat())
    rows = [{
        "repo_sha": "a" * 40, "profile": "health", "target": None,
        "started_at": now.isoformat(), "status": "completed",
        "payload_digest": "digest-health", "limitations": ["partial"],
        "coverage": {"complete": False, "files_skipped": 1},
        "host": {"host_class": "gh-linux-x64"},
    }]
    monkeypatch.setattr(db_module, "read_measurement_ledger", lambda _limit: rows)
    report = sleep_engine.g7_reproducibility_report()
    assert report["status"] == "awaiting_independent_run"
    assert report["run"]["observations"][0]["coverage_complete"] is False


def test_g7_coverage_accepts_documented_profile_limitations_when_coverage_is_complete(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "g7-limits.db")
    monkeypatch.setattr(sleep_engine, "code_fingerprint", lambda: "b" * 40)
    monkeypatch.setattr(sleep_engine, "_g3_shadow_report", lambda: {
        "nodes": 1, "hyperedges": 0, "e1_backed_structural_nodes": 1,
        "evidence_backed_edges": 0, "confidence_discrepancies": 0,
        "invariants": {"valid": True},
    })
    now = datetime.now(timezone.utc)
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setenv("GITHUB_RUN_ID", "run-g7-limits")
    monkeypatch.setenv("AETHER_G7_RUN_STARTED_AT", (now - timedelta(minutes=5)).isoformat())
    rows = [
        {"repo_sha": "a" * 40, "profile": "health", "target": None,
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-health", "limitations": [],
         "coverage": {}, "host": {"host_class": "gh-linux-x64"}},
        {"repo_sha": "a" * 40, "profile": "source_inventory", "target": "tests/aether/corpus",
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-source", "limitations": ["textual imports only"],
         "coverage": {"files_seen": 12, "files_skipped": 0},
         "host": {"host_class": "gh-linux-x64"}},
        {"repo_sha": "a" * 40, "profile": "source_inventory", "target": "tests/aether/corpus/mini-project",
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-mini", "limitations": ["textual imports only"],
         "coverage": {"files_seen": 4, "files_skipped": 0},
         "host": {"host_class": "gh-linux-x64"}},
        {"repo_sha": "a" * 40, "profile": "dependencies", "target": None,
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-deps", "limitations": [],
         "coverage": {"complete": True}, "host": {"host_class": "gh-linux-x64"}},
        {"repo_sha": "a" * 40, "profile": "binary_header",
         "target": "tests/aether/corpus/generated/sample.elf",
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-binary", "limitations": [],
         "coverage": {"ratio": 1.0}, "host": {"host_class": "gh-linux-x64"}},
    ]
    monkeypatch.setattr(db_module, "read_measurement_ledger", lambda _limit: rows)
    report = sleep_engine.g7_reproducibility_report()
    assert all(item["coverage_complete"] for item in report["run"]["observations"])


def test_g7_coverage_rejects_partial_ratio_and_skipped_files(tmp_path, monkeypatch):
    from aether.core import sleep_engine

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "g7-partial-coverage.db")
    monkeypatch.setattr(sleep_engine, "code_fingerprint", lambda: "b" * 40)
    monkeypatch.setattr(sleep_engine, "_g3_shadow_report", lambda: {
        "nodes": 1, "hyperedges": 0, "e1_backed_structural_nodes": 1,
        "evidence_backed_edges": 0, "confidence_discrepancies": 0,
        "invariants": {"valid": True},
    })
    now = datetime.now(timezone.utc)
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setenv("GITHUB_RUN_ID", "run-g7-partial")
    monkeypatch.setenv("AETHER_G7_RUN_STARTED_AT", (now - timedelta(minutes=5)).isoformat())
    rows = [
        {"repo_sha": "a" * 40, "profile": profile, "target": target,
         "started_at": now.isoformat(), "status": "completed",
         "payload_digest": "digest-" + profile, "limitations": [],
         "coverage": coverage, "host": {"host_class": "gh-linux-x64"}}
        for profile, target, coverage in (
            ("health", None, {}),
            ("source_inventory", "tests/aether/corpus", {"ratio": 0.8}),
            ("source_inventory", "tests/aether/corpus/mini-project", {"files_skipped": 1}),
            ("dependencies", None, {"complete": True}),
            ("binary_header", "tests/aether/corpus/generated/sample.elf", {"ratio": 1.0}),
        )
    ]
    monkeypatch.setattr(db_module, "read_measurement_ledger", lambda _limit: rows)
    report = sleep_engine.g7_reproducibility_report()
    by_profile = {item["profile"]: item["coverage_complete"] for item in report["run"]["observations"]}
    assert by_profile["source_inventory:tests/aether/corpus"] is False
    assert by_profile["source_inventory:tests/aether/corpus/mini-project"] is False


def test_g7_coverage_completeness_rejects_invalid_ranges_and_malformed_markers():
    from aether.core.sleep_engine import _g7_coverage_complete

    assert _g7_coverage_complete({})
    assert _g7_coverage_complete({"files_seen": 12, "files_skipped": 0})
    assert _g7_coverage_complete({"ratio": 1.0, "complete": True})
    assert not _g7_coverage_complete({"ratio": 1.1})
    assert not _g7_coverage_complete({"ratio": -0.1})
    assert not _g7_coverage_complete({"files_skipped": -1})
    assert not _g7_coverage_complete({"files_skipped": True})
    assert not _g7_coverage_complete({"complete": "true"})
    assert not _g7_coverage_complete({"files_seen": 10, "files_total": 12})
    assert not _g7_coverage_complete({"files_seen": -1, "files_total": 12})




def test_g5_iteration_status_preserves_runtime_overhead_guard(tmp_path, monkeypatch):
    from aether.core.sleep_engine import _g5_codelet_iteration_status

    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "g5-runtime-guard.db")
    with db_module.connect() as db:
        for index in range(7):
            payload = {
                "mode": "shadow", "selection_authority": "legacy",
                "determinism_verified": True, "run_id": f"shadow-{index}",
                "shadow_overhead_ms": 120.0, "pulse_duration_ms": 900.0,
            }
            db.execute(
                "INSERT INTO episodes(content,source,created_at) VALUES(?,?,?)",
                ("G5 codelet shadow: " + json.dumps(payload), "g5_codelet_shadow", str(index)),
            )
        active = {
            "mode": "active", "selection_authority": "shadow",
            "determinism_verified": True, "run_id": "active-run",
            "shadow_overhead_ms": 6000.0,
        }
        db.execute(
            "INSERT INTO episodes(content,source,created_at) VALUES(?,?,?)",
            ("G5 codelet shadow: " + json.dumps(active), "g5_codelet_shadow", "active"),
        )
    status = _g5_codelet_iteration_status()
    assert status["runtime_run_count"] == 8
    assert status["max_shadow_overhead_ms"] == 6000.0
    assert status["overhead_gate"] is False
    assert status["status"] == "pending"
