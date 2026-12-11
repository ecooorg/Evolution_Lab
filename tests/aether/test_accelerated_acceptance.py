from repo_role import production_workflow_only
from pathlib import Path

from aether.bridge.accelerated_acceptance import _same_code_analysis, _same_code_arms
from aether.core.metrics import analyze_metric, load_metric_registry


def test_same_code_control_uses_configured_trailing_window():
    values = [114.0] + [64.0] * 30
    baseline, candidate = _same_code_arms(values, control_min_runs=14)
    assert baseline == [64.0] * 14
    assert candidate == [64.0] * 14


def test_same_code_control_requires_two_real_configured_arms():
    assert _same_code_arms([64.0] * 27, control_min_runs=14) is None
    assert _same_code_arms([64.0] * 28, control_min_runs=14) == ([64.0] * 14, [64.0] * 14)

def test_control_min_runs_does_not_lower_live_candidate_requirement():
    metric = {
        "id": "M-04",
        "kind": "perf",
        "direction": "lower",
        "noise_threshold": 0.10,
        "max_cv": 0.10,
        "min_runs": 21,
        "control_min_runs": 10,
    }
    assert _same_code_analysis(metric, [100.0] * 10, [100.0] * 10)["status"] == "stable"
    assert analyze_metric(metric, [100.0] * 10, [100.0] * 10)["status"] == "insufficient_data"



def test_g4_same_code_control_refuses_noisy_m04_and_m06_without_threshold_relaxation():
    registry = load_metric_registry()
    for metric_id in ("M-04", "M-06"):
        metric = registry[metric_id]
        assert metric["max_cv"] == 0.10
        assert metric["min_runs"] == 21
        assert metric["control_min_runs"] == 10
        noisy_arm = [114.0] * 9 + [300.0]
        quiet_arm = [114.0] * 10
        report = _same_code_analysis(metric, noisy_arm, quiet_arm)
        assert report["status"] == "noisy"
        assert report["noisy"] is True


@production_workflow_only
def test_g4_acceptance_uses_a_pinned_runner_image_without_relaxing_thresholds():
    root = Path(__file__).resolve().parents[2]
    workflow = (root / ".github/workflows/aether_accelerated_acceptance.yml").read_text(encoding="utf-8")
    assert "runs-on: ubuntu-24.04" in workflow
    registry = load_metric_registry()
    assert all(registry[key]["max_cv"] == 0.10 for key in ("M-04", "M-05", "M-06"))
