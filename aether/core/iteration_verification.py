"""Evidence-driven verification iteration contracts for Aether launch gates."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "aether-iteration-manifest@1"
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

G3_SCENARIOS = (
    "graph_invariant_replay",
    "structural_evidence_coverage",
    "confidence_drift_detection",
    "contradiction_detection",
    "stale_node_handling",
    "independent_graph_rebuild",
    "same_sha_reproducibility",
)
G5_SCENARIOS = (
    "shadow_selection_determinism",
    "selection_authority_isolation",
    "owner_priority_safety",
    "shadow_overhead_bound",
    "capacity_and_overlap",
    "drive_comparison_replay",
    "pipeline_failure_refusal",
    "shadow_runtime_safety",
)
T2_03_SCENARIOS = (
    "valid_candidate", "missing_preregistration", "altered_intent",
    "changed_base_sha", "missing_evidence", "incorrect_metric", "critic_rejection",
)
T2_04_SCENARIOS = ("probation_cycle_1", "probation_cycle_2", "probation_cycle_3")
G7_SCENARIOS = (
    "logical_time_retention_expiry",
    "real_storage_reopen",
    "process_restart_recovery",
    "crash_and_wal_recovery",
    "backup_restore",
    "corruption_detection",
    "evidence_tamper_detection",
    "storage_growth_bound",
    "same_sha_replay_reproducibility",
)
TRUSTED_PUBLIC_KEY_ENV = "AETHER_ITERATION_TRUSTED_PUBLIC_KEY"
SIGNING_PRIVATE_KEY_ENV = "AETHER_ITERATION_SIGNING_PRIVATE_KEY"
TRUSTED_ANCHOR_REF = "github-actions-variable:AETHER_ITERATION_TRUSTED_PUBLIC_KEY"


def _iteration_signing_payload(record, gate):
    payload = {
        "schema": SCHEMA,
        "gate": gate,
        "iteration_id": record.get("iteration_id"),
        "scenario_id": record.get("scenario_id"),
        "run_id": record.get("run_id"),
        "status": record.get("status"),
        "base_sha": record.get("base_sha"),
        "evidence_ids": record.get("evidence_ids"),
        "evidence_sha256": record.get("evidence_sha256"),
        "time_model": record.get("time_model"),
        "critic": record.get("critic"),
    }
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def sign_iteration_record(record, gate, private_key_pem=None, verification_run_id=None):
    """Sign a complete scenario record with the repository's Ed25519 iteration key."""
    if not isinstance(record, dict) or not isinstance(gate, str) or not gate:
        raise ValueError("invalid_iteration_signing_input")
    pem = private_key_pem or os.getenv(SIGNING_PRIVATE_KEY_ENV)
    if not isinstance(pem, str) or not pem.strip():
        raise ValueError("iteration_signing_private_key_unavailable")
    try:
        private_key = serialization.load_pem_private_key(pem.encode("utf-8"), password=None)
    except (TypeError, ValueError) as exc:
        raise ValueError("iteration_signing_private_key_invalid") from exc
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("iteration_signing_key_must_be_ed25519")
    public_key = private_key.public_key()
    public_der = public_key.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    fingerprint = hashlib.sha256(public_der).hexdigest()
    signature = private_key.sign(_iteration_signing_payload(record, gate)).hex()
    verification_run_id = str(
        verification_run_id or os.getenv("GITHUB_RUN_ID", "")
    ).strip()
    if not verification_run_id:
        raise ValueError("iteration_verification_run_id_required")
    signed = dict(record)
    signed["integrity"] = {
        "verified": True,
        "algorithm": "ed25519",
        "signer_fingerprint": fingerprint,
        "signature_ref": "ed25519:" + hashlib.sha256(bytes.fromhex(signature)).hexdigest(),
        "signature": signature,
        "signed_evidence_sha256": record.get("evidence_sha256"),
        "verification_run_id": verification_run_id,
        "trusted_anchor_ref": TRUSTED_ANCHOR_REF,
    }
    return signed


def _verify_iteration_integrity(record, gate):
    """Verify the signature against the pinned public key; metadata alone is never proof."""
    integrity = record.get("integrity")
    pem = os.getenv(TRUSTED_PUBLIC_KEY_ENV)
    if not isinstance(integrity, dict) or not isinstance(pem, str) or not pem.strip():
        return False
    signature = integrity.get("signature")
    if not isinstance(signature, str) or re.fullmatch(r"[0-9a-f]{128}", signature) is None:
        return False
    try:
        public_key = serialization.load_pem_public_key(pem.encode("utf-8"))
        if not isinstance(public_key, Ed25519PublicKey):
            return False
        public_der = public_key.public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        fingerprint = hashlib.sha256(public_der).hexdigest()
        if (
            integrity.get("verified") is not True
            or integrity.get("algorithm") != "ed25519"
            or integrity.get("signer_fingerprint") != fingerprint
            or integrity.get("signature_ref")
            != "ed25519:" + hashlib.sha256(bytes.fromhex(signature)).hexdigest()
            or integrity.get("signed_evidence_sha256") != record.get("evidence_sha256")
            or not isinstance(integrity.get("verification_run_id"), str)
            or not integrity["verification_run_id"]
            or integrity.get("trusted_anchor_ref") != TRUSTED_ANCHOR_REF
        ):
            return False
        public_key.verify(bytes.fromhex(signature), _iteration_signing_payload(record, gate))
        return True
    except (InvalidSignature, TypeError, ValueError, OSError):
        return False


REAL_TIME_SCENARIOS = {
    "real_storage_reopen",
    "process_restart_recovery",
    "crash_and_wal_recovery",
    "backup_restore",
}


@dataclass
class LogicalClock:
    """Deterministic monotonic clock for accelerated, explicitly simulated scenarios."""

    elapsed_seconds: float = 0.0

    def monotonic(self):
        return self.elapsed_seconds

    def advance(self, seconds):
        if (
            isinstance(seconds, bool)
            or not isinstance(seconds, (int, float))
            or not math.isfinite(float(seconds))
            or seconds < 0
        ):
            raise ValueError("logical_clock_advance_must_be_finite_non_negative")
        self.elapsed_seconds += float(seconds)
        return self.elapsed_seconds

    def sleep(self, seconds):
        """Advance virtual time without blocking the test process."""
        return self.advance(seconds)


def evaluate_iteration_manifest(manifest, gate, required_scenarios, owner_required=False):
    """Count only unique, passed, independently reviewed and integrity-verified iterations."""
    required = tuple(required_scenarios)
    records = manifest.get("iterations", []) if isinstance(manifest, dict) else []
    valid_by_scenario = {}
    seen_iteration_ids = set()
    seen_run_ids = set()
    seen_critic_run_ids = set()
    seen_scenarios = set()
    seen_evidence_ids = set()
    invalid_records = 0
    if not isinstance(records, list):
        records = []
        invalid_records = 1

    for record in records:
        if not isinstance(record, dict):
            invalid_records += 1
            continue
        iteration_id = record.get("iteration_id")
        scenario = record.get("scenario_id")
        run_id = record.get("run_id")
        evidence_ids = record.get("evidence_ids")
        critic = record.get("critic")
        integrity = record.get("integrity")
        valid = (
            isinstance(iteration_id, str)
            and bool(iteration_id)
            and iteration_id not in seen_iteration_ids
            and isinstance(run_id, str)
            and bool(run_id)
            and run_id not in seen_run_ids
            and scenario in required
            and record.get("status") == "passed"
            and isinstance(record.get("base_sha"), str)
            and SHA1_RE.fullmatch(record["base_sha"]) is not None
            and isinstance(evidence_ids, list)
            and bool(evidence_ids)
            and all(isinstance(item, str) and item for item in evidence_ids)
            and len(set(evidence_ids)) == len(evidence_ids)
            and isinstance(record.get("evidence_sha256"), str)
            and SHA256_RE.fullmatch(record["evidence_sha256"]) is not None
            and isinstance(critic, dict)
            and critic.get("status") == "passed"
            and critic.get("independent") is True
            and isinstance(critic.get("critic_id"), str)
            and bool(critic["critic_id"])
            and isinstance(critic.get("run_id"), str)
            and critic["run_id"].isdigit()
            and critic.get("run_id") != run_id
            and critic.get("run_id") not in seen_run_ids
            and critic.get("run_id") not in seen_critic_run_ids
            and critic.get("base_sha") == record.get("base_sha")
            and critic.get("evidence_sha256") == record.get("evidence_sha256")
            and isinstance(integrity, dict)
            and integrity.get("verified") is True
            and integrity.get("algorithm") == "ed25519"
            and isinstance(integrity.get("signer_fingerprint"), str)
            and bool(integrity["signer_fingerprint"])
            and isinstance(integrity.get("signature_ref"), str)
            and bool(integrity["signature_ref"])
            and integrity.get("signed_evidence_sha256") == record.get("evidence_sha256")
            and isinstance(integrity.get("verification_run_id"), str)
            and bool(integrity["verification_run_id"])
            and integrity.get("trusted_anchor_ref") == TRUSTED_ANCHOR_REF
            and _verify_iteration_integrity(record, gate)
        )
        if scenario in REAL_TIME_SCENARIOS:
            valid = valid and record.get("time_model") == "real"
        if scenario == "logical_time_retention_expiry":
            valid = valid and record.get("time_model") == "logical"
        if not valid:
            invalid_records += 1
            continue
        if scenario in seen_scenarios or any(item in seen_evidence_ids for item in evidence_ids):
            invalid_records += 1
            continue
        seen_iteration_ids.add(iteration_id)
        seen_run_ids.add(run_id)
        seen_run_ids.add(critic["run_id"])
        seen_critic_run_ids.add(critic["run_id"])
        seen_scenarios.add(scenario)
        seen_evidence_ids.update(evidence_ids)
        valid_by_scenario[scenario] = record

    missing = [scenario for scenario in required if scenario not in valid_by_scenario]
    owner_ok = (
        not owner_required
        or (
            isinstance(manifest, dict)
            and manifest.get("owner_verified") is True
            and isinstance(manifest.get("run_ref"), str)
            and bool(manifest["run_ref"])
        )
    )
    schema_ok = (
        isinstance(manifest, dict)
        and manifest.get("schema") == SCHEMA
        and manifest.get("gate") == gate
    )
    remaining = len(missing)
    tasks_remaining = int(not owner_ok) + int(not schema_ok) + int(invalid_records > 0)
    passed = schema_ok and owner_ok and not missing and invalid_records == 0
    return {
        "status": "passed" if passed else "pending",
        "gate": gate,
        "iterations_required": len(required),
        "iterations_completed": len(valid_by_scenario),
        "iterations_remaining": remaining,
        "tasks_remaining": tasks_remaining,
        "missing_scenarios": missing,
        "next_iterations": [
            {
                "scenario_id": scenario,
                "time_model": "real" if scenario in REAL_TIME_SCENARIOS else "logical",
            }
            for scenario in missing
        ],
        "invalid_records": invalid_records,
        "owner_verified": owner_ok,
        "manifest_valid": schema_ok,
        "run_ref": manifest.get("run_ref") if isinstance(manifest, dict) else None,
        "evidence_basis": "unique scenario coverage + independent Critic + signed evidence",
    }


def load_iteration_manifest(repo_root, gate, required_scenarios, owner_required=False):
    """Load one repository-local acceptance manifest; missing files fail closed."""
    path = Path(repo_root) / "aether" / "state" / f"{gate}_iteration_acceptance.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}
    return evaluate_iteration_manifest(manifest, gate, required_scenarios, owner_required)
