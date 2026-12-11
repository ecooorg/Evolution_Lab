"""Minimal propose -> validate -> measure -> critic -> retain-evidence evolution loop."""

from __future__ import annotations

import ast
import hashlib
import json
import statistics
import time
from pathlib import Path
from typing import Callable

Proposal = Callable[[str, str], str]
FIXTURES = [[], [3, 1, 3, 2, 1], [0, -1, 5, 0], list(range(80, -1, -1))]
_ALLOWED_NODES = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Expr,
    ast.Constant, ast.Name, ast.Load, ast.Store, ast.Call, ast.List, ast.Subscript,
    ast.Assign, ast.AnnAssign, ast.For, ast.If, ast.Compare, ast.NotIn, ast.Attribute,
)
_SAFE_GLOBALS = {"__builtins__": {"sorted": sorted, "set": set, "list": list, "int": int}}


def _load_source(source: str):
    tree = ast.parse(source, filename="candidate.py", mode="exec")
    body = [
        node for node in tree.body
        if not (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )
    ]
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef):
        raise ValueError("candidate must contain exactly one function")
    function = body[0]
    if function.name != "unique_sorted" or len(function.args.args) != 1:
        raise ValueError("candidate must define unique_sorted(values)")
    if any(not isinstance(node, _ALLOWED_NODES) for node in ast.walk(tree)):
        raise ValueError("candidate contains syntax outside the lab's safe subset")
    allowed_names = {"unique_sorted", "values", "result", "value", "sorted", "set", "list", "int"}
    if any(isinstance(node, ast.Name) and node.id not in allowed_names for node in ast.walk(tree)):
        raise ValueError("candidate references a name outside the lab's safe subset")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and (
            node.attr not in {"append", "sort"}
            or not isinstance(node.value, ast.Name)
            or node.value.id != "result"
        ):
            raise ValueError("candidate uses a disallowed attribute")
        if isinstance(node, ast.Call) and not (
            isinstance(node.func, ast.Name) and node.func.id in {"sorted", "set", "list"}
            or isinstance(node.func, ast.Attribute) and node.func.attr in {"append", "sort"}
        ):
            raise ValueError("candidate uses a disallowed call")
    code = compile(tree, "candidate.py", "exec")
    namespace = dict(_SAFE_GLOBALS)
    exec(code, namespace)
    return namespace["unique_sorted"]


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
    baseline = _load_source(baseline_source)
    candidate_source = proposer(baseline_source, task)
    candidate = _load_source(candidate_source)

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
        json.dumps(report, indent=2, sort_keys=True) + "\\n", encoding="utf-8"
    )
    return report
