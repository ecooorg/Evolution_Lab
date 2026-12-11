"""B4/CG-07: one deterministic fitness number in [0, 1] for a test-lane attempt, built only from measured evidence.

The score never grants authority and is not a gate. It summarises how far an attempt got and how strong its
sandbox evidence was, so ranking and the shadow outcome predictor can compare attempts on one scale:

* gate (0.4): 1.0 when the remote required checks passed, 0.5 when a candidate was published but not verified,
  0.0 when no candidate reached publication;
* ops (0.4): exact operation-count E4 (EV-07) is 1.0 when produced, otherwise the relative effect divided by the
  preregistered minimum effect, capped at 0.8 (a negative effect scores 0);
* wall (0.2): the same rule for wall-time E4, capped at 0.8 and only when the effect also exceeds the noise floor.

Unchanged correctness is a precondition: when the correctness fingerprint changed, the score is 0.0.
"""
import math

GATE_WEIGHT, OPS_WEIGHT, WALL_WEIGHT = 0.4, 0.4, 0.2
NOT_PROVEN_CAP = 0.8


def _number(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def _share(measurements, status, *, floor_matters):
    if status == "e4_produced":
        return 1.0
    effect = _number((measurements or {}).get("effect"))
    minimum = _number((measurements or {}).get("min_effect"))
    if effect is None or effect <= 0.0 or not minimum or minimum <= 0.0:
        return 0.0
    if floor_matters and effect <= (_number((measurements or {}).get("noise_floor")) or 0.0):
        return 0.0
    return min(NOT_PROVEN_CAP, effect / minimum * NOT_PROVEN_CAP)


def candidate_fitness(details):
    """Return ``{"score": float, "components": {...}}`` for an attempt ``details`` dict (never raises)."""
    details = details if isinstance(details, dict) else {}
    shadow = details.get("e4_shadow") if isinstance(details.get("e4_shadow"), dict) else {}
    ops = shadow.get("ops") if isinstance(shadow.get("ops"), dict) else {}
    wall = shadow.get("measurements") if isinstance(shadow.get("measurements"), dict) else {}
    ops_m = ops.get("measurements") if isinstance(ops.get("measurements"), dict) else {}
    remote = details.get("remote_checks") if isinstance(details.get("remote_checks"), dict) else {}
    if remote.get("ok") is True:
        gate = 1.0
    elif details.get("commit"):
        gate = 0.5
    else:
        gate = 0.0
    changed = wall.get("correctness_unchanged") is False or ops_m.get("correctness_unchanged") is False
    components = {
        "gate": gate,
        "ops": _share(ops_m, ops.get("status"), floor_matters=False),
        "wall": _share(wall, shadow.get("status"), floor_matters=True),
        "correctness_changed": changed,
    }
    score = 0.0 if changed else (GATE_WEIGHT * gate + OPS_WEIGHT * components["ops"] + WALL_WEIGHT * components["wall"])
    return {"score": round(score, 4), "components": components}
