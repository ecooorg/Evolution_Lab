from aether.core import trace_critic


def test_trace_critic_reports_undetermined_without_evidence(monkeypatch):
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: [])
    report = trace_critic.evaluate_critic_trace_gate([], stakes="S2")
    assert report["actionable"] is False
    assert report["reason"] == "no_evidence"
    assert report["uncertainty"]["undetermined"] is True
    assert report["runtime_blocking"] is False
    assert report["evolution_authority"] is False


def test_trace_critic_leave_one_out_is_explicit_and_read_only(monkeypatch):
    evidence = [
        {"id": "ev-a", "class": "E1", "origin": "DERIVED",
         "method": "indexer@2", "input_hash": "sha256:" + "a" * 64, "quality": 0.8},
        {"id": "ev-b", "class": "E2", "origin": "ANCHORED",
         "method": "reverse@1", "input_hash": "sha256:" + "b" * 64, "quality": 0.7},
    ]
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: evidence)
    report = trace_critic.evaluate_critic_trace_gate(["ev-b", "ev-a"], stakes="S2")
    assert report["evidence_count"] == 2
    assert {item["excluded_evidence_id"] for item in report["leave_one_out"]} == {"ev-a", "ev-b"}
    assert 0 <= report["robustness"] <= 1
    assert report["actionable"] is False
    assert report["reason"] in {"prior_sensitivity_undetermined", "stake_or_leave_one_out_gate"}
    assert report["runtime_blocking"] is False


def test_trace_critic_invalid_stakes_fail_closed(monkeypatch):
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: [])
    report = trace_critic.evaluate_critic_trace_gate([], stakes="S9")
    assert report["actionable"] is False
    assert report["status"] == "undetermined"


def test_t2_03_candidate_gate_requires_verified_preregistration_and_ancestor(monkeypatch):
    record = {
        "metric_ids": ["M-03"],
        "correctness_metric_ids": ["M-07", "M-08"],
        "direction": "lower",
        "commit_sha": "a" * 40,
    }
    monkeypatch.setattr(
        trace_critic, "verify_prediction_chain",
        lambda: {"status": "verified", "verified": True},
    )
    monkeypatch.setattr(trace_critic, "load_prediction_record", lambda _id: record)
    monkeypatch.setattr(
        trace_critic, "load_metric_registry",
        lambda: {
            "M-03": {"kind": "performance", "direction": "lower"},
            "M-07": {"kind": "correctness", "direction": "target"},
            "M-08": {"kind": "correctness", "direction": "target"},
        },
    )
    monkeypatch.setattr(
        trace_critic, "verify_prediction_ancestor",
        lambda *_args: {"status": "verified", "is_ancestor": True},
    )
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: [{"id": "ev-1"}])
    monkeypatch.setattr(
        trace_critic, "evaluate_critic_trace_gate",
        lambda *_args, **_kwargs: {"actionable": True, "uncertainty": {"psi": 0.05}},
    )

    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-1"]
    )
    assert report["candidate_gate_passed"] is True
    assert report["prediction_chain_verified"] is True
    assert report["preregistration_is_ancestor"] is True
    assert report["trace_gate"]["uncertainty"]["psi"] == 0.05
    assert report["candidate_execution_authorized"] is False
    assert report["evolution_authority"] is False


def test_t2_03_candidate_gate_fails_closed_on_unverified_chain_or_bad_metric(monkeypatch):
    monkeypatch.setattr(
        trace_critic, "verify_prediction_chain",
        lambda: {"status": "invalid", "verified": False},
    )
    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-1"]
    )
    assert report["candidate_gate_passed"] is False
    assert report["reason"] == "prediction_chain_not_verified"

    monkeypatch.setattr(
        trace_critic, "verify_prediction_chain",
        lambda: {"status": "verified", "verified": True},
    )
    monkeypatch.setattr(
        trace_critic, "load_prediction_record",
        lambda _id: {
            "metric_ids": ["M-99"], "correctness_metric_ids": [],
            "direction": "lower", "commit_sha": "a" * 40,
        },
    )
    monkeypatch.setattr(trace_critic, "load_metric_registry", lambda: {})
    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-1"]
    )
    assert report["candidate_gate_passed"] is False
    assert report["reason"] == "preregistered_metric_unavailable"
    assert report["evolution_authority"] is False


def test_t2_03_candidate_gate_rejects_non_ancestor_and_psi_failure(monkeypatch):
    evidence = [
        {"id": "ev-1", "class": "E1", "origin": "DERIVED",
         "method": "indexer@2", "input_hash": "sha256:" + "a" * 64, "quality": 0.8},
        {"id": "ev-2", "class": "E2", "origin": "ANCHORED",
         "method": "reverse@1", "input_hash": "sha256:" + "b" * 64, "quality": 0.7},
    ]
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: evidence)
    record = {
        "metric_ids": ["M-03"], "correctness_metric_ids": [],
        "direction": "lower", "commit_sha": "a" * 40,
    }
    monkeypatch.setattr(
        trace_critic, "verify_prediction_chain",
        lambda: {"status": "verified", "verified": True},
    )
    monkeypatch.setattr(trace_critic, "load_prediction_record", lambda _id: record)
    monkeypatch.setattr(
        trace_critic, "load_metric_registry",
        lambda: {"M-03": {"kind": "performance", "direction": "lower"}},
    )
    monkeypatch.setattr(
        trace_critic, "verify_prediction_ancestor",
        lambda *_args: {"status": "rejected", "is_ancestor": False},
    )
    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-1", "ev-2"]
    )
    assert report["reason"] == "preregistration_not_candidate_ancestor"

    monkeypatch.setattr(
        trace_critic, "verify_prediction_ancestor",
        lambda *_args: {"status": "verified", "is_ancestor": True},
    )
    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-1", "ev-2"]
    )
    assert report["candidate_gate_passed"] is False
    assert report["trace_gate"]["actionable"] is False
    assert report["reason"] in {
        "prior_sensitivity_undetermined", "admission_psi_or_robustness_gate",
    }
    assert report["candidate_execution_authorized"] is False

def test_t2_03_candidate_gate_rejects_missing_evidence(monkeypatch):
    monkeypatch.setattr(
        trace_critic, "verify_prediction_chain",
        lambda: {"status": "verified", "verified": True},
    )
    monkeypatch.setattr(
        trace_critic, "load_prediction_record",
        lambda _id: {
            "metric_ids": ["M-03"],
            "correctness_metric_ids": ["M-07"],
            "direction": "lower",
            "commit_sha": "a" * 40,
        },
    )
    monkeypatch.setattr(
        trace_critic, "load_metric_registry",
        lambda: {
            "M-03": {"kind": "performance", "direction": "lower"},
            "M-07": {"kind": "correctness", "direction": "target"},
        },
    )
    monkeypatch.setattr(
        trace_critic, "verify_prediction_ancestor",
        lambda *_args: {"status": "verified", "is_ancestor": True},
    )

    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, []
    )
    assert report["candidate_gate_passed"] is False
    assert report["reason"] == "candidate_evidence_missing"
    assert report["candidate_execution_authorized"] is False
    assert report["evolution_authority"] is False


def test_t2_03_candidate_gate_rejects_duplicate_and_unregistered_evidence(monkeypatch):
    monkeypatch.setattr(trace_critic, "verify_prediction_chain", lambda: {"verified": True})
    monkeypatch.setattr(trace_critic, "load_prediction_record", lambda _id: {
        "metric_ids": ["M-03"], "correctness_metric_ids": [],
        "direction": "lower", "commit_sha": "a" * 40,
    })
    monkeypatch.setattr(trace_critic, "load_metric_registry", lambda: {
        "M-03": {"kind": "performance", "direction": "lower"},
    })
    monkeypatch.setattr(trace_critic, "verify_prediction_ancestor", lambda *_: {
        "is_ancestor": True, "status": "verified",
    })
    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-1", "ev-1"]
    )
    assert report["candidate_gate_passed"] is False
    assert report["reason"] == "candidate_evidence_ids_invalid"

    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: [])
    report = trace_critic.evaluate_preregistered_candidate_gate(
        "pred-example", "b" * 40, ["ev-missing"]
    )
    assert report["candidate_gate_passed"] is False
    assert report["reason"] == "candidate_evidence_not_registered"
