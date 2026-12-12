"""One bounded experiment per worker invocation; chooses the next task from prior evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import functools

from aether_lab.agent import run_cycle
from aether_lab import gemini, research, targets
from aether_lab.gemini import propose_source


TASKS = {kind: text.format(function="unique_sorted") for kind, text in research.TEMPLATES.items() if kind != "first"}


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
    parser.add_argument("--ledger-summary", type=Path, default=None, help="summary.json read from the lab-ledger branch")
    parser.add_argument("--output-dir", type=Path, default=Path("aether-lab-output"))
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary = research.load_summary(args.ledger_summary)
    previous = research.load_previous_report(args.previous_dir)
    candidates = args.ledger_summary.parent / "candidates" if args.ledger_summary else None
    target, task, decision = research.decide(summary, previous, candidates)
    (args.output_dir / "task-decision.json").write_text(
        json.dumps(decision, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    proposer = propose_source if target.id == targets.DEFAULT_TARGET else functools.partial(propose_source, contract=target.contract_prompt())
    result = None
    error_text = None
    try:
        try:
            try:
                result = run_cycle(proposer, args.output_dir, task=task, target=target)
            except Exception as inner:
                error_text = type(inner).__name__
                raise
        finally:
            (args.output_dir / "api-usage.json").write_text(
                json.dumps(gemini.usage(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
            record = research.cycle_record(decision, result, error_text, research.next_plan(summary, result, target.id))
            (args.output_dir / "research-cycle.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except Exception as exc:  # keep the evidence for the control step; the run itself must fail visibly
        error = {"error_type": type(exc).__name__, "message": str(exc)[:500]}
        (args.output_dir / "experiment-error.json").write_text(
            json.dumps(error, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"decision": decision, "error": error}, indent=2, sort_keys=True))
        raise SystemExit(1) from exc
    print(json.dumps({"decision": decision, "result": result}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
