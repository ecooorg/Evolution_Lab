from datetime import datetime, timedelta, timezone

from aether.core.motivation import assess_motivation
from aether.core.attention import rank_motivation_candidates
from aether.core.homeostasis import update_drives


def _signal(**changes):
    payload = {
        "id": "gap:module-a",
        "source": "grounding_ledger",
        "provenance": "measured",
        "evidence_class": "E1",
        "evidence_ids": ["evidence-1"],
        "observed_at": datetime(2026, 12, 8, tzinfo=timezone.utc).isoformat(),
        "status": "active",
        "noisy": False,
        "knowledge_gap": 0.8,
        "information_gain": 0.7,
        "prediction_error": 0.2,
        "novelty": 0.6,
        "goal_relevance": 0.9,
        "actionability": 0.8,
        "resource_cost": 0.2,
        "risk": 0.1,
        "evidence_quality": 0.9,
    }
    payload.update(changes)
    return payload


def test_evidence_backed_signal_is_normalized_and_shadow_only():
    now = datetime(2026, 12, 8, 1, tzinfo=timezone.utc)
    result = assess_motivation(_signal(), now=now)
    assert result["status"] == "eligible"
    assert 0.0 <= result["score"] <= 1.0
    assert result["score_mode"] == "shadow_only"
    assert result["evidence_ids"] == ["evidence-1"]


def test_hypothesis_only_or_e0_signal_is_rejected():
    assert assess_motivation(_signal(provenance="hypothesis"))["status"] == "rejected"
    assert assess_motivation(_signal(evidence_class="E0"))["status"] == "rejected"


def test_noisy_stale_and_expired_signals_do_not_affect_score():
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    assert assess_motivation(_signal(noisy=True), now=now)["reason"] == "noisy_measurement"
    assert assess_motivation(_signal(status="stale"), now=now)["reason"] == "stale_status"
    old = (now - timedelta(days=8)).isoformat()
    assert assess_motivation(_signal(observed_at=old), now=now)["reason"] == "expired_evidence"


def test_score_is_deterministic_and_penalizes_cost_and_risk():
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    base = assess_motivation(_signal(), now=now)
    costly = assess_motivation(_signal(resource_cost=1.0, risk=1.0), now=now)
    assert base["score"] == assess_motivation(_signal(), now=now)["score"]
    assert costly["score"] < base["score"]


def test_attention_ranking_is_stable_and_excludes_rejected_inputs():
    items = [
        {"id": "b", "status": "eligible", "score": 0.7},
        {"id": "a", "status": "eligible", "score": 0.7},
        {"id": "bad", "status": "rejected", "score": 1.0},
    ]
    assert [item["id"] for item in rank_motivation_candidates(items)] == ["a", "b"]


def test_allowlist_mastery_remains_separate_from_reverse_mastery():
    result = update_drives({"reverse_mastery": 0.4}, indexed_ratio=0.6, allowlist_ratio=0.9)
    assert result["reverse_mastery"] == 0.6
    assert result["allowlist_mastery"] == 0.9
    assert "allowlist_mastery" not in ("curiosity", "coherence", "efficiency", "reverse_mastery")
