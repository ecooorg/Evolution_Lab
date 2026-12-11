import json

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aether.scripts.sign_iteration_artifact import main




@pytest.fixture(autouse=True)
def _deterministic_verification_run_id(monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_ID", "99999")


def _keys():
    private = Ed25519PrivateKey.generate()
    private_pem = private.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    return private_pem, public_pem


def _manifest():
    sha = "a" * 40
    digest = "b" * 64
    run_id = "11111"
    return {
        "schema": "aether-iteration-manifest@1",
        "gate": "g3",
        "iterations": [{
            "iteration_id": "iteration-1",
            "scenario_id": "graph_invariant_replay",
            "run_id": run_id,
            "status": "passed",
            "base_sha": sha,
            "evidence_ids": ["evidence-1"],
            "evidence_sha256": digest,
            "time_model": "logical",
            "critic": {
                "status": "passed",
                "independent": True,
                "critic_id": "critic-1",
                "run_id": "22345",
                "base_sha": sha,
                "evidence_sha256": digest,
            },
        }],
    }


def test_signer_binds_artifact_to_source_run_and_sha(tmp_path, monkeypatch):
    private_pem, public_pem = _keys()
    (tmp_path / "iteration-evidence.json").write_text(json.dumps(_manifest()))
    monkeypatch.setenv("AETHER_ITERATION_SIGNING_PRIVATE_KEY", private_pem)
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", public_pem)
    monkeypatch.setenv("GITHUB_RUN_ID", "99999")
    monkeypatch.setattr(
        "sys.argv",
        ["sign_iteration_artifact.py", str(tmp_path), "g3", "12345", "a" * 40],
    )

    main()

    signed = json.loads((tmp_path / "signed-iteration-manifest.json").read_text())
    record = signed["iterations"][0]
    assert record["integrity"]["algorithm"] == "ed25519"
    assert record["integrity"]["verification_run_id"] == "99999"
    assert signed["signing"]["source_run_id"] == "12345"
    assert signed["signing"]["source_sha"] == "a" * 40


def test_signer_rejects_source_sha_mismatch(tmp_path, monkeypatch):
    private_pem, public_pem = _keys()
    (tmp_path / "iteration-evidence.json").write_text(json.dumps(_manifest()))
    monkeypatch.setenv("AETHER_ITERATION_SIGNING_PRIVATE_KEY", private_pem)
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", public_pem)
    monkeypatch.setattr(
        "sys.argv",
        ["sign_iteration_artifact.py", str(tmp_path), "g3", "12345", "c" * 40],
    )
    with pytest.raises(SystemExit, match="iteration_source_run_or_sha_mismatch"):
        main()


def test_signer_rejects_mismatched_keypair(tmp_path, monkeypatch):
    private_pem, _ = _keys()
    _, wrong_public_pem = _keys()
    (tmp_path / "iteration-evidence.json").write_text(json.dumps(_manifest()))
    monkeypatch.setenv("AETHER_ITERATION_SIGNING_PRIVATE_KEY", private_pem)
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", wrong_public_pem)
    monkeypatch.setattr(
        "sys.argv",
        ["sign_iteration_artifact.py", str(tmp_path), "g3", "12345", "a" * 40],
    )
    with pytest.raises(SystemExit, match="signing_key_does_not_match_trusted_public_key"):
        main()


def test_signer_rejects_reused_evidence_ids_across_scenarios(tmp_path, monkeypatch):
    private_pem, public_pem = _keys()
    manifest = _manifest()
    duplicate = dict(manifest["iterations"][0])
    duplicate["iteration_id"] = "iteration-2"
    duplicate["scenario_id"] = "structural_evidence_coverage"
    duplicate["run_id"] = "12346"
    duplicate["critic"] = dict(duplicate["critic"], run_id="22346")
    manifest["iterations"].append(duplicate)
    (tmp_path / "iteration-evidence.json").write_text(json.dumps(manifest))
    monkeypatch.setenv("AETHER_ITERATION_SIGNING_PRIVATE_KEY", private_pem)
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", public_pem)
    monkeypatch.setattr(
        "sys.argv",
        ["sign_iteration_artifact.py", str(tmp_path), "g3", "12345", "a" * 40],
    )
    with pytest.raises(SystemExit, match="duplicate_evidence_id"):
        main()


def test_signer_rejects_critic_reusing_scenario_run(tmp_path, monkeypatch):
    private_pem, public_pem = _keys()
    manifest = _manifest()
    manifest["iterations"][0]["critic"]["run_id"] = manifest["iterations"][0]["run_id"]
    (tmp_path / "iteration-evidence.json").write_text(json.dumps(manifest))
    monkeypatch.setenv("AETHER_ITERATION_SIGNING_PRIVATE_KEY", private_pem)
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", public_pem)
    monkeypatch.setattr(
        "sys.argv",
        ["sign_iteration_artifact.py", str(tmp_path), "g3", "12345", "a" * 40],
    )
    with pytest.raises(SystemExit, match="critic_source_binding_mismatch"):
        main()



def test_signer_rejects_batch_run_reused_as_scenario_run(tmp_path, monkeypatch):
    private_pem, public_pem = _keys()
    manifest = _manifest()
    manifest["iterations"][0]["run_id"] = "12345"
    (tmp_path / "iteration-evidence.json").write_text(json.dumps(manifest))
    monkeypatch.setenv("AETHER_ITERATION_SIGNING_PRIVATE_KEY", private_pem)
    monkeypatch.setenv("AETHER_ITERATION_TRUSTED_PUBLIC_KEY", public_pem)
    monkeypatch.setattr(
        "sys.argv",
        ["sign_iteration_artifact.py", str(tmp_path), "g3", "12345", "a" * 40],
    )
    with pytest.raises(SystemExit, match="iteration_source_run_or_sha_mismatch"):
        main()
