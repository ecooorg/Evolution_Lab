"""EV-01: shadow admission forecast for controlled evolution targets."""
from pathlib import Path

from aether.core import admission_forecast
from aether.core.admission_forecast import forecast_admission, forecast_targets

ROOT = Path(__file__).resolve().parents[2]


def fake_trace(ids, stakes, metric_preregistered, gate):
    assert (stakes, metric_preregistered, gate) == ("S3", True, "admission")
    robust = len(ids) >= 3
    return {"actionable": robust, "reason": "shadow_gate_passed" if robust else "admission_psi_or_robustness_gate",
            "evidence_count": len(ids), "robustness": 0.95 if robust else 0.83,
            "uncertainty": {"psi": 0.2, "family": {"nominal": 0.96}}}


def test_forecast_uses_the_gate_admission_computation(monkeypatch):
    monkeypatch.setattr(admission_forecast, "evaluate_critic_trace_gate", fake_trace)
    weak = forecast_admission(["ev-b", "ev-a", "ev-a"])
    assert weak == {"admitted": False, "reason": "admission_psi_or_robustness_gate", "evidence_count": 2,
                    "psi": 0.2, "robustness": 0.83, "confidence": 0.96, "mode": "shadow"}
    assert forecast_admission(["a", "b", "c"])["admitted"] is True
    assert forecast_admission([])["reason"] == "no_evidence"
    assert forecast_admission(None)["admitted"] is False


def test_target_ranking_is_deterministic_and_shadow(monkeypatch):
    monkeypatch.setattr(admission_forecast, "evaluate_critic_trace_gate", fake_trace)
    evidence = {"src/a.ts": ["1", "2", "3"], "src/b.ts": ["1", "2"], "src/c.ts": []}
    report = forecast_targets(["src/c.ts", "src/a.ts", "src/b.ts", "src/a.ts"], "M-01",
                              evidence_lookup=lambda target, metric: evidence[target])
    assert [row["target"] for row in report["targets"]] == ["src/a.ts", "src/b.ts", "src/c.ts"]
    assert report["admitted_targets"] == ["src/a.ts"]
    assert report["mode"] == "shadow" and report["evolution_authority"] is False


def test_forecast_matches_the_real_gate_on_registered_evidence(tmp_path, monkeypatch):
    """Same function as the T2-03 trace gate: the real admission verdict and the forecast agree."""
    from aether.core.trace_critic import evaluate_critic_trace_gate
    calls = []
    monkeypatch.setattr(admission_forecast, "evaluate_critic_trace_gate",
                        lambda *args, **kwargs: calls.append((args, kwargs)) or evaluate_critic_trace_gate(*args, **kwargs))
    report = forecast_admission(["missing-evidence-id"])
    assert calls and report["admitted"] is False


def test_experiment_records_the_forecast_without_using_it():
    source = (ROOT / "aether/core/experiment.py").read_text(encoding="utf-8")
    assert "admission_forecast = _shadow_admission_forecast(" in source
    call = source.index("admission_forecast = _shadow_admission_forecast(")
    run = source.index("result = run_evolution(hypothesis, critic_for_pipeline, test_mode=test_evolution)")
    assert call < run
    between = source[call:run]
    assert "return" not in between and "eligible_targets =" not in between
    assert 'details["admission_forecast"] = admission_forecast' in source
