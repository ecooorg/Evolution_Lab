"""Admission forecast for controlled evolution targets (EV-01 yield), shadow mode.

Attempts 58 (``48766506327``) and 62 (``48771521395``) spent a model call and a full sandbox baseline before
the T2-03 admission gate rejected them for leave-one-out robustness (two evidence items, robustness 0.83).
The admission decision depends only on the evidence the Critic attaches to a (target, metric) pair: the
target's graph evidence plus the fresh metric baseline evidence. This module evaluates exactly the
admission computation the gate uses (``trace_critic.evaluate_critic_trace_gate`` with ``gate="admission"``)
for each eligible target before any candidate exists.

Shadow mode: the forecast is recorded next to the attempt result and never changes which target is chosen,
what the planner sees, or any gate. It grants no authority. An active pre-filter is a separate change that
needs observed agreement between forecasts and real gate decisions.
"""
from aether.core.trace_critic import evaluate_critic_trace_gate

MODE = "shadow"


def _evidence_for(target, metric_id):
    from aether.core.critic import _fresh_metric_baseline, _graph_context

    refs = set()
    try:
        refs.update(item for item in _graph_context(target).get("evidence_ids", []) if isinstance(item, str))
    except Exception:
        pass
    try:
        baseline = _fresh_metric_baseline(metric_id)
    except Exception:
        baseline = None
    if isinstance(baseline, dict):
        refs.update(item for item in baseline.get("evidence_ids", []) if isinstance(item, str))
    return sorted(refs)


def forecast_admission(evidence_ids):
    """Return the admission verdict the T2-03 gate would compute for these evidence IDs."""
    ids = sorted({item for item in evidence_ids or [] if isinstance(item, str) and item})
    if not ids:
        return {"admitted": False, "reason": "no_evidence", "evidence_count": 0, "psi": None,
                "robustness": None, "confidence": None, "mode": MODE}
    trace = evaluate_critic_trace_gate(ids, stakes="S3", metric_preregistered=True, gate="admission")
    uncertainty = trace.get("uncertainty") if isinstance(trace.get("uncertainty"), dict) else {}
    family = uncertainty.get("family") if isinstance(uncertainty.get("family"), dict) else {}
    return {
        "admitted": trace.get("actionable") is True,
        "reason": trace.get("reason"),
        "evidence_count": trace.get("evidence_count", len(ids)),
        "psi": uncertainty.get("psi"),
        "robustness": trace.get("robustness"),
        "confidence": family.get("nominal"),
        "mode": MODE,
    }


def forecast_targets(targets, metric_id, evidence_lookup=None):
    """Forecast admission for every eligible target with the chosen metric; deterministic order."""
    lookup = evidence_lookup or _evidence_for
    rows = []
    for target in sorted({item for item in targets if isinstance(item, str)}):
        verdict = forecast_admission(lookup(target, metric_id))
        rows.append({"target": target, **verdict})
    admitted = [row["target"] for row in rows if row["admitted"]]
    return {"metric_id": metric_id, "targets": rows, "admitted_targets": admitted,
            "admitted_count": len(admitted), "target_count": len(rows), "mode": MODE,
            "evolution_authority": False}
