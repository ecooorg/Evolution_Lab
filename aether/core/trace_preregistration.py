"""TRACE T2-02 immutable prediction pre-registration and provenance chain."""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

from aether.core.metrics import load_metric_registry
from aether.storage.db import connect

_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")
_PATH_PART = re.compile(r"^[A-Za-z0-9_.-]+$")


def _canonical(record):
    return json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _valid_relative_path(value):
    if not isinstance(value, str) or not value or len(value) > 1024 or "\\" in value:
        return False
    parts = value.split("/")
    return (
        not value.startswith("/")
        and len(parts) >= 2
        and all(part not in {"", ".", ".."} and _PATH_PART.fullmatch(part) for part in parts)
    )


def _valid_sha(value):
    return isinstance(value, str) and _SHA40.fullmatch(value) is not None


def _valid_git_commit(commit_sha, repo_root):
    if not _valid_sha(commit_sha):
        return False
    try:
        result = subprocess.run(
            ["git", "cat-file", "-e", commit_sha + "^{commit}"],
            cwd=Path(repo_root), capture_output=True, text=True,
            timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def register_prediction(
    candidate_hash,
    target_path,
    metric_ids,
    direction,
    min_effect,
    noise_floor,
    correctness_metric_ids,
    stop_rule,
    commit_sha,
    repo_root=None,
    now=None,
):
    """Persist an immutable, metric-registered prediction before candidate application."""
    if not isinstance(candidate_hash, str) or not _SHA256.fullmatch(candidate_hash):
        raise ValueError("invalid_candidate_hash")
    if not _valid_relative_path(target_path):
        raise ValueError("invalid_target_path")
    if not isinstance(metric_ids, list) or not metric_ids or len(metric_ids) > 8:
        raise ValueError("invalid_metric_ids")
    if any(not isinstance(item, str) for item in metric_ids):
        raise ValueError("invalid_metric_ids")
    if len(set(metric_ids)) != len(metric_ids):
        raise ValueError("duplicate_metric_ids")
    if not isinstance(correctness_metric_ids, list) or len(correctness_metric_ids) > 8:
        raise ValueError("invalid_correctness_metric_ids")
    if any(not isinstance(item, str) for item in correctness_metric_ids):
        raise ValueError("invalid_correctness_metric_ids")
    if len(set(correctness_metric_ids)) != len(correctness_metric_ids):
        raise ValueError("duplicate_correctness_metric_ids")
    if not isinstance(stop_rule, str) or not stop_rule.strip() or len(stop_rule) > 500:
        raise ValueError("invalid_stop_rule")
    if isinstance(min_effect, bool) or not isinstance(min_effect, (int, float)) or not math.isfinite(float(min_effect)) or not 0 <= min_effect <= 1:
        raise ValueError("invalid_min_effect")
    if isinstance(noise_floor, bool) or not isinstance(noise_floor, (int, float)) or not math.isfinite(float(noise_floor)) or not 0 <= noise_floor <= 1:
        raise ValueError("invalid_noise_floor")

    registry = load_metric_registry()
    selected = [registry.get(metric_id) for metric_id in metric_ids]
    if any(item is None for item in selected):
        raise ValueError("no_registered_metric")
    directions = {item.get("direction") for item in selected}
    if len(directions) != 1 or direction not in directions:
        raise ValueError("metric_direction_mismatch")
    correctness = [registry.get(metric_id) for metric_id in correctness_metric_ids]
    if any(item is None or item.get("kind") != "correctness" for item in correctness):
        raise ValueError("invalid_correctness_metric")
    if any(item.get("kind") == "correctness" for item in selected):
        raise ValueError("correctness_metrics_must_be_listed_separately")

    root = Path(repo_root or Path(__file__).resolve().parents[2])
    if not _valid_git_commit(commit_sha, root):
        raise ValueError("prediction_commit_not_found")
    timestamp = now or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    created_at = timestamp.astimezone(timezone.utc).isoformat()
    prediction_id = "pred_" + uuid.uuid4().hex

    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT hash FROM predictions ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        prev_hash = previous["hash"] if previous else "0" * 64
        record = {
            "id": prediction_id,
            "candidate_hash": candidate_hash,
            "target_path": target_path,
            "metric_ids": metric_ids,
            "direction": direction,
            "min_effect": float(min_effect),
            "noise_floor": float(noise_floor),
            "correctness_metric_ids": correctness_metric_ids,
            "stop_rule": stop_rule.strip(),
            "created_at": created_at,
            "commit_sha": commit_sha,
        }
        digest = hashlib.sha256(
            prev_hash.encode("ascii") + _canonical(record).encode("utf-8")
        ).hexdigest()
        db.execute(
            """INSERT INTO predictions(
                id,candidate_hash,target_path,metric_ids_json,direction,min_effect,
                noise_floor,correctness_ids_json,stop_rule,created_at,commit_sha,prev_hash,hash
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                prediction_id, candidate_hash, target_path,
                json.dumps(metric_ids, separators=(",", ":")), direction,
                float(min_effect), float(noise_floor),
                json.dumps(correctness_metric_ids, separators=(",", ":")),
                stop_rule.strip(), created_at, commit_sha, prev_hash, digest,
            ),
        )
    return {
        "status": "preregistered",
        "prediction_id": prediction_id,
        "hash": digest,
        "prev_hash": prev_hash,
        "commit_sha": commit_sha,
        "immutable": True,
        "candidate_applied": False,
        "evolution_authority": False,
    }


def verify_prediction_chain(limit=10000):
    """Verify the complete bounded append-only prediction hash chain."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10000:
        raise ValueError("invalid_prediction_chain_limit")
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM predictions ORDER BY rowid ASC LIMIT ?", (limit + 1,)
        ).fetchall()
    if len(rows) > limit:
        return {"status": "incomplete", "verified": False, "reason": "chain_limit_exceeded"}
    previous_hash = "0" * 64
    for row in rows:
        try:
            metric_ids = json.loads(row["metric_ids_json"] or "[]")
            correctness_ids = json.loads(row["correctness_ids_json"] or "[]")
            if not isinstance(metric_ids, list) or not isinstance(correctness_ids, list):
                raise ValueError("invalid_metric_lists")
            record = {
                "id": row["id"],
                "candidate_hash": row["candidate_hash"],
                "target_path": row["target_path"],
                "metric_ids": metric_ids,
                "direction": row["direction"],
                "min_effect": float(row["min_effect"]),
                "noise_floor": float(row["noise_floor"]),
                "correctness_metric_ids": correctness_ids,
                "stop_rule": row["stop_rule"],
                "created_at": row["created_at"],
                "commit_sha": row["commit_sha"],
            }
            expected = hashlib.sha256(
                previous_hash.encode("ascii") + _canonical(record).encode("utf-8")
            ).hexdigest()
        except (TypeError, ValueError, KeyError, OverflowError):
            return {"status": "invalid", "verified": False, "reason": "malformed_prediction"}
        if row["prev_hash"] != previous_hash or row["hash"] != expected:
            return {
                "status": "invalid", "verified": False,
                "reason": "prediction_hash_chain_mismatch", "prediction_id": row["id"],
            }
        previous_hash = row["hash"]
    return {
        "status": "verified",
        "verified": True,
        "prediction_count": len(rows),
        "head_hash": previous_hash if rows else None,
    }


def verify_prediction_ancestor(prediction_commit_sha, candidate_commit_sha, repo_root=None):
    """Enforce PR-2: the pre-registration commit must be an ancestor of the candidate."""
    if not _valid_sha(prediction_commit_sha) or not _valid_sha(candidate_commit_sha):
        return {"status": "rejected", "is_ancestor": False, "reason": "invalid_commit_sha"}
    if prediction_commit_sha == candidate_commit_sha:
        return {"status": "rejected", "is_ancestor": False, "reason": "candidate_must_follow_preregistration"}
    root = Path(repo_root or Path(__file__).resolve().parents[2])
    if not _valid_git_commit(prediction_commit_sha, root) or not _valid_git_commit(candidate_commit_sha, root):
        return {"status": "undetermined", "is_ancestor": False, "reason": "commit_not_found"}
    try:
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", prediction_commit_sha, candidate_commit_sha],
            cwd=root, capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "undetermined", "is_ancestor": False, "reason": "git_check_failed"}
    if result.returncode == 0:
        return {"status": "verified", "is_ancestor": True, "reason": "prediction_is_ancestor"}
    if result.returncode == 1:
        return {"status": "rejected", "is_ancestor": False, "reason": "prediction_not_ancestor"}
    return {"status": "undetermined", "is_ancestor": False, "reason": "git_check_failed"}


def load_prediction_record(prediction_id):
    """Read one immutable prediction record without exposing mutable database state."""
    if not isinstance(prediction_id, str) or not prediction_id.startswith("pred_"):
        return None
    with connect() as db:
        row = db.execute(
            "SELECT * FROM predictions WHERE id = ?", (prediction_id,)
        ).fetchone()
    if row is None:
        return None
    try:
        metric_ids = json.loads(row["metric_ids_json"] or "[]")
        correctness_ids = json.loads(row["correctness_ids_json"] or "[]")
        if not isinstance(metric_ids, list) or not metric_ids:
            return None
        if not isinstance(correctness_ids, list):
            return None
        return {
            "id": row["id"],
            "candidate_hash": row["candidate_hash"],
            "target_path": row["target_path"],
            "metric_ids": metric_ids,
            "direction": row["direction"],
            "correctness_metric_ids": correctness_ids,
            "commit_sha": row["commit_sha"],
            "hash": row["hash"],
            "prev_hash": row["prev_hash"],
        }
    except (TypeError, ValueError, KeyError):
        return None


def candidate_intent_hash(hypothesis):
    """Hash the immutable research intent that must be registered before generation."""
    if hasattr(hypothesis, "model_dump"):
        hypothesis = hypothesis.model_dump()
    if not isinstance(hypothesis, dict):
        raise ValueError("invalid_candidate_intent")
    target = hypothesis.get("target_component")
    intervention = hypothesis.get("intervention")
    expected_effect = hypothesis.get("expected_effect")
    risks = hypothesis.get("risk_factors", [])
    metric_id = hypothesis.get("metric_id")
    min_effect = hypothesis.get("min_effect")
    stop_rule = hypothesis.get("stop_rule")
    if (
        not isinstance(target, str) or not target.strip()
        or not isinstance(intervention, str) or not intervention.strip()
        or not isinstance(expected_effect, str) or not expected_effect.strip()
        or not isinstance(risks, list) or any(not isinstance(item, str) for item in risks)
        or (metric_id is not None and not isinstance(metric_id, str))
        or (min_effect is not None and (
            isinstance(min_effect, bool) or not isinstance(min_effect, (int, float))
            or not math.isfinite(float(min_effect)) or not 0 <= min_effect <= 1
        ))
        or (stop_rule is not None and (
            not isinstance(stop_rule, str) or not stop_rule.strip() or len(stop_rule) > 500
        ))
    ):
        raise ValueError("invalid_candidate_intent")
    payload = {
        "target_component": target,
        "intervention": intervention,
        "expected_effect": expected_effect,
        "metric_id": metric_id,
        "risk_factors": risks,
        "min_effect": float(min_effect) if min_effect is not None else None,
        "stop_rule": stop_rule.strip() if isinstance(stop_rule, str) else None,
    }
    return "sha256:" + hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
