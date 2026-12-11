import pytest

from aether.core.goals import (
    Goal,
    approve_research_goal,
    create_goal,
    propose_research_goal,
    rank_goals,
)
from aether.storage import db


def _goal(goal_id, kind, parents=(), value=0.5, uncertainty=0.2, budget=600):
    return Goal(
        id=goal_id,
        kind=kind,
        title=f"{kind} goal {goal_id}",
        rationale="A bounded, evidence-aware objective.",
        expected_value=value,
        uncertainty=uncertainty,
        budget_seconds=budget,
        stop_condition="Stop when the bounded check completes or budget expires.",
        safe_method="Read-only measurement and report.",
        parent_goal_ids=tuple(parents),
    )


def test_goal_hierarchy_is_strict_and_deterministic(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    owner = create_goal(_goal("owner-1", "owner"), owner_authorized=True)
    system = create_goal(_goal("system-1", "system", ("owner-1",)), owner_authorized=True)
    development = create_goal(_goal("dev-1", "development", ("system-1",)))
    research = propose_research_goal(
        "research-1", "Investigate a knowledge gap", "A grounded gap was observed.",
        0.99, 0.01, 120, "Stop after one bounded experiment.",
        "Read-only benchmark and evidence review.", ("dev-1",),
    )
    assert research["status"] == "proposed"
    assert research["execution_authorized"] is False
    ranked = rank_goals([research, development, system, owner])
    assert [goal["kind"] for goal in ranked] == [
        "owner", "system", "development", "research"
    ]


def test_research_goal_requires_parent_and_owner_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    with pytest.raises(ValueError, match="research_goal_requires_higher_level_parent"):
        create_goal(_goal("orphan-research", "research"))
    create_goal(_goal("owner-2", "owner"), owner_authorized=True)
    propose_research_goal(
        "research-2", "Study uncertainty", "A measured uncertainty remains.",
        0.7, 0.4, 300, "Stop after a single evidence-backed report.",
        "Read-only analysis.", ("owner-2",),
    )
    with pytest.raises(PermissionError, match="owner_authorization_required"):
        approve_research_goal("research-2")
    approved = approve_research_goal("research-2", owner_authorized=True)
    assert approved["status"] == "accepted"
    assert approved["execution_authorized"] is False


def test_owner_and_system_goals_require_owner_authorization(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    with pytest.raises(PermissionError, match="owner_authorization_required"):
        create_goal(_goal("owner-3", "owner"))
    create_goal(_goal("owner-3", "owner"), owner_authorized=True)
    with pytest.raises(PermissionError, match="owner_authorization_required"):
        create_goal(_goal("system-3", "system", ("owner-3",)))


def test_development_goal_must_descend_from_owner_or_system(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    with pytest.raises(ValueError, match="development_goal_requires_owner_or_system_parent"):
        create_goal(_goal("dev-orphan", "development"))


def test_goal_requires_budget_stop_condition_and_safe_method(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    invalid = Goal(
        id="invalid", kind="research", title="Gap", rationale="Why",
        expected_value=0.5, uncertainty=0.2, budget_seconds=0,
        stop_condition="", safe_method="", parent_goal_ids=(),
    )
    with pytest.raises(ValueError, match="goal_stop_condition_and_safe_method_required"):
        create_goal(invalid)
