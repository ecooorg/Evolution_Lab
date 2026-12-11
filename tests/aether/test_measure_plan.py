import json
import sys
from datetime import datetime, timedelta, timezone

from aether.core import planner
from aether.storage import db as db_module


def _graph(nodes=None):
    now = datetime.now(timezone.utc)
    nodes = nodes or [
        {
            "id": "module:src/a.ts", "type": "module", "name": "a.ts",
            "path": "src/a.ts", "origin": "structural", "status": "active",
            "sti": 0.5, "confidence": 0.2,
            "last_verified": (now - timedelta(days=90)).isoformat(),
        },
        {
            "id": "module:src/core/b.ts", "type": "module", "name": "b.ts",
            "path": "src/core/b.ts", "origin": "structural", "status": "active",
            "sti": 0.1, "confidence": 0.9, "last_verified": now.isoformat(),
        },
    ]
    return {
        "schema_version": 2,
        "nodes": nodes,
        "hyperedges": [
            {
                "sources": ["module:src/a.ts"],
                "relation": "depends_on",
                "targets": ["module:src/core/b.ts"],
                "origin": "structural",
                "status": "active",
            }
        ],
    }


def _isolate(monkeypatch, tmp_path):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(planner, "load_graph", _graph)
    monkeypatch.setattr(planner, "_repo_sha", lambda *_args: "a" * 40)


def test_plan_uses_priority_formula_and_deterministic_order(tmp_path, monkeypatch):
    _isolate(monkeypatch, tmp_path)
    plan = planner.build_plan(budget_runs=2, budget_seconds=1200)
    assert plan["selected"][0]["node_id"] == "module:src/a.ts"
    assert plan["selected"][0]["priority"] > plan["selected"][1]["priority"]
    assert plan["score_weights"] == planner.WEIGHTS
    assert plan["selected"][0]["score_components"]["novelty"] == 1.0
    assert plan["selected"][0]["prediction"]["metric_id"] == "M-05"
    assert plan["selected"][0]["prediction"]["noise_source"] == "registry_noise_floor"


def test_plan_respects_run_budget_and_skips_already_queued(tmp_path, monkeypatch):
    _isolate(monkeypatch, tmp_path)
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO measure_queue(node_id,reason,priority,status,enqueued_at) VALUES(?,?,?,?,?)",
            ("module:src/a.ts", "existing", 1.0, "queued", datetime.now(timezone.utc).isoformat()),
        )
    plan = planner.build_plan(budget_runs=1, budget_seconds=1200)
    assert len(plan["selected"]) == 1
    assert plan["selected"][0]["node_id"] == "module:src/core/b.ts"


def test_plan_dry_run_does_not_persist_or_execute(tmp_path, monkeypatch):
    _isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(planner, "run_profile", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not execute")))
    plan = planner.plan_measurements(dry_run=True)
    assert plan["status"] == "dry_run"
    with db_module.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM measurement_runs").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM measure_queue").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM prediction_records").fetchone()[0] == 0


def test_plan_persists_queue_and_executes_only_read_only_profile(tmp_path, monkeypatch):
    _isolate(monkeypatch, tmp_path)
    calls = []
    def fake_run_profile(profile, target=None):
        calls.append((profile, target))
        with db_module.connect() as db:
            prediction = db.execute(
                """SELECT status FROM prediction_records
                   WHERE target=? ORDER BY registered_at DESC LIMIT 1""",
                (target,),
            ).fetchone()
        assert prediction["status"] == "registered"
        return {
            "status": "completed",
            "observation": {
                "id": "obs-" + target.replace("/", "-"),
                "duration_ms": 45000,
            },
        }
    monkeypatch.setattr(planner, "run_profile", fake_run_profile)
    plan = planner.plan_measurements(budget_runs=2, budget_seconds=1200)
    assert plan["status"] == "completed"
    assert calls == [("source_inventory", "src"), ("source_inventory", "src/core")]
    with db_module.connect() as db:
        run = db.execute(
            "SELECT status,planned_json FROM measurement_runs WHERE run_id=?",
            (plan["plan_id"],),
        ).fetchone()
        assert run["status"] == "completed"
        saved = json.loads(run["planned_json"])
        assert saved["summary"]["completed_runs"] == 2
        assert db.execute(
            "SELECT COUNT(*) FROM measure_queue WHERE status='completed'"
        ).fetchone()[0] == 2
        predictions = db.execute(
            "SELECT status,prediction_error,evidence_ids_json FROM prediction_records ORDER BY node_id"
        ).fetchall()
        assert len(predictions) == 2
        assert all(row["status"] == "resolved" for row in predictions)
        assert all(0.0 <= row["prediction_error"] <= 1.0 for row in predictions)


def test_plan_rejects_invalid_budgets():
    import pytest
    with pytest.raises(ValueError):
        planner.build_plan(budget_runs=0)
    with pytest.raises(ValueError):
        planner.build_plan(budget_seconds=0)


def test_measure_plan_cli_dry_run(monkeypatch, capsys):
    from aether import main as aether_main
    monkeypatch.setattr(
        sys, "argv",
        ["aether", "--mode", "measure", "--plan", "--dry-run"],
    )
    monkeypatch.setattr(
        aether_main, "plan_measurements",
        lambda **kwargs: {"status": "dry_run", "selected": []},
    )
    assert aether_main.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "dry_run"


def test_repeat_history_reduces_planner_novelty(tmp_path, monkeypatch):
    _isolate(monkeypatch, tmp_path)
    with db_module.connect() as db:
        db.execute(
            "INSERT INTO measurement_runs(run_id,status) VALUES(?,?)",
            ("prior-plan", "completed"),
        )
        db.execute(
            """INSERT INTO prediction_records(
                id,plan_id,node_id,target,metric_id,predicted_value,predicted_sigma,
                noise_floor,noise_source,source_fingerprint,registered_at,status
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,'resolved')""",
            (
                "prior-prediction", "prior-plan", "module:src/a.ts", "src/a.ts",
                "M-05", 45000, 4500, 4500, "registry_noise_floor", "f" * 40,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    plan = planner.build_plan(budget_runs=2, budget_seconds=1200)
    by_id = {item["node_id"]: item for item in plan["selected"]}
    assert by_id["module:src/a.ts"]["repeat_count"] == 1
    assert by_id["module:src/a.ts"]["score_components"]["novelty"] == 0.5
    assert by_id["module:src/core/b.ts"]["score_components"]["novelty"] == 1.0


def test_measure_plan_partial_result_is_a_failed_workflow_exit(monkeypatch, capsys):
    import sys
    from aether import main as main_module

    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--plan"])
    monkeypatch.setattr(main_module, "plan_measurements", lambda **_kwargs: {"status": "partial"})
    assert main_module.main() == 2
    assert '"status": "partial"' in capsys.readouterr().out


def test_measure_plan_completed_result_is_successful_workflow_exit(monkeypatch, capsys):
    import sys
    from aether import main as main_module

    monkeypatch.setattr(sys, "argv", ["aether", "--mode", "measure", "--plan"])
    monkeypatch.setattr(main_module, "plan_measurements", lambda **_kwargs: {"status": "completed"})
    assert main_module.main() == 0
    assert '"status": "completed"' in capsys.readouterr().out


def test_plan_groups_modules_by_directory_and_never_targets_source_files(tmp_path, monkeypatch):
    _isolate(monkeypatch, tmp_path)
    graph = _graph([
        {
            "id": "module:src/a.ts", "type": "module", "name": "a.ts",
            "path": "src/a.ts", "origin": "structural", "status": "active",
            "sti": 0.9, "confidence": 0.2,
        },
        {
            "id": "module:src/core/b.ts", "type": "module", "name": "b.ts",
            "path": "src/core/b.ts", "origin": "structural", "status": "active",
            "sti": 0.5, "confidence": 0.5,
        },
        {
            "id": "module:src/core/c.ts", "type": "module", "name": "c.ts",
            "path": "src/core/c.ts", "origin": "structural", "status": "active",
            "sti": 0.1, "confidence": 0.8,
        },
    ])
    monkeypatch.setattr(planner, "load_graph", lambda: graph)
    plan = planner.build_plan(budget_runs=5, budget_seconds=1200)
    targets = {item["target"] for item in plan["selected"]}
    assert targets == {"src", "src/core"}
    grouped = next(item for item in plan["selected"] if item["target"] == "src/core")
    assert grouped["member_count"] == 2
    assert set(grouped["member_node_ids"]) == {
        "module:src/core/b.ts", "module:src/core/c.ts"
    }
    assert all(not item["target"].endswith(".ts") for item in plan["selected"])



def test_constant_priority_signals_receive_zero_effective_weight():
    from aether.core.planner import _effective_score_weights

    candidates = [
        {"score_components": {"staleness": 0.2, "confidence_gap": 0.8, "sti": 0.1,
                              "centrality": 0.3, "cost_efficiency": 0.2, "novelty": 1.0}},
        {"score_components": {"staleness": 0.8, "confidence_gap": 0.8, "sti": 0.1,
                              "centrality": 0.3, "cost_efficiency": 0.9, "novelty": 0.4}},
    ]
    weights = _effective_score_weights(candidates)
    assert weights["confidence_gap"] == 0
    assert weights["sti"] == 0
    assert weights["centrality"] == 0
    assert weights["staleness"] > 0
    assert abs(sum(weights.values()) - 1.0) < 1e-6
