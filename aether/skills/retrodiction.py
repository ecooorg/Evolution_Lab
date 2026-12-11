"""Bounded, deterministic TRACE toy histories for exact posterior calibration.

This module operates only on explicitly SIMULATED fixtures. It never reads or
writes Aether memory, evidence, repository state, or production measurements.
"""
from __future__ import annotations

import math
import random
from typing import Any

_MAX_COMMITS = 12
_EPSILON = 1e-15


def generate_toy_history(seed: int, commits: int) -> dict[str, Any]:
    """Generate a reproducible binary-effect history with noisy observations."""
    if isinstance(seed, bool) or not isinstance(seed, int) or not -(1 << 63) <= seed < (1 << 63):
        raise ValueError("seed must be a signed 64-bit integer")
    if isinstance(commits, bool) or not isinstance(commits, int) or not 1 <= commits <= _MAX_COMMITS:
        raise ValueError("commits must be between 1 and 12")
    rng = random.Random(seed)
    truth_mask = rng.getrandbits(commits)
    observations = []
    for _ in range(commits * 2):
        index = rng.randrange(commits)
        accuracy = 0.75 + rng.random() * 0.20
        truth = bool((truth_mask >> index) & 1)
        observed = truth if rng.random() <= accuracy else not truth
        observations.append({
            "commit_index": index,
            "observed_effect": observed,
            "accuracy": round(accuracy, 8),
        })
    return {
        "schema_version": 1,
        "origin": "SIMULATED",
        "seed": seed,
        "commits": commits,
        "truth_mask": truth_mask,
        "observations": observations,
    }


def evaluate_toy_history(history: dict[str, Any]) -> dict[str, Any]:
    """Enumerate all 2**n binary histories and return the exact posterior summary."""
    if not isinstance(history, dict) or history.get("origin") != "SIMULATED":
        raise ValueError("history must be an explicitly SIMULATED toy fixture")
    if history.get("schema_version") != 1:
        raise ValueError("unsupported toy-history schema_version")
    commits = history.get("commits")
    truth_mask = history.get("truth_mask")
    observations = history.get("observations")
    if isinstance(commits, bool) or not isinstance(commits, int) or not 1 <= commits <= _MAX_COMMITS:
        raise ValueError("commits must be between 1 and 12")
    state_count = 1 << commits
    if isinstance(truth_mask, bool) or not isinstance(truth_mask, int) or not 0 <= truth_mask < state_count:
        raise ValueError("truth_mask is outside the binary-history space")
    if not isinstance(observations, list) or not observations or len(observations) > commits * 8:
        raise ValueError("observations must be a non-empty bounded list")
    checked = []
    for item in observations:
        if not isinstance(item, dict):
            raise ValueError("observation must be an object")
        index = item.get("commit_index")
        observed = item.get("observed_effect")
        accuracy = item.get("accuracy")
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < commits:
            raise ValueError("observation commit_index is invalid")
        if not isinstance(observed, bool):
            raise ValueError("observed_effect must be boolean")
        if isinstance(accuracy, bool) or not isinstance(accuracy, (int, float)) or not math.isfinite(accuracy) or not 0.5 < accuracy <= 1:
            raise ValueError("accuracy must be finite and in (0.5, 1]")
        checked.append((index, observed, float(accuracy)))

    log_weights = []
    for state in range(state_count):
        log_weight = 0.0
        for index, observed, accuracy in checked:
            matches = bool((state >> index) & 1) == observed
            probability = accuracy if matches else 1.0 - accuracy
            log_weight += math.log(max(probability, _EPSILON))
        log_weights.append(log_weight)
    peak = max(log_weights)
    weights = [math.exp(value - peak) for value in log_weights]
    normalizer = math.fsum(weights)
    posterior = [weight / normalizer for weight in weights]
    entropy = -math.fsum(probability * math.log2(probability) for probability in posterior if probability > 0)
    map_state = max(range(state_count), key=log_weights.__getitem__)
    hamming_error = (map_state ^ truth_mask).bit_count()
    return {
        "origin": "SIMULATED",
        "candidate_histories": state_count,
        "map_state": map_state,
        "map_correct": map_state == truth_mask,
        "hamming_error": hamming_error,
        "posterior_true_state": posterior[truth_mask],
        "exact_posterior_entropy_bits": entropy,
        "di_proxy": max(0.0, min(1.0, 1.0 - entropy / commits)),
        "di_proxy_definition": "1 - exact_posterior_entropy_bits / commits; normalized information-gain proxy, not calibrated",
        "normalization_error": abs(math.fsum(posterior) - 1.0),
    }


def run_toy_history(seed: int, commits: int) -> dict[str, Any]:
    """Generate and exactly evaluate one deterministic SIMULATED world."""
    history = generate_toy_history(seed, commits)
    return {"history": history, "evaluation": evaluate_toy_history(history)}
