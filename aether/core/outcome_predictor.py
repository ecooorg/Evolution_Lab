"""B5/CG-08: shadow outcome predictor for (metric, target) pairs, learned from the attempt archive.

Each archived test-lane attempt carries compact ``features`` (target, metric, exact-ops and wall-time E4 status and
effects, fitness). ``predict`` shrinks per-pair statistics toward per-target and global ones (Beta-style, prior
strength ``PRIOR_STRENGTH``), so a pair with few attempts is judged mostly by its target and by the global rate.
``shadow_report`` ranks the admitted pairs and says whether the model would have chosen differently from the
hypothesis; it is recorded in the attempt details only. It changes no selection, gate or threshold, uses no
randomness and no new dependency, and it is not evidence.
"""
import json
from pathlib import Path

from aether.core.evolution_fitness import candidate_fitness

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / "aether" / "state" / "test_evolution_trial.json"
PRIOR_STRENGTH = 2.0
MODE = "shadow"


def attempt_features(record):
    """Compact features of one archived attempt record (the state file's top-level record), or None."""
    if not isinstance(record, dict):
        return None
    result = record.get("result") if isinstance(record.get("result"), dict) else {}
    details = result.get("details") if isinstance(result.get("details"), dict) else {}
    shadow = details.get("e4_shadow") if isinstance(details.get("e4_shadow"), dict) else {}
    target = record.get("target") or details.get("target")
    if not target:
        return None
    ops = shadow.get("ops") if isinstance(shadow.get("ops"), dict) else {}
    ops_m = ops.get("measurements") if isinstance(ops.get("measurements"), dict) else {}
    wall = shadow.get("measurements") if isinstance(shadow.get("measurements"), dict) else {}
    return {
        "target": str(target), "metric_id": shadow.get("metric_id"),
        "ops": ops.get("status"), "ops_effect": ops_m.get("effect"),
        "e4": shadow.get("status"), "e4_effect": wall.get("effect"),
        "fitness": candidate_fitness(details)["score"],
    }


def load_history(path=STATE):
    """Archived attempts with features, including the latest record that is not in ``attempt_history`` yet."""
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(record, dict):
        return []
    history = [item for item in record.get("attempt_history", []) if isinstance(item, dict)]
    known = {(item.get("attempt_count"), item.get("workflow_run_id")) for item in history}
    if (record.get("attempt_count"), record.get("workflow_run_id")) not in known:
        history.append({"attempt_count": record.get("attempt_count"), "status": record.get("status"),
                        "workflow_run_id": record.get("workflow_run_id"), "features": attempt_features(record)})
    return history


def _shrunk(successes, total, parent):
    return (successes + PRIOR_STRENGTH * parent) / (total + PRIOR_STRENGTH)


def predict(history, target, metric_id):
    """Smoothed estimates for one pair: P(test_validated), P(exact-ops E4) and expected fitness."""
    history = [item for item in history if isinstance(item, dict)]
    validated = lambda item: 1.0 if item.get("status") == "test_validated" else 0.0
    rows = [item for item in history if isinstance(item.get("features"), dict)]
    total = len(history)
    global_validated = (sum(validated(item) for item in history) + 1.0) / (total + 2.0)
    by_target = [item for item in rows if item["features"].get("target") == target]
    by_pair = [item for item in by_target if item["features"].get("metric_id") == metric_id]
    result = {"pair_n": len(by_pair), "target_n": len(by_target), "history_n": total}
    for name, getter, prior in (
        ("p_validated", validated, global_validated),
        ("p_ops_e4", lambda item: 1.0 if item["features"].get("ops") == "e4_produced" else 0.0, 0.05),
        ("expected_fitness", lambda item: float(item["features"].get("fitness") or 0.0), 0.2),
    ):
        level_target = _shrunk(sum(getter(item) for item in by_target), len(by_target), prior)
        level_pair = _shrunk(sum(getter(item) for item in by_pair), len(by_pair), level_target)
        result[name] = round(level_pair, 4)
    result["basis"] = "pair" if by_pair else "target" if by_target else "global"
    return result


def rank_pairs(history, pairs):
    """Pairs (``{metric: [targets]}``) ordered by expected fitness, exact-ops E4 odds, validation odds, name."""
    scored = []
    for metric_id, targets in sorted((pairs or {}).items()):
        for target in sorted(targets):
            scored.append({"metric_id": metric_id, "target": target, **predict(history, target, metric_id)})
    scored.sort(key=lambda row: (-row["expected_fitness"], -row["p_ops_e4"], -row["p_validated"],
                                 row["metric_id"], row["target"]))
    return scored


def shadow_report(history, pairs, metric_id, target):
    """Shadow comparison of the hypothesis' pair with the predictor's ranking; never changes the choice."""
    ranking = rank_pairs(history, pairs)
    chosen = next((index for index, row in enumerate(ranking)
                   if row["metric_id"] == metric_id and row["target"] == target), None)
    top = ranking[0] if ranking else None
    return {"mode": MODE, "evolution_authority": False, "history_n": len(history), "pair_count": len(ranking),
            "chosen_rank": chosen, "top": top,
            "would_change_choice": bool(top and chosen is not None and chosen != 0
                                        and (top["metric_id"], top["target"]) != (metric_id, target)),
            "chosen": ranking[chosen] if chosen is not None else None}
