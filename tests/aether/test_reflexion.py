import json
from datetime import datetime, timezone

import pytest

from aether.core.reflexion import record_reflexion, retrieve_lessons
from aether.storage import db


def _evidence_fixture(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "memory.db")
    with db.connect() as connection:
        connection.execute(
            "INSERT INTO measurement_runs(run_id,status) VALUES(?,?)",
            ("reflexion-run", "completed"),
        )
        connection.execute(
            """INSERT INTO observations(id,run_id,status,host_json,repo_sha,summary_json)
               VALUES(?,?,?,?,?,?)""",
            (
                "reflexion-observation", "reflexion-run", "completed",
                json.dumps({"host_class": "linux-x64"}), "a" * 40,
                json.dumps({"code_fingerprint": "f" * 40}),
            ),
        )
        for evidence_id, evidence_class, char in (
            ("ev-reflexion", "E1", "b"),
            ("ev-hypothesis", "E0", "c"),
        ):
            connection.execute(
                """INSERT INTO evidence(id,observation_id,class,method,input_hash,quality,created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (
                    evidence_id, "reflexion-observation", evidence_class, "bench_cli@1",
                    "sha256:" + char * 64, 1.0, datetime.now(timezone.utc).isoformat(),
                ),
            )


def test_reflexion_record_contains_prediction_result_cause_and_evidence(tmp_path, monkeypatch):
    _evidence_fixture(monkeypatch, tmp_path)
    result = record_reflexion(
        target_component="src/analysis-demo.ts",
        metric_id="M-03",
        prediction={"expected_delta": -0.10},
        observed_result={"actual_delta": 0.15, "status": "regression"},
        cause_hypothesis="cache invalidation missed a dependent path",
        cause_uncertainty=0.2,
        lesson="verify invalidation across dependent modules",
        evidence_ids=["ev-reflexion"],
        outcome="regression",
    )
    record = result["record"]
    assert record["schema"] == "reflexion@1"
    assert record["prediction"]["expected_delta"] == -0.10
    assert record["observed_result"]["actual_delta"] == 0.15
    assert record["cause_uncertainty"] == 0.2
    assert record["evidence_ids"] == ["ev-reflexion"]
    assert record["status"] == "active"


def test_retrieval_filters_by_scope_uncertainty_and_evidence(tmp_path, monkeypatch):
    _evidence_fixture(monkeypatch, tmp_path)
    record_reflexion(
        "src/analysis-demo.ts", "M-03", 1.0, 1.2,
        "measured regression", 0.2, "recheck this component/metric",
        ["ev-reflexion"], "regression",
    )
    record_reflexion(
        "src/other.ts", "M-03", 1.0, 1.2,
        "different target", 0.1, "not applicable",
        ["ev-reflexion"], "regression",
    )
    record_reflexion(
        "src/analysis-demo.ts", "M-03", 1.0, 1.2,
        "cause is uncertain", 0.9, "do not reuse this lesson",
        ["ev-reflexion"], "regression",
    )
    matches = retrieve_lessons("src/analysis-demo.ts", "M-03")
    assert len(matches) == 1
    record = json.loads(matches[0]["content"])
    assert record["lesson"] == "recheck this component/metric"


def test_reflexion_requires_existing_evidence_quality_and_bounded_uncertainty(tmp_path, monkeypatch):
    _evidence_fixture(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="unknown_reflexion_evidence"):
        record_reflexion(
            "src/analysis-demo.ts", "M-03", 1.0, 1.2,
            "cause", 0.2, "lesson", ["ev-missing"], "regression",
        )
    with pytest.raises(ValueError, match="reflexion_requires_evidence_class_e1_or_higher"):
        record_reflexion(
            "src/analysis-demo.ts", "M-03", 1.0, 1.2,
            "cause", 0.2, "lesson", ["ev-hypothesis"], "regression",
        )
    with pytest.raises(ValueError, match="invalid_cause_uncertainty"):
        record_reflexion(
            "src/analysis-demo.ts", "M-03", 1.0, 1.2,
            "cause", 1.5, "lesson", ["ev-reflexion"], "regression",
        )
