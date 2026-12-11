"""Hierarchical goal records; Research Goals are proposals, never action permissions."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone

from aether.storage.db import connect


GOAL_PRIORITY = {
    "owner": 4,
    "system": 3,
    "development": 2,
    "research": 1,
}


@dataclass(frozen=True)
class Goal:
    id: str
    kind: str
    title: str
    rationale: str
    expected_value: float
    uncertainty: float
    budget_seconds: int
    stop_condition: str
    safe_method: str
    parent_goal_ids: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()


def _validate_goal(goal):
    if goal.kind not in GOAL_PRIORITY:
        raise ValueError("invalid_goal_kind")
    if not goal.id or not goal.title.strip() or not goal.rationale.strip():
        raise ValueError("goal_identity_and_rationale_required")
    if not goal.stop_condition.strip() or not goal.safe_method.strip():
        raise ValueError("goal_stop_condition_and_safe_method_required")
    if isinstance(goal.budget_seconds, bool) or not isinstance(goal.budget_seconds, int):
        raise ValueError("invalid_goal_budget")
    if not 1 <= goal.budget_seconds <= 86400:
        raise ValueError("goal_budget_out_of_range")
    for name, value in (("expected_value", goal.expected_value), ("uncertainty", goal.uncertainty)):
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid_goal_{name}") from exc
        if isinstance(value, bool) or not math.isfinite(number) or not 0 <= number <= 1:
            raise ValueError(f"invalid_goal_{name}")
    if len(set(goal.parent_goal_ids)) != len(goal.parent_goal_ids):
        raise ValueError("duplicate_parent_goal")
    if len(set(goal.evidence_ids)) != len(goal.evidence_ids):
        raise ValueError("duplicate_goal_evidence")


def _decode(row):
    if row is None:
        return None
    result = dict(row)
    result["parent_goal_ids"] = json.loads(result.pop("parent_goal_ids_json") or "[]")
    result["evidence_ids"] = json.loads(result.pop("evidence_ids_json") or "[]")
    result["execution_authorized"] = bool(result["execution_authorized"])
    return result


def get_goal(goal_id):
    with connect() as db:
        row = db.execute("SELECT * FROM goal_records WHERE id=?", (goal_id,)).fetchone()
    return _decode(row)


def list_goals():
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM goal_records ORDER BY created_at,id"
        ).fetchall()
    return [_decode(row) for row in rows]


def create_goal(goal: Goal, owner_authorized=False):
    """Create a goal record; no goal created here carries execution authority."""
    _validate_goal(goal)
    if goal.kind in {"owner", "system"} and not owner_authorized:
        raise PermissionError("owner_authorization_required_for_owner_or_system_goal")
    parents = [get_goal(parent_id) for parent_id in goal.parent_goal_ids]
    if any(parent is None for parent in parents):
        raise ValueError("unknown_parent_goal")
    if goal.kind == "owner" and parents:
        raise ValueError("owner_goal_cannot_have_parent")
    if goal.kind == "system" and any(parent["kind"] != "owner" for parent in parents):
        raise ValueError("system_goal_parent_must_be_owner")
    if goal.kind == "development" and not any(
        parent["kind"] in {"owner", "system"} for parent in parents
    ):
        raise ValueError("development_goal_requires_owner_or_system_parent")
    if goal.kind == "research" and not any(
        parent["kind"] in {"owner", "system", "development"} for parent in parents
    ):
        raise ValueError("research_goal_requires_higher_level_parent")
    for parent in parents:
        if GOAL_PRIORITY[parent["kind"]] <= GOAL_PRIORITY[goal.kind]:
            raise ValueError("goal_parent_priority_must_be_higher")
        if parent["status"] not in {"active", "accepted"}:
            raise ValueError("goal_parent_not_active")
    if goal.evidence_ids:
        with connect() as db:
            found = {
                row["id"] for row in db.execute(
                    "SELECT id FROM evidence WHERE id IN (" +
                    ",".join("?" for _ in goal.evidence_ids) + ")",
                    list(goal.evidence_ids),
                ).fetchall()
            }
        if found != set(goal.evidence_ids):
            raise ValueError("unknown_goal_evidence")
    now = datetime.now(timezone.utc).isoformat()
    status = "proposed" if goal.kind == "research" else "active"
    with connect() as db:
        db.execute(
            """INSERT INTO goal_records(
                id,kind,title,rationale,expected_value,uncertainty,budget_seconds,
                stop_condition,safe_method,parent_goal_ids_json,evidence_ids_json,
                status,execution_authorized,created_at,updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)""",
            (
                goal.id, goal.kind, goal.title.strip(), goal.rationale.strip(),
                float(goal.expected_value), float(goal.uncertainty), goal.budget_seconds,
                goal.stop_condition.strip(), goal.safe_method.strip(),
                json.dumps(list(goal.parent_goal_ids)), json.dumps(list(goal.evidence_ids)),
                status, now, now,
            ),
        )
    return get_goal(goal.id)


def propose_research_goal(
    goal_id, title, rationale, expected_value, uncertainty, budget_seconds,
    stop_condition, safe_method, parent_goal_ids, evidence_ids=(),
):
    goal = Goal(
        id=goal_id,
        kind="research",
        title=title,
        rationale=rationale,
        expected_value=expected_value,
        uncertainty=uncertainty,
        budget_seconds=budget_seconds,
        stop_condition=stop_condition,
        safe_method=safe_method,
        parent_goal_ids=tuple(parent_goal_ids),
        evidence_ids=tuple(evidence_ids),
    )
    return create_goal(goal)


def approve_research_goal(goal_id, owner_authorized=False):
    if not owner_authorized:
        raise PermissionError("owner_authorization_required")
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        row = db.execute(
            "SELECT kind,status,parent_goal_ids_json FROM goal_records WHERE id=?",
            (goal_id,),
        ).fetchone()
        if row is None:
            raise ValueError("unknown_goal")
        if row["kind"] != "research" or row["status"] != "proposed":
            raise ValueError("goal_not_approvable_research_proposal")
        parent_ids = json.loads(row["parent_goal_ids_json"] or "[]")
        if parent_ids:
            marks = ",".join("?" for _ in parent_ids)
            parents = db.execute(
                f"SELECT status FROM goal_records WHERE id IN ({marks})", parent_ids
            ).fetchall()
            if len(parents) != len(parent_ids) or any(
                parent["status"] not in {"active", "accepted"} for parent in parents
            ):
                raise ValueError("goal_parent_not_active")
        db.execute(
            "UPDATE goal_records SET status='accepted',execution_authorized=0,updated_at=? WHERE id=?",
            (now, goal_id),
        )
    return get_goal(goal_id)


def rank_goals(goals=None):
    """Owner > System > Development > Research; scores only break ties within a level."""
    candidates = list(goals if goals is not None else list_goals())

    def key(goal):
        priority = GOAL_PRIORITY[goal["kind"]]
        score = (
            float(goal["expected_value"]) * (1.0 - float(goal["uncertainty"]))
            / max(1, int(goal["budget_seconds"]))
        )
        return (-priority, -score, str(goal["id"]))

    return sorted(candidates, key=key)
