"""Deterministic T0 runner-cost probe for seeded toy histories.

This is a test-only exact-enumeration microbenchmark, not the production
retrodiction engine. Its timing is a bounded lower-level workload estimate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import random
import statistics
import time
from pathlib import Path

_BASE_SEED = 20261209


def _make_history(seed: int, variables: int) -> tuple[int, list[tuple[int, bool, float]]]:
    rng = random.Random(seed)
    truth = rng.getrandbits(variables)
    observations: list[tuple[int, bool, float]] = []
    for _ in range(variables * 2):
        bit = rng.randrange(variables)
        accuracy = 0.75 + rng.random() * 0.20
        observed = bool((truth >> bit) & 1)
        if rng.random() > accuracy:
            observed = not observed
        observations.append((bit, observed, accuracy))
    return truth, observations


def _evaluate_history(seed: int, variables: int) -> tuple[float, bool, float]:
    truth, observations = _make_history(seed, variables)
    state_count = 1 << variables
    log_weights: list[float] = []
    for state in range(state_count):
        log_weight = 0.0
        for bit, observed, accuracy in observations:
            matches = bool((state >> bit) & 1) == observed
            probability = accuracy if matches else 1.0 - accuracy
            log_weight += math.log(probability)
        log_weights.append(log_weight)

    peak = max(log_weights)
    weights = [math.exp(value - peak) for value in log_weights]
    normalizer = math.fsum(weights)
    posterior_true = weights[truth] / normalizer
    map_state = max(range(state_count), key=log_weights.__getitem__)
    normalization_error = abs(math.fsum(weight / normalizer for weight in weights) - 1.0)
    return posterior_true, map_state == truth, normalization_error


def run_probe(trials: int, variables: int) -> dict[str, object]:
    if trials < 1:
        raise ValueError("trials must be positive")
    if variables < 1 or variables > 12:
        raise ValueError("variables must be between 1 and 12")

    for warmup in range(2):
        _evaluate_history(_BASE_SEED - warmup - 1, variables)

    durations_ms: list[float] = []
    digest = hashlib.sha256()
    correct = 0
    max_normalization_error = 0.0
    posterior_total = 0.0
    for index in range(trials):
        seed = _BASE_SEED + index
        started = time.perf_counter_ns()
        posterior_true, map_correct, normalization_error = _evaluate_history(seed, variables)
        durations_ms.append((time.perf_counter_ns() - started) / 1_000_000)
        correct += int(map_correct)
        posterior_total += posterior_true
        max_normalization_error = max(max_normalization_error, normalization_error)
        digest.update(
            f"{seed}:{variables}:{int(map_correct)}:{posterior_true:.12f}\n".encode("ascii")
        )

    ordered = sorted(durations_ms)
    p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    total_seconds = math.fsum(durations_ms) / 1000.0
    projected_seconds = total_seconds * (1000 / trials)
    reserved_seconds = projected_seconds * 1.25
    return {
        "benchmark": "trace-t0-exact-enumeration-microbenchmark",
        "scope": "synthetic test-only lower-level workload; not production retrodiction",
        "trials": trials,
        "variables_per_world": variables,
        "observations_per_history": variables * 2,
        "states_per_history": 1 << variables,
        "seed_start": _BASE_SEED,
        "seed_digest_sha256": digest.hexdigest(),
        "runner": {
            "os": os.environ.get("RUNNER_OS", platform.system()),
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "logical_cpus": os.cpu_count(),
        },
        "measurements": {
            "total_seconds": round(total_seconds, 6),
            "median_ms": round(statistics.median(ordered), 4),
            "p95_ms": round(ordered[p95_index], 4),
            "max_ms": round(max(ordered), 4),
            "map_correct_count": correct,
            "mean_posterior_true_state": round(posterior_total / trials, 8),
            "max_posterior_normalization_error": max_normalization_error,
        },
        "projection": {
            "trials": 1000,
            "linear_seconds": round(projected_seconds, 4),
            "seconds_with_25_percent_reserve": round(reserved_seconds, 4),
            "runner_minutes_with_25_percent_reserve": round(reserved_seconds / 60, 4),
            "assumption": "linear scaling from measured fixed-size histories; validate again in T4",
        },
        "limitations": [
            "Synthetic SIMULATED histories only; no real Aether evidence is read or written.",
            "The probe measures exact enumeration, not the future full retrodiction pipeline.",
            "The 1,000-trial projection is a planning estimate, not an observed Actions charge.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=200)
    parser.add_argument("--variables", type=int, default=12)
    parser.add_argument("--output", type=Path, default=Path("/tmp/trace-t0-runner-cost.json"))
    args = parser.parse_args()

    report = run_probe(args.trials, args.variables)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    measurements = report["measurements"]
    projection = report["projection"]
    summary = (
        "### TRACE T0-05 seeded-history runner-cost probe\n"
        f"- Workload: {args.trials} deterministic histories; {args.variables} binary variables; "
        f"{1 << args.variables} states/history.\n"
        f"- Runner: {report['runner']['os']} / {report['runner']['architecture']}; "
        f"Python {report['runner']['python']}; {report['runner']['logical_cpus']} logical CPUs.\n"
        f"- Observed: {measurements['total_seconds']} s total; median "
        f"{measurements['median_ms']} ms/history; p95 {measurements['p95_ms']} ms/history.\n"
        f"- 1,000-history projection: {projection['linear_seconds']} s; with 25% reserve "
        f"{projection['runner_minutes_with_25_percent_reserve']} runner minutes.\n"
        f"- Seed digest: `{report['seed_digest_sha256']}`.\n"
        "- Limitation: exact-enumeration microbenchmark only; not the production retrodiction pipeline.\n"
    )
    print(summary)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as stream:
            stream.write(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
