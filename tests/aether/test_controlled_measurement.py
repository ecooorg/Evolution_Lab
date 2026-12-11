import json

from aether.bridge import controlled


def test_controlled_suite_fails_closed_outside_shadow(monkeypatch):
    monkeypatch.setattr(controlled, "load_settings", lambda: {"grounding": {"enabled": True, "mode": "active"}})
    result = controlled.run_controlled_suite()
    assert result == {"status": "unavailable", "errors": ["grounding_disabled_or_not_shadow"]}


def test_controlled_suite_uses_fixed_sandbox_and_records_two_observations(tmp_path, monkeypatch):
    from aether.storage import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(controlled, "ROOT", tmp_path)
    monkeypatch.setattr(controlled, "CORPUS_ROOT", tmp_path / "tests/aether/corpus")
    (tmp_path / "tests/aether/corpus").mkdir(parents=True)
    (tmp_path / "tests/reverse/grounding-corpus").mkdir(parents=True)
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist/cli-main.js").write_text("", encoding="utf-8")
    (tmp_path / "package.json").write_text(json.dumps({"version": "2.0.102"}), encoding="utf-8")
    (tmp_path / "tests/reverse/grounding-corpus/stable-output.mjs").write_text("console.log('ok')", encoding="utf-8")
    monkeypatch.setattr(controlled, "load_settings", lambda: {"grounding": {"enabled": True, "mode": "shadow"}})
    monkeypatch.setattr(controlled, "_repo_sha", lambda root: "a" * 40)
    monkeypatch.setattr(controlled, "_target_digest", lambda target: "sha256:" + "b" * 64)
    monkeypatch.setattr(controlled, "_host", lambda version: {
        "os": "linux", "arch": "x64", "node": version, "host_class": "runner-test", "cpus": 2
    })
    output = (
        'AETHER_GROUND_BENCHMARK_RESULT={"repetitions":10,"successfulRuns":10,"medianDurationMs":12.5}\n'
        'AETHER_GROUND_VALIDATE_RESULT={"passed":true,"checks":3}\n'
        'AETHER_GROUND_CI_METRICS_RESULT={"passed":true,"buildDurationMs":120.0}\n'
    )
    monkeypatch.setattr(controlled, "_run_sandbox", lambda root: {"ok": True, "stdout": output, "exit_code": 0})
    result = controlled.run_controlled_suite(tmp_path)
    assert result["status"] == "completed"
    assert {item["profile"] for item in result["observations"]} == {"bench_cli", "validate_golden", "ci_build"}
    with db.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM observations").fetchone()[0] == 3
        assert connection.execute("SELECT COUNT(*) FROM metric_samples").fetchone()[0] == 3


def test_seeded_control_failure_names_the_detector_verdict(tmp_path, monkeypatch):
    """G4-FLAKE (4.23): a noisy seeded control reports `:noisy` instead of one generic reason."""
    from aether.storage import db
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    monkeypatch.setattr(controlled, "ROOT", tmp_path)
    monkeypatch.setattr(controlled, "CORPUS_ROOT", tmp_path / "tests/aether/corpus")
    (tmp_path / "tests/aether/corpus").mkdir(parents=True)
    (tmp_path / "tests/reverse/grounding-corpus").mkdir(parents=True)
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist/cli-main.js").write_text("", encoding="utf-8")
    (tmp_path / "package.json").write_text(json.dumps({"version": "2.0.102"}), encoding="utf-8")
    (tmp_path / "tests/reverse/grounding-corpus/stable-output.mjs").write_text("console.log('ok')", encoding="utf-8")
    monkeypatch.setattr(controlled, "load_settings", lambda: {"grounding": {"enabled": True, "mode": "shadow"}})
    monkeypatch.setattr(controlled, "_repo_sha", lambda root: "a" * 40)
    monkeypatch.setattr(controlled, "_target_digest", lambda target: "sha256:" + "b" * 64)
    monkeypatch.setattr(controlled, "_host", lambda version: {
        "os": "linux", "arch": "x64", "node": version, "host_class": "runner-test", "cpus": 2
    })
    monkeypatch.setattr(controlled, "_record_metric_evidence", lambda *args: [])
    monkeypatch.setenv("AETHER_SEEDED_REGRESSION", "true")
    noisy = [10.0, 40.0] * 10
    seeded = {"baseline": noisy, "candidate": [value * 1.3 for value in noisy], "interleaved": True,
              "detected": True}
    output = (
        'AETHER_GROUND_BENCHMARK_RESULT={"repetitions":10,"successfulRuns":10,"medianDurationMs":12.5}\n'
        'AETHER_GROUND_VALIDATE_RESULT={"passed":true,"checks":3}\n'
        'AETHER_GROUND_CI_METRICS_RESULT={"passed":true,"buildDurationMs":120.0}\n'
        'AETHER_GROUND_SEEDED_REGRESSION_RESULT=' + json.dumps(seeded) + '\n'
    )
    monkeypatch.setattr(controlled, "_run_sandbox", lambda root, **_kw: {"ok": True, "stdout": output, "exit_code": 0})
    result = controlled.run_controlled_suite(tmp_path)
    assert result["status"] == "failed"
    assert result["errors"] == ["seeded_regression_detector_did_not_flag_regression:noisy"]
    assert result["seeded_regression"]["status"] == "noisy"
