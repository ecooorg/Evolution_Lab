"""TRACE T0-07 full candidate verification-cycle cost reporting."""
from __future__ import annotations

import json
import math
import statistics

from aether.storage.db import connect


# D-5 (owner decision 2026-12-12): weekly budget of controlled candidate-verification runs.
OWNER_VERIFICATION_RUNS_PER_WEEK = 100


def summarize_verification_cycles(rows):
    """Summarize observed full cycles; never substitute the T0-05 microbenchmark."""
    samples = []
    malformed = 0
    for row in rows:
        try:
            payload = json.loads(row.get("verdict_json") or "{}")
            cycle = payload.get("verification_cycle") if isinstance(payload, dict) else None
            seconds = cycle.get("full_verification_cycle_seconds") if isinstance(cycle, dict) else None
            wall_minutes = cycle.get("full_verification_cycle_wall_minutes") if isinstance(cycle, dict) else None
            candidate_sha = payload.get("commit") if isinstance(payload, dict) else None
            remote_checks = payload.get("remote_checks") if isinstance(payload, dict) else None
            completed_checks = remote_checks.get("checks") if isinstance(remote_checks, dict) else None
            test_publication = payload.get("test_publication") if isinstance(payload, dict) else None
            test_cleanup = payload.get("test_branch_cleanup") if isinstance(payload, dict) else None
            pushed_sha = row.get("pushed_sha")
            if not isinstance(cycle, dict):
                continue
            if (
                isinstance(seconds, bool) or not isinstance(seconds, (int, float))
                or not math.isfinite(float(seconds)) or seconds <= 0
                or isinstance(wall_minutes, bool) or not isinstance(wall_minutes, (int, float))
                or not math.isfinite(float(wall_minutes)) or wall_minutes <= 0
                or not isinstance(candidate_sha, str) or len(candidate_sha) != 40
                or candidate_sha != pushed_sha
                or not isinstance(completed_checks, dict) or len(completed_checks) < 4
                or any(not isinstance(item, dict) or not item.get("run_id")
                       or item.get("conclusion") != "success" for item in completed_checks.values())
                or payload.get("test_evolution") is not True
                or not isinstance(test_publication, dict) or test_publication.get("verified") is not True
                or not isinstance(test_cleanup, dict) or test_cleanup.get("verified") is not True
                or payload.get("global_evolution_enabled") is not False
            ):
                malformed += 1
                continue
            samples.append({
                "candidate_sha": candidate_sha,
                "seconds": float(seconds),
                "wall_minutes": float(wall_minutes),
                "created_at": row.get("created_at"),
                "status": row.get("status"),
                "remote_check_count": len(completed_checks),
                "remote_run_ids": [item.get("run_id") for item in completed_checks.values()],
            })
        except (TypeError, ValueError, AttributeError):
            malformed += 1
    ordered = sorted(item["wall_minutes"] for item in samples)
    p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1) if ordered else 0
    return {
        "task": "TRACE T0-07",
        "status": "measured" if samples else "pending_observation",
        "scope": "isolated test candidate generation, baseline validation, T2-03, independent Critic, candidate validation, exact-SHA remote required checks and verified disposable-branch cleanup",
        "sample_count": len(samples),
        "malformed_records": malformed,
        "total_wall_minutes": round(sum(ordered), 4),
        "total_remote_checks": sum(item["remote_check_count"] for item in samples),
        "median_wall_minutes": round(statistics.median(ordered), 4) if ordered else None,
        "p95_wall_minutes": round(ordered[p95_index], 4) if ordered else None,
        "max_wall_minutes": round(max(ordered), 4) if ordered else None,
        "samples": samples[-20:],
        "verification_runs_per_week": OWNER_VERIFICATION_RUNS_PER_WEEK,
        "limitations": (
            [] if samples else [
                "No complete candidate verification cycle has been observed.",
                "Evolution remains disabled; T0-05 synthetic enumeration and the prior 4.67 runner-minute remote-gate lower bound are not substitutes.",
            ]
        ) + ["D-5 owner budget: 100 verification runs per week (owner, 2026-12-12); it is a budget, not a measured cost."],
        "evolution_authority": False,
    }


def verification_cycle_cost_report():
    with connect() as db:
        rows = db.execute(
            """SELECT status,verdict_json,created_at,pushed_sha FROM evolution_ledger
               WHERE verdict_json IS NOT NULL ORDER BY created_at DESC LIMIT 500"""
        ).fetchall()
    return summarize_verification_cycles([dict(row) for row in rows])
