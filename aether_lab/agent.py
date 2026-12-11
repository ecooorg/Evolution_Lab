"""Minimal propose -> validate -> measure -> critic -> retain-evidence evolution loop."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import statistics
import time
from pathlib import Path
from types import ModuleType
from typing import Callable

from aether_lab.target import unique_sorted as baseline_function

Proposal = Callable[[str, str], str]
FIXTURES = [[], [3, 1, 3, 2, 1], [0, -1, 5, 0], list(range(80, -1, -1))]


def _load_source(source: str) -> ModuleType:
    compile(source, "candidate.py", "exec")
    module = ModuleType("candidate")
    exec(compile(source, "candidate.py", "exec"), module.__dict__)
    function = getattr(module, "unique_sorted", None)
    if not callable(function):
        raise ValueError("candidate must define unique_sorted(values)")
    return module


def _measure(function: Callable[[list[int]], list[int]]) -> float:
    values = [((index * 7919) % 997) for index in range(3500)]
    samples = []
    for _ in range(3):
        started = time.perf_counter()
        function(values)
        samples.append(time.perf_counter() - started)
    return statistics.median(samples)


def run_cycle(proposer: Proposal, output_dir: Path, task: str = "Improve unique_sorted runtime without changing results.") -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    source_path = Path(__file__).with_name("target.py")
    baseline_source = source_path.read_text(encoding="utf-8")
    baseline = _load_source(baseline_source).unique_sorted
    candidate_source = proposer(baseline_source, task)
    candidate = _load_source(candidate_source).unique_sorted

    mismatches = []
    for fixture in FIXTURES:
        expected = baseline(fixture)
        actual = candidate(fixture)
        if actual != expected:
            mismatches.append({"input_size": len(fixture), "expected": expected, "actual": actual})

    baseline_seconds = _measure(baseline)
    candidate_seconds = _measure(candidate)
    faster = candidate_seconds < baseline_seconds * 0.95
    accepted = not mismatches and faster
    report = {
        "status": "accepted" if accepted else "rejected",
        "task": task,
        "baseline_sha256": hashlib.sha256(baseline_source.encode()).hexdigest(),
        "candidate_sha256": hashlib.sha256(candidate_source.encode()).hexdigest(),
        "correctness": "pass" if not mismatches else "fail",
        "critic": "pass" if not mismatches else "reject: output mismatch",
        "baseline_seconds_median": baseline_seconds,
        "candidate_seconds_median": candidate_seconds,
        "speedup": baseline_seconds / candidate_seconds if candidate_seconds else None,
        "performance_gate": "pass" if faster else "not improved by at least 5 percent",
        "mismatches": mismatches,
        "candidate_promoted": False,
        "promotion_policy": "candidates are evidence artifacts only; no repository files or branches are modified",
    }
    (output_dir / "candidate.py").write_text(candidate_source, encoding="utf-8")
    (output_dir / "evolution-report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report
