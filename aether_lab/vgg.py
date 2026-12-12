"""Verified Generalization Growth (VGG) v0 for the lab ledger (audit 5 recommendation, owner approval 2026-12-12).

Read-only: reads a checkout of the ``lab-ledger`` branch (``entries/*.json``) and prints one JSON report. It measures how the
lab's ability grows across targets, not how many runs it made: targets solved (at least one accepted entry), the cost to the
first accepted entry per target in the order the targets were first tried (falling cost means experience helps on new
targets), the accepted rate in the first and the second half of the ledger, and model tokens per accepted entry. It is a
measurement for the owner, never a gate and never evidence for production.

Manual interventions (specification "Evolutionary Autonomous Improvement", section 6, "reduced owner workload"): with
``--runs-json`` (one or more saved pages of the GitHub API ``/actions/runs`` response) the report also counts, per UTC day,
the workflow runs a person started (``triggering_actor.type == "User"``; runs the workflows start themselves are bots) and
names the workflows. A falling count means the chains need fewer restarts and stops by hand.

Usage: python -m aether_lab.vgg --ledger-dir <checkout of lab-ledger> [--runs-json runs.json ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

SCHEMA = "aether-lab-vgg@0"


def load_entries(ledger_dir: Path) -> list[dict]:
    entries = []
    for path in sorted((ledger_dir / "entries").glob("*.json")):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(item, dict) and isinstance(item.get("target"), str):
            entries.append(item)
    entries.sort(key=lambda item: (str(item.get("recorded_at", "")), str(item.get("run_id", ""))))
    return entries


def _rate(items: list[dict]) -> float | None:
    return round(sum(1 for item in items if item.get("status") == "accepted") / len(items), 4) if items else None


def report(entries: list[dict]) -> dict:
    order: list[str] = []
    tries: dict[str, int] = {}
    first_accept: dict[str, int] = {}
    for item in entries:
        target = item["target"]
        if target not in tries:
            order.append(target)
            tries[target] = 0
        tries[target] += 1
        if item.get("status") == "accepted" and target not in first_accept:
            first_accept[target] = tries[target]
    half = len(entries) // 2
    accepted = sum(1 for item in entries if item.get("status") == "accepted")
    tokens = sum(int((item.get("api") or {}).get("estimated_tokens") or 0) for item in entries)
    return {
        "schema": SCHEMA, "entries": len(entries), "targets_tried": len(order), "targets_solved": len(first_accept),
        "tries_to_first_accept": [{"target": t, "tries": first_accept.get(t)} for t in order],
        "accepted_rate_first_half": _rate(entries[:half]), "accepted_rate_second_half": _rate(entries[half:]),
        "tokens_per_accepted": round(tokens / accepted) if accepted else None, "mode": "measurement",
    }


def manual_interventions(pages: list[dict]) -> dict:
    """Runs started by a person, per UTC day and per workflow name. Duplicate run ids across pages count once."""
    seen: set = set()
    per_day: dict[str, int] = {}
    per_workflow: dict[str, int] = {}
    total = 0
    for page in pages:
        for run in page.get("workflow_runs", []) if isinstance(page, dict) else []:
            if not isinstance(run, dict) or run.get("id") in seen:
                continue
            seen.add(run.get("id"))
            total += 1
            actor = run.get("triggering_actor") or run.get("actor") or {}
            if actor.get("type") != "User":
                continue
            day = str(run.get("created_at", ""))[:10]
            per_day[day] = per_day.get(day, 0) + 1
            name = str(run.get("name") or run.get("path") or "?")
            per_workflow[name] = per_workflow.get(name, 0) + 1
    return {"runs_seen": total, "manual_runs": sum(per_day.values()), "manual_per_day": dict(sorted(per_day.items())),
            "manual_per_workflow": dict(sorted(per_workflow.items()))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--runs-json", type=Path, nargs="*", default=[])
    args = parser.parse_args(argv)
    result = report(load_entries(args.ledger_dir))
    if args.runs_json:
        result["interventions"] = manual_interventions([json.loads(path.read_text(encoding="utf-8")) for path in args.runs_json])
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
