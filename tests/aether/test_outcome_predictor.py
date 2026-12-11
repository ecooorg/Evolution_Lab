"""B4/CG-07 fitness and B5/CG-08 shadow outcome predictor."""
import json

from aether.core import outcome_predictor as op
from aether.core.evolution_fitness import candidate_fitness


def _details(ops_status="rejected", ops_effect=0.0, wall_status="rejected", wall_effect=0.0, ok=True,
             correctness=True):
    return {"commit": "abc", "remote_checks": {"ok": ok}, "e4_shadow": {
        "status": wall_status, "metric_id": "M-04",
        "measurements": {"effect": wall_effect, "min_effect": 0.05, "noise_floor": 0.05,
                         "correctness_unchanged": correctness},
        "ops": {"status": ops_status, "measurements": {"effect": ops_effect, "min_effect": 0.05,
                                                        "correctness_unchanged": correctness}}}}


def test_fitness_orders_exact_evidence_above_partial_evidence_and_zeroes_changed_behaviour():
    none = candidate_fitness({})["score"]
    plain = candidate_fitness(_details())["score"]
    partial = candidate_fitness(_details(ops_effect=0.025, ops_status="rejected"))["score"]
    exact = candidate_fitness(_details(ops_status="e4_produced", ops_effect=0.3))["score"]
    both = candidate_fitness(_details("e4_produced", 0.3, "e4_produced", 0.2))["score"]
    assert none == 0.0 < plain < partial < exact < both == 1.0
    assert candidate_fitness(_details("e4_produced", 0.3, correctness=False))["score"] == 0.0
    assert candidate_fitness(_details(wall_effect=0.04))["components"]["wall"] == 0.0  # inside the noise floor
    assert candidate_fitness(_details(ok=False))["components"]["gate"] == 0.5


def test_attempt_features_are_compact_and_need_a_target():
    record = {"target": "src/a.ts", "result": {"details": _details("e4_produced", 0.3)}}
    features = op.attempt_features(record)
    assert features["target"] == "src/a.ts" and features["metric_id"] == "M-04" and features["ops"] == "e4_produced"
    assert features["fitness"] > 0.7 and len(json.dumps(features)) < 300
    assert op.attempt_features({"result": {}}) is None and op.attempt_features(None) is None


def _history():
    good = {"status": "test_validated", "features": {"target": "src/good.ts", "metric_id": "M-04",
                                                       "ops": "e4_produced", "fitness": 0.9}}
    bad = {"status": "rolled_back", "features": {"target": "src/bad.ts", "metric_id": "M-04", "ops": "rejected",
                                                  "fitness": 0.0}}
    return [good, good, bad, bad, bad, {"status": "rolled_back"}]


def test_predict_shrinks_toward_target_and_global_and_ranks_pairs_deterministically():
    history = _history()
    good, bad, new = (op.predict(history, target, "M-04") for target in ("src/good.ts", "src/bad.ts", "src/new.ts"))
    assert good["basis"] == "pair" and new["basis"] == "global"
    assert good["expected_fitness"] > new["expected_fitness"] > bad["expected_fitness"]
    assert good["p_ops_e4"] > new["p_ops_e4"] > bad["p_ops_e4"]
    pairs = {"M-04": ["src/new.ts", "src/bad.ts", "src/good.ts"]}
    ranking = op.rank_pairs(history, pairs)
    assert [row["target"] for row in ranking] == ["src/good.ts", "src/new.ts", "src/bad.ts"]
    assert ranking == op.rank_pairs(list(history), pairs)
    assert op.predict([], "x", "M-04")["basis"] == "global"


def test_shadow_report_never_decides_and_says_when_it_would_choose_differently():
    pairs = {"M-04": ["src/new.ts", "src/bad.ts", "src/good.ts"]}
    differ = op.shadow_report(_history(), pairs, "M-04", "src/bad.ts")
    same = op.shadow_report(_history(), pairs, "M-04", "src/good.ts")
    assert differ["would_change_choice"] is True and differ["top"]["target"] == "src/good.ts"
    assert same["would_change_choice"] is False and same["chosen_rank"] == 0
    assert differ["mode"] == "shadow" and differ["evolution_authority"] is False
    assert op.shadow_report([], {}, "M-04", "x")["chosen_rank"] is None


def test_load_history_includes_the_latest_record_once(tmp_path):
    record = {"attempt_count": 3, "workflow_run_id": "9", "status": "test_validated", "target": "src/a.ts",
              "attempt_history": [{"attempt_count": 2, "workflow_run_id": "8", "status": "rolled_back"}],
              "result": {"details": _details("e4_produced", 0.3)}}
    path = tmp_path / "state.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    history = op.load_history(path)
    assert [item["attempt_count"] for item in history] == [2, 3] and history[1]["features"]["ops"] == "e4_produced"
    record["attempt_history"].append({"attempt_count": 3, "workflow_run_id": "9", "status": "test_validated"})
    path.write_text(json.dumps(record), encoding="utf-8")
    assert len(op.load_history(path)) == 2
    assert op.load_history(tmp_path / "missing.json") == []


def test_experiment_hook_is_shadow_and_never_raises(monkeypatch):
    from aether.core import experiment

    assert experiment._shadow_outcome_forecast(None, "M-04", "src/a.ts") is None
    monkeypatch.setattr(op, "load_history", lambda: _history())
    report = experiment._shadow_outcome_forecast({"admitted_pairs": {"M-04": ["src/good.ts", "src/bad.ts"]}},
                                                 "M-04", "src/bad.ts")
    assert report["would_change_choice"] is True and report["evolution_authority"] is False

    def boom():
        raise OSError("x")

    monkeypatch.setattr(op, "load_history", boom)
    assert experiment._shadow_outcome_forecast({"pairs": {}}, "M-04", "x")["status"] == "unavailable"


def test_ev11_walk_forward_scores_only_attempts_with_features_and_demands_enough_of_them():
    assert op.walk_forward([]) == {"scored": 0, "better_than_base": False}
    rows = []
    for index in range(30):  # a target that always validates with high fitness, one that never does
        good = index % 2 == 0
        rows.append({"status": "test_validated" if good else "rolled_back",
                     "features": {"target": "src/g.ts" if good else "src/b.ts", "metric_id": "M-04",
                                  "ops": "rejected", "fitness": 0.9 if good else 0.0}})
    result = op.walk_forward(rows)
    assert result["scored"] == 29 and result["brier_model"] < result["brier_base"]
    assert result["fitness_mae_model"] < result["fitness_mae_base"] and result["better_than_base"] is True
    assert op.walk_forward(rows[:10])["better_than_base"] is False  # too few scored attempts
    assert "calibration" in op.shadow_report(rows, {"M-04": ["src/g.ts"]}, "M-04", "src/g.ts")
