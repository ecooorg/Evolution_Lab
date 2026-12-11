from aether.bridge.measurement import _stable_payload_digest
from aether.bridge.profiles import get_profile


def _payload(observed_at, evidence_id, mtime, artifact_path):
    return {
        "id": evidence_id,
        "generatedAt": observed_at,
        "host": {"hostname": evidence_id, "platform": "linux", "arch": "x64"},
        "schemaVersion": "1.0",
        "operation": "source_inventory",
        "status": "completed",
        "findings": [{"fileCount": 1, "totalBytes": 64, "approximateLines": 3}],
        "evidence": [{
            "id": evidence_id,
            "kind": "directory",
            "source": "/repo/tests/aether/fixtures/measurement-source",
            "observedAt": observed_at,
            "details": {
                "sizeBytes": 32,
                "mtime": mtime,
                "artifactPath": artifact_path,
            },
        }],
        "limitations": ["stable"],
        "errors": [],
        "coverage": {"examined": True, "complete": True},
    }


def test_source_inventory_digest_ignores_ephemeral_evidence_metadata():
    profile = get_profile("source_inventory")
    first = _stable_payload_digest(
        profile, _payload("2026-12-08T10:00:00Z", "run-1", "2026-12-08T10:00:00Z", "/tmp/a.json")
    )
    second = _stable_payload_digest(
        profile, _payload("2026-12-08T10:00:02Z", "run-2", "2026-12-08T10:00:02Z", "/tmp/b.json")
    )
    assert first == second


def test_source_inventory_digest_still_detects_semantic_drift():
    profile = get_profile("source_inventory")
    before = _payload("2026-12-08T10:00:00Z", "run-1", "2026-12-08T10:00:00Z", "/tmp/a.json")
    after = _payload("2026-12-08T10:00:02Z", "run-2", "2026-12-08T10:00:02Z", "/tmp/b.json")
    after["findings"][0]["fileCount"] = 2
    assert _stable_payload_digest(profile, before) != _stable_payload_digest(profile, after)
