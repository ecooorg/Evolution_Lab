"""Deterministic statistics and regression decisions for GROUND G4."""
import math
import statistics
from pathlib import Path
import yaml
from aether.storage.db import connect

ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = ROOT / "aether" / "config" / "metrics.yaml"
REGISTRY_VERSION = "metrics@4"


def load_metric_registry(path=None):
    data = yaml.safe_load(Path(path or METRICS_PATH).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("unsupported_metrics_registry")
    items = data.get("metrics")
    if not isinstance(items, list) or not items:
        raise ValueError("metrics_registry_empty")
    result = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("invalid_metric_entry")
        key = item.get("id")
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("invalid_or_duplicate_metric_id")
        if item.get("direction") not in {"lower", "higher", "target"} or item.get("kind") not in {"perf", "correctness"}:
            raise ValueError("invalid_metric_semantics")
        for name in ("noise_threshold", "max_cv"):
            value = item.get(name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise ValueError("invalid_metric_" + name)
        if not isinstance(item.get("min_runs"), int) or not 3 <= item["min_runs"] <= 100:
            raise ValueError("invalid_metric_min_runs")
        control_min_runs = item.get("control_min_runs", item["min_runs"])
        if (
            isinstance(control_min_runs, bool)
            or not isinstance(control_min_runs, int)
            or not 3 <= control_min_runs <= 100
        ):
            raise ValueError("invalid_metric_control_min_runs")
        normalized = dict(item)
        normalized["control_min_runs"] = control_min_runs
        result[key] = normalized
    return result


def _samples(values):
    if not isinstance(values, (list, tuple)) or not values:
        raise ValueError("samples_required")
    result = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("samples_must_be_finite_numbers")
        result.append(float(value))
    return result


def summarize_samples(values):
    samples = _samples(values)
    median = statistics.median(samples)
    mad = statistics.median(abs(x - median) for x in samples)
    mean = statistics.fmean(samples)
    stdev = statistics.stdev(samples) if len(samples) > 1 else 0.0
    cv = stdev / abs(mean) if mean else (0.0 if not stdev else math.inf)
    sigma = 1.4826 * mad or stdev
    margin = 1.96 * 1.2533 * sigma / math.sqrt(len(samples))
    return {"n": len(samples), "median": median, "mad": mad, "mean": mean,
            "stdev": stdev, "cv": cv, "ci_low": median - margin, "ci_high": median + margin}


def analyze_metric(metric, baseline, candidate):
    base, cand = summarize_samples(baseline), summarize_samples(candidate)
    enough = min(base["n"], cand["n"]) >= metric["min_runs"]
    noisy = base["cv"] > metric["max_cv"] or cand["cv"] > metric["max_cv"]
    if not enough:
        status, regressed = "insufficient_data", None
    elif noisy:
        status, regressed = "noisy", None
    elif metric["direction"] == "lower":
        regressed = (cand["median"] - base["median"] > abs(base["median"]) * metric["noise_threshold"]
                     and cand["ci_low"] > base["ci_high"])
        status = "regression" if regressed else "stable"
    elif metric["direction"] == "higher":
        regressed = (base["median"] - cand["median"] > abs(base["median"]) * metric["noise_threshold"]
                     and cand["ci_high"] < base["ci_low"])
        status = "regression" if regressed else "stable"
    else:
        regressed = cand["median"] != float(metric.get("target_value", 1.0))
        status = "regression" if regressed else "stable"
    return {"metric_id": metric["id"], "kind": metric["kind"], "baseline": base,
            "candidate": cand, "status": status, "regressed": regressed,
            "noisy": noisy, "direction": metric["direction"],
            "noise_threshold": metric["noise_threshold"]}


def interleaved_arms(items):
    if not isinstance(items, (list, tuple)) or len(items) < 6 or len(items) % 2:
        raise ValueError("interleaved_samples_require_even_length_at_least_six")
    expected = items[0].get("arm")
    if expected not in {"baseline", "candidate"}:
        raise ValueError("invalid_interleaved_arm")
    for item in items:
        if item.get("arm") != expected:
            raise ValueError("samples_not_interleaved")
        expected = "candidate" if expected == "baseline" else "baseline"
    baseline = _samples([x["value"] for x in items if x["arm"] == "baseline"])
    candidate = _samples([x["value"] for x in items if x["arm"] == "candidate"])
    return baseline, candidate


def quality_gate(results):
    by_id = {item["metric_id"]: item for item in results}
    required = {f"M-{index:02d}" for index in range(1, 9)}
    correctness_required = {"M-07", "M-08"}
    missing = sorted(required - set(by_id))
    correctness_ok = not (correctness_required - set(by_id)) and all(
        by_id[k]["status"] == "stable" and not by_id[k]["noisy" ] for k in correctness_required
    )
    regressions = sorted(x["metric_id"] for x in results if x.get("kind") == "perf" and x.get("status") == "regression")
    noisy = sorted(x["metric_id"] for x in results if x.get("noisy"))
    insufficient = sorted(x["metric_id"] for x in results if x.get("status") == "insufficient_data")
    status = "insufficient_data" if missing or insufficient else (
        "passed" if correctness_ok and not regressions and not noisy else "not_passed")
    return {"status": status, "blocking_regressions": regressions, "noisy_metrics": noisy,
            "insufficient_metrics": insufficient, "missing_correctness_metrics": missing,
            "evolution_blocking": True}


def persist_metric_samples(observation_id, metric_id, values, unit, arm):
    samples = _samples(values)
    if arm not in {"baseline", "candidate", "single"}:
        raise ValueError("invalid_metric_arm")
    if metric_id not in load_metric_registry():
        raise ValueError("unknown_metric_id")
    if not isinstance(unit, str) or not unit or len(unit) > 32:
        raise ValueError("invalid_metric_unit")
    with connect() as db:
        row = db.execute("SELECT status,host_json,summary_json FROM observations WHERE id=?",
                         (observation_id,)).fetchone()
        if not row or row["status"] != "completed":
            raise ValueError("metric_samples_require_completed_observation")
        count = db.execute("SELECT COUNT(*) n FROM metric_samples WHERE observation_id=? AND metric_id=? AND arm=?",
                           (observation_id, metric_id, arm)).fetchone()["n"]
        if count:
            raise ValueError("metric_samples_already_recorded")
        db.executemany("""INSERT INTO metric_samples(observation_id,metric_id,value,unit,run_index,arm)
                          VALUES(?,?,?,?,?,?)""",
                       [(observation_id, metric_id, value, unit, i, arm) for i, value in enumerate(samples)])
        import json
        host = json.loads(row["host_json"] or "{}")
        summary = json.loads(row["summary_json"] or "{}")
        code_id = summary.get("code_fingerprint")
        host_class = host.get("host_class")
    calibration = None
    if arm == "single" and isinstance(code_id, str) and len(code_id) == 40 and host_class:
        calibration = calibrate_metric_baseline(metric_id, code_id, host_class)
    return {"status": "recorded", "count": len(samples), "metric_id": metric_id,
            "calibration": calibration}


def persist_baseline(metric_id, repo_sha, host_class, values, noisy=False):
    metric = load_metric_registry().get(metric_id)
    if not metric:
        raise ValueError("unknown_metric_id")
    summary = summarize_samples(values)
    noisy = bool(noisy or summary["cv"] > metric["max_cv"])
    if not isinstance(repo_sha, str) or len(repo_sha) != 40:
        raise ValueError("invalid_baseline_repo_sha")
    if not isinstance(host_class, str) or not host_class or len(host_class) > 128:
        raise ValueError("invalid_baseline_host_class")
    with connect() as db:
        db.execute("""INSERT INTO baselines(metric_id,repo_sha,host_class,n,median,mad,ci_low,ci_high,noisy,created_at)
                      VALUES(?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)
                      ON CONFLICT(metric_id,repo_sha,host_class) DO UPDATE SET
                      n=excluded.n,median=excluded.median,mad=excluded.mad,ci_low=excluded.ci_low,
                      ci_high=excluded.ci_high,noisy=excluded.noisy,created_at=excluded.created_at""",
                   (metric_id, repo_sha, host_class, summary["n"], summary["median"], summary["mad"],
                    summary["ci_low"], summary["ci_high"], int(bool(noisy))))
    return {**summary, "metric_id": metric_id, "repo_sha": repo_sha,
            "host_class": host_class, "noisy": bool(noisy)}



def calibrate_metric_baseline(metric_id, code_id, host_class):
    """Persist a host-scoped baseline after the registry's real-run minimum is met."""
    metric = load_metric_registry().get(metric_id)
    if not metric:
        raise ValueError("unknown_metric_id")
    if not isinstance(code_id, str) or len(code_id) != 40:
        raise ValueError("invalid_code_fingerprint")
    with connect() as db:
        rows = db.execute(
            """SELECT ms.value FROM metric_samples ms
               JOIN observations o ON o.id=ms.observation_id
               WHERE ms.metric_id=? AND ms.arm='single' AND o.status='completed'
                 AND json_extract(o.host_json,'$.host_class')=?
                 AND json_extract(o.summary_json,'$.code_fingerprint')=?
               ORDER BY o.started_at DESC, o.rowid DESC, ms.run_index DESC LIMIT ?""",
            (metric_id, host_class, code_id, metric["min_runs"]),
        ).fetchall()
    values = [float(row["value"]) for row in reversed(rows)]
    if len(values) < metric["min_runs"]:
        return {"status": "insufficient_data", "count": len(values),
                "required": metric["min_runs"], "metric_id": metric_id}
    summary = summarize_samples(values)
    noisy = summary["cv"] > metric["max_cv"]
    baseline = persist_baseline(metric_id, code_id, host_class, values, noisy=noisy)
    return {"status": "noisy" if noisy else "calibrated", **baseline}


def evaluate_quality_gate(code_id, host_class):
    """Compare the current fingerprint with the latest prior non-noisy host baseline."""
    registry = load_metric_registry()
    results = []
    for metric_id, metric in sorted(registry.items()):
        with connect() as db:
            previous = db.execute(
                """SELECT repo_sha FROM baselines
                   WHERE metric_id=? AND host_class=? AND repo_sha<>? AND noisy=0
                   ORDER BY created_at DESC LIMIT 1""",
                (metric_id, host_class, code_id),
            ).fetchone()
            current_rows = db.execute(
                """SELECT ms.value FROM metric_samples ms
                   JOIN observations o ON o.id=ms.observation_id
                   WHERE ms.metric_id=? AND ms.arm='single' AND o.status='completed'
                     AND json_extract(o.host_json,'$.host_class')=?
                     AND json_extract(o.summary_json,'$.code_fingerprint')=?
                   ORDER BY o.started_at DESC, o.rowid DESC LIMIT ?""",
                (metric_id, host_class, code_id, metric["min_runs"]),
            ).fetchall()
        candidate = [float(row["value"]) for row in reversed(current_rows)]
        if not previous or len(candidate) < metric["min_runs"]:
            results.append({"metric_id": metric_id, "kind": metric["kind"],
                            "status": "insufficient_data", "noisy": False})
            continue
        with connect() as db:
            baseline_rows = db.execute(
                """SELECT ms.value FROM metric_samples ms
                   JOIN observations o ON o.id=ms.observation_id
                   WHERE ms.metric_id=? AND ms.arm='single' AND o.status='completed'
                     AND json_extract(o.host_json,'$.host_class')=?
                     AND json_extract(o.summary_json,'$.code_fingerprint')=?
                   ORDER BY o.started_at DESC, o.rowid DESC LIMIT ?""",
                (metric_id, host_class, previous["repo_sha"], metric["min_runs"]),
            ).fetchall()
        baseline = [float(row["value"]) for row in reversed(baseline_rows)]
        if len(baseline) < metric["min_runs"]:
            results.append({"metric_id": metric_id, "kind": metric["kind"],
                            "status": "insufficient_data", "noisy": False})
            continue
        results.append(analyze_metric(metric, baseline, candidate))
    return {"results": results, "gate": quality_gate(results),
            "code_fingerprint": code_id, "host_class": host_class}

def load_baseline(metric_id, repo_sha, host_class):
    with connect() as db:
        row = db.execute("""SELECT metric_id,repo_sha,host_class,n,median,mad,ci_low,ci_high,noisy,created_at
                            FROM baselines WHERE metric_id=? AND repo_sha=? AND host_class=?""",
                         (metric_id, repo_sha, host_class)).fetchone()
    return dict(row) if row else None
