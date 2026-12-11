import copy

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aether.core.iteration_verification import (
    G3_SCENARIOS,
    G5_SCENARIOS,
    G7_SCENARIOS,
    LogicalClock,
    evaluate_iteration_manifest,
    sign_iteration_record,
)

_PRIVATE_KEY = Ed25519PrivateKey.generate()
_PRIVATE_PEM = _PRIVATE_KEY.private_bytes(
    serialization.Encoding.PEM,
    serialization.PrivateFormat.PKCS8,
    serialization.NoEncryption(),
).decode("utf-8")
_PUBLIC_PEM = _PRIVATE_KEY.public_key().public_bytes(
    serialization.Encoding.PEM,
    serialization.PublicFormat.SubjectPublicKeyInfo,
).decode("utf-8")


@pytest.fixture(autouse=True)
def _trusted_iteration_key(monkeypatch):
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", _PUBLIC_PEM)


def _record(scenario, index, gate):
    real = scenario in {
        "real_storage_reopen",
        "process_restart_recovery",
        "crash_and_wal_recovery",
        "backup_restore",
    }
    digest = "b" * 64
    run_id = str(10000 + index)
    record = {
        "iteration_id": f"iteration-{index}",
        "scenario_id": scenario,
        "run_id": run_id,
        "status": "passed",
        "base_sha": "a" * 40,
        "evidence_ids": [f"evidence-{index}"],
        "evidence_sha256": digest,
        "time_model": "real" if real else "logical",
        "critic": {
            "status": "passed",
            "independent": True,
            "critic_id": f"critic-v1-{index}",
            "run_id": str(20000 + index),
            "base_sha": "a" * 40,
            "evidence_sha256": digest,
        },
    }
    return sign_iteration_record(
        record, gate, private_key_pem=_PRIVATE_PEM,
        verification_run_id=f"verify-{index}",
    )


def _manifest(gate, scenarios):
    return {
        "schema": "aether-iteration-manifest@1",
        "gate": gate,
        "iterations": [
            _record(scenario, index, gate)
            for index, scenario in enumerate(scenarios)
        ],
        "owner_verified": True,
        "run_ref": "https://github.com/ecooorg/Aether_Reverse/actions/runs/1",
    }


def test_g3_and_g5_require_unique_signed_scenario_iterations():
    for gate, scenarios in (("g3", G3_SCENARIOS), ("g5", G5_SCENARIOS)):
        result = evaluate_iteration_manifest(_manifest(gate, scenarios), gate, scenarios)
        assert result["status"] == "passed"
        assert result["iterations_completed"] == len(scenarios)
        assert result["iterations_remaining"] == 0


def test_g7_requires_logical_and_real_time_evidence_classes():
    result = evaluate_iteration_manifest(
        _manifest("g7", G7_SCENARIOS), "g7", G7_SCENARIOS, True
    )
    assert result["status"] == "passed"
    altered = copy.deepcopy(_manifest("g7", G7_SCENARIOS))
    target = next(
        item for item in altered["iterations"]
        if item["scenario_id"] == "backup_restore"
    )
    target["time_model"] = "logical"
    result = evaluate_iteration_manifest(altered, "g7", G7_SCENARIOS, True)
    assert result["status"] == "pending"
    assert "backup_restore" in result["missing_scenarios"]


def test_iteration_gate_rejects_duplicate_ids_unreviewed_and_unsigned_evidence():
    manifest = _manifest("g3", G3_SCENARIOS)
    manifest["iterations"][1]["iteration_id"] = manifest["iterations"][0]["iteration_id"]
    manifest["iterations"][2]["critic"]["independent"] = False
    manifest["iterations"][3]["integrity"]["verified"] = False
    result = evaluate_iteration_manifest(manifest, "g3", G3_SCENARIOS)
    assert result["status"] == "pending"
    assert result["invalid_records"] == 3
    assert result["iterations_remaining"] == 3
    assert result["tasks_remaining"] == 1


def test_missing_manifest_fails_closed_and_counts_missing_owner_record():
    result = evaluate_iteration_manifest({}, "g7", G7_SCENARIOS, True)
    assert result["status"] == "pending"
    assert result["iterations_completed"] == 0
    assert result["iterations_remaining"] == len(G7_SCENARIOS)
    assert result["tasks_remaining"] == 2


def test_gate_and_schema_binding_are_required():
    result = evaluate_iteration_manifest(
        _manifest("g3", G3_SCENARIOS), "g5", G5_SCENARIOS
    )
    assert result["status"] == "pending"
    assert result["manifest_valid"] is False


def test_logical_clock_advances_without_wall_clock_sleep():
    clock = LogicalClock()
    assert clock.monotonic() == 0.0
    assert clock.sleep(30 * 24 * 60 * 60) == 2_592_000.0
    assert clock.monotonic() == 2_592_000.0


def test_logical_clock_rejects_invalid_advances():
    clock = LogicalClock()
    for value in (-1, float("nan"), float("inf"), True, "10"):
        with pytest.raises(ValueError):
            clock.advance(value)
    assert clock.monotonic() == 0.0


def test_iteration_gate_binds_critic_and_signature_to_same_evidence():
    manifest = _manifest("g3", G3_SCENARIOS)
    manifest["iterations"][0]["critic"]["evidence_sha256"] = "c" * 64
    manifest["iterations"][1]["integrity"]["signed_evidence_sha256"] = "c" * 64
    manifest["iterations"][2]["run_id"] = manifest["iterations"][0]["run_id"]
    result = evaluate_iteration_manifest(manifest, "g3", G3_SCENARIOS)
    assert result["status"] == "pending"
    assert result["invalid_records"] == 3


def test_iteration_gate_rejects_missing_trusted_key(monkeypatch):
    monkeypatch.delenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY")
    result = evaluate_iteration_manifest(
        _manifest("g3", G3_SCENARIOS), "g3", G3_SCENARIOS
    )
    assert result["status"] == "pending"
    assert result["invalid_records"] == len(G3_SCENARIOS)


def test_iteration_gate_rejects_tampered_evidence_digest():
    manifest = _manifest("g3", G3_SCENARIOS)
    manifest["iterations"][0]["evidence_sha256"] = "c" * 64
    result = evaluate_iteration_manifest(manifest, "g3", G3_SCENARIOS)
    assert result["status"] == "pending"
    assert result["invalid_records"] == 1


def test_iteration_gate_rejects_duplicate_scenario_even_with_distinct_signature():
    manifest = _manifest("g3", G3_SCENARIOS)
    duplicate = _record(G3_SCENARIOS[0], 100, "g3")
    manifest["iterations"].append(duplicate)
    result = evaluate_iteration_manifest(manifest, "g3", G3_SCENARIOS)
    assert result["status"] == "pending"
    assert result["invalid_records"] == 1
    assert result["iterations_completed"] == len(G3_SCENARIOS)
