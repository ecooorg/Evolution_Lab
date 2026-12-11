from copy import deepcopy
import hashlib
import json
from datetime import datetime, timezone

import pytest

from aether.core.trace_launch_gate_manifest import ELG_MANIFEST_SCHEMA, validate_elg_manifest

NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)


def _manifest():
    payload = {"run_id": "run-1", "base_sha": "a" * 40, "candidate_sha": "b" * 40, "result": "PASS"}
    digest = "sha256:" + hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    ).hexdigest()
    return {
        "schema_version": 1,
        "base_sha": "a" * 40,
        "candidate_sha": "b" * 40,
        "authorization": {"owner_authorized": True},
        "producer_identity": "runner-A",
        "evidence": [{
            "run_id": "run-1", "digest": digest, "payload": payload, "base_sha": "a" * 40, "candidate_sha": "b" * 40,
            "timestamp": "2026-12-09T23:00:00Z",
        }],
        "critic": {"approved": True, "identity": "critic-B"},
        "rollback": {"verified": True, "baseline_sha": "a" * 40, "candidate_sha": "b" * 40},
        "changed_paths": ["src/analysis-demo.ts"],
        "rate_limit": {"used": 1, "maximum": 3},
        "incident": {"downgrade_verified": True},
        "emergency_off": {"verified": True, "evolution_enabled": False},
        "gates": [f"ELG-{number}" for number in range(1, 10)],
    }


def test_elg_manifest_validates_all_nine_static_contracts_without_authority():
    report = validate_elg_manifest(_manifest(), now=NOW)
    assert report["valid"] is True
    assert report["gates_checked"] == [f"ELG-{number}" for number in range(1, 10)]
    assert report["authority_granted"] is False
    assert report["execution_performed"] is False
    assert report["evolution_enabled"] is False


@pytest.mark.parametrize(("mutate", "expected"), [
    (lambda value: value.pop("authorization"), "authorization_missing"),
    (lambda value: value.update(base_sha="bad"), "base_sha_invalid"),
    (lambda value: value.update(candidate_sha="bad"), "candidate_sha_invalid"),
    (lambda value: value["evidence"][0].update(candidate_sha="d" * 40), "evidence_candidate_sha_mismatch"),
    (lambda value: value["evidence"][0]["payload"].update(result="TAMPERED"), "evidence_digest_mismatch"),
    (lambda value: value["evidence"][0].update(base_sha="d" * 40), "evidence_base_sha_mismatch"),
    (lambda value: value["evidence"][0].update(timestamp="2020-01-01T00:00:00Z"), "evidence_stale"),
    (lambda value: value["evidence"].append(deepcopy(value["evidence"][0])), "duplicate_run_id"),
    (lambda value: value.update(rollback={"verified": False, "baseline_sha": "c" * 40, "candidate_sha": "b" * 40}), "rollback_proof_invalid"),
    (lambda value: value.update(changed_paths=["aether/core/loop.py"]), "ring_violation"),
    (lambda value: value.update(changed_paths=["./aether/core/loop.py"]), "changed_paths_invalid"),
    (lambda value: value.update(changed_paths=["aether/core"]), "ring_violation"),
    (lambda value: value.update(rate_limit={"used": 4, "maximum": 3}), "rate_limit_overflow"),
    (lambda value: value.update(incident={"downgrade_verified": False}), "incident_downgrade_failure"),
    (lambda value: value.update(emergency_off={"verified": False, "evolution_enabled": True}), "emergency_off_failure"),
])
def test_elg_manifest_negative_fixtures_fail_closed(mutate, expected):
    value = _manifest()
    mutate(value)
    report = validate_elg_manifest(value, now=NOW)
    assert report["valid"] is False
    assert expected in report["errors"]
    assert report["authority_granted"] is False


def test_elg_manifest_rejects_non_independent_critic_and_invalid_digest():
    value = _manifest()
    value["critic"]["identity"] = value["producer_identity"]
    value["evidence"][0]["digest"] = "not-a-digest"
    report = validate_elg_manifest(value, now=NOW)
    assert report["valid"] is False
    assert "critic_not_independent" in report["errors"]
    assert "evidence_digest_invalid" in report["errors"]


def test_elg_manifest_rejects_malformed_manifest_and_gate_inventory():
    assert validate_elg_manifest(None, now=NOW)["valid"] is False
    value = _manifest()
    value["gates"].pop()
    report = validate_elg_manifest(value, now=NOW)
    assert "gate_inventory_invalid" in report["errors"]


def test_elg_manifest_schema_declares_all_required_static_fields():
    assert ELG_MANIFEST_SCHEMA["type"] == "object"
    assert set(ELG_MANIFEST_SCHEMA["required"]) == {
        "schema_version", "base_sha", "candidate_sha", "authorization", "producer_identity",
        "evidence", "critic", "rollback", "changed_paths", "rate_limit",
        "incident", "emergency_off", "gates",
    }
    assert len(ELG_MANIFEST_SCHEMA["properties"]["gates"]["const"]) == 9
    assert set(ELG_MANIFEST_SCHEMA["properties"]["evidence"]["items"]["required"]) == {
        "run_id", "digest", "payload", "timestamp", "base_sha", "candidate_sha",
    }


def test_elg_manifest_rejects_missing_producer_identity_and_boolean_schema_version():
    value = _manifest()
    value["producer_identity"] = ""
    report = validate_elg_manifest(value, now=NOW)
    assert "producer_identity_invalid" in report["errors"]
    value = _manifest()
    value["schema_version"] = True
    report = validate_elg_manifest(value, now=NOW)
    assert "schema_version_invalid" in report["errors"]
