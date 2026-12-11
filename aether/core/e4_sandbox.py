"""B1: run the E4 producer on real sandbox trees, shadow mode (measurement, never publication).

After a test-lane candidate passed sandbox validation, ``measure_candidate_e4`` copies the baseline and the
candidate tree side by side into one networkless sandbox container, builds both once, and runs a fixed Reverse
CLI command chosen by the hypothesis metric (M-03 benchmark, M-04 binary, M-05 source, M-06 dependencies) on the
same fixed input in the counterbalanced baseline/candidate/control order from
``e4_producer.interleaved_schedule``. Wall time is the metric; exit code, CLI status and a digest of the findings
are the correctness fingerprint, so a faster but behaviour-changing candidate yields no E4.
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

METRIC_NAMES = {
    "M-03": "cli_bench_wall_ms",
    "M-04": "analyze_binary_call_ms",
    "M-05": "analyze_source_call_ms",
    "M-06": "analyze_dependencies_call_ms",
}
# EV-04: what each metric's sandbox measurement actually times, for the planner and edit prompts.
METRIC_MEASUREMENT = {
    "M-03": "wall time of one `reverse benchmark --command node --arg stable-output.mjs --repeat 1 --json` "
            "process (CLI start, module loading, benchmark engine and result serialisation)",
    "M-04": "in-process mean time of `analyzeBinary(<node executable>)` from dist/analysis-binary.js over 3 calls "
            "after one warm-up call (ELF header and section parsing)",
    "M-05": "in-process mean time of `analyzeSource(<repository src directory>)` from dist/analysis-source.js over "
            "3 calls after one warm-up call (source inventory)",
    "M-06": "in-process mean time of `analyzeDependencies(<repository root>)` from dist/analysis-dependencies.js "
            "over 10 calls after one warm-up call (dependency resolution)",
}


def measurement_context(metric_id):
    """One deterministic sentence about how ``metric_id`` is measured, or None if not sandbox-measurable."""
    text = METRIC_MEASUREMENT.get(metric_id)
    if not text:
        return None
    return (f"{metric_id} is measured as the {text}, in 7 interleaved baseline/candidate/control triples; "
            "publication evidence needs a median speedup above the same-code noise floor in all 7 pairs and "
            "byte-identical analysis findings.")


MARKER = "AETHER_E4_RESULT="
SANDBOX_TIMEOUT_SECONDS = 300
_IGNORED = {".git", "node_modules", "dist", "dist-tests", "__pycache__"}

# Runs inside the sandbox. argv[1] is the JSON schedule. Output is one compact marker line (< 2000 chars).
E4_MEASURE_SCRIPT = """import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

spec = json.loads(sys.argv[1])
work = os.getcwd()  # /workspace inside the sandbox
trees = {"baseline": work + "/a", "candidate": work + "/b", "control": work + "/a"}
corpus = work + "/a/tests/reverse/grounding-corpus"
node = os.path.realpath(shutil.which("node") or "node")
metric_id = spec["metric_id"]
# Every arm analyses the SAME input (the baseline tree, the node executable or the fixed corpus); only the
# Reverse code under test differs. M-04..M-06 time the analysis function in-process (EV-05), so node start-up
# does not drown the effect; M-03 times the whole benchmark CLI process.
calls = {
    "M-04": ("analysis-binary.js", "analyzeBinary", node, 3),
    "M-05": ("analysis-source.js", "analyzeSource", work + "/a/src", 3),
    "M-06": ("analysis-dependencies.js", "analyzeDependencies", work + "/a", 10),
}
HARNESS = (
    "import { createHash } from 'node:crypto';"
    "const [mod, fn, arg, k] = process.argv.slice(1);"
    "const f = (await import(process.cwd() + '/dist/' + mod))[fn];"
    "let last = await f(arg);"
    "const t = performance.now();"
    "for (let i = 0; i < Number(k); i += 1) { last = await f(arg); }"
    "const ms = (performance.now() - t) / Number(k);"
    "const digest = createHash('sha256').update(JSON.stringify(last.findings ?? null)).digest('hex').slice(0, 16);"
    "process.stdout.write(JSON.stringify({ ms, status: last.status, digest }));"
)
env = dict(os.environ, REVERSE_MODE="CONTROLLED_EXECUTION", REVERSE_COMMAND_ALLOWLIST="node",
           REVERSE_CWD_ROOT=corpus, REVERSE_HOME="/tmp/aether-e4-reverse-home")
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
    for step in spec["schedule"]:
        root = trees[step["arm"]]
        try:
            if metric_id in calls:
                mod, fn, arg, k = calls[metric_id]
                argv = ["node", "--input-type=module", "-e", HARNESS, mod, fn, arg, str(k)]
            else:
                argv = ["node", "dist/cli-main.js", "benchmark", "--command", "node", "--arg", "stable-output.mjs",
                        "--cwd", corpus, "--timeout", "5000", "--repeat", "1", "--json"]
            started = time.perf_counter()
            done = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True, timeout=120)
            elapsed = (time.perf_counter() - started) * 1000.0
            try:
                result = json.loads(done.stdout)
                status = result.get("status")
                if metric_id in calls:
                    elapsed, digest = float(result["ms"]), result.get("digest")
                else:
                    digest = None
            except (ValueError, AttributeError, KeyError, TypeError):
                status, digest = None, None
            observations.append([step["arm"], step["pair"], round(elapsed, 3), done.returncode, status, digest])
        except (OSError, subprocess.SubprocessError):
            observations.append([step["arm"], step["pair"], None, None, None, None])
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
        if not isinstance(row, list) or len(row) != 6 or row[0] not in ARMS:
            return None
        arm, pair, metric, exit_code, status, digest = row
        observations.append({
            "arm": arm, "pair": pair, "metric": metric,
            "tests_ok": exit_code == 0 and status == "completed",
            "correctness": {"exit_code": exit_code, "status": status, "findings_digest": digest},
        })
    return observations


def measure_candidate_e4(baseline_root, candidate_root, work_root, run, *, metric_id, min_effect,
                         pairs=MIN_INTERLEAVED_RUNS, created_at=None):
    """Measure baseline versus candidate in one sandbox and summarise into E4 evidence (shadow)."""
    base = {"mode": MODE, "metric_id": metric_id, "metric": METRIC_NAMES.get(metric_id), "pairs": pairs,
            "evolution_authority": False}
    if metric_id not in METRIC_NAMES:
        # M-01/M-02 (build and test time) and correctness metrics have no per-run sandbox command yet.
        return {**base, "status": "unavailable", "reason": "metric_not_sandbox_measurable"}
    try:
        work = Path(work_root) / "e4-measure"
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        _copy_tree(baseline_root, work / "a")
        _copy_tree(candidate_root, work / "b")
        schedule = interleaved_schedule(pairs)
        spec = {"metric_id": metric_id, "schedule": schedule}
        result = run(["python", "-c", E4_MEASURE_SCRIPT, json.dumps(spec, separators=(",", ":"))],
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
        created_at=created_at or datetime.now(timezone.utc).isoformat(), metric_name=METRIC_NAMES[metric_id],
    )
    return {**base, **summary, "observation_count": len(observations),
            "sandbox_seconds": round(float(result.get("seconds", 0.0)), 3)}
