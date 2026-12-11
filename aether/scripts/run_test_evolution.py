"""Run a bounded, owner-authorized test-evolution attempt without publishing to main."""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from aether.core.experiment import propose_hypothesis
from aether.core.outcome_predictor import attempt_features

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "aether" / "state" / "test_evolution_trial.json"
MAX_ATTEMPTS = 147
GOAL = (
    "Run one controlled test-evolution cycle. Select a single low-risk, falsifiable "
    "improvement in an explicitly allowlisted Reverse analysis, benchmark, or provider "
    "source file. Prefer a small measurable change with a clear correctness guard. "
    "Do not target Aether, tests, documentation, package metadata, workflows, or protected "
    "paths. Generate, apply, validate, independently critique, remotely verify, and then "
    "delete the disposable candidate branch. Never publish candidate code to main."
)


def _sha() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
        text=True, check=True, timeout=10,
    ).stdout.strip()


def _main_contains_candidate(candidate_sha: str | None) -> bool | None:
    if not candidate_sha:
        return False
    fetched = subprocess.run(
        ["git", "fetch", "origin", "main"], cwd=ROOT,
        capture_output=True, text=True, timeout=60, check=False,
    )
    if fetched.returncode != 0:
        return None
    check = subprocess.run(
        ["git", "merge-base", "--is-ancestor", candidate_sha, "FETCH_HEAD"],
        cwd=ROOT, capture_output=True, text=True, timeout=10, check=False,
    )
    if check.returncode == 0:
        return True
    if check.returncode == 1:
        return False
    return None


def main() -> int:
    previous = {}
    try:
        previous = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = {}
    attempts = int(previous.get("attempt_count", 0)) + 1
    history = list(previous.get("attempt_history", []))
    if previous.get("attempt_count") and not any(
        item.get("attempt_count") == previous.get("attempt_count")
        and item.get("workflow_run_id") == previous.get("workflow_run_id")
        for item in history if isinstance(item, dict)
    ):
        history.append({
            "attempt_count": previous.get("attempt_count"),
            "status": previous.get("status"),
            "workflow_run_id": previous.get("workflow_run_id"),
            "base_sha": previous.get("base_sha"),
            "candidate_sha": previous.get("candidate_sha"),
            "features": attempt_features(previous),
        })
    base_sha = _sha()
    try:
        result = propose_hypothesis(GOAL, reset_budget=True)
    except Exception as exc:  # the durable record must survive a failed model or tool call
        result = {"status": "unavailable", "reason": str(exc)[:500]}
    status = result.get("status", "undetermined") if isinstance(result, dict) else "undetermined"
    details = result.get("details", {}) if isinstance(result, dict) else {}
    candidate_sha = result.get("commit") if isinstance(result, dict) else None
    mainline_contains_candidate = _main_contains_candidate(candidate_sha)
    if status == "test_validated" and mainline_contains_candidate is not False:
        status = "test_candidate_unverified"
        result = {
            **result,
            "status": status,
            "mainline_candidate_check": (
                "failed" if mainline_contains_candidate is None
                else "candidate_is_ancestor_of_main"
            ),
        }
    complete = status == "test_validated" or attempts >= MAX_ATTEMPTS
    record = {
        "schema": "aether-test-evolution-trial@1",
        "status": status,
        "attempt_count": attempts,
        "max_attempts": MAX_ATTEMPTS,
        "attempt_history": history[-MAX_ATTEMPTS:],
        "complete": complete,
        "owner_authorized": True,
        "authorization_basis": "owner-chat-confirmation-2026-12-11-standing-authorization-attempts-up-to-ceiling",
        "test_evolution_enabled": True,
        "global_evolution_enabled": False,
        "base_sha": base_sha,
        "workflow_run_id": os.getenv("GITHUB_RUN_ID", ""),
        "candidate_sha": candidate_sha,
        "target": details.get("target"),
        "test_branch": details.get("test_branch"),
        "phase_timings": details.get("phase_timings") or details.get("verification_cycle"),
        "last_completed_phase": details.get("last_completed_phase"),
        "remote_checks": details.get("remote_checks"),
        "branch_cleanup": details.get("test_branch_cleanup"),
        "mainline_modified_by_candidate": mainline_contains_candidate,
        "result": result,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    # B2: an attempt that reached baseline validation refreshes the cache entry; others carry it forward.
    from aether.core import evolution
    cache = (evolution.LAST_BASELINE_CACHE["entry"] if evolution.LAST_BASELINE_CACHE["updated"]
             else previous.get("baseline_validation_cache"))
    if cache:
        record["baseline_validation_cache"] = cache
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: record[key] for key in (
        "status", "attempt_count", "max_attempts", "complete", "base_sha",
        "workflow_run_id", "candidate_sha", "target", "test_branch",
        "mainline_modified_by_candidate",
    )}, ensure_ascii=False))
    return 0 if status == "test_validated" else 1


if __name__ == "__main__":
    raise SystemExit(main())
