"""Pre-registered, noise-aware prediction utilities for the shadow growth loop."""
from __future__ import annotations

import math
from statistics import median


def _finite_nonnegative(value, name):
    if isinstance(value, bool):
        raise ValueError(f"invalid_{name}")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid_{name}") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"invalid_{name}")
    return number


def estimate_noise(predicted_value, samples, threshold=0.10, min_samples=7, absolute_floor=100.0):
    """Use same-source dispersion when available, otherwise the registry noise floor."""
    predicted = _finite_nonnegative(predicted_value, "predicted_value")
    floor_ratio = _finite_nonnegative(threshold, "noise_threshold")
    floor_absolute = _finite_nonnegative(absolute_floor, "absolute_noise_floor")
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 1:
        raise ValueError("invalid_min_samples")
    clean = []
    for sample in samples or []:
        try:
            value = _finite_nonnegative(sample, "noise_sample")
        except ValueError:
            continue
        clean.append(value)
    noise_floor = max(floor_absolute, predicted * floor_ratio)
    if len(clean) >= min_samples:
        center = median(clean)
        mad = median(abs(value - center) for value in clean)
        robust_sigma = 1.4826 * mad
        source = "same_host_repo_code_mad"
    else:
        robust_sigma = 0.0
        source = "registry_noise_floor"
    sigma = max(noise_floor, robust_sigma)
    return {
        "predicted_sigma": round(sigma, 6),
        "noise_floor": round(noise_floor, 6),
        "noise_source": source,
        "sample_count": len(clean),
    }


def normalized_prediction_error(predicted_value, observed_value, predicted_sigma, noise_floor):
    """Return absolute forecast error normalized by measured noise, capped to [0, 1]."""
    predicted = _finite_nonnegative(predicted_value, "predicted_value")
    observed = _finite_nonnegative(observed_value, "observed_value")
    sigma = _finite_nonnegative(predicted_sigma, "predicted_sigma")
    floor = _finite_nonnegative(noise_floor, "noise_floor")
    denominator = max(sigma, floor, 1e-9)
    return round(min(1.0, abs(observed - predicted) / denominator), 6)


def expected_information_gain(prior_sigma, noise_sigma, samples=1):
    """Expected information gain, in nats, of `samples` independent Gaussian measurements.

    With prior standard deviation s and measurement noise n the posterior variance is
    1 / (1/s^2 + samples/n^2), so the gain is 0.5 * ln(1 + samples * s^2 / n^2). The value is
    deterministic and non-negative. It is a shadow ranking input only: it is not evidence and
    is not wired into live planning. Invalid or non-positive inputs return 0.0 (fail closed).
    """
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 1:
        return 0.0
    try:
        prior = _finite_nonnegative(prior_sigma, "prior_sigma")
        noise = _finite_nonnegative(noise_sigma, "noise_sigma")
    except ValueError:
        return 0.0
    if prior <= 0.0 or noise <= 0.0:
        return 0.0
    return round(0.5 * math.log1p(samples * (prior / noise) ** 2), 6)


def novelty_decay(repeat_count, decay=0.5, floor=0.05):
    """Deterministic geometric novelty decay for repeated target/metric observations."""
    if isinstance(repeat_count, bool) or not isinstance(repeat_count, int) or repeat_count < 0:
        raise ValueError("invalid_repeat_count")
    factor = _finite_nonnegative(decay, "novelty_decay")
    minimum = _finite_nonnegative(floor, "novelty_floor")
    if factor > 1 or minimum > 1:
        raise ValueError("novelty_parameters_out_of_range")
    return round(max(minimum, factor ** repeat_count), 6)
