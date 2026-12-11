"""Persist provenance-bound build and test-suite timings collected by CI."""
import argparse
import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from aether.bridge.measurement import ROOT, _host, _record_observation, _repo_sha, _target_digest, code_fingerprint
from aether.core.evidence import record_evidence
from aether.core.metrics import persist_metric_samples
from aether.storage.schemas import Observation


def record_ci_metric(metric_id, duration_ms, exit_code, root=None):
    if metric_id not in {"M-01", "M-02"}:
        raise ValueError("unsupported_ci_metric")
    if isinstance(duration_ms, bool) or not isinstance(duration_ms, int) or not 0 <= duration_ms <= 86_400_000:
        raise ValueError("invalid_ci_duration")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int) or not -255 <= exit_code <= 255:
        raise ValueError("invalid_ci_exit_code")
    root = Path(root or ROOT).resolve()
    repo_sha = _repo_sha(root)
    metric = "build" if metric_id == "M-01" else "test"
    target = "src" if metric_id == "M-01" else "tests"
    target_hash = _target_digest(root / target)
    if not target_hash:
        raise RuntimeError("ci_metric_target_digest_unavailable")
    started_at = datetime.now(timezone.utc)
    run_id = "run_ci_" + started_at.strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:8]
    observation_id = "obs_ci_" + uuid.uuid4().hex
    status = "completed" if exit_code == 0 else "failed"
    command = "npm run build" if metric_id == "M-01" else "npm test"
    payload = f"{metric_id}:{repo_sha}:{target_hash}:{duration_ms}:{exit_code}"
    observation = Observation(
        id=observation_id, run_id=run_id, profile="ci_" + metric,
        command=command, args=[command], target=target, target_hash=target_hash,
        repo_sha=repo_sha, reverse_version=str(
            json.loads((root / "package.json").read_text(encoding="utf-8")).get("version", "unknown")
        )[:32],
        host=_host("v22"), started_at=started_at, duration_ms=duration_ms,
        status=status, exit_code=exit_code,
        payload_digest="sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        summary={"metric_id": metric_id, "duration_ms": duration_ms, "code_fingerprint": code_fingerprint(root)},
        coverage={"examined": True, "complete": exit_code == 0},
        limitations=[] if exit_code == 0 else ["ci_command_failed"],
    )
    _record_observation(observation)
    if status == "completed":
        persist_metric_samples(observation_id, metric_id, [float(duration_ms)], "ms", "single")
        evidence_hash = "sha256:" + hashlib.sha256(
            f"{repo_sha}:{target_hash}:{metric_id}:ci@1".encode("utf-8")
        ).hexdigest()
        record_evidence(observation_id, "E2", f"ci-metric@1/{metric_id}", evidence_hash)
    return observation.model_dump(mode="json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--metric", required=True, choices=["M-01", "M-02"])
    parser.add_argument("--duration-ms", required=True, type=int)
    parser.add_argument("--exit-code", required=True, type=int)
    args = parser.parse_args()
    print(json.dumps(record_ci_metric(args.metric, args.duration_ms, args.exit_code),
                     sort_keys=True))


if __name__ == "__main__":
    main()
