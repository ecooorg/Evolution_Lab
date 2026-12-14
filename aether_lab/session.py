"""One bounded experiment per worker invocation; chooses the next task from prior evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import functools

from aether_lab.agent import run_cycle
from aether_lab import gemini, research, targets
from aether_lab.gemini import propose_source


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
