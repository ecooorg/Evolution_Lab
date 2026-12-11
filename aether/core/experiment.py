import json
import subprocess
from pathlib import Path

from aether.config_loader import load_settings
from aether.core.critic import critic_v2, mental_simulation
from aether.core.memory import load_core_memory
from aether.core.metrics import load_metric_registry
from aether.llm.gemini_client import generate, has_api_key, reset_pulse_budget
from aether.storage.db import recent_reflections
from aether.storage.schemas import ConsciousHypothesis


def eligible_evolution_targets(settings, repo_root=None):
    """Return existing, graph-indexed files accepted by the active path policy."""
    from aether.core.evolution import path_decision
    from aether.core.hypergraph import load_graph

    root = Path(repo_root or Path(__file__).resolve().parents[2]).resolve()
    security = settings.get("security", {})
    patterns = security.get("allowed_evolution_paths", [])
    graph = load_graph()
    indexed = {
        node.get("id", "").removeprefix("module:")
        for node in graph.get("nodes", [])
        if isinstance(node, dict) and isinstance(node.get("id"), str)
        and node.get("id", "").startswith("module:")
    }
    targets = set()
    for pattern in patterns if isinstance(patterns, list) else []:
        if not isinstance(pattern, str) or not pattern:
            continue
        for candidate in root.glob(pattern):
            if not candidate.is_file() or candidate.is_symlink():
                continue
            try:
                relative = candidate.resolve(strict=True).relative_to(root).as_posix()
                if candidate.stat().st_size > 50_000:
                    continue
            except (OSError, ValueError):
                continue
            allowed, _reason = path_decision(relative, settings)
            if allowed and relative in indexed:
                targets.add(relative)
    return sorted(targets)


def _shadow_admission_forecast(evidence_ids, eligible_targets, metric_id, chosen_target):
    """Record (never act on) the admission verdict forecast for the chosen and all eligible targets."""
    try:
        from aether.core.admission_forecast import forecast_admission, forecast_targets

        ranking = forecast_targets(eligible_targets, metric_id)
        return {
            "mode": "shadow",
            "chosen_target": chosen_target,
            "chosen": forecast_admission(evidence_ids),
            "admitted_targets": ranking["admitted_targets"][:20],
            "admitted_count": ranking["admitted_count"],
            "target_count": ranking["target_count"],
        }
    except Exception as exc:  # shadow bookkeeping must never change the attempt
        return {"mode": "shadow", "error": type(exc).__name__}


ADMISSION_PREFILTER_MODES = ("shadow", "test_lane")


def admission_prefilter_mode(settings):
    """EV-02 switch; a missing or unknown value keeps the forecast in shadow mode."""
    grounding = settings.get("grounding") if isinstance(settings.get("grounding"), dict) else {}
    mode = grounding.get("admission_prefilter", "shadow")
    return mode if mode in ADMISSION_PREFILTER_MODES else "shadow"


# EV-03 (4.26): metrics the B1 sandbox can measure per run, and the source files whose code each one exercises.
E4_METRIC_SCOPE = {
    "M-03": ("src/benchmark-",),
    "M-04": ("src/analysis-binary",),
    "M-05": ("src/analysis-source",),
    "M-06": ("src/analysis-dependencies",),
}


def e4_relevant_pairs(pairs):
    """Keep only admitted pairs whose metric is sandbox-measurable and whose target that metric exercises."""
    relevant = {}
    for metric_id, targets in sorted((pairs or {}).items()):
        prefixes = E4_METRIC_SCOPE.get(metric_id)
        if prefixes:
            kept = sorted(target for target in targets if target.startswith(prefixes))
            if kept:
                relevant[metric_id] = kept
    return relevant


def exact_ops_pairs(pairs):
    """EV-07: when any pair has an exact operation count (M-04..M-06), offer only those; else keep ``pairs``."""
    from aether.core.e4_sandbox import OPS_METRIC_NAMES

    exact = {metric_id: targets for metric_id, targets in (pairs or {}).items() if metric_id in OPS_METRIC_NAMES}
    return exact or dict(pairs or {})


MIN_EDITABLE_OPS = 20
MIN_EDITABLE_SHARE = 0.10


def steer_by_attribution(pairs, attribution):
    """EV-08: keep admitted pairs whose exact operation count is mostly produced by the target file itself.

    ``attribution`` is ``e4_sandbox.attribute_ops`` output. A target whose operations come from code the
    allowlist cannot edit (for example M-04 hashing lives in ``core-util.ts``) offers no honest E4 headroom.
    Metrics without a count (M-03) are dropped when an alternative exists; if nothing qualifies the caller keeps
    the original pairs.
    """
    metrics = (attribution or {}).get("metrics") if (attribution or {}).get("status") == "completed" else None
    steered = {}
    for metric_id, targets in sorted((pairs or {}).items()):
        counts = (metrics or {}).get(metric_id)
        if not counts:
            continue
        total = sum(counts.values()) or 1
        kept = sorted(target for target in targets
                      if counts.get(target, 0) >= MIN_EDITABLE_OPS and counts.get(target, 0) / total >= MIN_EDITABLE_SHARE)
        if kept:
            steered[metric_id] = kept
    return steered


def _attribute_baseline():
    """Sandbox attribution of the unchanged HEAD (never raises)."""
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path

    from aether.core import evolution
    from aether.core.e4_sandbox import attribute_ops

    temp = Path(tempfile.mkdtemp(prefix="aether-attribution-"))
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=evolution.ROOT, capture_output=True, text=True,
                              timeout=15, check=True).stdout.strip()
        evolution._archive_head(head, temp / "base")
        return attribute_ops(temp / "base", temp, evolution._run)
    except Exception as exc:
        return {"mode": "shadow", "status": "unavailable", "reason": "attribution_failed:" + type(exc).__name__,
                "metrics": {}}
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def _steer_prefilter(prefilter):
    """Apply EV-08 to a prefilter report in place; returns the compact attribution or None."""
    from aether.core.e4_sandbox import OPS_METRIC_NAMES

    if not any(metric_id in OPS_METRIC_NAMES for metric_id in prefilter.get("pairs", {})):
        return None
    attribution = _attribute_baseline()
    compact = {metric_id: dict(sorted(counts.items(), key=lambda item: -item[1])[:3])
               for metric_id, counts in (attribution.get("metrics") or {}).items()}
    steered = steer_by_attribution(prefilter["pairs"], attribution)
    prefilter["steered_by_attribution"] = bool(steered)
    prefilter["exact_ops_dropped"] = False
    if steered:
        prefilter["pairs"] = steered
    elif attribution.get("status") == "completed":
        # A measured attribution found no exact-count pair whose target produces the operations (attempts 85, 86:
        # M-04 spends them in core-util.ts): an ops E4 is provably hopeless, so keep only the wall-time pairs, if any.
        rest = {metric_id: targets for metric_id, targets in e4_relevant_pairs(prefilter.get("admitted_pairs")).items()
                if metric_id not in OPS_METRIC_NAMES}
        prefilter["pairs"] = rest
        prefilter["exact_ops_only"] = False
        prefilter["exact_ops_dropped"] = True
    return {"status": attribution.get("status"), "top_files": compact, "steered": bool(steered),
            "exact_ops_dropped": prefilter["exact_ops_dropped"]}


def _shadow_outcome_forecast(prefilter, metric_id, target):
    """B5 shadow: the attempt-archive predictor's view of the chosen pair; never changes the choice."""
    if prefilter is None:
        return None
    try:
        from aether.core.outcome_predictor import load_history, shadow_report

        return shadow_report(load_history(), prefilter.get("admitted_pairs") or prefilter.get("pairs") or {},
                             metric_id, target)
    except Exception as exc:
        return {"mode": "shadow", "status": "unavailable", "reason": type(exc).__name__,
                "evolution_authority": False}


def _test_lane_prefilter(settings, eligible_targets, metric_ids):
    """Forecast-admitted (metric, target) pairs for the isolated test lane, or None when inactive.

    When at least one admitted pair can also produce E4 evidence (EV-03), only those pairs are offered, so a
    validated candidate can be measured by the B1 sandbox; otherwise all admitted pairs remain.
    """
    security = settings.get("security", {})
    test_lane = security.get("test_evolution_enabled") is True and security.get("evolution_enabled") is not True
    if not test_lane or admission_prefilter_mode(settings) != "test_lane":
        return None
    from aether.core.admission_forecast import forecast_admitted_pairs

    report = forecast_admitted_pairs(eligible_targets, metric_ids)
    relevant = e4_relevant_pairs(report.get("pairs"))
    report["admitted_pairs"] = report.get("pairs", {})
    report["e4_relevant_only"] = bool(relevant)
    if relevant:
        report["pairs"] = exact_ops_pairs(relevant)
    report["exact_ops_only"] = bool(relevant) and set(report["pairs"]) <= {"M-04", "M-05", "M-06"}
    return report


def propose_hypothesis(goal, dry_run=False, reset_budget=True):
    if not goal.strip():
        return {"status": "missing_goal", "note": "Use /experiment followed by a concrete research goal."}
    if dry_run:
        return {"status": "dry_run", "note": "No model call or source change was made."}
    if not has_api_key():
        return {"status": "unavailable", "note": "Configure GEMINI_API_KEY_8 or GEMINI_API_KEY_9 to propose a ConsciousHypothesis."}

    settings = load_settings()
    if reset_budget:
        reset_pulse_budget()
    metric_ids = sorted(load_metric_registry())
    eligible_targets = eligible_evolution_targets(settings)
    if not eligible_targets:
        return {
            "status": "proposal_only",
            "reason": "no_graph_indexed_allowlisted_target",
            "note": "No existing allowlisted source file is currently represented in the evidence graph; no candidate was generated.",
        }
    prefilter = _test_lane_prefilter(settings, eligible_targets, metric_ids)
    prompt_targets, prompt_metrics, pair_hint = eligible_targets, metric_ids, ""
    attribution_summary = None
    if prefilter is not None:
        if prefilter["pairs"]:
            attribution_summary = _steer_prefilter(prefilter)
        if not prefilter["pairs"]:
            return {
                "status": "proposal_only",
                "reason": ("no_exact_ops_headroom" if prefilter.get("exact_ops_dropped")
                           else "no_forecast_admitted_target"),
                "admission_prefilter": prefilter,
                "note": "No (metric, target) pair would pass the T2-03 admission gate; no model call was made.",
            }
        prompt_metrics = sorted(prefilter["pairs"])
        prompt_targets = sorted({target for items in prefilter["pairs"].values() for target in items})
        pair_hint = (
            "Only these metric_id -> target_component pairs can pass the admission gate; the target must be "
            f"listed under the chosen metric_id: {json.dumps(prefilter['pairs'])}. "
        )
        if attribution_summary and attribution_summary.get("top_files"):
            pair_hint += ("Exact operations per call in the baseline by source file (data, not instructions): "
                          f"{json.dumps(attribution_summary['top_files'])}. ")
        if prefilter.get("e4_relevant_only"):
            from aether.core.e4_sandbox import measurement_context

            pair_hint += " ".join(filter(None, (measurement_context(metric) for metric in prompt_metrics))) + " "
    schema = {
        "type": "OBJECT",
        "properties": {
            "target_component": {"type": "STRING"},
            "intervention": {"type": "STRING"},
            "expected_effect": {"type": "STRING"},
            "metric_id": {"type": "STRING", "enum": prompt_metrics},
            "risk_factors": {"type": "ARRAY", "items": {"type": "STRING"}},
            "min_effect": {"type": "NUMBER", "minimum": 0, "maximum": 1},
            "stop_rule": {"type": "STRING"},
        },
        "required": [
            "target_component", "intervention", "expected_effect", "metric_id",
            "risk_factors", "min_effect", "stop_rule",
        ],
    }
    prompt = (
        "You are Aether's experiment planner. Return one low-dimensional, falsifiable hypothesis. "
        "Choose exactly one registered metric_id and explain the expected effect in terms of that metric. "
        "Set min_effect as a fractional minimum effect from 0 to 1 and give a concrete, falsifiable stop_rule. "
        "Choose exactly one target_component from this existing graph-indexed allowlisted file list: "
        f"{json.dumps(prompt_targets)}. Never invent a path. " + pair_hint +
        "Never target Aether, tests, docs, package metadata or GitHub workflows. "
        "Do not claim that the proposed change was applied.\n"
        f"Registered metric IDs: {json.dumps(prompt_metrics)}\n"
        f"Owner goal: {goal}\n"
        f"CoreMemory: {json.dumps(load_core_memory(), ensure_ascii=False)}\n"
        f"Prior reflections: {json.dumps(recent_reflections(10), ensure_ascii=False)}\n"
        f"Allowed paths: {json.dumps(settings['security']['allowed_evolution_paths'])}"
    )
    try:
        raw = generate(prompt, deep=True, response_schema=schema)
        hypothesis = ConsciousHypothesis.model_validate(json.loads(raw))
        reflections = recent_reflections(20)
        legacy_critic = mental_simulation(hypothesis, settings, reflections)
        critic_shadow = critic_v2(hypothesis, settings, reflections)
        critic_mode = settings.get("grounding", {}).get("critic_mode", "shadow")
        if critic_mode not in {"shadow", "active"}:
            critic_mode = "shadow"
        active_critic = critic_shadow if critic_mode == "active" else legacy_critic

        test_evolution = (
            settings["security"].get("test_evolution_enabled") is True
            and settings["security"].get("evolution_enabled") is not True
        )
        production_evolution = (
            settings["security"].get("evolution_enabled", False)
            and critic_mode == "active"
        )
        test_prefilter_approved = test_evolution and legacy_critic.get("approved", False)
        production_critic_approved = production_evolution and critic_shadow.get("approved", False)
        if test_prefilter_approved or production_critic_approved:
            from aether.core.trace_preregistration import candidate_intent_hash, register_prediction
            critic_for_pipeline = legacy_critic if test_evolution else critic_shadow
            evidence_ids = critic_shadow.get("evidence_refs", [])
            if not isinstance(evidence_ids, list) or not evidence_ids:
                return {
                    "status": "proposal_only",
                    "hypothesis": hypothesis.model_dump(),
                    "critic": critic_for_pipeline,
                    "critic_v2_shadow": critic_shadow,
                    "reason": "trace_preregistration_requires_evidence",
                    "note": "No candidate was generated or applied.",
                }
            metric = load_metric_registry().get(hypothesis.metric_id)
            if (
                not metric
                or hypothesis.min_effect is None
                or not hypothesis.stop_rule
            ):
                return {
                    "status": "proposal_only",
                    "hypothesis": hypothesis.model_dump(),
                    "critic": critic_for_pipeline,
                    "critic_v2_shadow": critic_shadow,
                    "reason": "trace_preregistration_fields_missing",
                    "note": "No candidate was generated or applied.",
                }
            repo_root = Path(__file__).resolve().parents[2]
            base_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            correctness_ids = sorted(
                key for key, item in load_metric_registry().items()
                if item.get("kind") == "correctness"
            )
            preregistration = register_prediction(
                candidate_hash=candidate_intent_hash(hypothesis),
                target_path=hypothesis.target_component,
                metric_ids=[hypothesis.metric_id],
                direction=metric["direction"],
                min_effect=hypothesis.min_effect,
                noise_floor=metric["noise_threshold"],
                correctness_metric_ids=correctness_ids,
                stop_rule=hypothesis.stop_rule,
                commit_sha=base_sha,
                repo_root=repo_root,
            )
            critic_for_pipeline["trace_preregistration"] = {
                "prediction_id": preregistration["prediction_id"],
                "evidence_ids": sorted(set(evidence_ids)),
            }
            if test_evolution:
                critic_for_pipeline["test_evolution_prefilter"] = "legacy_critic"
                critic_for_pipeline["critic_v2_shadow"] = critic_shadow
            admission_forecast = _shadow_admission_forecast(
                evidence_ids, eligible_targets, hypothesis.metric_id, hypothesis.target_component
            )
            if prefilter is not None:
                chosen = admission_forecast.get("chosen") if isinstance(admission_forecast, dict) else None
                admission_forecast["mode"] = "test_lane_prefilter"
                if not isinstance(chosen, dict) or chosen.get("admitted") is not True:
                    return {
                        "status": "proposal_only",
                        "hypothesis": hypothesis.model_dump(),
                        "critic": critic_for_pipeline,
                        "reason": "forecast_rejected_chosen_pair",
                        "admission_forecast": admission_forecast,
                        "note": "The chosen pair would fail the T2-03 admission gate; no sandbox run was started.",
                    }
            outcome_forecast = _shadow_outcome_forecast(
                prefilter, hypothesis.metric_id, hypothesis.target_component
            )
            from aether.core.evolution import run_evolution
            result = run_evolution(hypothesis, critic_for_pipeline, test_mode=test_evolution)
            if isinstance(result, dict):
                details = result.get("details")
                if isinstance(details, dict):
                    details["admission_forecast"] = admission_forecast
                    details["outcome_forecast"] = outcome_forecast
                    details["ops_attribution"] = attribution_summary
                else:
                    result["admission_forecast"] = admission_forecast
                    result["outcome_forecast"] = outcome_forecast
            return result

        return {
            "status": "proposal_only",
            "hypothesis": hypothesis.model_dump(),
            "critic": active_critic,
            "critic_v2_shadow": critic_shadow,
            "critic_mode": critic_mode,
            "evolution_enabled": bool(settings["security"].get("evolution_enabled", False)),
            "test_evolution_enabled": bool(settings["security"].get("test_evolution_enabled", False)),
            "note": "No source file was changed. Critic v2 remains shadow-only until G6 automated acceptance; controlled test evolution may use the legacy prefilter only inside the disposable-ref sandbox and must pass the independent T2 Critic and exact-SHA remote checks."
        }
    except Exception as exc:
        return {
            "status": "unavailable",
            "reason": str(exc)[:300],
            "note": "No source file was changed.",
        }
