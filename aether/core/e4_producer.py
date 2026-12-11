"""E4 evidence producer for the publication gate (NEXT.md CG-09), shadow mode.

The publication gate (``aether/core/publication_gate.py``) needs measured, same-session evidence about an
executed candidate. This module produces it from repeated, interleaved measurements:

* ``interleaved_schedule`` gives a deterministic counterbalanced order (ABBA blocks) of baseline (A),
  candidate (B) and a same-code control (A') so drift and warm-up effects cancel instead of biasing one arm.
* ``run_interleaved`` executes caller-supplied measurement callables in that order. It never runs a model,
  never touches the network by itself and records every observation it receives.
* ``summarize_measurements`` turns the observations into the exact ``measurements`` dictionary that
  ``evaluate_publication_gate`` reads, plus E4 evidence items. Statistics are deterministic and
  dependency-free: paired relative differences, their median as the effect, a noise floor from the
  same-code control (A versus A'), an exact one-sided sign test and a control check for systematic bias.

Fail closed: any missing, non-finite or mismatched observation, a failed test run, a changed correctness
metric, too few pairs or an effect inside the noise floor yields no E4 evidence. The module grants no
authority: it is not wired into ``evolution.py`` (``mode`` is ``shadow``) and it changes no threshold,
allowlist or ``evolution_enabled``. Activating it is a separate, observed change.
"""
import hashlib
import json
import math

from aether.core.publication_gate import MIN_INTERLEAVED_RUNS

MODE = "shadow"
SIGN_TEST_ALPHA = 0.05
NOISE_FLOOR_QUANTILE = 0.9
ARMS = ("baseline", "candidate", "control")
_DIRECTIONS = ("lower_is_better", "higher_is_better")


def interleaved_schedule(pairs):
    """Return a deterministic counterbalanced run order for ``pairs`` baseline/candidate/control triples.

    Even blocks run baseline, candidate, control; odd blocks run control, candidate, baseline. Every arm
    therefore occupies the first and the last slot equally often over two blocks.
    """
    if isinstance(pairs, bool) or not isinstance(pairs, int) or pairs < 1:
        raise ValueError("pairs_must_be_positive_int")
    order = []
    for index in range(pairs):
        arms = ARMS if index % 2 == 0 else tuple(reversed(ARMS))
        order.extend({"pair": index, "arm": arm} for arm in arms)
    return order


def run_interleaved(measure, pairs=MIN_INTERLEAVED_RUNS):
    """Run ``measure(arm, pair)`` in the interleaved order and return the observations.

    ``measure`` must return a dict with ``metric`` (number), ``tests_ok`` (bool) and optionally
    ``correctness`` (a JSON-serialisable fingerprint of correctness outputs). Exceptions are recorded as
    failed observations instead of escaping, so a crash can never look like a missing (ignorable) run.
    """
    observations = []
    for slot, step in enumerate(interleaved_schedule(pairs)):
        try:
            result = measure(step["arm"], step["pair"])
        except Exception as exc:  # recorded, never swallowed silently
            result = {"metric": None, "tests_ok": False, "error": type(exc).__name__}
        if not isinstance(result, dict):
            result = {"metric": None, "tests_ok": False, "error": "non_dict_result"}
        observations.append({**result, "pair": step["pair"], "arm": step["arm"], "slot": slot})
    return observations


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _median(values):
    ordered = sorted(values)
    middle = len(ordered) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def _quantile(values, q):
    """Nearest-rank quantile (deterministic, no interpolation)."""
    ordered = sorted(values)
    rank = max(1, math.ceil(q * len(ordered)))
    return ordered[rank - 1]


def sign_test_p_value(successes, trials):
    """Exact one-sided binomial sign-test p-value P(X >= successes | n=trials, p=0.5)."""
    if trials <= 0 or successes < 0 or successes > trials:
        raise ValueError("invalid_sign_test_counts")
    return sum(math.comb(trials, k) for k in range(successes, trials + 1)) / 2 ** trials


def _digest(payload):
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _rejected(reason, **extra):
    return {"status": "rejected", "reason": reason, "measurements": None, "evidence": [], "mode": MODE,
            "evolution_authority": False, **extra}


def _pairs(observations):
    table = {}
    for item in observations:
        if not isinstance(item, dict) or item.get("arm") not in ARMS:
            return None, "observation_invalid"
        pair = item.get("pair")
        if isinstance(pair, bool) or not isinstance(pair, int):
            return None, "observation_invalid"
        slot = table.setdefault(pair, {})
        if item["arm"] in slot:
            return None, "duplicate_observation"
        slot[item["arm"]] = item
    if any(set(slot) != set(ARMS) for slot in table.values()):
        return None, "incomplete_pair"
    return [table[key] for key in sorted(table)], None


def summarize_measurements(observations, *, direction, min_effect, created_at, metric_name="wall_seconds"):
    """Summarise interleaved observations into publication-gate measurements and E4 evidence.

    Effects are relative improvements of the candidate over the baseline: positive means better in the
    preregistered ``direction``. ``created_at`` is passed in (UTC ISO-8601) so the output is reproducible.
    """
    if direction not in _DIRECTIONS:
        return _rejected("direction_invalid")
    min_effect = _number(min_effect)
    if min_effect is None or min_effect < 0:
        return _rejected("min_effect_invalid")
    if not isinstance(observations, list) or not observations:
        return _rejected("observations_missing")
    pairs, error = _pairs(observations)
    if error:
        return _rejected(error)
    if len(pairs) < MIN_INTERLEAVED_RUNS:
        return _rejected("too_few_interleaved_runs", interleaved_runs=len(pairs))
    sign = 1.0 if direction == "lower_is_better" else -1.0
    effects, control_effects = [], []
    tests_ok = True
    correctness = set()
    for slot in pairs:
        values = {arm: _number(slot[arm].get("metric")) for arm in ARMS}
        if any(value is None or value <= 0 for value in values.values()):
            return _rejected("metric_missing_or_non_positive")
        tests_ok = tests_ok and all(slot[arm].get("tests_ok") is True for arm in ARMS)
        correctness.update(
            json.dumps(slot[arm].get("correctness"), sort_keys=True, default=str) for arm in ARMS
        )
        effects.append(sign * (values["baseline"] - values["candidate"]) / values["baseline"])
        control_effects.append(sign * (values["baseline"] - values["control"]) / values["baseline"])
    effect = _median(effects)
    control_bias = _median(control_effects)
    noise_floor = _quantile([abs(value) for value in control_effects], NOISE_FLOOR_QUANTILE)
    wins = sum(1 for value in effects if value > noise_floor)
    p_value = sign_test_p_value(wins, len(effects))
    # Same-code control: A versus A' must show no systematic direction (two-sided exact sign test) and a
    # median bias inside the noise floor; an order or drift effect would make the control lean one way.
    control_up = sum(1 for value in control_effects if value > 0)
    control_down = sum(1 for value in control_effects if value < 0)
    control_tail = max(control_up, control_down)
    control_p_value = min(1.0, 2 * sign_test_p_value(control_tail, control_up + control_down)) if control_tail else 1.0
    same_code_control_ok = control_p_value > SIGN_TEST_ALPHA and abs(control_bias) <= noise_floor
    measurements = {
        "interleaved_runs": len(pairs),
        "effect": effect,
        "min_effect": min_effect,
        "noise_floor": noise_floor,
        "candidate_tests_ok": tests_ok,
        "correctness_unchanged": len(correctness) == 1,
        "same_code_control_ok": same_code_control_ok,
        "sign_test_wins": wins,
        "sign_test_p_value": p_value,
        "control_bias": control_bias,
        "control_sign_test_p_value": control_p_value,
        "metric": metric_name,
        "direction": direction,
    }
    input_hash = _digest({"observations": observations, "direction": direction, "metric": metric_name})
    checks = {
        "interleaved_paired_effect": tests_ok and measurements["correctness_unchanged"]
        and effect >= max(min_effect, noise_floor),
        "exact_sign_test": p_value <= SIGN_TEST_ALPHA,
        "same_code_control": same_code_control_ok,
    }
    evidence = [
        {"id": f"e4-{method}-{input_hash[7:19]}", "class": "E4", "quality": 1.0, "method": method,
         "input_hash": input_hash, "created_at": created_at, "trace_origin": "ANCHORED", "coverage": 1.0,
         "metric": metric_name, "mode": MODE}
        for method, passed in checks.items() if passed
    ]
    status = "e4_produced" if all(checks.values()) else "rejected"
    reason = "all_e4_checks_passed" if status == "e4_produced" else "failed:" + ",".join(
        name for name, passed in checks.items() if not passed
    )
    return {"status": status, "reason": reason, "measurements": measurements,
            "evidence": evidence if status == "e4_produced" else [], "checks": checks,
            "input_hash": input_hash, "mode": MODE, "evolution_authority": False}
