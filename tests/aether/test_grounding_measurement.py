import hashlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from aether.bridge import measurement
from aether.storage import db as storage_db


def _repo(tmp_path):
    (tmp_path / "package.json").write_text('{"version":"2.0.66"}', encoding="utf-8")
    (tmp_path / "dist").mkdir()
    (tmp_path / "tests/aether/corpus").mkdir(parents=True)
    (tmp_path / "src/nested").mkdir(parents=True)
    (tmp_path / "src/nested/file.ts").write_text("export const value = 1;\n", encoding="utf-8")
    return tmp_path


def _payload():
    return {
        "schemaVersion": "1.0",
        "operation": "source_inventory",
        "status": "completed",
        "findings": [{"fileCount": 1, "totalBytes": 10, "approximateLines": 1}],
        "evidence": [],
        "limitations": [],
        "errors": [],
        "coverage": {"examined": True, "complete": True, "notes": []},
    }


def test_target_paths_allow_nested_files_and_reject_parent_traversal(tmp_path):
    root = _repo(tmp_path)
    nested = measurement._safe_target(root, "src/nested", "repository", require_file=False)
    assert nested == root / "src/nested"

    with pytest.raises(measurement.MeasurementInputError, match="parent_traversal"):
        measurement._safe_target(root, "src/../package.json", "repository")

    with pytest.raises(measurement.MeasurementInputError, match="parent_traversal"):
        measurement._safe_target(root, "../outside", "repository")


def test_target_paths_reject_symlinks_even_when_they_resolve_inside_root(tmp_path):
    root = _repo(tmp_path)
    (root / "alias").symlink_to(root / "src", target_is_directory=True)
    with pytest.raises(measurement.MeasurementInputError, match="symlink"):
        measurement._safe_target(root, "alias/nested", "repository", require_file=False)


def test_corpus_scope_rejects_repository_paths_outside_corpus(tmp_path):
    root = _repo(tmp_path)
    with pytest.raises(measurement.MeasurementInputError, match="outside_corpus"):
        measurement._safe_target(root, "src/nested/file.ts", "corpus", require_file=True)


def test_profile_output_schema_rejects_malformed_and_accepts_verified_shape():
    profile = measurement.get_profile("source_inventory")
    assert measurement._valid_output(profile, _payload())
    assert not measurement._valid_output(profile, {"operation": "source_inventory"})
    assert not measurement._valid_output(profile, {**_payload(), "findings": "not-an-array"})


def test_arbitrary_arguments_and_controlled_execution_profiles_fail_closed(tmp_path):
    root = _repo(tmp_path)
    assert measurement.run_profile("health", args=["--unsafe"], root=root)["status"] == "rejected"
    controlled = measurement.run_profile("bench_cli", root=root)
    assert controlled["status"] == "unavailable"
    assert "controlled_execution_requires_g4_sandbox" in controlled["errors"]


def test_output_limit_terminates_process_tree_and_caps_both_streams(monkeypatch):
    class Pipe:
        def __init__(self, payload):
            self.payload = payload

        def read(self, size):
            if not self.payload:
                return b""
            chunk, self.payload = self.payload[:size], self.payload[size:]
            return chunk

        def close(self):
            pass

    class Process:
        pid = 123

        def __init__(self, *args, **kwargs):
            self.stdout = Pipe(b"x" * 100)
            self.stderr = Pipe(b"")
            self.returncode = None
            self.killed = False

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            self.returncode = -9
            return self.returncode

        def kill(self):
            self.killed = True
            self.returncode = -9

    process = Process()
    monkeypatch.setattr(measurement.subprocess, "Popen", lambda *a, **k: process)
    monkeypatch.setattr(measurement, "_terminate_tree", lambda proc: proc.kill())
    result = measurement._run_bounded(["node"], Path.cwd(), 1, 10, {})
    assert result["status"] == "unparsed"
    assert len(result["stdout"]) <= 10
    assert result["error"] == "output_limit_exceeded"
    assert isinstance(result["duration_ms"], int) and result["duration_ms"] >= 0
    assert process.killed


def test_run_profile_records_valid_observation_without_persisting_raw_output(monkeypatch, tmp_path):
    root = _repo(tmp_path)
    database = tmp_path / "memory.db"
    monkeypatch.setattr(storage_db, "DB_PATH", database)
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setattr(measurement.shutil, "which", lambda command: "/usr/bin/node")
    payload = json.dumps(_payload()).encode("utf-8")
    captured = {}

    def fake_run(argv, cwd, timeout_seconds, max_output_bytes, env):
        captured["argv"] = argv
        captured["env"] = env
        return {
            "status": "completed",
            "stdout": payload,
            "stderr": b"",
            "exit_code": 0,
            "duration_ms": 42,
            "error": None,
        }

    monkeypatch.setattr(measurement, "_run_bounded", fake_run)
    monkeypatch.setattr(
        measurement.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="v22.0.0", stderr=""),
    )
    result = measurement.run_profile("source_inventory", "src/nested", root=root)

    assert result["status"] == "completed"
    observation = result["observation"]
    assert observation["repo_sha"] == "a" * 40
    assert observation["duration_ms"] == 42
    assert observation["target"] == "src/nested"
    assert all(not value.startswith("/") for value in observation["args"])
    assert observation["target_hash"] == "sha256:" + hashlib.sha256(
        b"file.ts\0export const value = 1;\n"
    ).hexdigest()
    assert captured["argv"][2] == "source"
    assert captured["argv"][-1] == "--json"
    assert "GITHUB_SHA" not in captured["env"]
    with storage_db.connect() as db:
        row = db.execute("SELECT payload_digest, summary_json FROM observations").fetchone()
        assert row["payload_digest"] == observation["payload_digest"]
        assert "fileCount" in row["summary_json"]
        assert "export const value" not in row["summary_json"]


def test_run_profile_marks_invalid_json_unparsed_and_records_digest(monkeypatch, tmp_path):
    root = _repo(tmp_path)
    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setenv("GITHUB_SHA", "b" * 40)
    monkeypatch.setattr(measurement.shutil, "which", lambda command: "/usr/bin/node")
    monkeypatch.setattr(
        measurement,
        "_run_bounded",
        lambda *a, **k: {
            "status": "completed",
            "stdout": b"{broken",
            "stderr": b"",
            "exit_code": 0,
            "error": None,
        },
    )
    monkeypatch.setattr(
        measurement.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=0, stdout="v22.0.0", stderr=""),
    )
    result = measurement.run_profile("source_inventory", "src/nested", root=root)
    assert result["status"] == "unparsed"
    assert result["observation"]["payload_digest"] == "sha256:" + hashlib.sha256(b"{broken").hexdigest()


def test_run_profile_rejects_extra_args_before_spawning(monkeypatch, tmp_path):
    root = _repo(tmp_path)
    monkeypatch.setattr(measurement.subprocess, "Popen", lambda *a, **k: pytest.fail("must not spawn"))
    result = measurement.run_profile("source_inventory", "src/nested", args=["--anything"], root=root)
    assert result["status"] == "rejected"


def test_output_limit_is_shared_by_stdout_and_stderr(monkeypatch):
    class Pipe:
        def __init__(self, payload):
            self.payload = payload
        def read(self, size):
            if not self.payload:
                return b""
            chunk, self.payload = self.payload[:size], self.payload[size:]
            return chunk
        def close(self):
            pass
    class Process:
        pid = 124
        def __init__(self, *args, **kwargs):
            self.stdout = Pipe(b"a" * 8)
            self.stderr = Pipe(b"b" * 8)
            self.returncode = None
        def poll(self):
            return self.returncode
        def wait(self, timeout=None):
            self.returncode = -9
            return self.returncode
        def kill(self):
            self.returncode = -9
    process = Process()
    monkeypatch.setattr(measurement.subprocess, "Popen", lambda *a, **k: process)
    monkeypatch.setattr(measurement, "_terminate_tree", lambda proc: proc.kill())
    result = measurement._run_bounded(["node"], Path.cwd(), 1, 10, {})
    assert result["status"] == "unparsed"
    assert len(result["stdout"]) + len(result["stderr"]) <= 11


def test_timeout_is_reported_and_process_tree_is_terminated(monkeypatch):
    class Pipe:
        def read(self, size):
            return b""
        def close(self):
            pass
    class Process:
        pid = 125
        stdout = Pipe()
        stderr = Pipe()
        returncode = None
        killed = False
        waits = 0
        def poll(self):
            return self.returncode
        def wait(self, timeout=None):
            self.waits += 1
            if self.waits == 1:
                raise subprocess.TimeoutExpired("node", timeout)
            self.returncode = -9
            return self.returncode
        def kill(self):
            self.killed = True
            self.returncode = -9
    process = Process()
    monkeypatch.setattr(measurement.subprocess, "Popen", lambda *a, **k: process)
    monkeypatch.setattr(measurement, "_terminate_tree", lambda proc: proc.kill())
    result = measurement._run_bounded(["node"], Path.cwd(), 0.01, 100, {})
    assert result["status"] == "timeout"
    assert process.killed


def test_missing_node_is_recorded_as_unavailable_observation(monkeypatch, tmp_path):
    root = _repo(tmp_path)
    monkeypatch.setattr(storage_db, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setenv("GITHUB_SHA", "c" * 40)
    monkeypatch.setattr(measurement.shutil, "which", lambda command: None)
    result = measurement.run_profile("source_inventory", "src/nested", root=root)
    assert result["status"] == "unavailable"
    assert result["observation"]["status"] == "unavailable"
    with storage_db.connect() as db:
        assert db.execute("SELECT COUNT(*) FROM observations").fetchone()[0] == 1


def test_run_profile_fails_closed_when_grounding_is_not_shadow_enabled(monkeypatch, tmp_path):
    root = _repo(tmp_path)
    monkeypatch.setattr(measurement, "load_settings", lambda: {"runtime": {}, "security": {}})
    monkeypatch.setattr(measurement.subprocess, "Popen", lambda *a, **k: pytest.fail("must not spawn"))
    result = measurement.run_profile("health", root=root)
    assert result == {"status": "unavailable", "errors": ["grounding_disabled_or_not_shadow"]}


def test_host_uses_github_runner_environment_and_image_version(monkeypatch):
    monkeypatch.delenv("GITHUB_RUNNER_OS", raising=False)
    monkeypatch.delenv("AETHER_HOST_CLASS", raising=False)
    monkeypatch.setenv("RUNNER_OS", "Linux")
    monkeypatch.setenv("RUNNER_ARCH", "X64")
    monkeypatch.setenv("ImageOS", "ubuntu24")
    monkeypatch.setenv("ImageVersion", "20261201.1.0")
    host = measurement._host("v22.0.0")
    assert host["host_class"] == "gh-linux-x64-ubuntu24-20261201.1.0"


def test_host_class_override_is_preserved_and_local_fallback_is_explicit(monkeypatch):
    for key in ("RUNNER_OS", "RUNNER_ARCH", "ImageOS", "ImageVersion", "AETHER_HOST_CLASS"):
        monkeypatch.delenv(key, raising=False)
    assert measurement._host("unknown")["host_class"] == "local"
    monkeypatch.setenv("RUNNER_OS", "Linux")
    monkeypatch.setenv("AETHER_HOST_CLASS", "reviewed-runner")
    assert measurement._host("unknown")["host_class"] == "reviewed-runner"
