"""Which worker runs the ledger still has to record (4.89).

GitHub keeps at most one pending run per concurrency group, so a burst of ``Aether Lab Ledger`` dispatches can cancel a
queued one even with ``cancel-in-progress: false`` (observed 2026-12-13: three runs cancelled). A lost dispatch must not lose an
experiment, so the ledger workflow records the run it was given AND every earlier completed worker run on main that has no
entry yet, oldest first. Whatever run the next dispatch carries, the backlog is closed. Pure selection logic; the workflow does
the downloading. ``skipped.txt`` on the ledger branch lists runs that cannot be recorded (no artifact, refused by validation) so
they are not retried forever.

4.90: the run list is read completely (every page, not the first 100), a temporary failure (the artifact list or the download
cannot be reached) is told apart from an artifact that is really absent, and only the latter is written to ``skipped.txt``.
A temporary failure increments a counter in ``retries.json`` on the ledger branch and the run is tried again by the next pass;
after ``MAX_ATTEMPTS`` failed passes it is written as ``retry-exhausted`` (a visible line the owner can delete to retry).
The entries and the two files are the durable state: a pass that stops anywhere loses nothing, the next one starts from them.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WINDOW_HOURS = 168  # artifacts are kept 90 days; the run list is requested with this window and read to the last page
LIMIT = 40  # per pass, so one run never takes long; the next pass continues (the number left over is printed)
MAX_ATTEMPTS = 12  # temporary failures per run before it is written to skipped.txt as retry-exhausted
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


def load_retries(ledger_dir: Path) -> dict[str, int]:
    path = ledger_dir / "retries.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(key): int(value) for key, value in data.items() if str(key).isdigit() and isinstance(value, int)} if isinstance(data, dict) else {}


def _save_retries(ledger_dir: Path, retries: dict[str, int]) -> None:
    path = ledger_dir / "retries.json"
    if retries:
        path.write_text(json.dumps(dict(sorted(retries.items())), indent=1) + "\n", encoding="utf-8")
    elif path.exists():
        path.unlink()


def bump_retry(ledger_dir: Path, run_id: str) -> int:
    """Count one temporary failure; at MAX_ATTEMPTS the run is written to skipped.txt as retry-exhausted."""
    retries = load_retries(ledger_dir)
    retries[run_id] = retries.get(run_id, 0) + 1
    if retries[run_id] >= MAX_ATTEMPTS:
        with (ledger_dir / "skipped.txt").open("a", encoding="utf-8") as handle:
            handle.write(f"{run_id} retry-exhausted\n")
        del retries[run_id]
    _save_retries(ledger_dir, retries)
    return retries.get(run_id, MAX_ATTEMPTS)


def clear_retry(ledger_dir: Path, run_id: str) -> None:
    retries = load_retries(ledger_dir)
    if retries.pop(run_id, None) is not None:
        _save_retries(ledger_dir, retries)


def read_runs(path: Path) -> list[dict]:
    """A JSON array, or one JSON object per line (what ``gh api --paginate --jq`` prints for every page)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    try:
        data = json.loads(text)
        items = data if isinstance(data, list) else [data]
    except ValueError:
        items = []
        for line in text.splitlines():
            try:
                items.append(json.loads(line))
            except ValueError:
                continue
    return [item for item in items if isinstance(item, dict)]


def backlog(runs: list[dict], recorded: set[str], skipped: set[str], now: datetime) -> list[str]:
    """Every run id still to record, oldest first, without the per-pass limit."""
    return select(runs, recorded, skipped, now, "", limit=None)


def select(runs: list[dict], recorded: set[str], skipped: set[str], now: datetime, input_run_id: str, limit: int | None = LIMIT) -> list[str]:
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
    ids = [str(item["id"]) for item in chosen][:limit]
    if input_run_id.isdigit() and input_run_id not in recorded and input_run_id not in skipped and input_run_id not in ids:
        ids.append(input_run_id)  # the run that was asked for is never dropped by the limit or by a gap in the run list
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("--runs", type=Path)
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--input-run-id", default="")
    parser.add_argument("--now", default=None)
    parser.add_argument("--bump-retry", default="", help="count one temporary failure for this run id")
    parser.add_argument("--clear-retry", default="", help="forget the temporary failures of this run id")
    args = parser.parse_args(argv)
    if args.bump_retry.isdigit():
        print(bump_retry(args.ledger_dir, args.bump_retry))
        return 0
    if args.clear_retry.isdigit():
        clear_retry(args.ledger_dir, args.clear_retry)
        return 0
    if args.runs is None:
        parser.error("--runs is required")
    runs = read_runs(args.runs)
    now = _time(args.now) if args.now else datetime.now(timezone.utc)
    recorded, skipped = recorded_ids(args.ledger_dir), skipped_ids(args.ledger_dir)
    ids = select(runs, recorded, skipped, now, args.input_run_id)
    for run_id in ids:
        print(run_id)
    left = len(backlog(runs, recorded, skipped, now)) - len([i for i in ids if i != args.input_run_id])
    if left > 0:
        print(f"{left} more run(s) wait for the next pass", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
