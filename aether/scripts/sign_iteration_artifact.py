"""Owner-triggered signing of exact-run GROUND iteration evidence artifacts."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from aether.core.iteration_verification import (
    G3_SCENARIOS,
    G5_SCENARIOS,
    G7_SCENARIOS,
    SCHEMA,
    TRUSTED_PUBLIC_KEY_ENV,
    SIGNING_PRIVATE_KEY_ENV,
    _verify_iteration_integrity,
    sign_iteration_record,
)

GATE_SCENARIOS = {"g3": set(G3_SCENARIOS), "g5": set(G5_SCENARIOS), "g7": set(G7_SCENARIOS)}
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def fail(message: str) -> None:
    raise SystemExit(message)


def main() -> None:
    if len(sys.argv) != 5:
        fail("usage: sign_iteration_artifact.py <artifact-dir> <gate> <source-run-id> <source-sha>")
    artifact_dir, gate, source_run_id, source_sha = sys.argv[1:]
    if gate not in GATE_SCENARIOS:
        fail("unsupported_gate")
    if not source_run_id.isdigit() or not SHA1_RE.fullmatch(source_sha):
        fail("invalid_source_run_binding")

    private_pem = os.environ.get(SIGNING_PRIVATE_KEY_ENV, "")
    public_pem = os.environ.get(TRUSTED_PUBLIC_KEY_ENV, "")
    if not private_pem.strip() or not public_pem.strip():
        fail("iteration_signing_keys_unavailable")
    try:
        private_key = serialization.load_pem_private_key(private_pem.encode(), password=None)
        public_key = serialization.load_pem_public_key(public_pem.encode())
    except (TypeError, ValueError):
        fail("iteration_signing_key_invalid")
    if not isinstance(private_key, Ed25519PrivateKey) or not isinstance(public_key, Ed25519PublicKey):
        fail("iteration_signing_key_must_be_ed25519")
    derived = private_key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    trusted = public_key.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    if derived != trusted:
        fail("signing_key_does_not_match_trusted_public_key")

    root = Path(artifact_dir)
    source = root / "iteration-evidence.json"
    if not source.is_file() or source.is_symlink():
        fail("required_iteration_evidence_file_missing")
    try:
        manifest = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        fail("iteration_evidence_json_invalid")
    if not isinstance(manifest, dict) or manifest.get("schema") != SCHEMA or manifest.get("gate") != gate:
        fail("iteration_evidence_manifest_mismatch")
    records = manifest.get("iterations")
    if not isinstance(records, list) or not records:
        fail("iteration_evidence_records_missing")

    seen_scenarios: set[str] = set()
    seen_iteration_ids: set[str] = set()
    seen_run_ids: set[str] = set()
    seen_evidence_ids: set[str] = set()
    seen_critic_run_ids: set[str] = set()
    signed_records = []
    for record in records:
        if not isinstance(record, dict):
            fail("iteration_record_invalid")
        scenario = record.get("scenario_id")
        iteration_id = record.get("iteration_id")
        evidence_ids = record.get("evidence_ids")
        critic = record.get("critic")
        if scenario not in GATE_SCENARIOS[gate] or scenario in seen_scenarios:
            fail("unknown_or_duplicate_scenario")
        if not isinstance(iteration_id, str) or not iteration_id or iteration_id in seen_iteration_ids:
            fail("missing_or_duplicate_iteration_id")
        if (
            not isinstance(record.get("run_id"), str) or not record["run_id"].isdigit()
            or record.get("run_id") == str(source_run_id)
            or record.get("run_id") in seen_run_ids
            or record.get("base_sha") != source_sha
        ):
            fail("iteration_source_run_or_sha_mismatch")
        if record.get("status") != "passed":
            fail("scenario_not_passed")
        if not isinstance(evidence_ids, list) or not evidence_ids or any(not isinstance(x, str) or not x for x in evidence_ids):
            fail("evidence_ids_invalid")
        if len(set(evidence_ids)) != len(evidence_ids) or any(x in seen_evidence_ids for x in evidence_ids):
            fail("duplicate_evidence_id")
        if not isinstance(record.get("evidence_sha256"), str) or not SHA256_RE.fullmatch(record["evidence_sha256"]):
            fail("evidence_digest_invalid")
        if (
            not isinstance(critic, dict) or critic.get("status") != "passed"
            or critic.get("independent") is not True
            or not isinstance(critic.get("critic_id"), str) or not critic["critic_id"]
        ):
            fail("independent_critic_acceptance_required")
        critic_run_id = critic.get("run_id") if isinstance(critic, dict) else None
        if (
            not isinstance(critic_run_id, str) or not critic_run_id.isdigit()
            or critic_run_id == record.get("run_id")
            or critic_run_id == str(source_run_id)
            or critic_run_id in seen_run_ids
            or critic_run_id in seen_critic_run_ids
            or critic.get("base_sha") != source_sha
        ):
            fail("critic_source_binding_mismatch")
        if critic.get("evidence_sha256") != record.get("evidence_sha256"):
            fail("critic_evidence_digest_mismatch")
        if scenario in {"real_storage_reopen", "process_restart_recovery", "crash_and_wal_recovery", "backup_restore"} and record.get("time_model") != "real":
            fail("real_time_scenario_requires_real_time")
        if scenario == "logical_time_retention_expiry" and record.get("time_model") != "logical":
            fail("retention_expiry_requires_logical_time")
        signed = sign_iteration_record(record, gate, private_key_pem=private_pem)
        os.environ[TRUSTED_PUBLIC_KEY_ENV] = public_pem
        if not _verify_iteration_integrity(signed, gate):
            fail("signature_self_verification_failed")
        seen_scenarios.add(scenario)
        seen_iteration_ids.add(iteration_id)
        seen_run_ids.add(record["run_id"])
        seen_run_ids.add(critic_run_id)
        seen_evidence_ids.update(evidence_ids)
        seen_critic_run_ids.add(critic_run_id)
        signed_records.append(signed)

    if gate == "g7" and (
        manifest.get("owner_verified") is not True
        or not isinstance(manifest.get("run_ref"), str)
        or not manifest["run_ref"].strip()
    ):
        fail("g7_owner_verification_required")

    output = dict(manifest)
    output["iterations"] = signed_records
    output["signing"] = {
        "algorithm": "ed25519",
        "source_run_id": str(source_run_id),
        "source_sha": source_sha,
        "signed_records": len(signed_records),
        "manifest_sha256": hashlib.sha256(
            json.dumps(output, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest(),
    }
    destination = root / "signed-iteration-manifest.json"
    destination.write_text(
        json.dumps(output, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Signed {len(signed_records)} {gate} scenario record(s); owner approval and gate closure remain separate.")


if __name__ == "__main__":
    main()
