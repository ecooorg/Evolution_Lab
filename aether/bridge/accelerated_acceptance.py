"""Accelerated G3/G4 diagnostics; full acceptance requires scenario iterations and calibrated evidence."""
import argparse
import json
import os
import subprocess
from pathlib import Path

from aether.bridge.measurement import code_fingerprint
from aether.core.metrics import (
    analyze_metric, calibrate_metric_baseline, load_metric_registry, quality_gate,
)
from aether.storage.db import connect
from aether.skills.repo_inspector import inspect_repository
from aether.core.sleep_engine import _g3_shadow_report


ROOT = Path(__file__).resolve().parents[2]
RUNS = 20


def g3_once():
    indexed = inspect_repository()
    shadow = _g3_shadow_report()
    invariants = shadow.get("invariants") or {}
    complete = (
        shadow.get("structural_nodes", 0) > 0
        and shadow.get("e1_backed_structural_nodes") == shadow.get("structural_nodes")
        and invariants.get("valid") is True
        and shadow.get("confidence_discrepancies", 0) == 0
    )
    report = {
        "status": "passed" if complete else "failed",
        "acceptance_state": "PROVISIONALLY_ACCEPTED" if complete else "NOT_ACCEPTED",
        "full_acceptance_state": "PENDING_ITERATION_EVIDENCE_AND_LONG_TERM_BASELINES",
        "evolution_authorized": False,
        "indexer": indexed.get("indexer"),
        "index_changed": indexed.get("changed"),
        "indexed_nodes": indexed.get("indexed"),
        "graph": shadow,
        "independent_process": True,
    }
    print(json.dumps(report, sort_keys=True))
    return 0 if complete else 2


def _run_profile(name, target=None):
    from aether.bridge.measurement import run_profile
    result = run_profile(name, target=target)
    if result.get("status") != "completed":
        raise RuntimeError(f"{name} failed: {result.get('errors')}")
    return result


def _run_controlled(seeded=False):
    from aether.bridge.controlled import run_controlled_suite
    if seeded:
        os.environ["AETHER_SEEDED_REGRESSION"] = "true"
    else:
        os.environ.pop("AETHER_SEEDED_REGRESSION", None)
    result = run_controlled_suite()
    if result.get("status") != "completed":
        seeded = result.get("seeded_regression") if isinstance(result.get("seeded_regression"), dict) else {}
        arms = {arm: {key: (seeded.get(arm) or {}).get(key) for key in ("n", "median", "cv")}
                for arm in ("baseline", "candidate")} if seeded else None
        raise RuntimeError(f"controlled suite failed: {result.get('errors')}; seeded_arms={arms}")
    return result


def _warm_read_only_profile(name, target=None):
    """Warm the exact fixed CLI path without recording an observation."""
    import tempfile
    from aether.bridge.profiles import get_profile
    from aether.bridge.measurement import SAFE_ENV_KEYS
    profile = get_profile(name)
    environment = {key: os.environ[key] for key in SAFE_ENV_KEYS if os.environ.get(key)}
    with tempfile.TemporaryDirectory(prefix="aether-warmup-") as home:
        environment["REVERSE_HOME"] = home
        environment["CI"] = "true"
        argv = ["node", str(ROOT / "dist" / "cli-main.js"), profile.command]
        argv.extend(profile.fixed_args)
        if target:
            argv.append(str(ROOT / target))
        elif name in {"source_inventory", "dependencies"}:
            argv.append(str(ROOT))
        argv.append("--json")
        result = subprocess.run(
            argv, cwd=ROOT, env=environment, capture_output=True,
            timeout=min(profile.timeout_seconds, 120), check=False,
        )
    if result.returncode != 0:
        raise RuntimeError(f"{name} warmup failed")


def _run_test_metric():
    from aether.bridge.ci_metrics import record_ci_metric
    started = __import__("time").monotonic()
    completed = subprocess.run(["npm", "test"], cwd=ROOT, capture_output=True, text=True, check=False)
    duration_ms = int((__import__("time").monotonic() - started) * 1000)
    result = record_ci_metric("M-02", duration_ms, completed.returncode, ROOT)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "")[-2000:]
        raise RuntimeError("npm test failed during M-02 repetition: " + detail)
    return result


def _same_code_arms(values, control_min_runs=10):
    """Use a predeclared number of real no-change observations in disjoint arms."""
    if (
        isinstance(control_min_runs, bool)
        or not isinstance(control_min_runs, int)
        or control_min_runs < 3
    ):
        raise ValueError("invalid_same_code_control_min_runs")
    required = 2 * control_min_runs
    if len(values) < required:
        return None
    window = values[-required:]
    return window[:control_min_runs], window[control_min_runs:]

def _same_code_analysis(metric, baseline, candidate):
    """Use the explicit no-change control sample floor, not the live candidate floor."""
    control_metric = dict(metric)
    control_metric["min_runs"] = metric.get("control_min_runs", metric["min_runs"])
    return analyze_metric(control_metric, baseline, candidate)



def _samples(metric_id, code_id, host_class):
    with connect() as db:
        rows = db.execute(
            """SELECT ms.value FROM metric_samples ms
               JOIN observations o ON o.id=ms.observation_id
               WHERE ms.metric_id=? AND ms.arm='single' AND o.status='completed'
                 AND json_extract(o.host_json,'$.host_class')=?
                 AND json_extract(o.summary_json,'$.code_fingerprint')=?
               ORDER BY o.started_at, o.rowid, ms.run_index""",
            (metric_id, host_class, code_id),
        ).fetchall()
    return [float(row["value"]) for row in rows]


def g4_accelerated():
    code_id = code_fingerprint(ROOT)
    registry = load_metric_registry()
    controlled_repetitions = max(
        RUNS,
        max(2 * item.get("control_min_runs", item["min_runs"]) for item in registry.values()),
    )
    # Warm all measured paths once; warmups are deliberately excluded from the ledger.
    from aether.bridge.controlled import _run_sandbox
    warmup = _run_sandbox(ROOT, seeded_regression=False)
    if not warmup.get("ok"):
        raise RuntimeError("controlled suite warmup failed: " + str(warmup.get("stderr") or warmup.get("stdout") or "")[-1200:])
    test_warmup = subprocess.run(["npm", "test"], cwd=ROOT, capture_output=True, text=True, check=False)
    if test_warmup.returncode != 0:
        detail = (test_warmup.stderr or test_warmup.stdout or "")[-2000:]
        raise RuntimeError("npm test warmup failed: " + detail)
    warmup_counts = {}
    for profile, target in (
        ("binary_header", "tests/aether/corpus/generated/sample.elf"),
        ("source_inventory", "tests/aether/fixtures/measurement-source"),
        ("dependencies", None),
    ):
        warmup_counts[profile] = 5
        for _ in range(warmup_counts[profile]):
            _warm_read_only_profile(profile, target)

    # M-03 gets 20 independent full controlled-suite observations so a 10+10
    # no-change control covers the registered 20 zero-run requirement.
    controlled_runs = []
    for index in range(controlled_repetitions):
        result = _run_controlled()
        controlled_runs.append({
            "run": index + 1,
            "run_id": result.get("run_id"),
            "host_class": result.get("host_class"),
            "benchmark": result.get("benchmark"),
            "quality_gate": (result.get("quality_gate") or {}).get("status"),
        })
    # Twenty-seven measured runs for each high-noise read-only profile (20 + 7 reserve).
    profiles = {
        "M-04": ("binary_header", "tests/aether/corpus/generated/sample.elf"),
        "M-05": ("source_inventory", "tests/aether/fixtures/measurement-source"),
        "M-06": ("dependencies", None),
    }
    profile_results = {}
    for metric_id, (profile, target) in profiles.items():
        profile_results[metric_id] = []
        repetitions = RUNS + 7 if metric_id in {"M-04", "M-05", "M-06"} else RUNS
        for _ in range(repetitions):
            result = _run_profile(profile, target)
            profile_results[metric_id].append(result["observation"]["id"])
    # Twenty complete test-suite measurements on this runner.
    test_observations = [_run_test_metric()["id"] for _ in range(RUNS)]

    # The source-inventory profile above also creates M-08 digest consistency
    # samples after the first run; M-01/M-03/M-07 come from controlled suite.
    host_class = controlled_runs[-1]["host_class"]
    metric_host_classes = {"M-01": host_class, "M-03": host_class, "M-07": host_class}
    with connect() as db:
        row = db.execute(
            """SELECT host_json FROM observations WHERE profile='binary_header'
               AND status='completed' ORDER BY started_at DESC, rowid DESC LIMIT 1"""
        ).fetchone()
    binary_host = json.loads(row["host_json"])["host_class"] if row else None
    with connect() as db:
        row = db.execute(
            """SELECT host_json FROM observations WHERE profile='ci_test'
               AND status='completed' ORDER BY started_at DESC, rowid DESC LIMIT 1"""
        ).fetchone()
    test_host = json.loads(row["host_json"])["host_class"] if row else None
    metric_host_classes.update({
        "M-02": test_host, "M-04": binary_host, "M-05": binary_host,
        "M-06": binary_host, "M-08": binary_host,
    })

    calibration = {}
    for metric_id, host in metric_host_classes.items():
        if not host:
            calibration[metric_id] = {"status": "missing_host"}
            continue
        calibration[metric_id] = calibrate_metric_baseline(metric_id, code_id, host)

    # Negative controls: 20 same-code observations split into disjoint 10+10 arms
    # for every registry metric; no versions or measurements are fabricated.
    same_code_controls = {}
    for metric_id, host in metric_host_classes.items():
        values = _samples(metric_id, code_id, host) if host else []
        arms = _same_code_arms(
            values, control_min_runs=registry[metric_id]["control_min_runs"]
        )
        if arms:
            same_code_controls[metric_id] = _same_code_analysis(
                registry[metric_id], arms[0], arms[1]
            )
    same_code_gate = quality_gate(list(same_code_controls.values())) if len(same_code_controls) == 8 else {
        "status": "insufficient_data", "evolution_blocking": True
    }

    # Positive control: 20+20 seeded, interleaved slowdown must be detected.
    seeded = _run_controlled(seeded=True)
    seeded_result = seeded.get("seeded_regression") or {}
    # controlled.py persists the 20+20 arms and returns the registered detector result.
    seeded_analysis = seeded_result if isinstance(seeded_result, dict) else None

    report = {
        "status": "provisional",
        "acceptance_state": "PROVISIONALLY_ACCEPTED",
        "full_acceptance_state": "PENDING_ITERATION_EVIDENCE_AND_LONG_TERM_BASELINES",
        "evolution_authorized": False,
        "code_fingerprint": code_id,
        "host_classes": metric_host_classes,
        "controlled_repetitions": len(controlled_runs),
        "same_code_control_arm_sizes": {
            key: registry[key]["control_min_runs"] for key in same_code_controls
        },
        "controlled_runs": controlled_runs,
        "profile_repetitions": {key: len(value) for key, value in profile_results.items()},
        "read_only_warmups_per_profile": warmup_counts,
        "M-02_repetitions": len(test_observations),
        "calibration": calibration,
        "samples": {key: len(_samples(key, code_id, host))
                    for key, host in metric_host_classes.items() if host},
        "same_code_control_window": "latest_20_samples_split_10_plus_10",
        "same_code_negative_controls": same_code_controls,
        "same_code_quality_gate": same_code_gate,
        "seeded_positive_control": seeded_result,
        "seeded_analysis": seeded_analysis,
        "iteration_evidence_waived": False,
    }
    required = {f"M-{index:02d}" for index in range(1, 9)}
    acceptance_errors = []
    if not required.issubset(report["samples"]):
        acceptance_errors.append("missing_metric_series")
    if any(report["samples"].get(metric_id, 0) < registry[metric_id]["min_runs"]
           for metric_id in required):
        acceptance_errors.append("metric_samples_below_min_runs")
    if not all(item.get("status") == "calibrated" for item in calibration.values()):
        acceptance_errors.append("noisy_or_incomplete_baseline")
    if same_code_gate.get("status") != "passed" or any(
        item.get("status") != "stable" for item in same_code_controls.values()
    ):
        acceptance_errors.append("same_code_false_positive_control_failed")
    if not seeded_analysis or seeded_analysis.get("status") != "regression":
        acceptance_errors.append("seeded_positive_control_not_detected")
    report["acceptance_errors"] = acceptance_errors
    report["status"] = "passed" if not acceptance_errors else "not_passed"
    print(json.dumps(report, indent=2, sort_keys=True), flush=True)
    return 0 if not acceptance_errors else 2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--g3-once", action="store_true")
    parser.add_argument("--g4", action="store_true")
    args = parser.parse_args()
    if args.g3_once:
        return g3_once()
    if args.g4:
        try:
            return g4_accelerated()
        except Exception as exc:
            print(json.dumps({
                "status": "failed",
                "acceptance_state": "NOT_ACCEPTED",
                "full_acceptance_state": "PENDING_ITERATION_EVIDENCE_AND_LONG_TERM_BASELINES",
                "evolution_authorized": False,
                "fatal_error": f"{type(exc).__name__}: {exc}",
                "iteration_evidence_waived": False,
            }, sort_keys=True), flush=True)
            return 2
    parser.error("select --g3-once or --g4")


if __name__ == "__main__":
    raise SystemExit(main())
