"""Bounded, allowlisted read-only measurement bridge for Reverse CLI profiles."""

import hashlib
import json
import os
import platform
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from aether.bridge.profiles import get_profile
from aether.config_loader import load_settings, grounding_settings
from aether.storage.db import connect
from aether.storage.schemas import Observation

ROOT = Path(__file__).resolve().parents[2]
CORPUS_ROOT = ROOT / "tests" / "aether" / "corpus"
SAFE_ENV_KEYS = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "LANG", "LC_ALL")
MAX_TARGET_FILES = 10_000
MAX_TARGET_BYTES = 100 * 1024 * 1024


class MeasurementInputError(ValueError):
    """A caller supplied a target or argument outside the reviewed profile contract."""


def _utc_now():
    return datetime.now(timezone.utc)


def _repo_sha(root):
    configured = os.getenv("GITHUB_SHA", "").strip()
    if len(configured) == 40 and all(char in "0123456789abcdef" for char in configured):
        return configured
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    value = result.stdout.strip()
    if result.returncode != 0 or len(value) != 40 or any(
        char not in "0123456789abcdef" for char in value
    ):
        raise RuntimeError("repository_sha_unavailable")
    return value



def code_fingerprint(root=None):
    """Stable source-tree identity, excluding nightly state and ledger commits."""
    root = Path(root or ROOT).resolve()
    digest = hashlib.sha1()
    selected = ["src", "aether", "tests/aether", "tests/reverse/grounding-corpus", ".github/docker"]
    explicit = ["package.json", "package-lock.json", "tsconfig.json", "tsconfig.tests.json"]
    excluded = {".git", "node_modules", "dist", "dist-tests", "__pycache__", "generated", "memory", "state"}
    files = []
    for relative in explicit:
        path = root / relative
        if path.is_file() and not path.is_symlink():
            files.append(path)
    for relative in selected:
        base = root / relative
        if not base.is_dir() or base.is_symlink():
            continue
        for current, directories, names in os.walk(base, followlinks=False):
            current_path = Path(current)
            directories[:] = sorted(
                name for name in directories if name not in excluded
                and not (current_path / name).is_symlink()
            )
            for name in sorted(names):
                path = current_path / name
                if path.is_file() and not path.is_symlink() and path.name not in {
                    "memory.db", "memory.db-wal", "memory.db-shm"
                }:
                    files.append(path)
    for path in sorted(set(files), key=lambda item: item.relative_to(root).as_posix()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(bytes([0]))
        with path.open("rb") as stream:
            while chunk := stream.read(65_536):
                digest.update(chunk)
    return digest.hexdigest()


def _safe_target(root, raw_path, scope, require_file=None):
    if not isinstance(raw_path, (str, os.PathLike)):
        raise MeasurementInputError("target_required")
    raw = os.fspath(raw_path)
    if not raw or any(char in raw for char in ("\0", "\n", "\r")):
        raise MeasurementInputError("invalid_target")
    supplied = Path(raw)
    if ".." in supplied.parts:
        raise MeasurementInputError("parent_traversal_rejected")

    candidate = supplied if supplied.is_absolute() else root / supplied
    try:
        relative = candidate.absolute().relative_to(root)
    except ValueError as exc:
        raise MeasurementInputError("target_outside_repository") from exc

    cursor = root
    for part in relative.parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise MeasurementInputError("symlink_target_rejected")

    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root.resolve(strict=True))
    except (OSError, ValueError) as exc:
        raise MeasurementInputError("target_outside_repository_or_missing") from exc

    if scope == "corpus":
        try:
            resolved.relative_to(CORPUS_ROOT.resolve(strict=True))
        except (OSError, ValueError) as exc:
            raise MeasurementInputError("target_outside_corpus") from exc
    elif scope == "repository":
        try:
            resolved.relative_to(root.resolve(strict=True))
        except (OSError, ValueError) as exc:
            raise MeasurementInputError("target_outside_repository") from exc

    if require_file is True and not resolved.is_file():
        raise MeasurementInputError("target_must_be_file")
    if require_file is False and not resolved.is_dir():
        raise MeasurementInputError("target_must_be_directory")
    return resolved


def _target_digest(target):
    if target is None:
        return None
    digest = hashlib.sha256()
    files = [target] if target.is_file() else sorted(
        path for path in target.rglob("*") if path.is_file() and not path.is_symlink()
        and not any(part in {".git", "node_modules", "__pycache__"} for part in path.parts)
    )
    total = 0
    if len(files) > MAX_TARGET_FILES:
        return None
    for path in files:
        if path.is_symlink():
            return None
        try:
            relative = path.relative_to(target) if target.is_dir() else Path(path.name)
            digest.update(relative.as_posix().encode("utf-8"))
            digest.update(b"\0")
            with path.open("rb") as stream:
                while chunk := stream.read(65_536):
                    total += len(chunk)
                    if total > MAX_TARGET_BYTES:
                        return None
                    digest.update(chunk)
        except OSError:
            return None
    return "sha256:" + digest.hexdigest()


def _terminate_tree(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                capture_output=True,
                timeout=5,
                check=False,
            )
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        try:
            process.kill()
        except OSError:
            pass


def _run_bounded(argv, cwd, timeout_seconds, max_output_bytes, env):
    measurement_started = time.monotonic()
    creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
    try:
        process = subprocess.Popen(
            argv,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            start_new_session=os.name != "nt",
            creationflags=creationflags,
        )
    except FileNotFoundError:
        return {"status": "unavailable", "error": "node_unavailable", "stdout": b"", "stderr": b"", "exit_code": None, "duration_ms": max(0, int((time.monotonic() - measurement_started) * 1000))}
    except OSError:
        return {"status": "unavailable", "error": "process_start_failed", "stdout": b"", "stderr": b"", "exit_code": None, "duration_ms": max(0, int((time.monotonic() - measurement_started) * 1000))}

    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    overflow = threading.Event()
    output_lock = threading.Lock()
    total_output = [0]

    def drain(name, pipe):
        try:
            while True:
                chunk = pipe.read(16_384)
                if not chunk:
                    break
                with output_lock:
                    remaining = max_output_bytes - total_output[0]
                    accepted = chunk[:remaining] if remaining > 0 else b""
                    buffers[name].extend(accepted)
                    total_output[0] += len(accepted)
                    exceeded = len(chunk) > len(accepted)
                if exceeded:
                    overflow.set()
                    _terminate_tree(process)
                    break
        finally:
            pipe.close()

    readers = [
        threading.Thread(target=drain, args=("stdout", process.stdout), daemon=True),
        threading.Thread(target=drain, args=("stderr", process.stderr), daemon=True),
    ]
    for reader in readers:
        reader.start()

    status = "completed"
    try:
        process.wait(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        status = "timeout"
        _terminate_tree(process)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    for reader in readers:
        reader.join(timeout=5)
    if overflow.is_set():
        status = "unparsed"
    return {
        "status": status,
        "stdout": bytes(buffers["stdout"]),
        "stderr": bytes(buffers["stderr"]),
        "exit_code": process.returncode,
        "duration_ms": max(0, int((time.monotonic() - measurement_started) * 1000)),
        "error": "output_limit_exceeded" if overflow.is_set() else None,
    }


def _valid_output(profile, payload):
    if profile.name == "analyzers":
        return isinstance(payload, list) and all(
            isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and isinstance(item.get("state"), str)
            and isinstance(item.get("capabilities"), list)
            for item in payload
        )
    if not isinstance(payload, dict):
        return False
    if profile.name == "health":
        return (
            payload.get("operation") == "doctor"
            and payload.get("status") == "completed"
            and isinstance(payload.get("storeWritable"), bool)
            and isinstance(payload.get("providers"), list)
        )
    expected_operations = {
        "source_inventory": "source_inventory",
        "dependencies": "dependency_analysis",
        "binary_header": "binary_analysis",
        "compare_runs": "benchmark_comparison",
    }
    if profile.name not in expected_operations:
        return False
    return (
        payload.get("schemaVersion") == "1.0"
        and payload.get("operation") == expected_operations[profile.name]
        and payload.get("status") in {"completed", "partial", "failed"}
        and isinstance(payload.get("findings"), list)
        and isinstance(payload.get("evidence"), list)
        and isinstance(payload.get("limitations"), list)
        and isinstance(payload.get("errors"), list)
        and isinstance(payload.get("coverage"), dict)
    )


def _summary(profile, payload):
    if profile.name == "analyzers":
        return {"provider_count": len(payload)}
    findings = payload.get("findings", []) if isinstance(payload, dict) else []
    coverage = payload.get("coverage", {}) if isinstance(payload, dict) else {}
    result = {"finding_count": len(findings)}
    for key in ("fileCount", "totalBytes", "approximateLines"):
        values = [
            item.get(key) for item in findings
            if isinstance(item, dict) and isinstance(item.get(key), (int, float))
        ]
        if values:
            result[key] = sum(values)
    for key in ("examined", "complete"):
        if isinstance(coverage.get(key), bool):
            result[key] = coverage[key]
    return result


def _host(node_version):
    runner_os = os.getenv("RUNNER_OS", "").strip().lower()
    runner_arch = os.getenv("RUNNER_ARCH", "").strip().lower()
    image_os = os.getenv("ImageOS", "").strip().lower()
    image_version = os.getenv("ImageVersion", "").strip().lower()

    def stable_token(value):
        return "".join(char if char.isalnum() or char in ".-_" else "-" for char in value)

    explicit_class = os.getenv("AETHER_HOST_CLASS", "").strip()
    host_parts = ["gh", runner_os, runner_arch, image_os, image_version]
    detected_class = "-".join(stable_token(part) for part in host_parts if part)
    host_class = explicit_class or (detected_class if runner_os else "local")
    return {
        "os": platform.system().lower()[:64] or "unknown",
        "arch": platform.machine().lower()[:64] or "unknown",
        "node": node_version[:64],
        "host_class": host_class[:128],
        "cpus": os.cpu_count(),
    }


def _record_observation(observation):
    with connect() as db:
        db.execute(
            """INSERT OR IGNORE INTO measurement_runs
               (run_id, trigger, repo_sha, started_at, finished_at, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                observation.run_id,
                "measurement_bridge",
                observation.repo_sha,
                observation.started_at.isoformat(),
                _utc_now().isoformat(),
                observation.status,
            ),
        )
        db.execute(
            """INSERT INTO observations
               (id, run_id, profile, command, args_json, target, target_hash, repo_sha,
                reverse_version, host_json, started_at, duration_ms, status, exit_code,
                payload_digest, summary_json, coverage_json, limitations_json, artifact_ref)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                observation.id,
                observation.run_id,
                observation.profile,
                observation.command,
                json.dumps(observation.args),
                observation.target,
                observation.target_hash,
                observation.repo_sha,
                observation.reverse_version,
                observation.host.model_dump_json(),
                observation.started_at.isoformat(),
                observation.duration_ms,
                observation.status,
                observation.exit_code,
                observation.payload_digest,
                json.dumps(observation.summary, sort_keys=True),
                json.dumps(observation.coverage, sort_keys=True),
                json.dumps(observation.limitations),
                observation.artifact_ref,
            ),
        )



def _persist_g4_profile_metrics(observation):
    """Persist registry metrics and E2 provenance for approved read-only profiles."""
    metric_by_profile = {
        "binary_header": ("M-04", "ms"),
        "source_inventory": ("M-05", "ms"),
        "dependencies": ("M-06", "ms"),
    }
    from aether.core.evidence import record_evidence
    input_hash = "sha256:" + hashlib.sha256(
        f"{code_fingerprint()}:{observation.target_hash}:{observation.profile}@1".encode("utf-8")
    ).hexdigest()
    record_evidence(
        observation.id, "E2", f"reverse-profile@1/{observation.profile}", input_hash,
    )
    metric = metric_by_profile.get(observation.profile)
    if metric:
        from aether.core.metrics import persist_metric_samples
        metric_id, unit = metric
        persist_metric_samples(
            observation.id, metric_id, [float(observation.duration_ms)], unit, "single",
        )
    if observation.profile == "source_inventory" and observation.target_hash:
        with connect() as db:
            previous = db.execute(
                """SELECT json_extract(summary_json,'$.stable_payload_digest') AS stable_digest
                   FROM observations
                   WHERE profile='source_inventory' AND target_hash=?
                     AND status='completed' AND id<>?
                     AND json_extract(host_json,'$.host_class')=?
                     AND json_extract(summary_json,'$.code_fingerprint')=?
                   ORDER BY started_at DESC, rowid DESC LIMIT 1""",
                (observation.target_hash, observation.id,
                 observation.host.host_class, code_fingerprint()),
            ).fetchone()
        if previous:
            from aether.core.metrics import persist_metric_samples
            current_digest = observation.summary.get("stable_payload_digest")
            stable = 1.0 if previous["stable_digest"] == current_digest else 0.0
            persist_metric_samples(observation.id, "M-08", [stable], "ratio", "single")

def _stable_payload_digest(profile, payload):
    """Hash semantic output while excluding per-run evidence bookkeeping."""
    if profile.name != "source_inventory":
        return None
    normalized = json.loads(json.dumps(payload))
    if isinstance(normalized, dict):
        for key in ("id", "generatedAt"):
            normalized.pop(key, None)
        host = normalized.get("host")
        if isinstance(host, dict):
            host.pop("hostname", None)
    evidence = normalized.get("evidence") if isinstance(normalized, dict) else None
    if isinstance(evidence, list):
        for item in evidence:
            if not isinstance(item, dict):
                continue
            for key in ("id", "observedAt", "artifactPath"):
                item.pop(key, None)
            details = item.get("details")
            if isinstance(details, dict):
                details.pop("mtime", None)
                details.pop("artifactPath", None)
    encoded = json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def run_profile(profile_name, target=None, targets=None, args=None, root=None):
    """Run one fixed profile and persist a bounded Observation; arbitrary argv is rejected."""
    started_at = _utc_now()
    started = time.monotonic()
    profile = get_profile(profile_name)
    run_id = "run_" + started_at.strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:8]
    observation_id = "obs_" + uuid.uuid4().hex
    root = Path(root or ROOT).resolve()
    settings = load_settings()
    grounding = grounding_settings(settings)
    if not grounding["enabled"] or grounding["mode"] != "shadow":
        return {"status": "unavailable", "errors": ["grounding_disabled_or_not_shadow"]}
    empty_result = {"status": "rejected", "errors": []}
    if args:
        return {**empty_result, "errors": ["extra_arguments_rejected"]}
    if profile.mode != "read-only":
        return {"status": "unavailable", "errors": ["controlled_execution_requires_g4_sandbox"]}

    try:
        argv_targets = []
        resolved_targets = []
        if profile.name in {"health", "analyzers"}:
            if target is not None or targets:
                raise MeasurementInputError("target_not_allowed")
        elif profile.name == "compare_runs":
            if target is not None or not isinstance(targets, (list, tuple)) or len(targets) != 2:
                raise MeasurementInputError("two_comparison_targets_required")
            for item in targets:
                resolved = _safe_target(root, item, "repository", require_file=True)
                if resolved.stat().st_size > profile.max_output_bytes:
                    raise MeasurementInputError("comparison_input_too_large")
                resolved_targets.append(resolved)
                argv_targets.append(str(resolved))
        else:
            if targets:
                raise MeasurementInputError("multiple_targets_not_allowed")
            default = root if profile.name in {"source_inventory", "dependencies"} else None
            raw_target = target if target is not None else default
            scope = "corpus" if profile.target_scope == "corpus" else "repository"
            require_file = True if profile.name == "binary_header" else False
            resolved = _safe_target(root, raw_target, scope, require_file=require_file)
            resolved_targets.append(resolved)
            argv_targets.append(str(resolved))
    except (MeasurementInputError, OSError) as exc:
        reason = str(exc) if isinstance(exc, MeasurementInputError) else "target_stat_failed"
        return {"status": "rejected", "errors": [reason]}

    node_command = os.getenv("REVERSE_NODE", settings["reverse"].get("node_command", "node"))
    node = shutil.which(node_command)

    version = "unknown"
    try:
        package = json.loads((root / "package.json").read_text(encoding="utf-8"))
        version = str(package.get("version", "unknown"))[:32]
    except (OSError, ValueError):
        pass

    try:
        repo_sha = _repo_sha(root)
    except (OSError, subprocess.SubprocessError, RuntimeError):
        return {"status": "unavailable", "errors": ["repository_sha_unavailable"]}

    if not node:
        observation = Observation(
            id=observation_id, run_id=run_id, profile=profile.name, command=profile.command,
            args=[], target=",".join(path.relative_to(root).as_posix() for path in resolved_targets) if resolved_targets else None,
            target_hash=_target_digest(resolved_targets[0]) if len(resolved_targets) == 1 else None,
            repo_sha=repo_sha, reverse_version=version, host=_host("unavailable"),
            started_at=started_at, duration_ms=max(0, int((time.monotonic() - started) * 1000)),
            status="unavailable", exit_code=None,
            payload_digest="sha256:" + hashlib.sha256(b"").hexdigest(), summary={},
            coverage={"examined": False, "complete": False}, limitations=["node_unavailable"],
        )
        try:
            _record_observation(observation)
        except Exception:
            return {"status": "unavailable", "errors": ["ledger_write_failed"]}
        return {"status": "unavailable", "observation": observation.model_dump(mode="json"),
                "errors": ["node_unavailable"]}

    with tempfile.TemporaryDirectory(prefix="aether-measure-") as home:
        env = {key: os.environ[key] for key in SAFE_ENV_KEYS if os.environ.get(key)}
        env["REVERSE_HOME"] = home
        env["CI"] = "true"
        argv = [node, str(root / "dist" / "cli-main.js"), profile.command]
        argv.extend(profile.fixed_args)
        argv.extend(argv_targets)
        argv.append("--json")
        result = _run_bounded(
            argv,
            root,
            min(profile.timeout_seconds, 120),
            min(profile.max_output_bytes, 1_048_576),
            env,
        )

    raw_stdout = result["stdout"]
    payload_digest = "sha256:" + hashlib.sha256(raw_stdout).hexdigest()
    payload = None
    if result["status"] == "completed" and result["exit_code"] == 0:
        try:
            payload = json.loads(raw_stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            result["status"] = "unparsed"
            result["error"] = "invalid_json"
        else:
            if not _valid_output(profile, payload):
                result["status"] = "unparsed"
                result["error"] = "profile_schema_mismatch"
    elif result["status"] == "completed":
        result["status"] = "failed"

    if result["status"] == "unavailable":
        return {"status": "unavailable", "errors": [result.get("error", "runner_unavailable")]}
    status = result["status"]
    if status == "completed" and isinstance(payload, dict) and payload.get("status") == "partial":
        limitations = ["Reverse returned partial coverage."]
    else:
        limitations = []
    if status in {"timeout", "unparsed"}:
        limitations.append(result.get("error") or status)

    node_version = "unknown"
    try:
        version_result = subprocess.run(
            [node, "--version"], capture_output=True, text=True, timeout=5, check=False
        )
        if version_result.returncode == 0:
            node_version = version_result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass

    observation = Observation(
        id=observation_id,
        run_id=run_id,
        profile=profile.name,
        command=profile.command,
        args=profile.fixed_args + [item.relative_to(root).as_posix() for item in resolved_targets] + ["--json"],
        target=",".join(item.relative_to(root).as_posix() for item in resolved_targets) if resolved_targets else None,
        target_hash=_target_digest(resolved_targets[0]) if len(resolved_targets) == 1 else None,
        repo_sha=repo_sha,
        reverse_version=version,
        host=_host(node_version),
        started_at=started_at,
        duration_ms=result.get("duration_ms", max(0, int((time.monotonic() - started) * 1000))),
        status=status,
        exit_code=result.get("exit_code"),
        payload_digest=payload_digest,
        summary={**(_summary(profile, payload) if payload is not None else {}),
                 **({"stable_payload_digest": _stable_payload_digest(profile, payload)}
                    if payload is not None and profile.name == "source_inventory" else {}),
                 "code_fingerprint": code_fingerprint()},
        coverage={
            "examined": bool(payload is not None),
            "complete": bool(payload is not None and (
                not isinstance(payload, dict) or payload.get("status") == "completed"
                and payload.get("coverage", {}).get("complete", True)
            )),
        },
        limitations=limitations,
    )
    try:
        _record_observation(observation)
        if observation.status == "completed":
            _persist_g4_profile_metrics(observation)
    except Exception:
        return {"status": "unavailable", "errors": ["ledger_write_failed"]}
    return {
        "status": observation.status,
        "observation": observation.model_dump(mode="json"),
        "errors": [] if observation.status in {"completed"} else [limitations[0] if limitations else observation.status],
    }
