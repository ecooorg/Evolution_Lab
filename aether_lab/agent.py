"""Instrumented propose -> validate -> measure -> critic -> retain-evidence loop."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import statistics
import time
import traceback
import uuid
from datetime import datetime, timezone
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


class CycleDiagnostics:
    """Append-only structured event log; never records credentials or source text."""

    def __init__(self, output_dir: Path):
        self.path = output_dir / "diagnostics.jsonl"
        self.cycle_id = str(uuid.uuid4())
        self.started = time.perf_counter()
        self.emit("cycle_started", output_dir=str(output_dir))

    def emit(self, event: str, **fields) -> None:
        record = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "cycle_id": self.cycle_id,
            "event": event,
            **fields,
        }
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, sort_keys=True, default=str) + "\n")

    def stage_start(self, stage: str) -> float:
        started = time.perf_counter()
        self.emit("stage_started", stage=stage)
        return started

    def stage_end(self, stage: str, started: float, **fields) -> None:
        self.emit("stage_completed", stage=stage, duration_seconds=time.perf_counter() - started, **fields)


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


def _measure(function: Callable[[list[int]], list[int]]) -> dict:
    values = [((index * 7919) % 997) for index in range(3500)]
    samples = []
    for sample_index in range(3):
        started = time.perf_counter()
        function(values)
        elapsed = time.perf_counter() - started
        samples.append({"sample": sample_index + 1, "seconds": elapsed})
    return {"samples": samples, "median_seconds": statistics.median(x["seconds"] for x in samples)}


def run_cycle(proposer: Proposal, output_dir: Path, task: str = "Improve unique_sorted runtime without changing results.") -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    diagnostics = CycleDiagnostics(output_dir)
    try:
        stage = diagnostics.stage_start("load_baseline")
        source_path = Path(__file__).with_name("target.py")
        baseline_source = source_path.read_text(encoding="utf-8")
        baseline_sha = hashlib.sha256(baseline_source.encode()).hexdigest()
        baseline = _load_source(baseline_source)
        diagnostics.stage_end("load_baseline", stage, baseline_sha256=baseline_sha, source_bytes=len(baseline_source.encode()))

        stage = diagnostics.stage_start("generate_candidate")
        candidate_source = proposer(baseline_source, task)
        # Model credentials are needed only for proposal generation. Remove them
        # before parsing or executing any model-generated candidate code.
        credential_names = (
            "GEMINI_API_KEY",
            "GEMINI_API_KEY_4",
            "GEMINI_API_KEY_5",
            "GEMINI_API_KEY_6",
            "GEMINI_API_KEY_7",
            "GEMINI_API_KEY_8",
            "GEMINI_API_KEY_9",
        )
        cleared_credentials = sum(1 for name in credential_names if os.environ.pop(name, None))
        diagnostics.emit("model_credentials_cleared", configured_key_count=cleared_credentials)
        diagnostics.stage_end(
            "generate_candidate", stage,
            candidate_sha256=hashlib.sha256(candidate_source.encode()).hexdigest(),
            candidate_bytes=len(candidate_source.encode()),
        )

        stage = diagnostics.stage_start("validate_candidate")
        candidate = _load_source(candidate_source)
        diagnostics.stage_end("validate_candidate", stage, ast_policy="allowlist", result="pass")

        stage = diagnostics.stage_start("correctness_fixtures")
        mismatches = []
        for index, fixture in enumerate(FIXTURES, start=1):
            expected = baseline(fixture)
            actual = candidate(fixture)
            matched = actual == expected
            diagnostics.emit(
                "fixture_result", fixture_index=index, input_size=len(fixture),
                input_sha256=hashlib.sha256(json.dumps(fixture).encode()).hexdigest(),
                expected=expected, actual=actual, matched=matched,
            )
            if not matched:
                mismatches.append({"fixture_index": index, "input_size": len(fixture), "expected": expected, "actual": actual})
        diagnostics.stage_end("correctness_fixtures", stage, fixture_count=len(FIXTURES), mismatch_count=len(mismatches))

        stage = diagnostics.stage_start("benchmark_baseline")
        baseline_measurement = _measure(baseline)
        diagnostics.stage_end("benchmark_baseline", stage, **baseline_measurement)

        stage = diagnostics.stage_start("benchmark_candidate")
        candidate_measurement = _measure(candidate)
        diagnostics.stage_end("benchmark_candidate", stage, **candidate_measurement)

        baseline_seconds = baseline_measurement["median_seconds"]
        candidate_seconds = candidate_measurement["median_seconds"]
        faster = candidate_seconds < baseline_seconds * 0.95
        accepted = not mismatches and faster
        report = {
            "cycle_id": diagnostics.cycle_id,
            "status": "accepted" if accepted else "rejected",
            "task": task,
            "baseline_sha256": baseline_sha,
            "candidate_sha256": hashlib.sha256(candidate_source.encode()).hexdigest(),
            "correctness": "pass" if not mismatches else "fail",
            "critic": "pass" if not mismatches else "reject: output mismatch",
            "baseline_seconds_median": baseline_seconds,
            "candidate_seconds_median": candidate_seconds,
            "baseline_timing_samples": baseline_measurement["samples"],
            "candidate_timing_samples": candidate_measurement["samples"],
            "speedup": baseline_seconds / candidate_seconds if candidate_seconds else None,
            "performance_gate": "pass" if faster else "not improved by at least 5 percent",
            "mismatches": mismatches,
            "candidate_promoted": False,
            "promotion_policy": "candidates are evidence artifacts only; no repository files or branches are modified",
        }
        stage = diagnostics.stage_start("critic_decision")
        diagnostics.stage_end("critic_decision", stage, status=report["status"], correctness=report["correctness"], performance_gate=report["performance_gate"])
        (output_dir / "candidate.py").write_text(candidate_source, encoding="utf-8")
        (output_dir / "evolution-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        diagnostics.emit("cycle_completed", status=report["status"], total_duration_seconds=time.perf_counter() - diagnostics.started, candidate_promoted=False)
        return report
    except Exception as exc:
        diagnostics.emit(
            "cycle_failed", error_type=type(exc).__name__,
            error_message=str(exc)[:1000],
            traceback=traceback.format_exc()[-6000:],
            total_duration_seconds=time.perf_counter() - diagnostics.started,
        )
        raise
