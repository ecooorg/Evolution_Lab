import json

from aether.core.metrics import calibrate_metric_baseline
from aether.storage import db


def test_baseline_calibration_uses_latest_predeclared_window(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    code_id = "a" * 40
    host = "gh-linux-x64-test"
    with db.connect() as connection:
        for index in range(28):
            observation_id = f"obs-{index}"
            connection.execute(
                "INSERT INTO measurement_runs(run_id,status) VALUES(?, 'completed')",
                (f"run-{index}",),
            )
            connection.execute(
                """INSERT INTO observations(
                    id,run_id,status,host_json,summary_json,started_at
                ) VALUES(?,?,'completed',?,?,?)""",
                (
                    observation_id, f"run-{index}",
                    json.dumps({"host_class": host}),
                    json.dumps({"code_fingerprint": code_id}),
                    f"2026-12-08T00:{index:02d}:00+00:00",
                ),
            )
            # First seven samples are intentionally noisy; the latest 21
            # form the predeclared stable calibration window.
            value = [50, 500, 80, 600, 100, 700, 120][index] if index < 7 else [
                100, 101, 99
            ][(index - 7) % 3]
            connection.execute(
                """INSERT INTO metric_samples(
                    observation_id,metric_id,value,unit,run_index,arm
                ) VALUES(?, 'M-01', ?, 'ms', 0, 'single')""",
                (observation_id, float(value)),
            )

    result = calibrate_metric_baseline("M-01", code_id, host)
    assert result["status"] == "calibrated"
    assert result["n"] == 21
    assert result["median"] == 100

def test_noisy_profiles_use_twenty_one_latest_samples_without_relaxing_cv(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    code_id = "b" * 40
    host = "gh-linux-x64-test"
    stable = [100, 101, 99] * 7
    with db.connect() as connection:
        for index in range(27):
            observation_id = f"obs-noisy-{index}"
            connection.execute(
                "INSERT INTO measurement_runs(run_id,status) VALUES(?, 'completed')",
                (f"run-noisy-{index}",),
            )
            connection.execute(
                """INSERT INTO observations(
                    id,run_id,status,host_json,summary_json,started_at
                ) VALUES(?,?,'completed',?,?,?)""",
                (
                    observation_id, f"run-noisy-{index}",
                    json.dumps({"host_class": host}),
                    json.dumps({"code_fingerprint": code_id}),
                    f"2026-12-08T01:{index:02d}:00+00:00",
                ),
            )
            value = [50, 500, 80, 600, 100, 700][index] if index < 6 else stable[index - 6]
            for metric_id in ("M-04", "M-06"):
                connection.execute(
                    """INSERT INTO metric_samples(
                        observation_id,metric_id,value,unit,run_index,arm
                    ) VALUES(?,?,?,'ms',0,'single')""",
                    (observation_id, metric_id, float(value)),
                )

    from aether.core.metrics import load_metric_registry
    registry = load_metric_registry()
    assert registry["M-04"]["min_runs"] == 21
    assert registry["M-06"]["min_runs"] == 21
    assert registry["M-04"]["max_cv"] == 0.10
    assert registry["M-06"]["max_cv"] == 0.10
    assert registry["M-04"]["control_min_runs"] == 10
    assert registry["M-06"]["control_min_runs"] == 10

    for metric_id in ("M-04", "M-06"):
        result = calibrate_metric_baseline(metric_id, code_id, host)
        assert result["status"] == "calibrated"
        assert result["n"] == 21
        assert result["median"] == 100



def test_m01_registry_uses_expanded_calibration_and_control_windows():
    from aether.core.metrics import load_metric_registry

    metric = load_metric_registry()["M-01"]
    assert metric["min_runs"] == 21
    assert metric["control_min_runs"] == 14
    assert metric["max_cv"] == 0.10

def test_negative_control_floor_is_independent_of_live_candidate_floor():
    from aether.core.metrics import load_metric_registry

    registry = load_metric_registry()
    assert registry["M-01"]["control_min_runs"] == 14
    for metric_id in ("M-02", "M-03", "M-04", "M-05", "M-06", "M-07", "M-08"):
        assert registry[metric_id]["control_min_runs"] == 10
    # Correctness live-candidate requirements remain three; the independent
    # same-code negative control deliberately collects ten observations/arm.
    assert registry["M-07"]["min_runs"] == 3
    assert registry["M-08"]["min_runs"] == 3
