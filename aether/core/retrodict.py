"""Shadow-only Bayesian commit attribution for TRACE T4-03.

The module evaluates already-recorded measurements and recommends a next
read-only probe. It never executes builds, runs Git commands, applies patches,
or grants source-evolution authority.
"""
from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path
from typing import Any

_MAX_COMMITS = 64
_MAX_OBSERVATIONS = 512
_EPSILON = 1e-300


def _finite_number(value: Any, name: str, lower: float, upper: float, *, lower_open: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or (number <= lower if lower_open else number < lower) or number > upper:
        raise ValueError(f"{name} is outside its allowed range")
    return number


def _normalize(log_weights: list[float]) -> list[float]:
    peak = max(log_weights)
    weights = [math.exp(value - peak) for value in log_weights]
    total = math.fsum(weights)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("posterior normalization failed")
    return [value / total for value in weights]


def _entropy(probabilities: list[float]) -> float:
    return -math.fsum(p * math.log2(p) for p in probabilities if p > 0)


def _likelihoods(commit_count: int, observations: list[dict[str, Any]]) -> tuple[list[float], bool, set[int]]:
    log_likelihoods = [0.0] * (commit_count + 1)
    normalized = []
    measured = set()
    for item in observations:
        if not isinstance(item, dict):
            raise ValueError("each observation must be an object")
        index = item.get("commit_index")
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < commit_count:
            raise ValueError("observation commit_index is invalid")
        outcome = item.get("outcome")
        if not isinstance(outcome, str) or outcome not in {"bad", "good"}:
            raise ValueError("observation outcome must be bad or good")
        sensitivity = _finite_number(item.get("sensitivity", 0.95), "sensitivity", 0.5, 1.0, lower_open=True)
        false_positive = _finite_number(item.get("false_positive", 0.05), "false_positive", 0.0, 0.5, lower_open=False)
        if false_positive >= 0.5 or sensitivity <= false_positive:
            raise ValueError("sensitivity must exceed false_positive and false_positive must be below 0.5")
        bad = outcome == "bad"
        measured.add(index)
        normalized.append((index, bad))
        for hypothesis in range(commit_count + 1):
            is_culprit = hypothesis < commit_count and hypothesis <= index
            p_bad = sensitivity if is_culprit else false_positive
            probability = p_bad if bad else 1.0 - p_bad
            log_likelihoods[hypothesis] += math.log(max(probability, _EPSILON))
    grouped: dict[int, set[bool]] = {}
    for index, bad in normalized:
        grouped.setdefault(index, set()).add(bad)
    seen_bad = False
    non_monotonic = any(len(outcomes) > 1 for outcomes in grouped.values())
    for index in sorted(grouped):
        bad_outcomes = grouped[index]
        if True in bad_outcomes:
            seen_bad = True
        if False in bad_outcomes and seen_bad:
            non_monotonic = True
            break
    return log_likelihoods, non_monotonic, measured


def _weights(values: list[float] | None, count: int, name: str) -> list[float]:
    if values is None:
        return [1.0] * count
    if not isinstance(values, list) or len(values) != count:
        raise ValueError(f"{name} must contain one weight per commit")
    checked = [_finite_number(value, name, 0.0, 1e12) for value in values]
    if not any(value > 0 for value in checked):
        raise ValueError(f"{name} must contain at least one positive weight")
    return checked


def _expected_information_gain(
    posterior: list[float],
    commit_count: int,
    index: int,
    sensitivity: float,
    false_positive: float,
) -> float:
    p_bad_by_hypothesis = [
        sensitivity if hypothesis < commit_count and hypothesis <= index else false_positive
        for hypothesis in range(commit_count + 1)
    ]
    p_bad = math.fsum(p * likelihood for p, likelihood in zip(posterior, p_bad_by_hypothesis))
    p_good = 1.0 - p_bad
    bad_posterior = _normalize([
        math.log(max(p, _EPSILON)) + math.log(max(likelihood, _EPSILON))
        for p, likelihood in zip(posterior, p_bad_by_hypothesis)
    ])
    good_posterior = _normalize([
        math.log(max(p, _EPSILON)) + math.log(max(1.0 - likelihood, _EPSILON))
        for p, likelihood in zip(posterior, p_bad_by_hypothesis)
    ])
    before = _entropy(posterior)
    after = p_bad * _entropy(bad_posterior) + p_good * _entropy(good_posterior)
    return max(0.0, before - after)


def evaluate_bayesian_bisect(
    commit_count: int,
    observations: list[dict[str, Any]],
    *,
    change_size_weights: list[float] | None = None,
    graph_depth_weights: list[float] | None = None,
    costs: list[float] | None = None,
    sensitivity: float = 0.95,
    false_positive: float = 0.05,
    psi_limit: float = 0.30,
    posterior_threshold: float = 0.95,
    budget_remaining: int = 1,
    top_k: int = 5,
    h0_noise_boost: float = 2.0,
) -> dict[str, Any]:
    """Evaluate culprit hypotheses plus h0 and select a next EIG/cost probe."""
    if isinstance(commit_count, bool) or not isinstance(commit_count, int) or not 1 <= commit_count <= _MAX_COMMITS:
        raise ValueError("commit_count must be between 1 and 64")
    if not isinstance(observations, list) or len(observations) > _MAX_OBSERVATIONS:
        raise ValueError("observations must be a bounded list")
    if isinstance(budget_remaining, bool) or not isinstance(budget_remaining, int) or budget_remaining < 0:
        raise ValueError("budget_remaining must be a non-negative integer")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10")
    sensitivity = _finite_number(sensitivity, "sensitivity", 0.5, 1.0, lower_open=True)
    false_positive = _finite_number(false_positive, "false_positive", 0.0, 0.5)
    if false_positive >= 0.5 or sensitivity <= false_positive:
        raise ValueError("sensitivity must exceed false_positive and false_positive must be below 0.5")
    psi_limit = _finite_number(psi_limit, "psi_limit", 0.0, 1.0)
    posterior_threshold = _finite_number(posterior_threshold, "posterior_threshold", 0.5, 1.0)
    h0_noise_boost = _finite_number(h0_noise_boost, "h0_noise_boost", 1.0, 10.0)
    sizes = _weights(change_size_weights, commit_count, "change_size_weights")
    depths = _weights(graph_depth_weights, commit_count, "graph_depth_weights")
    if costs is None:
        costs = [1.0] * commit_count
    if not isinstance(costs, list) or len(costs) != commit_count:
        raise ValueError("costs must contain one positive cost per commit")
    costs = [_finite_number(value, "cost", 0.0, 1e9, lower_open=True) for value in costs]

    log_likelihoods, non_monotonic, measured = _likelihoods(commit_count, observations)
    if non_monotonic:
        log_likelihoods[-1] += math.log(h0_noise_boost)

    priors = {
        "uniform": [1.0] * commit_count + [1.0],
        "change_size": sizes + [1.0],
        "graph_depth": depths + [1.0],
    }
    posteriors = {}
    for name, weights in priors.items():
        prior_total = math.fsum(weights)
        prior_logs = [math.log(max(weight / prior_total, _EPSILON)) for weight in weights]
        posteriors[name] = _normalize([
            prior_logs[index] + log_likelihoods[index]
            for index in range(commit_count + 1)
        ])

    family_values = list(posteriors.values())
    psi = max(
        (0.5 * math.fsum(abs(a - b) for a, b in zip(left, right))
         for i, left in enumerate(family_values) for right in family_values[i + 1:]),
        default=0.0,
    )
    uniform_posterior = posteriors["uniform"]
    best_index = max(range(commit_count + 1), key=uniform_posterior.__getitem__)
    best_probability = uniform_posterior[best_index]
    top = sorted(
        range(commit_count + 1),
        key=lambda index: (-uniform_posterior[index], index),
    )[:top_k]
    hypotheses = [
        {
            "hypothesis": "h0_no_regression" if index == commit_count else f"culprit_commit_{index}",
            "commit_index": None if index == commit_count else index,
            "posterior": uniform_posterior[index],
        }
        for index in top
    ]
    if best_index < commit_count and best_probability >= posterior_threshold and psi <= psi_limit:
        status = "attributed"
    else:
        status = "undetermined"

    next_probe = None
    if budget_remaining > 0:
        candidates = []
        for index in range(commit_count):
            if index in measured:
                continue
            gain = _expected_information_gain(
                uniform_posterior, commit_count, index, sensitivity, false_positive
            )
            candidates.append({
                "commit_index": index,
                "expected_information_gain_bits": gain,
                "cost": costs[index],
                "eig_per_cost": gain / costs[index],
            })
        if candidates:
            next_probe = max(
                candidates,
                key=lambda item: (item["eig_per_cost"], -item["commit_index"]),
            )

    return {
        "status": status,
        "posterior_families": posteriors,
        "psi": psi,
        "psi_limit": psi_limit,
        "best_posterior": best_probability,
        "top_hypotheses": hypotheses,
        "no_regression_probability": uniform_posterior[-1],
        "interaction_or_noise": non_monotonic,
        "next_probe": next_probe,
        "budget_remaining": budget_remaining,
        "mode": "shadow",
        "runtime_blocking": False,
        "evolution_authority": False,
    }



def build_git_history_report(target_path: str, repo_root=None, limit: int = 32) -> dict[str, Any]:
    """Build a bounded, read-only Git-history candidate list for TRACE /why.

    Commit-size weights are ranking proxies only. Without recorded good/bad
    measurements the posterior remains undetermined; no benchmark is run.
    """
    if not isinstance(target_path, str) or not target_path or len(target_path) > 1024:
        raise ValueError("target_path must be a non-empty relative path")
    parts = target_path.split("/")
    if (target_path.startswith("/") or "\\" in target_path
            or any(part in {"", ".", ".."} for part in parts)):
        raise ValueError("target_path must be a safe repository-relative path")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 64:
        raise ValueError("limit must be between 1 and 64")

    root = Path(repo_root or Path(__file__).resolve().parents[2])
    pathspec = ":(literal)" + target_path
    try:
        history = subprocess.run(
            ["git", "log", "-n", str(limit), "--format=%H%x09%ct%x09%s", "--", pathspec],
            cwd=root, capture_output=True, text=True, timeout=15, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "unavailable", "reason": "git_history_unavailable",
                "target_path": target_path, "mode": "shadow"}
    if history.returncode != 0:
        return {"status": "unavailable", "reason": "git_history_unavailable",
                "target_path": target_path, "mode": "shadow"}

    commits = []
    for line in history.stdout.splitlines():
        fields = line.split("\t", 2)
        if len(fields) != 3 or re.fullmatch(r"[0-9a-f]{40}", fields[0]) is None:
            continue
        sha, timestamp, subject = fields
        try:
            committed_at = int(timestamp)
            stats = subprocess.run(
                ["git", "diff-tree", "--root", "--no-commit-id", "--numstat",
                 "-r", sha, "--", pathspec],
                cwd=root, capture_output=True, text=True, timeout=10, check=False,
            )
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return {"status": "unavailable", "reason": "git_diff_stats_unavailable",
                    "target_path": target_path, "mode": "shadow"}
        if stats.returncode != 0:
            return {"status": "unavailable", "reason": "git_diff_stats_unavailable",
                    "target_path": target_path, "mode": "shadow"}
        changed_lines = 0
        for stat_line in stats.stdout.splitlines():
            columns = stat_line.split("\t", 2)
            if len(columns) == 3:
                changed_lines += sum(int(value) for value in columns[:2] if value.isdigit())
        commits.append({
            "sha": sha, "committed_at_unix": committed_at,
            "subject": subject[:200], "changed_lines": changed_lines,
        })

    commits.reverse()  # git log is newest-first; evaluator indices are chronological.
    if not commits:
        return {"status": "unavailable", "reason": "no_matching_git_history",
                "target_path": target_path, "mode": "shadow"}

    weights = [max(1, item["changed_lines"]) for item in commits]
    costs = [max(1.0, math.log2(item["changed_lines"] + 1)) for item in commits]
    evaluation = evaluate_bayesian_bisect(
        len(commits), [], change_size_weights=weights, costs=costs, budget_remaining=1,
    )
    return {
        "status": "undetermined", "target_path": target_path, "mode": "shadow",
        "commit_count": len(commits), "commits": commits, "bayesian_bisect": evaluation,
        "measurement_count": 0,
        "cost_basis": "log2_changed_lines_proxy_not_measured_runtime",
        "runtime_blocking": False, "evolution_authority": False,
        "limitations": [
            "No registered good/bad benchmark observations: culprit attribution is undetermined.",
            "Change-size weights and probe costs are ranking proxies, not measured execution costs.",
            "Git history is inventoried read-only; no benchmarks or patches are executed.",
        ],
    }
