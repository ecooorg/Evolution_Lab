import pytest

from aether.core.trace_planner import expected_information_gain, shadow_plan_report


def test_perfect_measurement_reduces_binary_entropy_to_zero():
    confidence = 0.37
    gain = expected_information_gain(confidence, sensitivity=1.0, specificity=1.0)
    expected_entropy = -(
        confidence * __import__("math").log2(confidence)
        + (1 - confidence) * __import__("math").log2(1 - confidence)
    )
    assert gain == pytest.approx(expected_entropy)


def test_uninformative_measurement_has_zero_expected_information_gain():
    assert expected_information_gain(0.37, sensitivity=0.2, specificity=0.8) == pytest.approx(0.0)


def test_eig_is_bounded_by_prior_entropy_and_deterministic():
    for confidence in (0.0, 0.1, 0.5, 0.9, 1.0):
        gain = expected_information_gain(confidence, 0.8, 0.9)
        assert 0 <= gain <= 1
        assert gain == expected_information_gain(confidence, 0.8, 0.9)


def test_eig_cost_shadow_order_does_not_change_legacy_runtime_order():
    candidates = [
        {"id": "slow-low", "confidence": 0.5, "sensitivity": 0.6,
         "specificity": 0.6, "cost": 100, "legacy_priority": 0.9},
        {"id": "fast-high", "confidence": 0.5, "sensitivity": 0.95,
         "specificity": 0.95, "cost": 1, "legacy_priority": 0.2},
    ]
    report = shadow_plan_report(candidates)
    assert report["legacy_order"] == ["slow-low", "fast-high"]
    assert report["eig_order"] == ["fast-high", "slow-low"]
    assert report["runtime_order"] == report["legacy_order"]
    assert report["would_change_order"] is True
    assert report["runtime_blocking"] is False
    assert report["evolution_authority"] is False


def test_shadow_plan_is_order_stable_for_equal_scores():
    candidates = [
        {"id": "a", "confidence": 0.5, "sensitivity": 0.8,
         "specificity": 0.8, "cost": 1},
        {"id": "b", "confidence": 0.5, "sensitivity": 0.8,
         "specificity": 0.8, "cost": 1},
    ]
    assert shadow_plan_report(candidates)["eig_order"] == ["a", "b"]


@pytest.mark.parametrize("confidence", [-0.1, 1.1, float("nan"), True])
def test_eig_rejects_invalid_probabilities(confidence):
    with pytest.raises(ValueError):
        expected_information_gain(confidence, 0.8, 0.8)


def test_shadow_plan_rejects_nonpositive_cost_and_duplicate_ids():
    with pytest.raises(ValueError, match="invalid_cost"):
        shadow_plan_report([{
            "id": "bad", "confidence": 0.5, "sensitivity": 0.8,
            "specificity": 0.8, "cost": 0,
        }])
    with pytest.raises(ValueError, match="candidate_id_missing_or_duplicate"):
        shadow_plan_report([
            {"id": "same", "confidence": 0.5, "sensitivity": 0.8, "specificity": 0.8, "cost": 1},
            {"id": "same", "confidence": 0.5, "sensitivity": 0.8, "specificity": 0.8, "cost": 1},
        ])
