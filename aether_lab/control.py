"""Session control for the event-driven lab: error classes, durable counters and the continue/stop decision.

One workflow run runs one bounded experiment. This module is the only place that decides whether another run is
started. It reads the previous run's ``session-state.json`` (restored from the previous artifact), classifies the
outcome of the experiment step, updates the counters and writes ``session-state.json`` and ``decision.json``.
Standard library only; no credentials are read or written.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "aether-lab-session-state@1"
MAX_CONSECUTIVE_SYSTEM_ERRORS = 3
MAX_SAME_FAILURE = 2
HISTORY_LIMIT = 20
TEMPORARY_HTTP = {429, 500, 502, 503, 504}
CRITICAL_HTTP = {400, 401, 403, 404}
OWNER_NOTICE_HTTP = {401, 403}
_HTTP = re.compile(r"HTTP_(\d{3})")
_TEMPORARY_NAMES = ("URLError", "TimeoutError", "ConnectionError", "socket.timeout", "RemoteDisconnected")


def classify_failure(error_type: str, message: str) -> tuple[str, str]:
    """Return (class, reason): temporary, critical, experimental or system."""
    codes = {int(code) for code in _HTTP.findall(message or "")}
    if codes & CRITICAL_HTTP:
        return "critical", "http_" + "_".join(str(code) for code in sorted(codes & CRITICAL_HTTP))
    if "No Gemini key is configured" in (message or ""):
        return "critical", "no_api_key"
    if codes and codes <= TEMPORARY_HTTP:
        return "temporary", "http_" + "_".join(str(code) for code in sorted(codes))
    if any(name in (error_type or "") or name in (message or "") for name in _TEMPORARY_NAMES):
        return "temporary", "network"
    if error_type == "ValueError" and (message or "").startswith("candidate"):
        return "experimental", "candidate_rejected_by_policy"
    return "system", error_type or "unknown"


def fingerprint(*parts: str) -> str:
    return hashlib.sha256("|".join(re.sub(r"\d+", "#", part or "") for part in parts).encode()).hexdigest()[:16]


def empty_state() -> dict:
    return {
        "schema": SCHEMA, "cycle": 0, "total_experiments": 0, "consecutive_system_errors": 0,
        "last_fingerprint": None, "same_failure_count": 0, "history": [],
    }


def load_state(previous_dir: Path | None) -> tuple[dict, bool]:
    """Return (state, restored). A missing or unreadable file gives a fresh state and restored=False."""
    path = previous_dir / "session-state.json" if previous_dir else None
    try:
        state = json.loads(path.read_text(encoding="utf-8")) if path and path.is_file() else None
    except (OSError, ValueError):
        state = None
    if not isinstance(state, dict) or state.get("schema") != SCHEMA:
        return empty_state(), False
    return state, True


def decide(previous: dict, *, tests_ok: bool, experiment_ok: bool, upload_ok: bool, report: dict | None,
           error: dict | None, now: datetime, deadline: datetime, max_experiments: int,
           previous_expected: bool, restored: bool, run_id: str = "") -> tuple[dict, dict]:
    """Update counters and return (new_state, decision). ``decision['continue']`` is the only start signal."""
    state = dict(previous)
    state["history"] = list(previous.get("history", []))[-(HISTORY_LIMIT - 1):]
    state["cycle"] = int(previous.get("cycle", 0)) + 1
    state["total_experiments"] = int(previous.get("total_experiments", 0)) + 1
    outcome, reason, klass, notify = "accepted", "", "none", False
    fingerprint_now = None

    if not tests_ok:
        outcome, klass, reason = "regression_tests_failed", "critical", "regression_tests_failed"
    elif not experiment_ok:
        error = error or {}
        klass, reason = classify_failure(error.get("error_type", ""), error.get("message", ""))
        outcome = "experiment_failed"
        notify = klass == "critical" and bool(
            {int(code) for code in _HTTP.findall(error.get("message", ""))} & OWNER_NOTICE_HTTP)
        fingerprint_now = fingerprint(klass, error.get("error_type", ""), error.get("message", ""))
    elif report is None:
        outcome, klass, reason = "report_missing", "system", "report_missing"
        fingerprint_now = fingerprint("report_missing")
    else:
        outcome = report.get("status", "rejected")
        if outcome != "accepted":
            klass, reason = "experimental", "candidate_not_accepted"
            fingerprint_now = fingerprint("rejected", str(report.get("candidate_sha256")))

    if previous_expected and not restored:
        # Counters and budgets cannot be trusted without the previous state: stop instead of guessing.
        reason, klass = "state_not_restored", "critical"
    elif klass in ("system", "temporary"):
        state["consecutive_system_errors"] = int(previous.get("consecutive_system_errors", 0)) + 1
    elif klass != "none" and klass != "experimental":
        state["consecutive_system_errors"] = int(previous.get("consecutive_system_errors", 0))
    else:
        state["consecutive_system_errors"] = 0

    if fingerprint_now is not None and fingerprint_now == previous.get("last_fingerprint"):
        state["same_failure_count"] = int(previous.get("same_failure_count", 0)) + 1
    elif fingerprint_now is not None:
        state["same_failure_count"] = 1
    else:
        state["same_failure_count"] = 0
    state["last_fingerprint"] = fingerprint_now

    stop = ""
    if klass == "critical":
        stop = reason
    elif state["consecutive_system_errors"] >= MAX_CONSECUTIVE_SYSTEM_ERRORS:
        stop = "three_consecutive_system_errors"
    elif state["same_failure_count"] >= MAX_SAME_FAILURE and klass != "temporary":
        stop = "repeated_same_failure"
    elif not upload_ok:
        stop = "artifact_upload_failed"
    elif state["total_experiments"] >= max_experiments:
        stop = "max_experiments_reached"
    elif now >= deadline:
        stop = "duration_elapsed"

    state["history"].append({"cycle": state["cycle"], "run_id": run_id, "outcome": outcome, "class": klass,
                             "reason": reason, "at": now.isoformat()})
    decision = {"continue": not stop, "stop_reason": stop, "outcome": outcome, "class": klass, "reason": reason,
                "notify_owner": notify, "consecutive_system_errors": state["consecutive_system_errors"],
                "same_failure_count": state["same_failure_count"], "cycle": state["cycle"]}
    return state, decision


def _read_json(path: Path) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("aether-lab-output"))
    parser.add_argument("--previous-dir", type=Path, default=Path("aether-lab-previous"))
    parser.add_argument("--tests-outcome", default="success")
    parser.add_argument("--experiment-outcome", default="success")
    parser.add_argument("--upload-ok", default="true")
    parser.add_argument("--started-at", required=True)
    parser.add_argument("--duration-hours", type=int, required=True)
    parser.add_argument("--max-experiments", type=int, required=True)
    parser.add_argument("--previous-run-id", default="")
    parser.add_argument("--run-id", default="")
    args = parser.parse_args()

    previous, restored = load_state(args.previous_dir)
    started = datetime.fromisoformat(args.started_at.replace("Z", "+00:00"))
    state, decision = decide(
        previous, tests_ok=args.tests_outcome == "success", experiment_ok=args.experiment_outcome == "success",
        upload_ok=args.upload_ok == "true", report=_read_json(args.output_dir / "evolution-report.json"),
        error=_read_json(args.output_dir / "experiment-error.json"), now=datetime.now(timezone.utc),
        deadline=started + timedelta(hours=args.duration_hours), max_experiments=args.max_experiments,
        previous_expected=bool(args.previous_run_id), restored=restored, run_id=args.run_id)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "session-state.json").write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (args.output_dir / "decision.json").write_text(json.dumps(decision, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(decision, sort_keys=True))
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(f"continue={'true' if decision['continue'] else 'false'}\n")
            stream.write(f"stop_reason={decision['stop_reason']}\n")
            stream.write(f"notify_owner={'true' if decision['notify_owner'] else 'false'}\n")


if __name__ == "__main__":
    main()
