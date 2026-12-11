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


def _prefilter_env(monkeypatch, settings, pairs, chosen_admitted=True, generated=None):
    import json
    import aether.core.experiment as experiment
    import aether.core.admission_forecast as forecast

    registry = {
        "M-03": {"direction": "lower", "kind": "perf", "noise_threshold": 0.05},
        "M-08": {"direction": "higher", "kind": "correctness", "noise_threshold": 0.10},
    }
    payload = {
        "target_component": "src/analysis-good.ts", "intervention": "remove repeated work",
        "expected_effect": "lower latency", "metric_id": "M-03", "risk_factors": ["ordering"],
        "min_effect": 0.05, "stop_rule": "Stop on any correctness regression or safety-gate failure.",
    }
    prompts, pipeline = [], []
    monkeypatch.setattr(experiment, "load_settings", lambda: settings)
    monkeypatch.setattr(experiment, "eligible_evolution_targets",
                        lambda _settings: ["src/analysis-bad.ts", "src/analysis-good.ts"])
    monkeypatch.setattr(experiment, "has_api_key", lambda: True)
    monkeypatch.setattr(experiment, "load_metric_registry", lambda: registry)
    monkeypatch.setattr(experiment, "load_core_memory", lambda: {})
    monkeypatch.setattr(experiment, "recent_reflections", lambda limit: [])
    monkeypatch.setattr(experiment, "reset_pulse_budget", lambda: None)

    def fake_generate(prompt, **kwargs):
        prompts.append((prompt, kwargs["response_schema"]["properties"]["metric_id"]["enum"]))
        return json.dumps(generated or payload)

    monkeypatch.setattr(experiment, "generate", fake_generate)
    monkeypatch.setattr(experiment, "mental_simulation", lambda *args: {"approved": True})
    monkeypatch.setattr(experiment, "critic_v2", lambda *args: {"approved": True, "evidence_refs": ["ev-a"]})
    monkeypatch.setattr(forecast, "forecast_admitted_pairs",
                        lambda targets, metrics: {"pairs": pairs, "admitted_counts": {}, "pair_count": 0,
                                                  "target_count": len(targets), "evolution_authority": False})
    monkeypatch.setattr(experiment, "_shadow_admission_forecast",
                        lambda *args: {"mode": "shadow", "chosen": {"admitted": chosen_admitted}})
    from types import SimpleNamespace
    monkeypatch.setattr(experiment.subprocess, "run", lambda *_a, **_k: SimpleNamespace(stdout="a" * 40))
    import aether.core.trace_preregistration as prereg
    monkeypatch.setattr(prereg, "register_prediction", lambda **kwargs: {"prediction_id": "pred"})
    import aether.core.evolution as evolution
    monkeypatch.setattr(evolution, "run_evolution",
                        lambda *args, **kwargs: pipeline.append(args) or {"status": "pipeline", "details": {}})
    return experiment, prompts, pipeline


TEST_LANE = {"security": {"evolution_enabled": False, "test_evolution_enabled": True,
                          "allowed_evolution_paths": ["src/**/analysis-*.ts"]},
             "grounding": {"critic_mode": "shadow", "admission_prefilter": "test_lane"}}


def test_test_lane_prefilter_offers_only_admitted_pairs(monkeypatch):
    experiment, prompts, pipeline = _prefilter_env(monkeypatch, TEST_LANE, {"M-03": ["src/analysis-good.ts"]})
    result = experiment.propose_hypothesis("reduce latency", reset_budget=False)
    assert result["status"] == "pipeline" and len(pipeline) == 1
    prompt, enum = prompts[0]
    assert enum == ["M-03"]
    assert '["src/analysis-good.ts"]' in prompt and "src/analysis-bad.ts" not in prompt
    assert "is measured as" not in prompt  # EV-04 context only when the pairs are E4-relevant
    assert result["details"]["admission_forecast"]["mode"] == "test_lane_prefilter"


def test_test_lane_prefilter_skips_model_when_nothing_is_admitted(monkeypatch):
    experiment, prompts, pipeline = _prefilter_env(monkeypatch, TEST_LANE, {})
    result = experiment.propose_hypothesis("reduce latency", reset_budget=False)
    assert result["status"] == "proposal_only" and result["reason"] == "no_forecast_admitted_target"
    assert prompts == [] and pipeline == []


def test_test_lane_prefilter_stops_before_sandbox_for_rejected_chosen_pair(monkeypatch):
    experiment, prompts, pipeline = _prefilter_env(
        monkeypatch, TEST_LANE, {"M-03": ["src/analysis-good.ts"]}, chosen_admitted=False)
    result = experiment.propose_hypothesis("reduce latency", reset_budget=False)
    assert result["status"] == "proposal_only" and result["reason"] == "forecast_rejected_chosen_pair"
    assert len(prompts) == 1 and pipeline == []


def test_prefilter_is_shadow_when_setting_missing_or_production(monkeypatch):
    import copy
    import aether.core.experiment as experiment

    missing = copy.deepcopy(TEST_LANE)
    del missing["grounding"]["admission_prefilter"]
    production = copy.deepcopy(TEST_LANE)
    production["security"]["evolution_enabled"] = True
    unknown = copy.deepcopy(TEST_LANE)
    unknown["grounding"]["admission_prefilter"] = "active"
    for settings in (missing, production, unknown):
        assert experiment._test_lane_prefilter(settings, ["src/a.ts"], ["M-03"]) is None
    assert experiment.admission_prefilter_mode(missing) == "shadow"
    assert experiment.admission_prefilter_mode(unknown) == "shadow"


def test_e4_relevant_pairs_keep_measurable_metric_and_matching_target():
    import aether.core.experiment as experiment

    pairs = {"M-01": ["src/analysis-binary.ts"], "M-04": ["src/analysis-binary.ts", "src/benchmark-engine.ts"],
             "M-06": ["src/providers-detect-tools.ts"], "M-03": ["src/benchmark-engine.ts"]}
    assert experiment.e4_relevant_pairs(pairs) == {"M-03": ["src/benchmark-engine.ts"],
                                                   "M-04": ["src/analysis-binary.ts"]}
    assert experiment.e4_relevant_pairs({"M-01": ["src/analysis-binary.ts"]}) == {}
    assert experiment.e4_relevant_pairs(None) == {}


def test_prefilter_offers_e4_relevant_pairs_when_any_exist(monkeypatch):
    import aether.core.admission_forecast as forecast
    import aether.core.experiment as experiment

    admitted = {"M-01": ["src/analysis-binary.ts"], "M-04": ["src/analysis-binary.ts"]}
    monkeypatch.setattr(forecast, "forecast_admitted_pairs", lambda targets, metrics: {"pairs": dict(admitted)})
    report = experiment._test_lane_prefilter(TEST_LANE, ["src/analysis-binary.ts"], ["M-01", "M-04"])
    assert report["pairs"] == {"M-04": ["src/analysis-binary.ts"]} and report["e4_relevant_only"] is True
    assert report["admitted_pairs"] == admitted
    monkeypatch.setattr(forecast, "forecast_admitted_pairs",
                        lambda targets, metrics: {"pairs": {"M-01": ["src/analysis-binary.ts"]}})
    fallback = experiment._test_lane_prefilter(TEST_LANE, ["src/analysis-binary.ts"], ["M-01"])
    assert fallback["pairs"] == {"M-01": ["src/analysis-binary.ts"]} and fallback["e4_relevant_only"] is False


def test_e4_scope_matches_the_metrics_the_sandbox_can_measure():
    import aether.core.experiment as experiment
    from aether.core.e4_sandbox import METRIC_NAMES

    assert set(experiment.E4_METRIC_SCOPE) == set(METRIC_NAMES)


def test_e4_relevant_prefilter_adds_measurement_context_to_the_planner_prompt(monkeypatch):
    import aether.core.experiment as experiment

    experiment_module, prompts, pipeline = _prefilter_env(monkeypatch, TEST_LANE, {"M-03": ["src/analysis-good.ts"]})
    monkeypatch.setattr(experiment, "_test_lane_prefilter", lambda *args: {
        "pairs": {"M-03": ["src/analysis-good.ts"]}, "e4_relevant_only": True})
    experiment_module.propose_hypothesis("reduce latency", reset_budget=False)
    assert "M-03 is measured as the wall time of one `reverse benchmark" in prompts[0][0]


def test_ev07_prefilter_prefers_pairs_with_an_exact_operation_count():
    import aether.core.experiment as experiment

    pairs = {"M-03": ["src/benchmark-engine.ts"], "M-04": ["src/analysis-binary.ts"], "M-01": ["src/x.ts"]}
    assert experiment.exact_ops_pairs(experiment.e4_relevant_pairs(pairs)) == {"M-04": ["src/analysis-binary.ts"]}
    only_wall = {"M-03": ["src/benchmark-engine.ts"]}
    assert experiment.exact_ops_pairs(only_wall) == only_wall and experiment.exact_ops_pairs(None) == {}


def test_test_lane_skips_model_when_attribution_shows_no_exact_ops_headroom(monkeypatch):
    experiment, prompts, pipeline = _prefilter_env(monkeypatch, TEST_LANE, {"M-04": ["src/analysis-binary.ts"]})
    monkeypatch.setattr(experiment, "_attribute_baseline", lambda: {"status": "completed", "metrics": {
        "M-04": {"src/core-util.ts": 3808, "src/analysis-binary.ts": 5}}})
    result = experiment.propose_hypothesis("reduce latency", reset_budget=False)
    assert result["status"] == "proposal_only" and result["reason"] == "no_exact_ops_headroom"
    assert prompts == [] and pipeline == []
    assert result["admission_prefilter"]["exact_ops_dropped"] is True
