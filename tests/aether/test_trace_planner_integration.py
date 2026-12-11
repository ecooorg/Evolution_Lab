from aether.core import planner


def _candidates():
    return [
        {
            "node_id": "slow-low",
            "score_components": {"confidence_gap": 0.5},
            "estimated_seconds": 100,
            "priority": 0.9,
        },
        {
            "node_id": "fast-high",
            "score_components": {"confidence_gap": 0.5},
            "estimated_seconds": 1,
            "priority": 0.2,
        },
    ]


def test_planner_eig_shadow_is_undetermined_without_calibrated_accuracy():
    report = planner._trace_eig_shadow(_candidates(), {})
    assert report["status"] == "undetermined"
    assert report["reason"] == "measurement_accuracy_not_calibrated"
    assert report["runtime_order"] == ["slow-low", "fast-high"]
    assert report["eig_order"] == []
    assert report["runtime_blocking"] is False


def test_planner_eig_shadow_ranks_separately_without_reordering_runtime():
    report = planner._trace_eig_shadow(
        _candidates(), {"sensitivity": 0.95, "specificity": 0.95}
    )
    assert report["status"] == "computed"
    assert report["legacy_order"] == ["slow-low", "fast-high"]
    assert report["eig_order"] == ["fast-high", "slow-low"]
    assert report["runtime_order"] == report["legacy_order"]
    assert report["would_change_order"] is True
    assert report["evolution_authority"] is False


def test_build_plan_contains_trace_shadow_but_keeps_empty_legacy_plan(tmp_path, monkeypatch):
    from aether.storage import db

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "trace-plan.db")
    monkeypatch.setattr(planner, "load_graph", lambda: {"schema_version": 2, "nodes": [], "hyperedges": []})
    monkeypatch.setattr(planner, "load_metric_registry", lambda: {"M-05": {}})
    monkeypatch.setattr(planner, "_repo_sha", lambda *_args: "a" * 40)
    monkeypatch.setattr(planner, "code_fingerprint", lambda: "b" * 40)
    report = planner.build_plan(now=__import__("datetime").datetime(2026, 12, 9, tzinfo=__import__("datetime").timezone.utc))
    assert report["selected"] == []
    assert report["trace_eig_shadow"]["status"] == "undetermined"
    assert report["trace_eig_shadow"]["runtime_order"] == []
