import pytest

from aether.core.prediction import (
    estimate_noise,
    normalized_prediction_error,
    novelty_decay,
)


def test_noise_floor_uses_registry_until_same_source_sample_minimum():
    sparse = estimate_noise(1000, [980, 1020, 990], threshold=0.10, min_samples=7)
    assert sparse["noise_source"] == "registry_noise_floor"
    assert sparse["noise_floor"] == 100
    assert sparse["predicted_sigma"] == 100
    stable = estimate_noise(1000, [990, 1000, 1010, 995, 1005, 1000, 990], min_samples=7)
    assert stable["noise_source"] == "same_host_repo_code_mad"
    assert stable["sample_count"] == 7
    assert stable["predicted_sigma"] >= stable["noise_floor"]


def test_prediction_error_is_normalized_by_noise_and_capped():
    assert normalized_prediction_error(1000, 1050, 100, 100) == 0.5
    assert normalized_prediction_error(1000, 1100, 100, 100) == 1.0
    assert normalized_prediction_error(1000, 1000, 100, 100) == 0.0


def test_novelty_decays_geometrically_with_a_floor():
    assert novelty_decay(0) == 1.0
    assert novelty_decay(1) == 0.5
    assert novelty_decay(2) == 0.25
    assert novelty_decay(20) == 0.05
    with pytest.raises(ValueError):
        novelty_decay(-1)
