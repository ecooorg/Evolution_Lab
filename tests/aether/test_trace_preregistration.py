import subprocess

import pytest

from aether.core import trace_preregistration as prereg
from aether.storage import db as db_module


def _git(repo, *args):
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True,
    ).stdout.strip()


def _repository(path):
    path.mkdir()
    _git(path, "init", "-q")
    _git(path, "config", "user.name", "Aether Test")
    _git(path, "config", "user.email", "aether-test@example.invalid")
    (path / "README.md").write_text("baseline\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "baseline")
    return _git(path, "rev-parse", "HEAD")


def _register(repo, commit_sha):
    return prereg.register_prediction(
        candidate_hash="sha256:" + "a" * 64,
        target_path="src/analysis-example.ts",
        metric_ids=["M-03"],
        direction="lower",
        min_effect=0.05,
        noise_floor=0.01,
        correctness_metric_ids=["M-07", "M-08"],
        stop_rule="rollback if any correctness metric regresses",
        commit_sha=commit_sha,
        repo_root=repo,
    )


def test_t2_preregistration_records_immutable_hash_chained_predictions(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    commit_sha = _repository(repo)
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")

    first = _register(repo, commit_sha)
    second = _register(repo, commit_sha)

    assert first["status"] == "preregistered"
    assert first["immutable"] is True
    assert first["candidate_applied"] is False
    assert second["prev_hash"] == first["hash"]
    report = prereg.verify_prediction_chain()
    assert report["status"] == "verified"
    assert report["prediction_count"] == 2
    assert report["head_hash"] == second["hash"]

    with db_module.connect() as connection:
        with pytest.raises(Exception, match="predictions_immutable"):
            connection.execute(
                "UPDATE predictions SET stop_rule='weakened' WHERE id=?",
                (first["prediction_id"],),
            )


def test_t2_preregistration_enforces_registered_metrics_and_git_sha(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    commit_sha = _repository(repo)
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "invalid.db")

    with pytest.raises(ValueError, match="invalid_metric_ids"):
        prereg.register_prediction(
            "sha256:" + "a" * 64, "src/analysis-example.ts", [[]],
            "lower", 0.05, 0.01, ["M-07"], "stop", commit_sha, repo_root=repo,
        )
    with pytest.raises(ValueError, match="no_registered_metric"):
        prereg.register_prediction(
            "sha256:" + "a" * 64, "src/analysis-example.ts", ["M-99"],
            "lower", 0.05, 0.01, ["M-07"], "stop", commit_sha, repo_root=repo,
        )
    with pytest.raises(ValueError, match="prediction_commit_not_found"):
        prereg.register_prediction(
            "sha256:" + "a" * 64, "src/analysis-example.ts", ["M-03"],
            "lower", 0.05, 0.01, ["M-07"], "stop", "f" * 40, repo_root=repo,
        )


def test_t2_pr2_requires_preregistration_commit_to_be_candidate_ancestor(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    commit_sha = _repository(repo)
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "pr2.db")
    _register(repo, commit_sha)
    same_commit = prereg.verify_prediction_ancestor(commit_sha, commit_sha, repo)
    assert same_commit["status"] == "rejected"
    assert same_commit["is_ancestor"] is False

    (repo / "src").mkdir()
    (repo / "src" / "analysis-example.ts").write_text("export const x = 1;\n", encoding="utf-8")
    _git(repo, "add", "src/analysis-example.ts")
    _git(repo, "commit", "-m", "candidate")
    candidate_sha = _git(repo, "rev-parse", "HEAD")
    assert prereg.verify_prediction_ancestor(commit_sha, candidate_sha, repo)["is_ancestor"] is True

    tree_sha = _git(repo, "rev-parse", candidate_sha + "^{tree}")
    unrelated_sha = _git(repo, "commit-tree", tree_sha, "-m", "unrelated")
    result = prereg.verify_prediction_ancestor(commit_sha, unrelated_sha, repo)
    assert result["status"] == "rejected"
    assert result["is_ancestor"] is False


def test_t2_preregistration_rejects_unsafe_paths_and_malformed_chain_limit(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    commit_sha = _repository(repo)
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "paths.db")
    with pytest.raises(ValueError, match="invalid_target_path"):
        prereg.register_prediction(
            "sha256:" + "a" * 64, "src/../secret.ts", ["M-03"],
            "lower", 0.05, 0.01, ["M-07"], "stop", commit_sha, repo_root=repo,
        )
    with pytest.raises(ValueError, match="invalid_prediction_chain_limit"):
        prereg.verify_prediction_chain(limit=10001)


def test_load_prediction_record_returns_only_read_only_verified_shape(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    commit_sha = _repository(repo)
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "memory.db")
    registered = _register(repo, commit_sha)

    record = prereg.load_prediction_record(registered["prediction_id"])
    assert record["id"] == registered["prediction_id"]
    assert record["metric_ids"] == ["M-03"]
    assert record["correctness_metric_ids"] == ["M-07", "M-08"]
    assert record["commit_sha"] == commit_sha
    assert prereg.load_prediction_record("../invalid") is None
    assert prereg.load_prediction_record("pred_missing") is None


def test_candidate_intent_hash_is_canonical_and_binds_all_hypothesis_fields():
    from aether.core.trace_preregistration import candidate_intent_hash

    first = {
        "target_component": "src/analysis-demo.ts",
        "intervention": "remove duplicate scan",
        "expected_effect": "lower latency",
        "metric_id": "M-03",
        "risk_factors": ["ordering", "memory"],
    }
    reordered = dict(reversed(list(first.items())))
    assert candidate_intent_hash(first) == candidate_intent_hash(reordered)
    changed = {**first, "expected_effect": "lower memory"}
    assert candidate_intent_hash(first) != candidate_intent_hash(changed)



def test_prediction_chain_rejects_tampered_candidate_digest(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    commit_sha = _repository(repo)
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "tampered.db")
    _register(repo, commit_sha)
    with db_module.connect() as connection:
        row = dict(connection.execute("SELECT * FROM predictions").fetchone())
    row["candidate_hash"] = "sha256:" + "f" * 64

    class TamperedConnection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, *_args):
            return self

        def fetchall(self):
            return [row]

    monkeypatch.setattr(prereg, "connect", lambda: TamperedConnection())
    report = prereg.verify_prediction_chain()
    assert report["verified"] is False
    assert report["reason"] == "prediction_hash_chain_mismatch"
