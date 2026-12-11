from datetime import datetime, timezone
from pathlib import Path

import pytest

from aether.core import trace_critic
from aether.core.publication_gate import evaluate_publication_gate
from aether.core.trace_uncertainty import (
    ADMISSION_PSI_LIMIT, STAKES_PSI_LIMITS, admission_decision,
)

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime.now(timezone.utc).isoformat()


def items(klass, count, quality=1.0):
    return [
        {"id": f"ev-{klass}-{i}", "class": klass, "quality": quality, "method": f"m{i}",
         "input_hash": "sha256:" + f"{i:064x}", "created_at": NOW, "trace_origin": "ANCHORED",
         "coverage": 1.0}
        for i in range(count)
    ]


def admission(monkeypatch, evidence, preregistered=True):
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: evidence)
    return trace_critic.evaluate_critic_trace_gate(
        [item["id"] for item in evidence], stakes="S3", metric_preregistered=preregistered, gate="admission"
    )


GOOD = {
    "candidate_tests_ok": True, "correctness_unchanged": True, "same_code_control_ok": True,
    "interleaved_runs": 7, "effect": 0.08, "min_effect": 0.05, "noise_floor": 0.02,
}


def test_stake_table_is_unchanged():
    assert STAKES_PSI_LIMITS == {"S0": 0.50, "S1": 0.30, "S2": 0.15, "S3": 0.10, "S4": 0.0}
    assert ADMISSION_PSI_LIMIT == 0.30


@pytest.mark.parametrize("klass,count", [("E1", 3), ("E3", 3), ("E3", 10)])
def test_admission_accepts_evidence_available_before_execution(monkeypatch, klass, count):
    report = admission(monkeypatch, items(klass, count))
    assert report["gate"] == "admission" and report["actionable"] is True
    assert report["reason"] == "shadow_gate_passed" and report["evolution_authority"] is False


def test_admission_rejects_weak_or_unregistered_evidence(monkeypatch):
    weak = admission(monkeypatch, items("E2", 5))
    assert weak["actionable"] is False and weak["reason"] in {
        "admission_psi_or_robustness_gate", "prior_sensitivity_undetermined"}
    assert admission(monkeypatch, items("E3", 5), preregistered=False)["actionable"] is False
    assert admission(monkeypatch, [])["reason"] == "no_evidence"


def test_admission_decision_boundaries_and_malformed_inputs():
    base = {"psi": 0.30, "undetermined": False, "confidence": 0.9, "robustness": 0.90,
            "metric_preregistered": True}
    assert admission_decision(base) is True
    assert admission_decision({**base, "psi": 0.3001}) is False
    assert admission_decision({**base, "robustness": 0.89}) is False
    assert admission_decision({**base, "confidence": 0.5}) is False
    assert admission_decision({**base, "undetermined": True}) is False
    assert admission_decision({**base, "undetermined": None}) is False
    for bad in (True, float("nan"), float("inf"), -0.1, 1.1, "0.2", None):
        assert admission_decision({**base, "psi": bad}) is False
    assert admission_decision(None) is False


def test_publication_gate_accepts_strong_measured_e4_evidence():
    report = evaluate_publication_gate(items("E4", 7), GOOD)
    assert report["publication_gate_passed"] is True
    assert report["evolution_authority"] is False and report["candidate_execution_authorized"] is False


@pytest.mark.parametrize("evidence,measurements,reason", [
    (None, None, "post_execution_evidence_missing"),
    (items("E3", 7), GOOD, "requires_only_e4_evidence_with_minimum_count"),
    (items("E4", 2), GOOD, "requires_only_e4_evidence_with_minimum_count"),
    (items("E4", 7) + items("E3", 1), GOOD, "requires_only_e4_evidence_with_minimum_count"),
    (items("E4", 7, 0.9), GOOD, "publication_psi_limit"),
    (items("E4", 7), {**GOOD, "candidate_tests_ok": False}, "candidate_tests_ok_not_true"),
    (items("E4", 7), {**GOOD, "correctness_unchanged": 1}, "correctness_unchanged_not_true"),
    (items("E4", 7), {**GOOD, "same_code_control_ok": None}, "same_code_control_ok_not_true"),
    (items("E4", 7), {**GOOD, "interleaved_runs": 6}, "too_few_interleaved_runs"),
    (items("E4", 7), {**GOOD, "interleaved_runs": True}, "too_few_interleaved_runs"),
    (items("E4", 7), {**GOOD, "effect": 0.049}, "effect_below_minimum_or_noise"),
    (items("E4", 7), {**GOOD, "effect": 0.06, "noise_floor": 0.07}, "effect_below_minimum_or_noise"),
    (items("E4", 7), {**GOOD, "effect": float("nan")}, "effect_inputs_invalid"),
    (items("E4", 7), {**GOOD, "min_effect": True}, "effect_inputs_invalid"),
])
def test_publication_gate_fails_closed(evidence, measurements, reason):
    report = evaluate_publication_gate(evidence, measurements)
    assert report["publication_gate_passed"] is False and report["reason"] == reason


def test_production_commit_is_preceded_by_the_publication_gate_and_test_lane_is_not():
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    gate_at = source.index("evaluate_publication_gate(None,None)")
    commit_at = source.index("commit_sha=commit_evolution(")
    test_publish_at = source.index("publish_test_candidate(worktree")
    assert test_publish_at < gate_at < commit_at
    assert "if test_mode:" in source[test_publish_at - 120:test_publish_at]


def test_trial_state_records_phase_timings_and_current_authorization():
    runner = (ROOT / "aether/scripts/run_test_evolution.py").read_text(encoding="utf-8")
    assert '"phase_timings": details.get("phase_timings")' in runner
    assert '"last_completed_phase"' in runner
    assert "2026-12-11-standing-authorization" in runner
    evolution = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    assert '"phase_timings":dict(phase_timings)' in evolution
