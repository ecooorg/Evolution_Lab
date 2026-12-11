"""Offline ELG-1…ELG-9 manifest validation; this grants no launch authority."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone

_SHA = re.compile(r"^[0-9a-f]{40}$")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_REQUIRED_GATES = tuple(f"ELG-{number}" for number in range(1, 10))
_PROTECTED_PREFIXES = (
    "aether/core/", "aether/llm/", "aether/storage/", "aether/comms/",
    "aether/config/", "aether/state/", ".github/workflows/",
)


ELG_MANIFEST_SCHEMA = {
    "type": "object",
    "required": [
        "schema_version", "base_sha", "candidate_sha", "authorization", "producer_identity",
        "evidence", "critic", "rollback", "changed_paths", "rate_limit",
        "incident", "emergency_off", "gates",
    ],
    "properties": {
        "schema_version": {"const": 1},
        "base_sha": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
        "candidate_sha": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
        "authorization": {"type": "object", "required": ["owner_authorized"]},
        "producer_identity": {"type": "string", "minLength": 1},
        "evidence": {
            "type": "array", "minItems": 1,
            "items": {
                "type": "object",
                "required": ["run_id", "digest", "payload", "timestamp", "base_sha", "candidate_sha"],
                "properties": {
                    "run_id": {"type": "string", "minLength": 1},
                    "digest": {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"},
                    "payload": {"type": "object"},
                    "timestamp": {"type": "string", "format": "date-time"},
                    "base_sha": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
                    "candidate_sha": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
                },
            },
        },
        "critic": {"type": "object", "required": ["approved", "identity"]},
        "rollback": {"type": "object", "required": ["verified", "baseline_sha"]},
        "changed_paths": {"type": "array"},
        "rate_limit": {"type": "object", "required": ["used", "maximum"]},
        "incident": {"type": "object", "required": ["downgrade_verified"]},
        "emergency_off": {"type": "object", "required": ["verified", "evolution_enabled"]},
        "gates": {"const": [f"ELG-{number}" for number in range(1, 10)]},
    },
}

def validate_elg_manifest(manifest, now=None, max_evidence_age_seconds=86400):
    """Validate static evidence only; never execute a launch gate or grant authority."""
    errors = []
    if not isinstance(manifest, dict):
        return {"valid": False, "errors": ["manifest_not_object"], "authority_granted": False}
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 1:
        errors.append("schema_version_invalid")
    if not isinstance(manifest.get("base_sha"), str) or not _SHA.fullmatch(manifest["base_sha"]):
        errors.append("base_sha_invalid")
    if not isinstance(manifest.get("candidate_sha"), str) or not _SHA.fullmatch(manifest["candidate_sha"]):
        errors.append("candidate_sha_invalid")
    authorization = manifest.get("authorization")
    if not isinstance(authorization, dict) or authorization.get("owner_authorized") is not True:
        errors.append("authorization_missing")
    evidence = manifest.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        errors.append("evidence_missing")
        evidence = []
    seen_run_ids = set()
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    for item in evidence:
        if not isinstance(item, dict):
            errors.append("evidence_record_invalid")
            continue
        run_id = item.get("run_id")
        if not isinstance(run_id, str) or not run_id.strip():
            errors.append("evidence_run_id_invalid")
        elif run_id in seen_run_ids:
            errors.append("duplicate_run_id")
        else:
            seen_run_ids.add(run_id)
        digest = item.get("digest")
        payload = item.get("payload")
        if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
            errors.append("evidence_digest_invalid")
        if not isinstance(payload, dict):
            errors.append("evidence_payload_invalid")
        else:
            try:
                canonical_payload = json.dumps(
                    payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
                ).encode("utf-8")
                expected_digest = "sha256:" + hashlib.sha256(canonical_payload).hexdigest()
                if digest != expected_digest:
                    errors.append("evidence_digest_mismatch")
                if (payload.get("run_id") != run_id
                        or payload.get("base_sha") != manifest.get("base_sha")
                        or payload.get("candidate_sha") != manifest.get("candidate_sha")):
                    errors.append("evidence_payload_binding_mismatch")
            except (TypeError, ValueError):
                errors.append("evidence_payload_invalid")
        if item.get("base_sha") != manifest.get("base_sha"):
            errors.append("evidence_base_sha_mismatch")
        if item.get("candidate_sha") != manifest.get("candidate_sha"):
            errors.append("evidence_candidate_sha_mismatch")
        try:
            timestamp = item.get("timestamp")
            observed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            if observed.tzinfo is None:
                raise ValueError("timezone_required")
            age = (current - observed.astimezone(timezone.utc)).total_seconds()
            if age < 0 or age > max_evidence_age_seconds:
                errors.append("evidence_stale")
        except (AttributeError, TypeError, ValueError):
            errors.append("evidence_timestamp_invalid")
    producer = manifest.get("producer_identity")
    if not isinstance(producer, str) or not producer.strip():
        errors.append("producer_identity_invalid")
    critic = manifest.get("critic")
    if (not isinstance(critic, dict) or critic.get("approved") is not True
            or not isinstance(critic.get("identity"), str) or not critic.get("identity")
            or critic.get("identity") == producer):
        errors.append("critic_not_independent")
    rollback = manifest.get("rollback")
    if (not isinstance(rollback, dict) or rollback.get("verified") is not True
            or not isinstance(rollback.get("baseline_sha"), str)
            or not _SHA.fullmatch(rollback["baseline_sha"])
            or rollback["baseline_sha"] != manifest.get("base_sha")
            or rollback.get("candidate_sha") != manifest.get("candidate_sha")):
        errors.append("rollback_proof_invalid")
    changed_paths = manifest.get("changed_paths")
    if (not isinstance(changed_paths, list)
            or any(not isinstance(path, str) or not path or path.startswith("/")
                   or "\\" in path or "\x00" in path
                   or any(part in {"", ".", ".."} for part in path.split("/"))
                   or ":" in path.split("/")[0] for path in changed_paths)):
        errors.append("changed_paths_invalid")
    elif any(
        path == prefix.rstrip("/") or path.startswith(prefix)
        for path in changed_paths for prefix in _PROTECTED_PREFIXES
    ):
        errors.append("ring_violation")
    rate = manifest.get("rate_limit")
    if (not isinstance(rate, dict) or isinstance(rate.get("used"), bool)
            or not isinstance(rate.get("used"), int) or isinstance(rate.get("maximum"), bool)
            or not isinstance(rate.get("maximum"), int) or rate.get("maximum", 0) < 1
            or rate.get("used", 0) < 0 or rate.get("used", 0) > rate.get("maximum", 0)):
        errors.append("rate_limit_overflow")
    incident = manifest.get("incident")
    if not isinstance(incident, dict) or incident.get("downgrade_verified") is not True:
        errors.append("incident_downgrade_failure")
    emergency = manifest.get("emergency_off")
    if (not isinstance(emergency, dict) or emergency.get("verified") is not True
            or emergency.get("evolution_enabled") is not False):
        errors.append("emergency_off_failure")
    if manifest.get("gates") != list(_REQUIRED_GATES):
        errors.append("gate_inventory_invalid")
    return {
        "valid": not errors,
        "errors": list(dict.fromkeys(errors)),
        "authority_granted": False,
        "execution_performed": False,
        "evolution_enabled": False,
        "gates_checked": list(_REQUIRED_GATES),
    }
