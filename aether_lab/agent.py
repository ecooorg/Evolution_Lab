"""Instrumented propose -> validate -> measure -> critic -> retain-evidence loop."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import benchmark, isolation, targets

Proposal = Callable[[str, str], str]
FIXTURES = [list(item) for item in targets.REGISTRY[targets.DEFAULT_TARGET].fixtures]
_ALLOWED_NODES = targets.BASE_NODES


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


def validate_source(source: str, target: targets.Target | None = None) -> ast.Module:
    """Apply the size limit and the target's AST allowlist. Nothing is executed."""
    target = target or targets.get(targets.DEFAULT_TARGET)
    policy = target.policy
    isolation.check_source_size(source)
    tree = ast.parse(source, filename="candidate.py", mode="exec")
    body = [
        node for node in tree.body
        if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str))
    ]
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef):
        raise ValueError("candidate must contain exactly one function")
    function = body[0]
    if function.name != target.function or len(function.args.args) != 1:
        raise ValueError(f"candidate must define {target.function}(values)")
    outside = sorted({type(node).__name__ for node in ast.walk(tree) if not isinstance(node, _ALLOWED_NODES)})
    if outside:
        raise ValueError("candidate contains syntax outside the lab's safe subset: " + ", ".join(outside[:5]))
    if any(isinstance(node, ast.Name) and node.id not in policy.names for node in ast.walk(tree)):
        raise ValueError("candidate references a name outside the lab's safe subset")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and (
            not isinstance(node.value, ast.Name) or (node.value.id, node.attr) not in policy.methods
        ):
            raise ValueError("candidate uses a disallowed attribute")
        if isinstance(node, ast.Call) and not (
            isinstance(node.func, ast.Name) and node.func.id in policy.calls
            or isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
            and (node.func.value.id, node.func.attr) in policy.methods
        ):
            raise ValueError("candidate uses a disallowed call")
    return tree


def load_source(source: str, target: targets.Target | None = None):
    """Validate and execute a source. Trusted baselines in the parent; candidates only in the isolated child."""
    target = target or targets.get(targets.DEFAULT_TARGET)
    tree = validate_source(source, target)
    code = compile(tree, "candidate.py", "exec")
    namespace = {"__builtins__": target.safe_builtins()}
    exec(code, namespace)
    return namespace[target.function]


_load_source = load_source


def baseline_function(target: targets.Target | None = None):
    target = target or targets.get(targets.DEFAULT_TARGET)
    return load_source(target.baseline_source(), target)


def run_cycle(proposer: Proposal, output_dir: Path, task: str = "Improve unique_sorted runtime without changing results.",
              target: targets.Target | None = None) -> dict:
    target = target or targets.get(targets.DEFAULT_TARGET)
    output_dir.mkdir(parents=True, exist_ok=True)
    diagnostics = CycleDiagnostics(output_dir)
    try:
        stage = diagnostics.stage_start("load_baseline")
        baseline_source = target.baseline_source()
        baseline_sha = hashlib.sha256(baseline_source.encode()).hexdigest()
        load_source(baseline_source, target)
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
        validate_source(candidate_source, target)  # parent: size limit and AST policy only, nothing is executed
        diagnostics.stage_end("validate_candidate", stage, ast_policy="allowlist", result="pass")

        stage = diagnostics.stage_start("isolated_execution")
        inputs = {f"fixture_{index}": list(fixture) for index, fixture in enumerate(target.fixtures, start=1)}
        inputs.update({f"benchmark_{name}": list(values) for name, values in benchmark.input_sets().items()})
        inputs.update({f"hidden_{index}": values for index, values in enumerate(isolation.hidden_fixtures(), start=1)})
        request = {"source": candidate_source, "inputs": inputs, "measure": True, "target": target.id}
        limits = isolation.Limits()
        answer = isolation.run_child(request, limits=limits)
        mismatches = []
        if answer.get("status") != "ok":
            mismatches.append({"fixture_index": "child", "input_size": 0, "expected": "isolated run completes",
                               "actual": str(answer.get("reason", "failed"))})
        else:
            for item in isolation.verify_outputs(inputs, answer.get("outputs"), target.reference, target.output):
                mismatches.append({"fixture_index": item["input"], "input_size": item.get("size", 0),
                                   "expected": "independent reference", "actual": "different"})
        diagnostics.stage_end("isolated_execution", stage, status=answer.get("status"), reason=answer.get("reason"),
                              input_count=len(inputs), mismatch_count=len(mismatches), independent_verification="done")

        stage = diagnostics.stage_start("benchmark")
        measurement = answer.get("measurement") if not mismatches else None
        evaluation = benchmark.evaluate(measurement, target.no_regression_sets) if measurement else {
            "verdict": "rejected", "reasons": ["correctness failed; no timing"], "min_median_ratio": None,
            "median_of_median_ratios": None, "max_noise": None, "worst_spread": None}
        diagnostics.stage_end("benchmark", stage, verdict=evaluation["verdict"], reasons=evaluation["reasons"][:6],
                              min_median_ratio=evaluation["min_median_ratio"], max_noise=evaluation["max_noise"])
        faster = evaluation["verdict"] == "accepted"
        accepted = not mismatches and faster
        baseline_seconds = candidate_seconds = None
        if measurement:
            mixed = measurement["sets"]["mixed"]
            baseline_seconds, candidate_seconds = mixed["baseline_median_seconds"], mixed["candidate_median_seconds"]
        report = {
            "cycle_id": diagnostics.cycle_id,
            "status": "accepted" if accepted else "rejected",
            "task": task,
            "target": target.id,
            "baseline_sha256": baseline_sha,
            "candidate_sha256": hashlib.sha256(candidate_source.encode()).hexdigest(),
            "correctness": "pass" if not mismatches else "fail",
            "critic": "pass" if not mismatches else "reject: output mismatch",
            "baseline_seconds_median": baseline_seconds,
            "candidate_seconds_median": candidate_seconds,
            "benchmark": measurement,
            "benchmark_evaluation": evaluation,
            "speedup": evaluation["median_of_median_ratios"],
            "min_speedup": evaluation["min_median_ratio"],
            "performance_gate": "pass" if faster else "; ".join(evaluation["reasons"][:3]) or "not improved",
            "mismatches": mismatches,
            "isolation": {"process": "separate", "limits": isolation.asdict(limits), "child_status": answer.get("status"),
                          "independent_inputs": len(inputs), "verified_by_parent": not mismatches},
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
