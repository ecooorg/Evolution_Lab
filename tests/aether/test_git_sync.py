import subprocess

import pytest

from aether.core import git_sync


def test_list_dispatch_runs_uses_requested_immutable_branch(monkeypatch):
    captured = {}

    def fake_gh(args, token):
        captured["args"] = args
        return subprocess.CompletedProcess(args, 0, stdout="[]", stderr="")

    monkeypatch.setattr(git_sync, "_gh", fake_gh)
    assert git_sync._list_dispatch_runs(
        "aether_ci.yml", "owner/repo", "token", branch="aether-acceptance-abc"
    ) == []
    assert captured["args"][captured["args"].index("--branch") + 1] == "aether-acceptance-abc"


def test_required_dispatch_checks_use_exact_commit_ref(monkeypatch):
    commit = "a" * 40
    ref = "aether-acceptance-" + commit
    monkeypatch.setenv("GITHUB_REPOSITORY", "owner/repo")
    monkeypatch.setenv("GH_TOKEN", "test-token")
    dispatches = []

    def fake_gh(args, token):
        dispatches.append(args)
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    def fake_list(workflow, repo, token, branch="main"):
        assert branch == ref
        return [{
            "headSha": commit,
            "status": "completed",
            "conclusion": "success",
            "databaseId": len(dispatches),
        }]

    monkeypatch.setattr(git_sync, "_gh", fake_gh)
    monkeypatch.setattr(git_sync, "_list_dispatch_runs", fake_list)
    result = git_sync.dispatch_required_checks(
        commit, {"security": {"remote_checks_timeout_seconds": 1}}, ref=ref
    )
    assert result["ok"] is True
    assert result["commit"] == commit
    assert result["ref"] == ref
    assert len(dispatches) == len(git_sync._REQUIRED_WORKFLOWS)
    assert all(f"ref={ref}" in args for args in dispatches)


@pytest.mark.parametrize(
    ("fetch_code", "fetch_head_code", "message"),
    [
        (1, 0, "Cannot fetch origin/main"),
        (0, 1, "Cannot resolve fetched origin/main"),
    ],
)
def test_commit_evolution_fails_closed_on_incomplete_fetch(
    monkeypatch, tmp_path, fetch_code, fetch_head_code, message
):
    expected_sha = "a" * 40
    candidate_sha = "b" * 40
    advanced_sha = "c" * 40
    calls = []
    remote_reads = 0

    def fake_run(args, cwd=None, timeout=30):
        nonlocal remote_reads
        calls.append(args)
        if args[0] == "ls-remote":
            remote_reads += 1
            remote_sha = expected_sha if remote_reads == 1 else advanced_sha
            return subprocess.CompletedProcess(
                args, 0, stdout=f"{remote_sha}\trefs/heads/main\n", stderr=""
            )
        if args[0] in ("config", "add", "commit", "push"):
            return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
        if args == ["rev-parse", "HEAD"]:
            return subprocess.CompletedProcess(args, 0, stdout=candidate_sha + "\n", stderr="")
        if args == ["rev-parse", "HEAD^"]:
            return subprocess.CompletedProcess(args, 0, stdout=expected_sha + "\n", stderr="")
        if args == ["fetch", "origin", "refs/heads/main"]:
            return subprocess.CompletedProcess(
                args, fetch_code, stdout="", stderr="simulated fetch failure"
            )
        if args == ["rev-parse", "FETCH_HEAD"]:
            return subprocess.CompletedProcess(
                args, fetch_head_code, stdout="", stderr="simulated FETCH_HEAD failure"
            )
        raise AssertionError(f"Unexpected git command: {args}")

    monkeypatch.setattr(git_sync, "_run", fake_run)
    monkeypatch.setattr(
        git_sync,
        "validate_changed_paths",
        lambda paths, settings: {"approved": True, "rejected": []},
    )

    with pytest.raises(git_sync.EvolutionPublishedError, match=message):
        git_sync.commit_evolution(
            tmp_path,
            ["src/analysis-example.ts"],
            "test guarded evolution",
            expected_sha,
            {"security": {"evolution_enabled": True, "max_changed_files": 1}},
        )

    assert not any(command[:2] == ["merge-base", "--is-ancestor"] for command in calls)
