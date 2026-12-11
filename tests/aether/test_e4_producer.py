"""CG-09: deterministic E4 evidence producer (shadow mode)."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from aether.core import e4_producer
from aether.core.e4_producer import (
    interleaved_schedule, run_interleaved, sign_test_p_value, summarize_measurements,
)
from aether.core.publication_gate import evaluate_publication_gate

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime.now(timezone.utc).isoformat()
# Deterministic jitter, alternating sign so the same-code control has no systematic direction.
JITTER = [0.004, -0.006, 0.003, -0.002, 0.005, -0.004, 0.001, -0.003, 0.002]


def fake_measure(candidate_factor, control_factor=1.0, tests_ok=True, correctness="same"):
    def measure(arm, pair):
        base = 10.0 * (1 + JITTER[pair % len(JITTER)])
        factor = {"baseline": 1.0, "candidate": candidate_factor, "control": control_factor}[arm]
        control_jitter = 1 + (JITTER[(pair + 3) % len(JITTER)] if arm == "control" else 0.0)
        return {"metric": base * factor * control_jitter, "tests_ok": tests_ok, "correctness": correctness}
    return measure


def summarize(observations, **kwargs):
    kwargs.setdefault("direction", "lower_is_better")
    kwargs.setdefault("min_effect", 0.05)
    return summarize_measurements(observations, created_at=NOW, **kwargs)


def test_schedule_is_counterbalanced_and_deterministic():
    order = interleaved_schedule(4)
    assert [step["arm"] for step in order[:6]] == ["baseline", "candidate", "control", "control", "candidate", "baseline"]
    assert order == interleaved_schedule(4)
    firsts = [order[index * 3]["arm"] for index in range(4)]
    assert firsts.count("baseline") == firsts.count("control") == 2
    with pytest.raises(ValueError):
        interleaved_schedule(0)


def test_exact_sign_test_values():
    assert sign_test_p_value(7, 7) == pytest.approx(1 / 128)
    assert sign_test_p_value(6, 7) == pytest.approx(8 / 128)
    assert sign_test_p_value(0, 7) == 1.0


def test_clear_improvement_produces_e4_that_passes_the_publication_gate():
    report = summarize(run_interleaved(fake_measure(0.8), pairs=7))
    assert report["status"] == "e4_produced", report["reason"]
    assert report["mode"] == "shadow" and report["evolution_authority"] is False
    measurements = report["measurements"]
    assert measurements["interleaved_runs"] == 7
    assert measurements["effect"] == pytest.approx(0.2, abs=0.01)
    assert measurements["effect"] > measurements["noise_floor"]
    assert len(report["evidence"]) == 3 and all(item["class"] == "E4" for item in report["evidence"])
    decision = evaluate_publication_gate(report["evidence"], measurements)
    assert decision["publication_gate_passed"] is True, decision


def test_same_inputs_give_identical_reports():
    observations = run_interleaved(fake_measure(0.8), pairs=7)
    assert summarize(observations) == summarize(list(observations))


@pytest.mark.parametrize("case,reason_part", [
    ("no_effect", "interleaved_paired_effect"),
    ("tests_fail", "interleaved_paired_effect"),
    ("biased_control", "same_code_control"),
])
def test_unconvincing_measurements_produce_no_e4(case, reason_part):
    measure = {
        "no_effect": fake_measure(1.0),
        "tests_fail": fake_measure(0.8, tests_ok=False),
        "biased_control": fake_measure(0.8, control_factor=0.9),
    }[case]
    report = summarize(run_interleaved(measure, pairs=7))
    assert report["status"] == "rejected" and reason_part in report["reason"]
    assert report["evidence"] == []
    assert evaluate_publication_gate(report["evidence"], report["measurements"])["publication_gate_passed"] is False


def test_changed_correctness_output_blocks_e4():
    def measure(arm, pair):
        result = fake_measure(0.8)(arm, pair)
        return {**result, "correctness": "different" if arm == "candidate" else "same"}
    report = summarize(run_interleaved(measure, pairs=7))
    assert report["measurements"]["correctness_unchanged"] is False
    assert report["status"] == "rejected"


def test_higher_is_better_direction_is_respected():
    faster = run_interleaved(fake_measure(1.25), pairs=7)
    assert summarize(faster, direction="higher_is_better")["status"] == "e4_produced"
    assert summarize(run_interleaved(fake_measure(1.25), pairs=7))["status"] == "rejected"


def test_fail_closed_inputs():
    good = run_interleaved(fake_measure(0.8), pairs=7)
    assert summarize(run_interleaved(fake_measure(0.8), pairs=6))["reason"] == "too_few_interleaved_runs"
    assert summarize(good[:-1])["reason"] == "incomplete_pair"
    assert summarize(good + [good[0]])["reason"] == "duplicate_observation"
    assert summarize(good, direction="sideways")["reason"] == "direction_invalid"
    assert summarize(good, min_effect=-1)["reason"] == "min_effect_invalid"
    assert summarize([])["reason"] == "observations_missing"
    broken = [dict(item, metric=float("nan")) if index == 4 else item for index, item in enumerate(good)]
    assert summarize(broken)["reason"] == "metric_missing_or_non_positive"


def test_crashing_measurement_is_recorded_not_dropped():
    def measure(arm, pair):
        if arm == "candidate" and pair == 3:
            raise RuntimeError("boom")
        return fake_measure(0.8)(arm, pair)
    observations = run_interleaved(measure, pairs=7)
    assert len(observations) == 21
    assert observations[10]["error"] == "RuntimeError" and observations[10]["tests_ok"] is False
    assert summarize(observations)["reason"] == "metric_missing_or_non_positive"


def test_producer_is_shadow_only_and_not_wired_into_publication():
    evolution = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    assert "e4_producer" not in evolution
    assert "evaluate_publication_gate(None,None)" in evolution
    assert e4_producer.MODE == "shadow"
