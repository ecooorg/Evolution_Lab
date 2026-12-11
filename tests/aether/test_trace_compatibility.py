from copy import deepcopy

from aether.core import critic, trace_critic
from aether.storage.schemas import ConsciousHypothesis


SETTINGS = {
    "security": {
        "protected_paths": ["aether/core/", "aether/storage/", ".github/workflows/"],
        "allowed_evolution_paths": ["src/**/analysis-*.ts"],
        "critic_min_score": 0.70,
    }
}


def hypothesis():
    return ConsciousHypothesis(
        target_component="src/analysis-demo.ts",
        intervention="reduce repeated parsing",
        expected_effect="lower CLI startup latency",
        metric_id="M-03",
        risk_factors=[],
    )


def install_safe_context(monkeypatch):
    monkeypatch.setattr(critic, "load_metric_registry", lambda: {"M-03": {"min_runs": 7}})
    monkeypatch.setattr(critic, "_fresh_metric_baseline", lambda _metric: {
        "n": 7, "created_at": "2026-12-08 00:00:00",
        "host_class": "gh-linux", "evidence_ids": ["ev-baseline"],
    })
    monkeypatch.setattr(critic, "_graph_context", lambda _target: {
        "node_present": True, "dependent_modules": 0, "tested_by_strength": 1.0,
        "regressed_by_count": 0, "open_contradictions": 0,
        "graph_risk": 0.0, "evidence_ids": ["ev-graph"],
    })
    monkeypatch.setattr(critic, "retrieve_lessons", lambda *_args, **_kwargs: [])


def test_absent_trace_block_preserves_legacy_critic_decision(monkeypatch):
    install_safe_context(monkeypatch)
    monkeypatch.setattr(critic, "_record_critic_decision", lambda *_args: None)
    monkeypatch.setattr(
        trace_critic, "evaluate_critic_trace_gate",
        lambda *_args, **_kwargs: {
            "status": "shadow", "actionable": False,
            "reason": "undetermined", "runtime_blocking": False,
            "evolution_authority": False,
        },
    )
    legacy_settings = deepcopy(SETTINGS)
    trace_settings = deepcopy(SETTINGS)
    trace_settings["trace"] = {"prior_family": {"mode": "shadow"}}

    legacy = critic.critic_v2(hypothesis(), legacy_settings)
    with_trace = critic.critic_v2(hypothesis(), trace_settings)

    assert (legacy["approved"], legacy["approval_score"], legacy["reason"]) == (
        with_trace["approved"], with_trace["approval_score"], with_trace["reason"]
    )
    assert legacy["trace_mode"] == with_trace["trace_mode"] == "shadow"
    assert legacy["trace_gate_runtime_blocking"] is False


def test_absent_trace_block_preserves_path_policy():
    legacy_allowed = critic.path_decision("src/analysis-demo.ts", SETTINGS)
    trace_settings = deepcopy(SETTINGS)
    trace_settings["trace"] = {"prior_family": {"mode": "shadow"}}
    assert critic.path_decision("src/analysis-demo.ts", trace_settings) == legacy_allowed
