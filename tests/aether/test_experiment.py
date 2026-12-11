from aether.core.experiment import propose_hypothesis
from aether.storage.schemas import ConsciousHypothesis


def test_experiment_requires_a_goal():
    assert propose_hypothesis("")["status"]=="missing_goal"


def test_experiment_dry_run_does_not_call_model():
    assert propose_hypothesis("reduce memory overhead",dry_run=True)["status"]=="dry_run"


def test_active_experiment_preregisters_before_entering_candidate_pipeline(monkeypatch):
    import json
    import aether.core.experiment as experiment
    from aether.core.trace_preregistration import candidate_intent_hash

    events = []
    settings = {
        "security": {
            "evolution_enabled": True,
            "allowed_evolution_paths": ["src/**/analysis-*.ts"],
        },
        "grounding": {"critic_mode": "active"},
    }
    registry = {
        "M-03": {"direction": "lower", "kind": "perf", "noise_threshold": 0.05},
        "M-08": {"direction": "higher", "kind": "correctness", "noise_threshold": 0.10},
    }
    payload = {
        "target_component": "src/analysis-demo.ts",
        "intervention": "remove repeated work",
        "expected_effect": "lower latency",
        "metric_id": "M-03",
        "risk_factors": ["ordering"],
        "min_effect": 0.05,
        "stop_rule": "Stop on any correctness regression or safety-gate failure.",
    }
    hypothesis = ConsciousHypothesis.model_validate(payload)
    monkeypatch.setattr(experiment, "load_settings", lambda: settings)
    monkeypatch.setattr(experiment, "eligible_evolution_targets", lambda _settings: ["src/analysis-demo.ts"])
    monkeypatch.setattr(experiment, "has_api_key", lambda: True)
    monkeypatch.setattr(experiment, "load_metric_registry", lambda: registry)
    monkeypatch.setattr(experiment, "load_core_memory", lambda: {})
    monkeypatch.setattr(experiment, "recent_reflections", lambda limit: [])
    monkeypatch.setattr(experiment, "reset_pulse_budget", lambda: None)
    monkeypatch.setattr(experiment, "generate", lambda *args, **kwargs: json.dumps(payload))
    monkeypatch.setattr(experiment, "mental_simulation", lambda *args: {"approved": True})
    monkeypatch.setattr(
        experiment, "critic_v2",
        lambda *args: {"approved": True, "evidence_refs": ["ev-a", "ev-b"]},
    )
    from types import SimpleNamespace
    monkeypatch.setattr(
        experiment.subprocess, "run",
        lambda *_args, **_kwargs: SimpleNamespace(stdout="a" * 40),
    )

    import aether.core.trace_preregistration as prereg
    def fake_register(**kwargs):
        events.append(("preregister", kwargs))
        assert kwargs["candidate_hash"] == candidate_intent_hash(hypothesis)
        assert kwargs["correctness_metric_ids"] == ["M-08"]
        return {"status": "preregistered", "prediction_id": "pred-test"}
    monkeypatch.setattr(prereg, "register_prediction", fake_register)

    def fake_evolution(candidate, critic, test_mode=False):
        events.append(("evolution", critic, test_mode))
        return {"status": "candidate_pipeline_called"}
    import aether.core.evolution as evolution
    monkeypatch.setattr(evolution, "run_evolution", fake_evolution)

    result = experiment.propose_hypothesis("reduce latency", reset_budget=False)
    assert result["status"] == "candidate_pipeline_called"
    assert [item[0] for item in events] == ["preregister", "evolution"]
    assert events[1][1]["trace_preregistration"] == {
        "prediction_id": "pred-test",
        "evidence_ids": ["ev-a", "ev-b"],
    }
    assert events[1][2] is False


def test_eligible_evolution_targets_are_existing_allowlisted_graph_nodes(tmp_path, monkeypatch):
    from aether.core import evolution, experiment, hypergraph

    good = tmp_path / "src" / "analysis-good.ts"
    absent_from_graph = tmp_path / "src" / "analysis-not-indexed.ts"
    good.parent.mkdir()
    good.write_text("export const good = true;\\n", encoding="utf-8")
    absent_from_graph.write_text("export const ignored = true;\\n", encoding="utf-8")
    monkeypatch.setattr(
        hypergraph, "load_graph",
        lambda: {"nodes": [{"id": "module:src/analysis-good.ts"}], "hyperedges": []},
    )
    monkeypatch.setattr(evolution, "path_decision", lambda path, _settings: (path.startswith("src/analysis-"), "allowlisted"))

    targets = experiment.eligible_evolution_targets(
        {"security": {"allowed_evolution_paths": ["src/**/analysis-*.ts"]}},
        repo_root=tmp_path,
    )
    assert targets == ["src/analysis-good.ts"]
