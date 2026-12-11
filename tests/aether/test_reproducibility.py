from aether.core.reproducibility import compare_reproducibility_runs


def _run(run_id, *, graph_nodes=12, host="gh-linux-x64"):
    return {
        "run_id": run_id,
        "repo_sha": "a" * 40,
        "code_fingerprint": "b" * 40,
        "host_class": host,
        "graph": {
            "nodes": graph_nodes,
            "hyperedges": 20,
            "e1_backed_nodes": 12,
            "e1_backed_edges": 20,
            "invariants_valid": True,
            "confidence_discrepancies": 0,
        },
        "observations": [
            {"profile": "health", "status": "completed",
             "payload_digest": "digest-health", "coverage_complete": True},
            {"profile": "source_inventory", "status": "completed",
             "payload_digest": "digest-source", "coverage_complete": True},
        ],
    }


def test_same_sha_complete_runs_are_reproducible():
    report = compare_reproducibility_runs(_run("run-1"), _run("run-2"))
    assert report["status"] == "reproducible"
    assert report["differences"] == []
    assert report["timings_compared"] is False
    assert report["evolution_authority"] is False


def test_same_sha_deterministic_mismatch_is_reported():
    report = compare_reproducibility_runs(_run("run-1"), _run("run-2", graph_nodes=13))
    assert report["status"] == "non_reproducible"
    assert report["differences"] == ["graph.nodes"]


def test_different_hosts_are_incomparable_not_non_reproducible():
    report = compare_reproducibility_runs(_run("run-1"), _run("run-2", host="gh-linux-arm64"))
    assert report["status"] == "incomparable"
    assert report["evolution_authority"] is False


def test_incomplete_observation_yields_undetermined():
    second = _run("run-2")
    second["observations"][1]["coverage_complete"] = False
    report = compare_reproducibility_runs(_run("run-1"), second)
    assert report["status"] == "undetermined"


def test_same_run_id_is_not_independent_evidence():
    report = compare_reproducibility_runs(_run("same"), _run("same"))
    assert report["status"] == "undetermined"
    assert "runs_not_independent" in report["errors"]["second"]
