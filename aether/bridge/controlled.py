"""Fixed G4 benchmark/validation runner inside the credential-free Docker sandbox."""
import hashlib
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from aether.bridge.measurement import (
    CORPUS_ROOT, ROOT, _host, _record_observation, _repo_sha, _target_digest, code_fingerprint,
)
from aether.bridge.profiles import get_profile
from aether.config_loader import load_settings, grounding_settings
from aether.storage.db import connect
from aether.storage.schemas import Observation, Profile

SANDBOX_ENV = {
    "REVERSE_MODE": "CONTROLLED_EXECUTION",
    "REVERSE_COMMAND_ALLOWLIST": "node",
    "REVERSE_CWD_ROOT": "/workspace/tests/reverse/grounding-corpus",
    "REVERSE_HOME": "/tmp/reverse-grounding",
}


def _run_sandbox(root, seeded_regression=False):
    from aether.core.evolution import _run
    environment = dict(SANDBOX_ENV)
    environment["AETHER_SEEDED_REGRESSION"] = "true" if seeded_regression else "false"
    return _run(["node", "tests/aether/grounding_docker_acceptance.mjs"],
                root, timeout=180, sandbox_env=environment)


def _marker(output, name):
    match = re.search(r"^" + re.escape(name) + r"=(\{.*\})$", output, re.MULTILINE)
    if not match:
        raise ValueError("controlled_result_marker_missing:" + name)
    return json.loads(match.group(1))


def _record_metric_evidence(observations, target_hash, repo_sha, host_class, code_id):
    from aether.core.evidence import record_evidence
    from aether.core.metrics import (
        load_metric_registry, persist_baseline, summarize_samples,
    )
    evidence = []
    bench = next(item for item in observations if item["profile"] == "bench_cli")
    validation = next(item for item in observations if item["profile"] == "validate_golden")
    bench_input_hash = "sha256:" + hashlib.sha256(
        f"{code_id}:{target_hash}:bench_cli@1".encode("utf-8")
    ).hexdigest()
    validation_input_hash = "sha256:" + hashlib.sha256(
        f"{code_id}:{target_hash}:validate_golden@1".encode("utf-8")
    ).hexdigest()
    evidence.append(record_evidence(
        bench["id"], "E2", "reverse-profile@1/bench_cli", bench_input_hash,
    ))
    evidence.append(record_evidence(
        validation["id"], "E2", "reverse-profile@1/validate_golden", validation_input_hash,
    ))
    ci_build = next(item for item in observations if item["profile"] == "ci_build")
    ci_build_input_hash = "sha256:" + hashlib.sha256(
        f"{code_id}:{ci_build['target_hash']}:ci_build@1".encode("utf-8")
    ).hexdigest()
    evidence.append(record_evidence(
        ci_build["id"], "E2", "reverse-profile@1/ci_build", ci_build_input_hash,
    ))
    metric = load_metric_registry()["M-03"]
    with connect() as db:
        rows = db.execute(
            """SELECT o.id, ms.value FROM observations o
               JOIN metric_samples ms ON ms.observation_id=o.id
               WHERE o.profile='bench_cli' AND o.status='completed'
                 AND o.target_hash=? AND json_extract(o.host_json,'$.host_class')=?
                 AND ms.metric_id='M-03' AND ms.arm='single' AND json_extract(o.summary_json,'$.code_fingerprint')=?
               ORDER BY o.started_at DESC LIMIT ?""",
            (target_hash, host_class, code_id, metric["min_runs"]),
        ).fetchall()
    if len(rows) >= metric["min_runs"]:
        values = [float(row["value"]) for row in reversed(rows)]
        stats = summarize_samples(values)
        if stats["cv"] <= metric["max_cv"]:
            ids = [row["id"] for row in rows]
            evidence.append(record_evidence(
                ids[0], "E3", "bench_cli@1", bench_input_hash,
                observation_ids=ids[1:], metric_id="M-03", cv=stats["cv"],
            ))
            persist_baseline("M-03", code_id, host_class, values)
    return evidence


def _profile_for_controlled_observation(name):
    if name == "ci_build":
        return Profile(name=name, command="npm run build", mode="controlled-exec",
                       target_scope="repository", expected_schema="ci_build.v1",
                       timeout_seconds=120, max_output_bytes=8192,
                       description="Measure the fixed TypeScript build in the Docker sandbox.")
    if name == "ci_test":
        return Profile(name=name, command="npm test", mode="controlled-exec",
                       target_scope="repository", expected_schema="ci_test.v1",
                       timeout_seconds=120, max_output_bytes=8192,
                       description="Measure the fixed TypeScript test suite in the Docker sandbox.")
    return get_profile(name)


def run_controlled_suite(root=None):
    """Run only the two reviewed G4 corpus profiles; arbitrary argv is impossible."""
    root = Path(root or ROOT).resolve()
    settings = load_settings()
    grounding = grounding_settings(settings)
    if not grounding["enabled"] or grounding["mode"] != "shadow":
        return {"status": "unavailable", "errors": ["grounding_disabled_or_not_shadow"]}
    if not CORPUS_ROOT.is_dir() or not (root / "dist" / "cli-main.js").is_file():
        return {"status": "unavailable", "errors": ["controlled_corpus_or_built_cli_missing"]}
    try:
        repo_sha = _repo_sha(root)
        target_hash = _target_digest(root / "tests" / "reverse" / "grounding-corpus")
    except (OSError, RuntimeError):
        return {"status": "unavailable", "errors": ["controlled_target_identity_unavailable"]}
    if not target_hash:
        return {"status": "unavailable", "errors": ["controlled_target_digest_unavailable"]}

    code_id = code_fingerprint(root)
    started_at = datetime.now(timezone.utc)
    started = time.monotonic()
    seeded_requested = os.getenv("AETHER_SEEDED_REGRESSION", "").strip().lower() == "true"
    sandbox = _run_sandbox(root, seeded_regression=True) if seeded_requested else _run_sandbox(root)
    output = sandbox.get("stdout", "") if isinstance(sandbox, dict) else ""
    benchmark = validation = seeded_result = None
    ci_metrics = {}
    error = None
    try:
        if not sandbox.get("ok"):
            raise ValueError("controlled_sandbox_failed:" + str(sandbox.get("exit_code")))
        benchmark = _marker(output, "AETHER_GROUND_BENCHMARK_RESULT")
        validation = _marker(output, "AETHER_GROUND_VALIDATE_RESULT")
        ci_metrics = _marker(output, "AETHER_GROUND_CI_METRICS_RESULT")
        if ci_metrics.get("passed") is not True:
            raise ValueError("sandbox_ci_metrics_incomplete")
        if seeded_requested:
            seeded_result = _marker(output, "AETHER_GROUND_SEEDED_REGRESSION_RESULT")
            if len(seeded_result.get("baseline", [])) != 20 or len(seeded_result.get("candidate", [])) != 20:
                raise ValueError("seeded_regression_requires_twenty_samples_per_arm")
            if seeded_result.get("interleaved") is not True or seeded_result.get("detected") is not True:
                raise ValueError("seeded_regression_not_detected")
        if benchmark.get("repetitions") != 10 or benchmark.get("successfulRuns") != 10:
            raise ValueError("controlled_benchmark_incomplete")
        if validation.get("passed") is not True:
            raise ValueError("controlled_golden_validation_failed")
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        error = str(exc)

    run_id = "run_" + started_at.strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:8]
    payload_digest = "sha256:" + hashlib.sha256(output.encode("utf-8")).hexdigest()
    version = "unknown"
    try:
        version = str(json.loads((root / "package.json").read_text(encoding="utf-8")).get("version", "unknown"))[:32]
    except (OSError, ValueError):
        pass
    host = _host("v22")
    target = "tests/reverse/grounding-corpus"
    duration = max(0, int((time.monotonic() - started) * 1000))
    definitions = [
        ("bench_cli", "benchmark", benchmark or {}, "M-03", "ms",
         ["benchmark", "--command", "node", "--arg", "stable-output.mjs", "--repeat", "10"],
         target, target_hash),
        ("validate_golden", "validate", validation or {}, "M-07", "ratio",
         ["validate", "--command", "node", "--arg", "stable-output.mjs", "--repeat", "1"],
         target, target_hash),
        ("ci_build", "build", {"durationMs": ci_metrics.get("buildDurationMs"), "passed": True},
         "M-01", "ms", ["node", "typescript/bin/tsc", "-p", "tsconfig.json"], "src", _target_digest(root / "src")),
    ]
    recorded = []
    for name, command, summary, metric_id, unit, args, observation_target, observation_hash in definitions:
        passed = error is None
        observation = Observation(
            id="obs_" + uuid.uuid4().hex, run_id=run_id, profile=name, command=command,
            args=args, target=observation_target, target_hash=observation_hash, repo_sha=repo_sha,
            reverse_version=version, host=host, started_at=started_at,
            duration_ms=duration, status="completed" if passed else "failed",
            exit_code=0 if passed else (sandbox.get("exit_code") if isinstance(sandbox, dict) else -1),
            payload_digest=payload_digest,
            summary={**summary, "code_fingerprint": code_id} if passed else {"code_fingerprint": code_id},
            coverage={"examined": passed, "complete": passed},
            limitations=[] if passed else [error or "controlled_execution_failed"],
        )
        try:
            _record_observation(observation)
            if passed:
                if metric_id == "M-03":
                    value = summary.get("medianDurationMs")
                elif metric_id == "M-01":
                    value = summary.get("durationMs")
                else:
                    value = 1.0 if summary.get("passed") else 0.0
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    from aether.core.metrics import persist_metric_samples
                    persist_metric_samples(observation.id, metric_id, [float(value)], unit, "single")
            recorded.append(observation.model_dump(mode="json"))
        except Exception:
            return {"status": "unavailable", "errors": ["measurement_ledger_write_failed"]}

    with connect() as db:
        db.execute("UPDATE measurement_runs SET status=?, finished_at=? WHERE run_id=?",
                   ("completed" if error is None else "failed",
                    datetime.now(timezone.utc).isoformat(), run_id))
    evidence = []
    seeded_analysis = None
    if error is None:
        try:
            evidence = _record_metric_evidence(recorded, target_hash, repo_sha, host["host_class"], code_id)
            if seeded_result:
                from aether.core.metrics import analyze_metric, interleaved_arms, load_metric_registry, persist_metric_samples
                bench_observation = next(item for item in recorded if item["profile"] == "bench_cli")
                baseline_values = seeded_result["baseline"]
                candidate_values = seeded_result["candidate"]
                interleaved = []
                for baseline_value, candidate_value in zip(baseline_values, candidate_values):
                    interleaved.extend([
                        {"arm": "baseline", "value": baseline_value},
                        {"arm": "candidate", "value": candidate_value},
                    ])
                baseline_arm, candidate_arm = interleaved_arms(interleaved)
                persist_metric_samples(bench_observation["id"], "M-03", baseline_arm, "ms", "baseline")
                persist_metric_samples(bench_observation["id"], "M-03", candidate_arm, "ms", "candidate")
                seeded_analysis = analyze_metric(load_metric_registry()["M-03"], baseline_arm, candidate_arm)
                if seeded_analysis["status"] != "regression":
                    raise ValueError("seeded_regression_detector_did_not_flag_regression")
        except (ValueError, RuntimeError) as exc:
            evidence = [{"status": "not_eligible", "reason": "evidence_gate_not_met"}]
            if seeded_result:
                # G4-FLAKE: name what failed (evidence write vs detector verdict) instead of one generic reason.
                if seeded_analysis is None:
                    error = "seeded_regression_evidence_failed:" + str(exc)[:120]
                else:
                    error = ("seeded_regression_detector_did_not_flag_regression:"
                             + str(seeded_analysis.get("status")))
    quality_gate = None
    if error is None:
        try:
            from aether.core.metrics import evaluate_quality_gate
            quality_gate = evaluate_quality_gate(code_id, host["host_class"])
        except (ValueError, RuntimeError):
            quality_gate = {"status": "unavailable", "evolution_blocking": True}
    return {
        "status": "completed" if error is None else "failed",
        "run_id": run_id, "repo_sha": repo_sha, "host_class": host["host_class"],
        "observations": recorded, "evidence": evidence,
        "benchmark": benchmark, "validation": validation,
        "seeded_regression": seeded_analysis,
        "quality_gate": quality_gate,
        "errors": [] if error is None else [error],
    }
