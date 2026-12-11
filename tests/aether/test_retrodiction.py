import math

import pytest

from aether.skills.retrodiction import (
    evaluate_toy_history,
    generate_toy_history,
    run_toy_history,
)


def test_toy_history_generation_is_deterministic_and_explicitly_simulated():
    first = generate_toy_history(20261209, 8)
    second = generate_toy_history(20261209, 8)
    assert first == second
    assert first["origin"] == "SIMULATED"
    assert len(first["observations"]) == 16


def test_exact_posterior_enumerates_all_binary_histories_and_normalizes():
    result = run_toy_history(7, 12)["evaluation"]
    assert result["candidate_histories"] == 4096
    assert result["origin"] == "SIMULATED"
    assert result["normalization_error"] < 1e-12
    assert 0 <= result["posterior_true_state"] <= 1
    assert 0 <= result["exact_posterior_entropy_bits"] <= 12
    assert 0 <= result["di_proxy"] <= 1
    assert "not calibrated" in result["di_proxy_definition"]
    assert 0 <= result["hamming_error"] <= 12


def test_exact_posterior_is_repeatable_for_the_same_seed():
    first = run_toy_history(1234, 6)
    second = run_toy_history(1234, 6)
    assert first == second
    assert math.isclose(first["evaluation"]["normalization_error"], 0.0, abs_tol=1e-12)


def test_toy_world_rejects_out_of_bounds_and_unanchored_inputs():
    with pytest.raises(ValueError, match="between 1 and 12"):
        generate_toy_history(1, 13)
    with pytest.raises(ValueError, match="signed 64-bit"):
        generate_toy_history(1 << 80, 4)
    with pytest.raises(ValueError, match="signed 64-bit"):
        generate_toy_history(True, 4)
    history = generate_toy_history(1, 4)
    history["schema_version"] = 2
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_toy_history(history)
    history = generate_toy_history(1, 4)
    history["origin"] = "ANCHORED"
    with pytest.raises(ValueError, match="SIMULATED"):
        evaluate_toy_history(history)
    history = generate_toy_history(1, 4)
    history["observations"][0]["accuracy"] = 0.5
    with pytest.raises(ValueError, match="accuracy"):
        evaluate_toy_history(history)
