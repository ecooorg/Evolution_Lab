"""One bounded experiment per worker invocation; chooses the next task from prior evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aether_lab.agent import run_cycle
from aether_lab import gemini
from aether_lab.gemini import propose_source


TASKS = {
    "retry": "Produce a minimal AST-allowlisted unique_sorted(values) candidate. Preserve exact behavior on all inputs and prioritize a valid candidate over cleverness.",
    "correctness": "The previous candidate failed correctness. Propose a minimal AST-allowlisted unique_sorted(values) implementation that exactly matches the baseline, including empty, duplicate, negative, zero, and arbitrary integer inputs.",
    "performance": "The previous candidate was correct but did not beat the performance gate. Find a different AST-allowlisted implementation of unique_sorted(values) that preserves exact results and improves median runtime by at least 5 percent.",
    "explore": "The previous candidate passed the bounded checks. Explore a different AST-allowlisted implementation strategy for unique_sorted(values), preserving exact behavior and seeking a repeatable runtime improvement.",
}


def choose_next_task(previous_dir: Path | None) -> tuple[str, dict]:
    report_path = previous_dir / "evolution-report.json" if previous_dir else None
    report = {}
    if report_path and report_path.is_file():
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            report = {}

    if not report:
        category, reason = "retry", "No readable completed report from the previous cycle; retry with a minimal contract-compliant candidate."
    elif report.get("correctness") != "pass":
        category, reason = "correctness", "Previous candidate did not pass correctness; prioritize exact behavioral agreement."
    elif report.get("performance_gate") != "pass":
        category, reason = "performance", "Previous candidate was correct but did not pass the performance gate; change optimization strategy."
    else:
        category, reason = "explore", "Previous candidate passed bounded checks; explore another implementation strategy rather than promoting it."

    decision = {
        "decision": category,
        "reason": reason,
        "previous_cycle_id": report.get("cycle_id"),
        "previous_status": report.get("status"),
        "previous_correctness": report.get("correctness"),
        "previous_performance_gate": report.get("performance_gate"),
        "next_task": TASKS[category],
        "policy": "fixed task family and fixed target only; no autonomous repository edits or promotion",
    }
    return TASKS[category], decision


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--previous-dir", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=Path("aether-lab-output"))
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    task, decision = choose_next_task(args.previous_dir)
    (args.output_dir / "task-decision.json").write_text(
        json.dumps(decision, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    try:
        try:
            result = run_cycle(propose_source, args.output_dir, task=task)
        finally:
            (args.output_dir / "api-usage.json").write_text(
                json.dumps(gemini.usage(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:  # keep the evidence for the control step; the run itself must fail visibly
        error = {"error_type": type(exc).__name__, "message": str(exc)[:500]}
        (args.output_dir / "experiment-error.json").write_text(
            json.dumps(error, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"decision": decision, "error": error}, indent=2, sort_keys=True))
        raise SystemExit(1) from exc
    print(json.dumps({"decision": decision, "result": result}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
