from aether import main as aether_main


def _graph():
    return {
        "schema_version": 2,
        "nodes": [
            {"id": "module:blind.py", "type": "module", "name": "blind.py",
             "path": "aether/blind.py", "origin": "structural", "status": "active",
             "evidence_ids": []},
            {"id": "module:measured.py", "type": "module", "name": "measured.py",
             "path": "aether/measured.py", "origin": "measured", "status": "active",
             "evidence_ids": ["ev-node"]},
        ],
        "hyperedges": [{
            "id": "edge-test", "sources": ["module:measured.py"],
            "relation": "tested_by", "targets": ["test:test_measured"],
            "confidence": 0.8, "origin": "measured", "status": "active",
            "evidence_ids": ["ev-edge"],
        }],
    }


def _evidence():
    return [
        {"id": "ev-node", "class": "E1", "origin": "DERIVED",
         "method": "indexer@2", "input_hash": "sha256:" + "a" * 64, "quality": 0.9},
        {"id": "ev-edge", "class": "E2", "origin": "ANCHORED",
         "method": "reverse@1", "input_hash": "sha256:" + "b" * 64, "quality": 0.8},
    ]


def test_graph_report_exposes_trace_uncertainty_without_replacing_ground_confidence(monkeypatch):
    monkeypatch.setattr(aether_main, "load_graph", _graph)
    monkeypatch.setattr(
        aether_main, "evidence_for_edge",
        lambda ids: [item for item in _evidence() if item["id"] in ids],
    )
    report = aether_main.graph_report(limit=10)
    blind = next(item for item in report["nodes"] if item["id"] == "module:blind.py")
    measured = next(item for item in report["nodes"] if item["id"] == "module:measured.py")
    edge = report["edges"][0]
    assert blind["trace_uncertainty"]["undetermined"] is True
    assert measured["trace_uncertainty"]["undetermined"] is False
    assert edge["trace_uncertainty"]["undetermined"] is False
    assert edge["confidence"] == 0.8
    assert report["trace_uncertainty"]["mode"] == "shadow"
    assert report["trace_uncertainty"]["undetermined"] is True
    assert report["trace_uncertainty"]["undetermined_claims"] == 1


def test_coverage_report_includes_system_di_and_undetermined_counts(tmp_path, monkeypatch):
    from aether.storage import db

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-owner.db")
    monkeypatch.setattr(aether_main, "load_graph", _graph)
    monkeypatch.setattr(aether_main, "read_measurement_ledger", lambda _limit: [])
    monkeypatch.setattr(
        aether_main, "evidence_for_edge",
        lambda ids: [item for item in _evidence() if item["id"] in ids],
    )
    report = aether_main.coverage_report(limit=10)
    summary = report["trace_uncertainty"]
    assert summary["mode"] == "shadow"
    assert summary["claim_count"] == 3
    assert summary["undetermined"] is True
    assert summary["undetermined_claims"] == 1
    assert 0 <= summary["high_di_fraction"] <= 1
    assert 0 <= summary["mean_psi"] <= 1



def test_owner_why_report_uses_bounded_git_history_adapter(monkeypatch):
    from aether.comms.github_issues import parse_command

    monkeypatch.setattr(
        aether_main, "build_git_history_report",
        lambda target, limit=32: {
            "status": "undetermined", "target_path": target,
            "commit_count": 3, "measurement_count": 0,
            "runtime_blocking": False, "evolution_authority": False,
        },
    )
    command, stimulus = parse_command("/why src/analysis-sample.ts")
    assert command == "/why"
    report = aether_main.retrodict_report(stimulus, limit=5)
    assert report["target_path"] == "src/analysis-sample.ts"
    assert report["commit_count"] == 3
    assert report["evolution_authority"] is False
