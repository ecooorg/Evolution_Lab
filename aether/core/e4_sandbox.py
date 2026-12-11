"""B1: run the E4 producer on real sandbox trees, shadow mode (measurement, never publication).

After a test-lane candidate passed sandbox validation, ``measure_candidate_e4`` copies the baseline and the
candidate tree side by side into one networkless sandbox container, builds both once, and runs a fixed Reverse
CLI command in the counterbalanced baseline/candidate/control order from ``e4_producer.interleaved_schedule``.
The wall time of each run is the metric; exit code and the CLI result status are the correctness fingerprint.
``e4_producer.summarize_measurements`` turns the observations into publication-gate measurements.

Shadow: the result is recorded in the attempt details only. It never changes the attempt outcome, any gate,
threshold or ``evolution_enabled``, and the production publication gate still fails closed. Every failure
returns a structured ``status`` instead of raising.
"""
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from aether.core.e4_producer import ARMS, MODE, interleaved_schedule, summarize_measurements
from aether.core.publication_gate import MIN_INTERLEAVED_RUNS

METRIC_NAME = "cli_bench_wall_ms"
MARKER = "AETHER_E4_RESULT="
SANDBOX_TIMEOUT_SECONDS = 300
_IGNORED = {".git", "node_modules", "dist", "dist-tests", "__pycache__"}

# Runs inside the sandbox. argv[1] is the JSON schedule. Output is one compact marker line (< 2000 chars).
E4_MEASURE_SCRIPT = """import json
import os
import subprocess
import sys
import time

schedule = json.loads(sys.argv[1])
work = os.getcwd()  # /workspace inside the sandbox
trees = {"baseline": work + "/a", "candidate": work + "/b", "control": work + "/a"}
tsc = work + "/node_modules/typescript/bin/tsc"
built = []
for root in (trees["baseline"], trees["candidate"]):
    try:
        done = subprocess.run(["node", tsc, "-p", "tsconfig.json"], cwd=root, capture_output=True, timeout=120)
        built.append(done.returncode == 0)
    except (OSError, subprocess.SubprocessError):
        built.append(False)
observations = []
if all(built):
    for step in schedule:
        root = trees[step["arm"]]
        corpus = root + "/tests/reverse/grounding-corpus"
        argv = ["node", "dist/cli-main.js", "benchmark", "--command", "node", "--arg", "stable-output.mjs",
                "--cwd", corpus, "--timeout", "5000", "--repeat", "1", "--json"]
        env = dict(os.environ, REVERSE_MODE="CONTROLLED_EXECUTION", REVERSE_COMMAND_ALLOWLIST="node",
                   REVERSE_CWD_ROOT=corpus, REVERSE_HOME="/tmp/aether-e4-reverse-home")
        started = time.perf_counter()
        try:
            done = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True, timeout=30)
            elapsed = (time.perf_counter() - started) * 1000.0
            try:
                status = json.loads(done.stdout).get("status")
            except (ValueError, AttributeError):
                status = None
            observations.append([step["arm"], step["pair"], round(elapsed, 2), done.returncode, status])
        except (OSError, subprocess.SubprocessError):
            observations.append([step["arm"], step["pair"], None, None, None])
print("AETHER_E4_RESULT=" + json.dumps({"built": built, "obs": observations}, separators=(",", ":")))
"""


def _copy_tree(source, destination):
    shutil.copytree(
        source, destination,
        ignore=lambda _src, names: {name for name in names if name in _IGNORED or name.startswith(".env")},
        symlinks=True,
    )


def parse_marker(stdout):
    """Return the marker payload or None; the line must be complete JSON."""
    for line in str(stdout or "").splitlines():
        if line.startswith(MARKER):
            try:
                payload = json.loads(line[len(MARKER):])
            except ValueError:
                return None
            return payload if isinstance(payload, dict) else None
    return None


def observations_from_payload(payload):
    """Map compact sandbox rows to ``e4_producer`` observations; any malformed row rejects the whole payload."""
    observations = []
    for row in payload.get("obs", []) if isinstance(payload, dict) else []:
        if not isinstance(row, list) or len(row) != 5 or row[0] not in ARMS:
            return None
        arm, pair, metric, exit_code, status = row
        observations.append({
            "arm": arm, "pair": pair, "metric": metric,
            "tests_ok": exit_code == 0,
            "correctness": {"exit_code": exit_code, "status": status},
        })
    return observations


def measure_candidate_e4(baseline_root, candidate_root, work_root, run, *, min_effect,
                         pairs=MIN_INTERLEAVED_RUNS, created_at=None):
    """Measure baseline versus candidate in one sandbox and summarise into E4 evidence (shadow)."""
    base = {"mode": MODE, "metric": METRIC_NAME, "pairs": pairs, "evolution_authority": False}
    try:
        work = Path(work_root) / "e4-measure"
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        _copy_tree(baseline_root, work / "a")
        _copy_tree(candidate_root, work / "b")
        schedule = interleaved_schedule(pairs)
        result = run(["python", "-c", E4_MEASURE_SCRIPT, json.dumps(schedule, separators=(",", ":"))],
                     work, timeout=SANDBOX_TIMEOUT_SECONDS)
    except Exception as exc:  # shadow bookkeeping must never change the attempt
        return {**base, "status": "unavailable", "reason": "setup_failed:" + type(exc).__name__}
    finally:
        shutil.rmtree(Path(work_root) / "e4-measure", ignore_errors=True)
    payload = parse_marker(result.get("stdout") if isinstance(result, dict) else None)
    if payload is None:
        return {**base, "status": "unavailable", "reason": "marker_missing",
                "exit_code": result.get("exit_code") if isinstance(result, dict) else None}
    if payload.get("built") != [True, True]:
        return {**base, "status": "unavailable", "reason": "build_failed", "built": payload.get("built")}
    observations = observations_from_payload(payload)
    if not observations:
        return {**base, "status": "unavailable", "reason": "observations_malformed"}
    summary = summarize_measurements(
        observations, direction="lower_is_better", min_effect=min_effect,
        created_at=created_at or datetime.now(timezone.utc).isoformat(), metric_name=METRIC_NAME,
    )
    return {**base, **summary, "observation_count": len(observations),
            "sandbox_seconds": round(float(result.get("seconds", 0.0)), 3)}
