import json

from aether.core.metrics import load_baseline, persist_metric_samples
from aether.storage import db


def test_real_metric_samples_calibrate_host_scoped_baseline(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    code_id = "a" * 40
    host = {"os": "linux", "arch": "x86_64", "node": "v22",
            "host_class": "runner-A", "cpus": 4}
    with db.connect() as connection:
        for index in range(21):
            run_id = f"run-{index}"
            observation_id = f"obs-{index}"
            connection.execute(
                "INSERT INTO measurement_runs(run_id,status) VALUES(?,'completed')",
                (run_id,),
            )
            connection.execute(
                """INSERT INTO observations(id,run_id,status,host_json,summary_json)
                   VALUES(?,?,'completed',?,?)""",
                (observation_id, run_id, json.dumps(host),
                 json.dumps({"code_fingerprint": code_id})),
            )
    for index in range(21):
        persist_metric_samples(f"obs-{index}", "M-01", [100.0 + (index % 2)], "ms", "single")
    baseline = load_baseline("M-01", code_id, "runner-A")
    assert baseline is not None
    assert baseline["n"] == 21
    assert baseline["noisy"] == 0
