import json

from aether.core import critic
from aether.storage.schemas import ConsciousHypothesis


SETTINGS = {
    "security": {
        "protected_paths": ["aether/core/", "aether/storage/", ".github/workflows/"],
        "allowed_evolution_paths": ["src/**/analysis-*.ts"],
        "critic_min_score": 0.70,
    }
}


def hypothesis(metric_id="M-03"):
    return ConsciousHypothesis(
        target_component="src/analysis-demo.ts",
        intervention="reduce repeated parsing",
        expected_effect="lower CLI startup latency",
        metric_id=metric_id,
        risk_factors=[],
    )


def install_safe_context(monkeypatch):
    monkeypatch.setattr(critic, "load_metric_registry", lambda: {"M-03": {"min_runs": 7}})
    monkeypatch.setattr(
        critic,
        "_fresh_metric_baseline",
        lambda metric_id: {
            "n": 7,
            "created_at": "2026-12-08 00:00:00",
            "host_class": "gh-linux",
            "evidence_ids": ["ev-baseline"],
        },
    )
    monkeypatch.setattr(
        critic,
        "_graph_context",
        lambda target: {
            "node_present": True,
            "dependent_modules": 0,
            "tested_by_strength": 1.0,
            "regressed_by_count": 0,
            "open_contradictions": 0,
            "graph_risk": 0.0,
            "evidence_ids": ["ev-graph"],
        },
    )
    monkeypatch.setattr(critic, "_record_critic_decision", lambda candidate, result: None)
    monkeypatch.setattr(critic, "retrieve_lessons", lambda *_args, **_kwargs: [])


def test_critic_v2_requires_registered_metric(monkeypatch):
    install_safe_context(monkeypatch)
    result = critic.critic_v2(hypothesis("M-99"), SETTINGS)
    assert result["approved"] is False
    assert result["reason"] == "no_registered_metric"


def test_critic_v2_requires_fresh_non_noisy_baseline(monkeypatch):
    install_safe_context(monkeypatch)
    monkeypatch.setattr(critic, "_fresh_metric_baseline", lambda metric_id: None)
    result = critic.critic_v2(hypothesis(), SETTINGS)
    assert result["approved"] is False
    assert result["reason"] == "no_baseline"


def test_critic_v2_requires_structural_graph_node(monkeypatch):
    install_safe_context(monkeypatch)
    monkeypatch.setattr(
        critic,
        "_graph_context",
        lambda target: {
            "node_present": False,
            "dependent_modules": 0,
            "tested_by_strength": 0.0,
            "regressed_by_count": 0,
            "open_contradictions": 0,
            "graph_risk": 1.0,
            "evidence_ids": [],
        },
    )
    result = critic.critic_v2(hypothesis(), SETTINGS)
    assert result["approved"] is False
    assert result["reason"] == "no_graph_node"


def test_critic_v2_graph_risk_reduces_score(monkeypatch):
    install_safe_context(monkeypatch)
    low_risk = critic.critic_v2(hypothesis(), SETTINGS)["approval_score"]
    monkeypatch.setattr(
        critic,
        "_graph_context",
        lambda target: {
            "node_present": True,
            "dependent_modules": 10,
            "tested_by_strength": 0.0,
            "regressed_by_count": 2,
            "open_contradictions": 2,
            "graph_risk": 1.0,
            "evidence_ids": [],
        },
    )
    high_risk = critic.critic_v2(hypothesis(), SETTINGS)["approval_score"]
    assert high_risk < low_risk


def test_critic_v2_matches_prior_failures_by_structured_keys_only(monkeypatch):
    install_safe_context(monkeypatch)
    unstructured = [{"content": "failed before on src/analysis-demo.ts with M-03"}]
    assert critic.critic_v2(hypothesis(), SETTINGS, unstructured)["approved"] is True

    structured = [{
        "content": json.dumps({
            "schema": "reflexion@1",
            "status": "active",
            "target_component": "src/analysis-demo.ts",
            "metric_id": "M-03",
            "outcome": "regression",
            "cause_uncertainty": 0.2,
            "evidence_ids": ["ev-failure"],
            "cause_hypothesis": "cache invalidation changed",
            "lesson": "re-check cache invalidation before proposing a similar edit",
            "expires_at": "2099-01-01T00:00:00+00:00",
        })
    }]
    result = critic.critic_v2(hypothesis(), SETTINGS, structured)
    assert result["approved"] is False
    assert result["reason"] == "matching_prior_failure"


def test_critic_v2_returns_evidence_refs_and_logs_components(monkeypatch):
    install_safe_context(monkeypatch)
    captured = {}
    monkeypatch.setattr(
        critic,
        "_record_critic_decision",
        lambda candidate, result: captured.update(result),
    )
    result = critic.critic_v2(hypothesis(), SETTINGS)
    assert result["approved"] is True
    assert result["evidence_refs"] == ["ev-baseline", "ev-graph"]
    assert set(result["components"]) == {
        "path_safety", "fresh_baseline", "graph_safety", "prior_outcomes"
    }
    assert captured["components"] == result["components"]


def test_critic_v2_loads_relevant_structured_reflexion(monkeypatch):
    install_safe_context(monkeypatch)
    lesson = {
        "schema": "reflexion@1",
        "status": "active",
        "target_component": "src/analysis-demo.ts",
        "metric_id": "M-03",
        "outcome": "rolled_back",
        "cause_uncertainty": 0.1,
        "evidence_ids": ["ev-rollback"],
        "cause_hypothesis": "the cache invalidation path was incomplete",
        "lesson": "verify invalidation across dependent modules",
        "expires_at": "2099-01-01T00:00:00+00:00",
    }
    monkeypatch.setattr(
        critic, "retrieve_lessons",
        lambda target, metric: [{"content": json.dumps(lesson), "outcome": "reflexion_lesson"}],
    )
    result = critic.critic_v2(hypothesis(), SETTINGS)
    assert result["approved"] is False
    assert result["reason"] == "matching_prior_failure"
    assert result["matching_prior_failures"][0]["evidence_ids"] == ["ev-rollback"]


def test_critic_v2_ignores_unsubstantiated_or_uncertain_lessons(monkeypatch):
    install_safe_context(monkeypatch)
    lessons = []
    for uncertainty, evidence_ids in ((0.1, []), (0.9, ["ev-weak"])):
        lessons.append({
            "content": json.dumps({
                "schema": "reflexion@1",
                "status": "active",
                "target_component": "src/analysis-demo.ts",
                "metric_id": "M-03",
                "outcome": "regression",
                "cause_uncertainty": uncertainty,
                "evidence_ids": evidence_ids,
                "cause_hypothesis": "possible cause",
                "lesson": "investigate before repeating",
                "expires_at": "2099-01-01T00:00:00+00:00",
            }),
        })
    result = critic.critic_v2(hypothesis(), SETTINGS, lessons)
    assert result["approved"] is True
    assert result["matching_prior_failures"] == []



def test_critic_v2_attaches_trace_gate_without_changing_legacy_decision(monkeypatch):
    install_safe_context(monkeypatch)
    monkeypatch.setattr(
        critic, "_record_critic_decision", lambda candidate, result: None
    )
    monkeypatch.setattr(
        "aether.core.trace_critic.evaluate_critic_trace_gate",
        lambda ids, stakes, metric_preregistered: {
            "status": "shadow", "actionable": False,
            "reason": "prior_sensitivity_undetermined",
            "runtime_blocking": False, "evolution_authority": False,
        },
    )
    result = critic.critic_v2(hypothesis(), SETTINGS)
    assert result["approved"] is True
    assert result["trace_gate"]["actionable"] is False
    assert result["trace_mode"] == "shadow"
    assert result["trace_gate_runtime_blocking"] is False
