import pytest

from aether.core.retrodict import evaluate_bayesian_bisect


def test_bayesian_bisect_attributes_a_single_culprit_with_consistent_measurements():
    report = evaluate_bayesian_bisect(
        8,
        [
            {"commit_index": 1, "outcome": "good", "sensitivity": 0.999, "false_positive": 0.001},
            {"commit_index": 2, "outcome": "good", "sensitivity": 0.999, "false_positive": 0.001},
            {"commit_index": 3, "outcome": "bad", "sensitivity": 0.999, "false_positive": 0.001},
        ],
    )
    assert report["status"] == "attributed"
    assert report["top_hypotheses"][0]["hypothesis"] == "culprit_commit_3"
    assert report["best_posterior"] >= 0.95
    assert report["psi"] == 0
    assert report["interaction_or_noise"] is False
    assert report["runtime_blocking"] is False
    assert report["evolution_authority"] is False


def test_non_monotonic_measurements_raise_noise_flag_and_increase_h0():
    observations = [
        {"commit_index": 1, "outcome": "bad"},
        {"commit_index": 5, "outcome": "good"},
    ]
    without_boost = evaluate_bayesian_bisect(8, observations, h0_noise_boost=1.0)
    with_boost = evaluate_bayesian_bisect(8, observations, h0_noise_boost=2.0)
    assert with_boost["interaction_or_noise"] is True
    assert with_boost["no_regression_probability"] > without_boost["no_regression_probability"]
    same_point = evaluate_bayesian_bisect(8, [
        {"commit_index": 2, "outcome": "bad"},
        {"commit_index": 2, "outcome": "good"},
    ])
    assert same_point["interaction_or_noise"] is True


def test_eig_per_cost_selects_an_unmeasured_probe_and_respects_budget():
    report = evaluate_bayesian_bisect(
        8,
        [],
        costs=[8, 7, 6, 1, 1, 6, 7, 8],
        budget_remaining=1,
    )
    assert report["next_probe"] is not None
    assert report["next_probe"]["commit_index"] in range(8)
    assert report["next_probe"]["cost"] > 0
    assert report["next_probe"]["eig_per_cost"] >= 0
    exhausted = evaluate_bayesian_bisect(8, [], budget_remaining=0)
    assert exhausted["next_probe"] is None
    assert exhausted["status"] == "undetermined"


def test_prior_family_sensitivity_is_reported_as_total_variation_psi():
    report = evaluate_bayesian_bisect(
        4,
        [{"commit_index": 2, "outcome": "bad"}],
        change_size_weights=[10, 1, 1, 1],
        graph_depth_weights=[1, 1, 1, 10],
    )
    assert 0 <= report["psi"] <= 1
    assert report["psi"] > 0
    assert set(report["posterior_families"]) == {"uniform", "change_size", "graph_depth"}


def test_bayesian_bisect_rejects_invalid_inputs():
    with pytest.raises(ValueError, match="between 1 and 64"):
        evaluate_bayesian_bisect(65, [])
    with pytest.raises(ValueError, match="commit_index"):
        evaluate_bayesian_bisect(4, [{"commit_index": 4, "outcome": "bad"}])
    with pytest.raises(ValueError, match="outcome"):
        evaluate_bayesian_bisect(4, [{"commit_index": 1, "outcome": "maybe"}])
    with pytest.raises(ValueError, match="outcome"):
        evaluate_bayesian_bisect(4, [{"commit_index": 1, "outcome": []}])
    with pytest.raises(ValueError, match="false_positive"):
        evaluate_bayesian_bisect(4, [{"commit_index": 1, "outcome": "bad", "false_positive": 0.5}])
    with pytest.raises(ValueError, match="sensitivity"):
        evaluate_bayesian_bisect(4, [{"commit_index": 1, "outcome": "bad", "sensitivity": 0.5}])
    with pytest.raises(ValueError, match="cost"):
        evaluate_bayesian_bisect(4, [], costs=[1, 1, 0, 1])



def _git(repo, *args):
    import subprocess
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )


def test_git_history_report_is_bounded_chronological_and_does_not_claim_attribution(tmp_path):
    from aether.core.retrodict import build_git_history_report

    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.name", "Aether Test")
    _git(tmp_path, "config", "user.email", "aether-test@example.invalid")
    target = tmp_path / "src" / "analysis-sample.ts"
    target.parent.mkdir()
    target.write_text("const value = 1;\n", encoding="utf-8")
    _git(tmp_path, "add", "src/analysis-sample.ts")
    _git(tmp_path, "commit", "-m", "initial analysis")
    target.write_text("const value = 2;\nconst extra = 3;\n", encoding="utf-8")
    _git(tmp_path, "commit", "-am", "change analysis")

    report = build_git_history_report("src/analysis-sample.ts", repo_root=tmp_path, limit=8)

    assert report["status"] == "undetermined"
    assert report["commit_count"] == 2
    assert [item["subject"] for item in report["commits"]] == [
        "initial analysis", "change analysis"
    ]
    assert report["measurement_count"] == 0
    assert report["bayesian_bisect"]["status"] == "undetermined"
    assert report["runtime_blocking"] is False
    assert report["evolution_authority"] is False
    assert report["cost_basis"] == "log2_changed_lines_proxy_not_measured_runtime"


def test_git_history_report_rejects_path_traversal_and_unbounded_limits():
    from aether.core.retrodict import build_git_history_report

    with pytest.raises(ValueError, match="safe repository-relative"):
        build_git_history_report("../secrets.txt")
    with pytest.raises(ValueError, match="between 1 and 64"):
        build_git_history_report("src/file.ts", limit=65)
