"""Which worker runs the ledger still has to record (4.89).

GitHub keeps at most one pending run per concurrency group, so a burst of ``Aether Lab Ledger`` dispatches can cancel a
queued one even with ``cancel-in-progress: false`` (observed 2026-12-13: three runs cancelled). A lost dispatch must not lose an
experiment, so the ledger workflow records the run it was given AND every earlier completed worker run on main that has no
entry yet, oldest first. Whatever run the next dispatch carries, the backlog is closed. Pure selection logic; the workflow does
the downloading. ``skipped.txt`` on the ledger branch lists runs that cannot be recorded (no artifact, refused by validation) so
they are not retried forever.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

WINDOW_HOURS = 72  # artifacts are kept 90 days; older runs are not the concern of a lost dispatch
LIMIT = 25  # per pass, so one run never takes long; the next pass continues
RECORDABLE = {"success", "failure"}  # a worker run that was cancelled or timed out has no trusted evidence


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def recorded_ids(ledger_dir: Path) -> set[str]:
    directory = ledger_dir / "entries"
    return {path.stem for path in directory.glob("*.json")} if directory.is_dir() else set()


def skipped_ids(ledger_dir: Path) -> set[str]:
    path = ledger_dir / "skipped.txt"
    if not path.is_file():
        return set()
    return {line.split()[0] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def select(runs: list[dict], recorded: set[str], skipped: set[str], now: datetime, input_run_id: str) -> list[str]:
    """Run ids to record, oldest first; the dispatched run is always first in line when it has no entry."""
    since = now - timedelta(hours=WINDOW_HOURS)
    chosen: list[dict] = []
    for run in runs:
        run_id = str(run.get("id", ""))
        if not run_id.isdigit() or run_id in recorded or run_id in skipped:
            continue
        if run_id == input_run_id:
            chosen.append(run)
            continue
        if run.get("head_branch", "main") != "main" or run.get("event", "workflow_dispatch") != "workflow_dispatch":
            continue
        if run.get("status") != "completed" or run.get("conclusion") not in RECORDABLE or "created_at" not in run:
            continue
        if _time(run["created_at"]) >= since:
            chosen.append(run)
    chosen.sort(key=lambda item: (item.get("created_at", ""), int(item["id"])))
    ids = [str(item["id"]) for item in chosen][:LIMIT]
    if input_run_id.isdigit() and input_run_id not in recorded and input_run_id not in skipped and input_run_id not in ids:
        ids.append(input_run_id)  # the run that was asked for is never dropped by the limit or by a gap in the run list
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--input-run-id", default="")
    parser.add_argument("--now", default=None)
    args = parser.parse_args(argv)
    try:
        runs = json.loads(args.runs.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        runs = []
    runs = [run for run in runs if isinstance(run, dict)] if isinstance(runs, list) else []
    now = _time(args.now) if args.now else datetime.now(timezone.utc)
    for run_id in select(runs, recorded_ids(args.ledger_dir), skipped_ids(args.ledger_dir), now, args.input_run_id):
        print(run_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
