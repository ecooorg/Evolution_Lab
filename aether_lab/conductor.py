"""LAB-P4: unattended scheduling of lab sessions and a machine-readable status file.

The conductor workflow runs trusted code from ``main`` only (it never executes candidates). This module holds the pure
decision logic so that it can be tested: whether to start a new bounded session now, and what the status file says.
Limits live in ``.github/lab-conductor.json`` (changed by a commit, bounded here) and can be switched off at any time by
the repository variable ``LAB_CONDUCTOR_DISABLED=true`` or by ``"enabled": false``. A manual stop (a cancelled worker run)
also pauses the conductor until the owner dispatches it with ``force``. It starts no session while one is active, stops
after a streak of failed worker runs, and never touches production Aether.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "aether-lab-status@1"
CONFIG_PATH = ".github/lab-conductor.json"
BOUNDS = {
    "experiments_per_session": (1, 20),
    "duration_hours": (1, 6),
    "max_worker_runs_per_24h": (1, 1000),
    "max_failure_streak": (1, 10),
    "max_ledger_entries": (10, 2000),
    "min_gap_minutes": (0, 1440),
}
DEFAULTS = {
    "enabled": True,
    "experiments_per_session": 6,
    "duration_hours": 3,
    "max_worker_runs_per_24h": 700,
    "max_failure_streak": 3,
    "max_ledger_entries": 2000,
    "min_gap_minutes": 0,  # pause between the end of one worker run and the start of the next (0: no pause)
    "stop_at": "",  # UTC ISO time after which no session starts: the lab is frozen (owner decision 2026-12-14); "" = never
}
# Automatic recovery (4.86): after a failure streak the watchdog may start ONE probe session per cooldown, so a transient
# cause (an API outage, a flaky runner) heals without the owner; a persistent cause stops at the cap and waits for force=true.
RECOVER_COOLDOWN_MINUTES = 20
RECOVER_STREAK_CAP = 12


class ConfigError(ValueError):
    """The configuration is missing, malformed or outside its bounds."""


def parse_config(text: str) -> dict:
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ConfigError("configuration is not valid JSON") from exc
    if not isinstance(data, dict) or set(data) != set(DEFAULTS):
        raise ConfigError(f"configuration keys must be exactly {sorted(DEFAULTS)}")
    if not isinstance(data["enabled"], bool):
        raise ConfigError("enabled must be true or false")
    for key, (low, high) in BOUNDS.items():
        value = data[key]
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise ConfigError(f"{key} must be an integer from {low} to {high}")
    if not isinstance(data["stop_at"], str):
        raise ConfigError("stop_at must be a UTC ISO time or empty")
    if data["stop_at"]:
        try:
            _time(data["stop_at"])
        except ValueError as exc:
            raise ConfigError("stop_at must be a UTC ISO time or empty") from exc
    return data


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def worker_facts(runs: list[dict], now: datetime) -> dict:
    """Facts about worker runs on main (newest first in the input is not assumed)."""
    runs = sorted((r for r in runs if r.get("head_branch", "main") == "main"), key=lambda r: r["created_at"], reverse=True)
    active = [r for r in runs if r.get("status") in {"queued", "in_progress", "waiting", "pending", "requested"}]
    done = [r for r in runs if r.get("status") == "completed"]
    decisive = [r for r in done if r.get("conclusion") in {"success", "failure", "timed_out", "cancelled"}]
    streak = 0
    for run in decisive:
        if run["conclusion"] in {"failure", "timed_out"}:
            streak += 1
        elif run["conclusion"] == "success":
            break
        # a cancelled run neither counts as a failure nor resets the streak
    since = now - timedelta(hours=24)
    return {
        "active": len(active),
        "failure_streak": streak,
        "last_completed": decisive[0]["conclusion"] if decisive else None,
        "last_completed_at": (decisive[0].get("updated_at") or decisive[0]["created_at"]) if decisive else None,
        "runs_24h": sum(1 for r in runs if _time(r["created_at"]) >= since),
    }


def rearm(config: dict, facts: dict, disabled_variable: bool) -> bool:
    """Whether the watchdog should keep watching: not when switched off, manually stopped, out of ledger budget or given up."""
    return not (disabled_variable or not config["enabled"] or facts.get("frozen") or facts["last_completed"] == "cancelled"
                or facts["ledger_entries"] >= config["max_ledger_entries"] or facts["failure_streak"] >= RECOVER_STREAK_CAP)


def decide(config: dict, runs: list[dict], summary: dict, now: datetime, event: str, disabled_variable: bool, force: bool,
           recover: bool = False) -> dict:
    """Return {action: start|skip, reason, facts, session}. The order of the checks is the order of priority."""
    facts = worker_facts(runs, now)
    entries = summary.get("entries", 0) if isinstance(summary, dict) else 0
    facts["ledger_entries"] = entries if isinstance(entries, int) else 0
    facts["frozen"] = bool(config.get("stop_at")) and now >= _time(config["stop_at"])
    session = {"max_experiments": config["experiments_per_session"], "duration_hours": config["duration_hours"]}

    def result(action: str, reason: str) -> dict:
        return {"action": action, "reason": reason, "facts": facts, "session": session if action == "start" else None,
                "rearm_watchdog": rearm(config, facts, disabled_variable)}

    if event == "workflow_run":
        return result("skip", "status refresh only")
    if disabled_variable:
        return result("skip", "switched off by the repository variable LAB_CONDUCTOR_DISABLED")
    if not config["enabled"]:
        return result("skip", "switched off in .github/lab-conductor.json")
    if facts["frozen"]:
        return result("skip", f"frozen: the experiment period ended at {config['stop_at']} (successor: ecooorg/Aether_Lab)")
    if facts["active"]:
        return result("skip", "a worker run is already queued or running")
    if force:
        return result("start", "forced by the owner (limits on failures and manual stop are bypassed, budget limits are not)") \
            if facts["runs_24h"] < config["max_worker_runs_per_24h"] and facts["ledger_entries"] < config["max_ledger_entries"] \
            else result("skip", "budget limit reached even though forced")
    if facts["last_completed"] == "cancelled":
        return result("skip", "the last worker run was cancelled (manual stop); dispatch the conductor with force=true to resume")
    if facts["failure_streak"] >= config["max_failure_streak"]:
        waited = (now - _time(facts["last_completed_at"])).total_seconds() / 60 if facts["last_completed_at"] else 0.0
        if recover and facts["failure_streak"] < RECOVER_STREAK_CAP and waited >= RECOVER_COOLDOWN_MINUTES \
                and facts["runs_24h"] < config["max_worker_runs_per_24h"] and facts["ledger_entries"] < config["max_ledger_entries"]:
            return result("start", f"automatic recovery probe after {facts['failure_streak']} failed worker runs (waited {int(waited)} min)")
        if recover and facts["failure_streak"] >= RECOVER_STREAK_CAP:
            return result("skip", f"{facts['failure_streak']} failed worker runs in a row; automatic recovery gave up, fix the cause, then dispatch with force=true")
        return result("skip", f"{facts['failure_streak']} failed worker runs in a row; fix the cause, then dispatch with force=true")
    if config["min_gap_minutes"] and facts["last_completed_at"]:
        waited = (now - _time(facts["last_completed_at"])).total_seconds() / 60
        if waited < config["min_gap_minutes"]:
            return result("skip", f"minimum gap of {config['min_gap_minutes']} minutes between worker runs ({int(waited)} waited)")
    if facts["runs_24h"] >= config["max_worker_runs_per_24h"]:
        return result("skip", "daily limit of worker runs reached")
    if facts["ledger_entries"] >= config["max_ledger_entries"]:
        return result("skip", "ledger entry budget reached; the owner decides whether to raise it")
    return result("start", "no active session, limits not reached")


def build_status(decision: dict, runs: list[dict], checks: list[dict], summary: dict, main_sha: str, now: datetime) -> dict:
    by_target = {}
    if isinstance(summary, dict) and isinstance(summary.get("by_target"), dict):
        for name, stats in sorted(summary["by_target"].items()):
            if isinstance(stats, dict):
                by_target[name] = {key: stats.get(key) for key in ("entries", "accepted", "rejected", "failed", "best_speedup_min", "last_status")}
    latest: dict[str, dict] = {}
    for check in sorted(checks, key=lambda c: c.get("created_at", ""), reverse=True):
        latest.setdefault(check.get("name", "?"), check)
    recent = sorted(runs, key=lambda r: r["created_at"], reverse=True)[:10]
    return {
        "schema": SCHEMA,
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "main_sha": main_sha,
        "decision": {"action": decision["action"], "reason": decision["reason"], "session": decision["session"]},
        "facts": decision["facts"],
        "ci_on_main": [{"name": c.get("name"), "run_id": c.get("id"), "sha": c.get("head_sha"), "status": c.get("status"),
                        "conclusion": c.get("conclusion")} for c in sorted(latest.values(), key=lambda c: str(c.get("name")))],
        "recent_worker_runs": [{"run_id": r.get("id"), "created_at": r.get("created_at"), "status": r.get("status"),
                                "conclusion": r.get("conclusion")} for r in recent],
        "ledger": {"entries": decision["facts"]["ledger_entries"], "by_target": by_target},
    }


def _load(path: str | None, default):
    if not path:
        return default
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path(CONFIG_PATH))
    parser.add_argument("--runs")
    parser.add_argument("--checks")
    parser.add_argument("--summary")
    parser.add_argument("--event", default="schedule")
    parser.add_argument("--now", default=None)
    parser.add_argument("--main-sha", default="")
    parser.add_argument("--disabled", default="")
    parser.add_argument("--force", default="")
    parser.add_argument("--recover", default="")
    parser.add_argument("--decision-out", type=Path, required=True)
    parser.add_argument("--status-out", type=Path, required=True)
    args = parser.parse_args(argv)
    now = _time(args.now) if args.now else datetime.now(timezone.utc)
    try:
        config = parse_config(args.config.read_text(encoding="utf-8"))
    except (OSError, ConfigError) as exc:
        config = dict(DEFAULTS, enabled=False)
        print(f"Invalid conductor configuration, staying off: {exc}")
    runs = _load(args.runs, [])
    runs = [r for r in runs if isinstance(r, dict) and "created_at" in r] if isinstance(runs, list) else []
    checks = _load(args.checks, [])
    checks = [c for c in checks if isinstance(c, dict)] if isinstance(checks, list) else []
    summary = _load(args.summary, {})
    decision = decide(config, runs, summary, now, args.event, args.disabled.lower() == "true", args.force.lower() == "true",
                      args.recover.lower() == "true")
    args.decision_out.write_text(json.dumps(decision, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    status = build_status(decision, runs, checks, summary, args.main_sha, now)
    args.status_out.write_text(json.dumps(status, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{decision['action']}: {decision['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
