import json
from datetime import datetime, timedelta, timezone

from aether import main as main_module
from aether.comms.github_issues import parse_command
from aether.storage import db as db_module


def test_measure_and_coverage_commands_are_recognized():
    assert parse_command("/measure") == ("/measure", "")
    assert parse_command("/measure health") == ("/measure", "health")
    assert parse_command("/coverage") == ("/coverage", "")


def test_measure_command_runs_one_read_only_profile(monkeypatch):
    monkeypatch.setattr(main_module, "read_measurement_ledger", lambda limit: [])
    captured = {}
    def run(profile, target=None):
        captured.update(profile=profile, target=target)
        return {"status": "completed", "observation": {"id": "obs-read-only"}}
    monkeypatch.setattr(main_module, "run_profile", run)
    result = main_module.measure_command_report("health")
    assert result["status"] == "completed"
    assert result["measurement_class"] == "measured"
    assert captured == {"profile": "health", "target": None}
    assert result["rate_limit"]["limit"] == 5


def test_measure_command_rejects_controlled_and_path_traversal(monkeypatch):
    monkeypatch.setattr(main_module, "read_measurement_ledger", lambda limit: [])
    assert main_module.measure_command_report("bench_cli")["status"] == "rejected"
    assert main_module.measure_command_report("source_inventory ../outside")["status"] == "rejected"


def test_measure_command_enforces_five_observations_per_hour(monkeypatch):
    now = datetime.now(timezone.utc)
    recent = [
        {"started_at": (now - timedelta(minutes=minutes)).isoformat()}
        for minutes in (1, 2, 3, 4, 5)
    ]
    monkeypatch.setattr(main_module, "read_measurement_ledger", lambda limit: recent)
    monkeypatch.setattr(main_module, "run_profile", lambda *_args, **_kwargs: (_ for _ in ()).throw(
        AssertionError("rate-limited measurement must not execute")))
    result = main_module.measure_command_report("health")
    assert result["status"] == "rate_limited"
    assert result["recent_observations"] == 5


def test_coverage_report_separates_measured_derived_and_hypothesis(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(main_module, "load_graph", lambda: {
        "nodes": [
            {"id": "module:a", "type": "module", "origin": "structural", "status": "active",
             "evidence_ids": ["ev-1"], "path": "src/a.ts"},
            {"id": "module:b", "type": "module", "origin": "measured", "status": "stale",
             "evidence_ids": [], "path": "src/b.ts"},
            {"id": "idea:c", "type": "concept", "origin": "hypothesis", "status": "active",
             "evidence_ids": []},
        ],
        "hyperedges": [
            {"id": "edge-1", "sources": ["module:a"], "targets": ["test:a"],
             "relation": "tested_by", "origin": "measured", "status": "active",
             "evidence_ids": ["ev-1"]},
            {"id": "edge-2", "sources": ["idea:c"], "targets": ["module:b"],
             "relation": "related_to", "origin": "hypothesis", "status": "active",
             "evidence_ids": []},
        ],
    })
    monkeypatch.setattr(main_module, "read_measurement_ledger", lambda limit: [{"id": "obs-1"}])
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO contradictions(edge_key,existing_json,proposed_json,status) VALUES(?,?,?,'open')",
            ("edge", "{}", "{}"),
        )
    report = main_module.coverage_report()
    assert report["coverage_classification"]["measured"]["nodes"] == 1
    assert report["coverage_classification"]["measured"]["observations"] == 1
    assert report["coverage_classification"]["derived"]["nodes"] == 1
    assert report["coverage_classification"]["hypothesis"]["nodes"] == 1
    assert report["modules_with_test_evidence"] == 1
    assert report["modules_with_transitive_test_coverage"] == 0
    assert report["evolution_coverage"]["a3_ready"] is False
    assert report["stale_nodes"] == 1
    assert report["open_contradictions"] == 1


def test_standalone_g6_commands_are_in_owner_command_allowlist():
    from aether.main import OWNER_COMMANDS
    assert {"/measure", "/coverage"} <= OWNER_COMMANDS


def test_coverage_owner_response_matches_private_console_envelope_and_is_aggregate_only():
    import json
    from aether.main import coverage_owner_response

    response = coverage_owner_response({
        "coverage_classification": {
            "measured": {"nodes": 10, "edges": 8, "observations": 4},
            "derived": {"nodes": 3, "edges": 2},
            "hypothesis": {"nodes": 1, "edges": 0},
        },
        "stale_nodes": 2,
        "stale_edges": 1,
        "open_contradictions": 1,
        "blind_modules": [{"id": "module:blind"}],
        "private_text": "must not be serialized",
    })
    assert response.startswith("AETHER_COVERAGE@1\\n")
    payload = json.loads(response.split("\\n", 1)[1])
    assert payload["coverage_classification"]["measured"]["observations"] == 4
    assert payload["blind_modules"] == [{"id": "module:blind"}]
    assert "private_text" not in payload



def test_coverage_owner_response_includes_bounded_trace_trust_and_a3_coverage():
    from aether.main import coverage_owner_response

    response = coverage_owner_response({
        "coverage_classification": {"measured": {}, "derived": {}, "hypothesis": {}},
        "evolution_coverage": {
            "eligible_modules": 10, "directly_tested": 6,
            "transitively_exercised": 2, "uncovered": 2,
            "weighted_coverage": 0.7, "a3_ready": False,
        },
        "trace_uncertainty": {
            "mean_psi": 0.25, "undetermined_claims": 3, "claim_count": 12,
        },
        "blind_modules": [],
    })
    payload = json.loads(response.split("\\n", 1)[1])
    assert payload["trace_uncertainty"] == {
        "mean_psi": 0.25, "undetermined_claims": 3, "claims": 12,
    }
    assert payload["evolution_coverage"]["weighted_coverage"] == 0.7
    assert payload["evolution_coverage"]["a3_ready"] is False



def test_coverage_owner_response_does_not_present_empty_trace_as_zero_psi():
    from aether.main import coverage_owner_response

    response = coverage_owner_response({"trace_uncertainty": {"mean_psi": 0.0, "claim_count": 0}})
    payload = json.loads(response.split("\\n", 1)[1])
    assert payload["trace_uncertainty"]["mean_psi"] is None
    assert payload["trace_uncertainty"]["claims"] == 0
