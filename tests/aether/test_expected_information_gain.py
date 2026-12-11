import math

import pytest

from aether.core.prediction import expected_information_gain


def test_known_value():
    assert expected_information_gain(1.0, 1.0, 1) == round(0.5 * math.log(2), 6)


def test_monotonic_in_samples_and_prior_over_noise():
    assert expected_information_gain(1, 1, 4) > expected_information_gain(1, 1, 1)
    assert expected_information_gain(2, 1) > expected_information_gain(1, 1)
    assert expected_information_gain(1, 2) < expected_information_gain(1, 1)


@pytest.mark.parametrize("args", [
    (0, 1, 1), (1, 0, 1), (-1, 1, 1), (1, 1, 0), (1, 1, -2), (1, 1, True), (1, 1, 1.5),
    (float("nan"), 1, 1), (float("inf"), 1, 1), ("x", 1, 1), (None, 1, 1),
])
def test_invalid_inputs_fail_closed(args):
    assert expected_information_gain(*args) == 0.0
