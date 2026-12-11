import pytest
import subprocess
from aether.config_loader import load_settings
from aether.core.evolution import _patch_paths,_run,_verify_preregistration_base,run_evolution
from aether.core.git_sync import (EvolutionPublishedError,commit_evolution,delete_test_candidate_branch,dispatch_required_checks,publish_test_candidate,rollback_evolution,validate_changed_paths)
from aether.storage.schemas import ConsciousHypothesis


def test_candidate_commands_run_in_networkless_credential_free_docker(monkeypatch,tmp_path):
    import subprocess
    from types import SimpleNamespace
    monkeypatch.setenv("GEMINI_API_KEY_8","must-not-enter-container")
    monkeypatch.setenv("GITHUB_TOKEN","github-token-must-not-enter-container")
    monkeypatch.setenv("GH_TOKEN","gh-token-must-not-enter-container")
    captured={}
    def fake_run(command,**kwargs):
        captured["command"]=command
        captured["kwargs"]=kwargs
        return SimpleNamespace(returncode=0,stdout="ok",stderr="")
    monkeypatch.setattr(subprocess,"run",fake_run)
    result=_run(["npm","test"],tmp_path,timeout=17)
    assert result["ok"] is True
    assert result["sandbox"]=="docker-network-none"
    command=captured["command"]
    for flag in ("--pull=never","--rm","--init","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges",
                 "--stop-timeout=2","--pids-limit=128","--memory=2g","--memory-swap=2g","--cpus=2","--ipc=private"):
        assert flag in command
    assert "--mount" in command and any(x==f"type=bind,src={tmp_path.resolve()},dst=/input,readonly" for x in command)
    assert "--tmpfs" in command and any(x.startswith("/workspace:rw,nosuid,nodev,size=1g,uid=") and "mode=1777" in x for x in command)
    assert captured["kwargs"]["timeout"]==47
    assert "must-not-enter-container" not in str(command)
    assert "github-token-must-not-enter-container" not in str(command)
    assert "gh-token-must-not-enter-container" not in str(command)
    assert not ({"GEMINI_API_KEY_8","GITHUB_TOKEN","GH_TOKEN"} & set(captured["kwargs"]["env"]))
    assert set(captured["kwargs"]["env"])=={"PATH","LANG"}


def test_candidate_validation_fails_closed_when_docker_is_unavailable(monkeypatch,tmp_path):
    import subprocess
    def unavailable(*args,**kwargs):
        raise FileNotFoundError("docker unavailable")
    monkeypatch.setattr(subprocess,"run",unavailable)
    result=_run(["npm","test"],tmp_path)
    assert result["ok"] is False
    assert result["exit_code"]==-1
    assert result["sandbox"]=="docker-network-none"


def _mock_gh(monkeypatch, commit_sha, capabilities_result="success", candidate_subject="evo(reverse): test"):
    import json
    from datetime import datetime, timezone
    from types import SimpleNamespace
    import aether.core.git_sync as git_sync

    calls = []

    def fake_gh(args, token, timeout=30):
        calls.append(list(args))
        if args[:1] == ["api"] and "--method" in args and any("dispatches" in str(item) for item in args):
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        if args[:1] == ["api"] and len(args) == 2 and args[1].endswith("/commits/" + commit_sha):
            payload = {"sha": commit_sha, "commit": {"message": candidate_subject}}
            return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        if args[:2] == ["run", "list"]:
            workflow = args[args.index("--workflow") + 1]
            conclusion = capabilities_result if workflow == "capabilities.yml" else "success"
            payload = [{
                "databaseId": 99 if workflow == "aether_rollback.yml" else 1,
                "headSha": commit_sha,
                "status": "completed",
                "conclusion": conclusion,
                "createdAt": datetime.now(timezone.utc).isoformat(),
            }]
            return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        if args[:1] == ["api"] and len(args) == 2 and "commits?sha=main" in args[1]:
            payload = [{
                "sha": "rollback-sha",
                "commit": {"message": f"Revert test\\n\\nThis reverts commit {commit_sha}."},
            }]
            return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
        raise AssertionError("Unexpected gh invocation: " + repr(args))

    monkeypatch.setattr(git_sync, "_gh", fake_gh)
    return calls


def test_remote_check_dispatch_requires_all_four_workflows(monkeypatch,tmp_path):
    sha="a"*40
    _mock_gh(monkeypatch, sha)
    monkeypatch.setenv("GITHUB_REPOSITORY","ecooorg/Aether_Reverse")
    monkeypatch.setenv("GH_TOKEN","test-token")
    result=dispatch_required_checks(sha,{"security":{"remote_checks_timeout_seconds":3}})
    assert result["ok"] is True
    assert set(result["checks"])=={"aether_ci.yml","capabilities.yml","structure.yml","supply-chain.yml"}


def test_remote_rollback_refuses_non_evolution_sha_before_dispatch(monkeypatch,tmp_path):
    import aether.core.git_sync as git_sync
    sha="c"*40
    calls=_mock_gh(monkeypatch, sha, candidate_subject="ordinary maintenance")
    monkeypatch.setenv("GITHUB_REPOSITORY","ecooorg/Aether_Reverse")
    monkeypatch.setenv("GH_TOKEN","test-token")
    result=git_sync._dispatch_rollback(sha,"ecooorg/Aether_Reverse","test-token")
    assert result["verified"] is False
    assert "not an Aether evolution commit" in result["reason"]
    assert not any("--method" in args for args in calls)


def test_failed_remote_check_dispatches_and_verifies_rollback(monkeypatch,tmp_path):
    sha="b"*40
    calls=_mock_gh(monkeypatch, sha, capabilities_result="failure")
    monkeypatch.setenv("GITHUB_REPOSITORY","ecooorg/Aether_Reverse")
    monkeypatch.setenv("GH_TOKEN","test-token")
    result=dispatch_required_checks(sha,{"security":{"remote_checks_timeout_seconds":3}})
    assert result["ok"] is False
    assert result["rollback"]["verified"] is True
    assert any("aether_rollback.yml/dispatches" in " ".join(args) for args in calls)


def test_evolution_is_disabled_by_default():
    hypothesis=ConsciousHypothesis(target_component="src/analysis-x.ts",intervention="reduce work",
                                   expected_effect="latency",risk_factors=[])
    result=run_evolution(hypothesis,{"approved":True})
    assert result["status"]=="disabled_by_default"
    assert load_settings()["security"]["evolution_enabled"] is False
    assert load_settings()["security"]["test_evolution_enabled"] is True


def test_evolution_rechecks_critic_score_at_commit_boundary(monkeypatch):
    import aether.core.evolution as evolution
    hypothesis=ConsciousHypothesis(target_component="src/analysis-x.ts",intervention="reduce work",
                                   expected_effect="latency",risk_factors=[])
    monkeypatch.setattr(evolution,"load_settings",lambda:{"security":{"evolution_enabled":True,"critic_min_score":0.70}})
    result=evolution.run_evolution(hypothesis,{"approved":True,"approval_score":0.69})
    assert result["status"]=="rejected_critic_score"
    assert result["minimum_score"]==0.70


def test_evolution_rejects_approved_critic_result_without_numeric_score(monkeypatch):
    import aether.core.evolution as evolution
    hypothesis=ConsciousHypothesis(target_component="src/analysis-x.ts",intervention="reduce work",
                                   expected_effect="latency",risk_factors=[])
    monkeypatch.setattr(evolution,"load_settings",lambda:{"security":{"evolution_enabled":True,"critic_min_score":0.70}})
    result=evolution.run_evolution(hypothesis,{"approved":True})
    assert result["status"]=="rejected_critic_score"
    assert result["critic_score"]==0.0


def test_candidate_patch_cannot_target_protected_paths():
    settings=load_settings()
    result=validate_changed_paths([".github/workflows/aether_ci.yml"],settings)
    assert not result["approved"]


def test_candidate_patch_is_limited_to_allowlisted_reverse_files():
    settings=load_settings()
    assert validate_changed_paths(["src/analysis-sample.ts"],settings)["approved"]
    assert not validate_changed_paths(["src/cli-main.ts"],settings)["approved"]


def test_patch_parser_rejects_cross_file_and_path_traversal():
    with pytest.raises(ValueError):
        _patch_paths("--- a/src/analysis-a.ts\n+++ b/src/analysis-b.ts\n")
    with pytest.raises(ValueError):
        _patch_paths("--- a/src/analysis-a.ts\n+++ b/../aether/core/loop.py\n")


def test_patch_parser_rejects_oversized_candidate():
    with pytest.raises(ValueError,match="100 KB"):
        _patch_paths("x" * 100_001)


def test_push_timeout_is_reported_as_ambiguous_publication(monkeypatch):
    import subprocess
    import aether.core.git_sync as git_sync
    parent="a"*40
    candidate="b"*40
    def fake_run(args,cwd=None,timeout=30):
        if args[:2]==["ls-remote","origin"]:
            return subprocess.CompletedProcess(args,0,f"{parent}\trefs/heads/main\n","")
        if args==["rev-parse","HEAD"]:
            return subprocess.CompletedProcess(args,0,candidate+"\n","")
        if args==["rev-parse","HEAD^"]:
            return subprocess.CompletedProcess(args,0,parent+"\n","")
        if args and args[0]=="push":
            raise subprocess.TimeoutExpired(args,timeout)
        return subprocess.CompletedProcess(args,0,"","")
    monkeypatch.setattr(git_sync,"_run",fake_run)
    settings={"security":{"evolution_enabled":True,"protected_paths":["aether/core/"],
                          "allowed_evolution_paths":["src/analysis-*.ts"],"max_changed_files":1}}
    with pytest.raises(EvolutionPublishedError) as error:
        commit_evolution("/tmp/candidate",["src/analysis-demo.ts"],"evo(reverse): ambiguous",parent,settings)
    assert error.value.commit_sha==candidate


def test_git_commit_is_blocked_when_evolution_disabled():
    settings=load_settings()
    with pytest.raises(RuntimeError):
        commit_evolution("/not/a/worktree",["src/analysis-x.ts"],"test","deadbeef",settings)


def _git(args,cwd=None):
    return subprocess.run(["git",*args],cwd=cwd,capture_output=True,text=True,check=True).stdout.strip()


def _seed_repo(tmp_path, source_relative="src/analysis-demo.ts"):
    bare=tmp_path/"origin.git"
    repo=tmp_path/"repo"
    _git(["init","--bare",str(bare)])
    _git(["init","-b","main",str(repo)])
    _git(["config","user.name","test"],cwd=repo)
    _git(["config","user.email","test@example.invalid"],cwd=repo)
    source=repo/source_relative
    source.parent.mkdir(parents=True)
    source.write_text("export const value = 1;\\n",encoding="utf-8")
    settings=repo/"aether"/"config"/"settings.yaml"
    settings.parent.mkdir(parents=True)
    settings.write_text(
        """security:
  allowed_evolution_paths:
    - src/**/analysis-*.ts
    - src/**/benchmark-*.ts
    - src/**/providers-*.ts
  max_changed_files: 1
""",
        encoding="utf-8",
    )
    relative=source.relative_to(repo).as_posix()
    _git(["add",relative,"aether/config/settings.yaml"],cwd=repo)
    _git(["commit","-m","seed"],cwd=repo)
    _git(["remote","add","origin",str(bare)],cwd=repo)
    _git(["push","-u","origin","main"],cwd=repo)
    return bare,repo,source,_git(["rev-parse","HEAD"],cwd=repo)


def test_direct_main_evolution_is_fast_forward_and_reversible_locally(tmp_path):
    bare,repo,source,head=_seed_repo(tmp_path)
    worktree=tmp_path/"candidate"
    _git(["worktree","add","--detach",str(worktree),head],cwd=repo)
    candidate=worktree/"src"/"analysis-demo.ts"
    candidate.write_text("export const value = 2;\\n",encoding="utf-8")
    settings={"security":{"evolution_enabled":True,"protected_paths":["aether/core/","aether/llm/","aether/storage/","aether/comms/"],
                          "allowed_evolution_paths":["src/analysis-*.ts"],"max_changed_files":1}}
    commit=commit_evolution(worktree,["src/analysis-demo.ts"],"evo(reverse): test fast-forward",head,settings)
    remote_head=_git(["--git-dir",str(bare),"rev-parse","refs/heads/main"])
    assert remote_head==commit
    result=rollback_evolution(worktree,head)
    assert result["success"]
    assert _git(["rev-parse","HEAD"],cwd=worktree)==head
    _git(["worktree","remove","--force",str(worktree)],cwd=repo)


def test_remote_rollback_script_reverts_failed_evolution_on_bare_remote(tmp_path):
    import os
    from pathlib import Path
    bare,repo,source,baseline_sha=_seed_repo(tmp_path)
    source.write_text("export const value = 2;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
    _git(["commit","-m","evo(reverse): test rollback"],cwd=repo)
    evolution_sha=_git(["rev-parse","HEAD"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    script=Path(__file__).resolve().parents[2]/"scripts"/"aether-rollback-evolution.sh"
    result=subprocess.run(["bash",str(script)],cwd=repo,capture_output=True,text=True,
                          env={**os.environ,"EVOLUTION_SHA":evolution_sha},timeout=30)
    assert result.returncode==0,result.stderr
    remote_sha=_git(["--git-dir",str(bare),"rev-parse","refs/heads/main"])
    remote_tree=_git(["--git-dir",str(bare),"rev-parse",f"{remote_sha}^{{tree}}"])
    baseline_tree=_git(["--git-dir",str(bare),"rev-parse",f"{baseline_sha}^{{tree}}"])
    assert remote_tree==baseline_tree
    message=_git(["--git-dir",str(bare),"log","-1","--format=%B","refs/heads/main"])
    assert f"This reverts commit {evolution_sha}." in message


def test_remote_rollback_preserves_unrelated_concurrent_main_update(tmp_path):
    import os
    from pathlib import Path
    bare,repo,source,baseline_sha=_seed_repo(tmp_path)
    source.write_text("export const value = 2;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
    _git(["commit","-m","evo(reverse): concurrent preservation test"],cwd=repo)
    evolution_sha=_git(["rev-parse","HEAD"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    (repo/"concurrent-note.txt").write_text("keep this unrelated update\\n",encoding="utf-8")
    _git(["add","concurrent-note.txt"],cwd=repo)
    _git(["commit","-m","concurrent unrelated main update"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    script=Path(__file__).resolve().parents[2]/"scripts"/"aether-rollback-evolution.sh"
    result=subprocess.run(["bash",str(script)],cwd=repo,capture_output=True,text=True,
                          env={**os.environ,"EVOLUTION_SHA":evolution_sha},timeout=30)
    assert result.returncode==0,result.stderr
    remote_source=_git(["--git-dir",str(bare),"show","refs/heads/main:src/analysis-demo.ts"])
    remote_note=_git(["--git-dir",str(bare),"show","refs/heads/main:concurrent-note.txt"])
    assert remote_source=="export const value = 1;\\n"
    assert remote_note=="keep this unrelated update\\n"


def test_remote_rollback_refuses_conflicting_concurrent_target_update(tmp_path):
    import os
    from pathlib import Path
    bare,repo,source,baseline_sha=_seed_repo(tmp_path)
    source.write_text("export const value = 2;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
    _git(["commit","-m","evo(reverse): conflicting rollback test"],cwd=repo)
    evolution_sha=_git(["rev-parse","HEAD"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    source.write_text("export const value = 3;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
    _git(["commit","-m","concurrent conflicting main update"],cwd=repo)
    concurrent_sha=_git(["rev-parse","HEAD"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    script=Path(__file__).resolve().parents[2]/"scripts"/"aether-rollback-evolution.sh"
    result=subprocess.run(["bash",str(script)],cwd=repo,capture_output=True,text=True,
                          env={**os.environ,"EVOLUTION_SHA":evolution_sha},timeout=30)
    assert result.returncode==7
    assert _git(["--git-dir",str(bare),"rev-parse","refs/heads/main"])==concurrent_sha
    assert _git(["--git-dir",str(bare),"show","refs/heads/main:src/analysis-demo.ts"])=="export const value = 3;\\n"


def test_remote_rollback_script_refuses_non_evolution_commit(tmp_path):
    import os
    from pathlib import Path
    bare,repo,source,baseline_sha=_seed_repo(tmp_path)
    source.write_text("export const value = 2;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
    _git(["commit","-m","ordinary maintenance"],cwd=repo)
    ordinary_sha=_git(["rev-parse","HEAD"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    script=Path(__file__).resolve().parents[2]/"scripts"/"aether-rollback-evolution.sh"
    result=subprocess.run(["bash",str(script)],cwd=repo,capture_output=True,text=True,
                          env={**os.environ,"EVOLUTION_SHA":ordinary_sha},timeout=30)
    assert result.returncode==3
    assert _git(["--git-dir",str(bare),"rev-parse","refs/heads/main"])==ordinary_sha


def test_evolution_refuses_a_moved_remote_main(tmp_path):
    bare,repo,source,head=_seed_repo(tmp_path)
    worktree=tmp_path/"candidate"
    _git(["worktree","add","--detach",str(worktree),head],cwd=repo)
    (worktree/"src"/"analysis-demo.ts").write_text("export const value = 2;\\n",encoding="utf-8")
    source.write_text("export const value = 3;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
    _git(["commit","-m","concurrent main update"],cwd=repo)
    _git(["push","origin","main"],cwd=repo)
    settings={"security":{"evolution_enabled":True,"protected_paths":["aether/core/"],
                          "allowed_evolution_paths":["src/analysis-*.ts"],"max_changed_files":1}}
    with pytest.raises(RuntimeError,match="origin/main moved"):
        commit_evolution(worktree,["src/analysis-demo.ts"],"evo(reverse): stale",head,settings)
    _git(["worktree","remove","--force",str(worktree)],cwd=repo)



def test_sandbox_forwards_only_explicit_controlled_execution_environment(monkeypatch,tmp_path):
    import subprocess
    from types import SimpleNamespace
    captured={}
    def fake_run(command,**kwargs):
        captured["command"]=command
        captured["kwargs"]=kwargs
        return SimpleNamespace(returncode=0,stdout="ok",stderr="")
    monkeypatch.setattr(subprocess,"run",fake_run)
    sandbox_env={
        "REVERSE_MODE":"CONTROLLED_EXECUTION",
        "REVERSE_COMMAND_ALLOWLIST":"node",
        "REVERSE_CWD_ROOT":"/workspace/tests/reverse/grounding-corpus",
        "REVERSE_HOME":"/tmp/reverse-grounding",
    }
    result=_run(["node","--version"],tmp_path,sandbox_env=sandbox_env)
    assert result["ok"] is True
    for key,value in sandbox_env.items():
        assert f"{key}={value}" in captured["command"]
    assert set(captured["kwargs"]["env"]) == {"PATH","LANG"}


def test_sandbox_rejects_unapproved_environment_keys(tmp_path):
    with pytest.raises(ValueError,match="not allowlisted"):
        _run(["node","--version"],tmp_path,sandbox_env={"GEMINI_API_KEY":"must-not-enter"})



def test_rollback_path_policy_matches_critic_for_shared_corpus():
    from pathlib import Path
    from aether.core.critic import path_decision

    root = Path(__file__).resolve().parents[2]
    helper = root / "scripts" / "aether-evolution-path-policy.sh"
    settings_file = root / "aether" / "config" / "settings.yaml"
    settings = load_settings()
    paths = [
        "src/analysis-main.ts",
        "src/nested/analysis-nested.ts",
        "src/nested/deep/benchmark-run.ts",
        "src/providers-core.ts",
        "src/nested/deep/providers-core.ts",
        "src/other.ts",
        "src/nested/analysis-main.js",
        "src/../analysis-main.ts",
        "/src/analysis-main.ts",
        "aether/core/analysis-main.ts",
        "src//analysis-main.ts",
        "src/nested/./analysis-main.ts",
        r"src\nested\analysis-main.ts",
    ]
    for path in paths:
        expected = path_decision(path, settings)[0]
        result = subprocess.run(
            [
                "bash", "-c",
                'source "$1"; aether_evolution_path_allowed "$2" "$3"',
                "bash", str(helper), path, str(settings_file),
            ],
            capture_output=True, text=True, check=False,
        )
        assert (result.returncode == 0) is expected, path

    maximum = subprocess.run(
        [
            "bash", "-c",
            'source "$1"; aether_evolution_max_changed_files "$2"',
            "bash", str(helper), str(settings_file),
        ],
        capture_output=True, text=True, check=True,
    )
    assert int(maximum.stdout.strip()) == settings["security"]["max_changed_files"]


def test_remote_rollback_script_accepts_nested_allowlisted_path(tmp_path):
    import os
    from pathlib import Path

    bare, repo, source, baseline_sha = _seed_repo(
        tmp_path, "src/nested/deep/analysis-demo.ts"
    )
    source.write_text("export const value = 2;\\n", encoding="utf-8")
    relative = source.relative_to(repo).as_posix()
    _git(["add", relative], cwd=repo)
    _git(["commit", "-m", "evo(reverse): nested rollback test"], cwd=repo)
    evolution_sha = _git(["rev-parse", "HEAD"], cwd=repo)
    _git(["push", "origin", "main"], cwd=repo)
    _git(["config", "--unset", "user.name"], cwd=repo)
    _git(["config", "--unset", "user.email"], cwd=repo)

    script = Path(__file__).resolve().parents[2] / "scripts" / "aether-rollback-evolution.sh"
    result = subprocess.run(
        ["bash", str(script)], cwd=repo, capture_output=True, text=True,
        env={**os.environ, "EVOLUTION_SHA": evolution_sha}, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "Remote rollback verified on origin/main." in result.stdout
    remote_sha = _git(["--git-dir", str(bare), "rev-parse", "refs/heads/main"])
    remote_tree = _git(["--git-dir", str(bare), "rev-parse", f"{remote_sha}^{{tree}}"])
    baseline_tree = _git(["--git-dir", str(bare), "rev-parse", f"{baseline_sha}^{{tree}}"])
    assert remote_tree == baseline_tree


def test_remote_rollback_refuses_unallowlisted_nested_path(tmp_path):
    import os
    from pathlib import Path

    bare, repo, source, baseline_sha = _seed_repo(
        tmp_path, "src/nested/deep/unapproved.ts"
    )
    source.write_text("export const value = 2;\\n", encoding="utf-8")
    relative = source.relative_to(repo).as_posix()
    _git(["add", relative], cwd=repo)
    _git(["commit", "-m", "evo(reverse): disallowed nested rollback test"], cwd=repo)
    evolution_sha = _git(["rev-parse", "HEAD"], cwd=repo)
    _git(["push", "origin", "main"], cwd=repo)

    script = Path(__file__).resolve().parents[2] / "scripts" / "aether-rollback-evolution.sh"
    result = subprocess.run(
        ["bash", str(script)], cwd=repo, capture_output=True, text=True,
        env={**os.environ, "EVOLUTION_SHA": evolution_sha}, timeout=30,
    )
    assert result.returncode == 6
    remote_sha = _git(["--git-dir", str(bare), "rev-parse", "refs/heads/main"])
    assert remote_sha == evolution_sha



def test_commit_evolution_refuses_stale_fetch_head_when_fetch_fails(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from aether.core import git_sync

    expected = "a" * 40
    candidate = "b" * 40
    remote = "c" * 40
    remote_reads = 0

    def fake_run(args, cwd=None, timeout=30):
        nonlocal remote_reads
        if args[0] == "ls-remote":
            remote_reads += 1
            sha = expected if remote_reads == 1 else remote
            return SimpleNamespace(returncode=0, stdout=sha + " refs/heads/main", stderr="")
        if args[0] in {"config", "add", "commit"}:
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        if args[:2] == ["rev-parse", "HEAD"]:
            return SimpleNamespace(returncode=0, stdout=candidate, stderr="")
        if args[:2] == ["rev-parse", "HEAD^"]:
            return SimpleNamespace(returncode=0, stdout=expected, stderr="")
        if args[0] == "push":
            return SimpleNamespace(returncode=1, stdout="", stderr="rejected")
        if args[0] == "fetch":
            return SimpleNamespace(returncode=128, stdout="", stderr="network unavailable")
        if args[:2] == ["rev-parse", "FETCH_HEAD"]:
            raise AssertionError("stale FETCH_HEAD must never be inspected")
        raise AssertionError("unexpected git command")

    monkeypatch.setattr(git_sync, "_run", fake_run)
    monkeypatch.setattr(git_sync, "validate_changed_paths", lambda *_: {"approved": True, "rejected": []})
    with pytest.raises(git_sync.EvolutionPublishedError, match="Cannot fetch origin/main"):
        git_sync.commit_evolution(
            tmp_path, ["src/analysis-demo.ts"], "test candidate", expected,
            {"security": {"evolution_enabled": True, "max_changed_files": 1}},
        )


def test_evolution_refuses_missing_t2_preregistration_before_model_generation(monkeypatch):
    import aether.core.evolution as evolution

    hypothesis = ConsciousHypothesis(
        target_component="src/analysis-binary.ts",
        intervention="reduce repeated work",
        expected_effect="lower latency",
        metric_id="M-03",
        risk_factors=[],
    )
    monkeypatch.setattr(evolution, "load_settings", lambda: {
        "security": {"evolution_enabled": True, "critic_min_score": 0.70, "protected_paths": ["aether/core/", "aether/storage/", ".github/workflows/"], "allowed_evolution_paths": ["src/**/analysis-*.ts"], "max_changed_files": 1}
    })
    monkeypatch.setattr(evolution, "_only_mutable_state_is_dirty", lambda: [])
    called = {"generate": False}
    monkeypatch.setattr(evolution, "generate", lambda *args, **kwargs: called.update(generate=True))
    result = evolution.run_evolution(
        hypothesis, {"approved": True, "approval_score": 0.95, "evidence_refs": ["ev-a"]}
    )
    assert result["status"] == "rejected_t2_03"
    assert result["reason"] == "preregistration_binding_required"
    assert called["generate"] is False


def test_commit_evolution_pushes_the_exact_t2_prepared_candidate_sha(monkeypatch, tmp_path):
    import subprocess
    from types import SimpleNamespace
    import aether.core.git_sync as git_sync

    repo = tmp_path / "prepared-candidate"
    repo.mkdir()
    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, text=True, check=True
        ).stdout.strip()

    git("init")
    git("config", "user.name", "test")
    git("config", "user.email", "test@example.invalid")
    target = repo / "src" / "analysis-demo.ts"
    target.parent.mkdir()
    target.write_text("export const value = 1;\n", encoding="utf-8")
    git("add", "src/analysis-demo.ts")
    git("commit", "-m", "base")
    base_sha = git("rev-parse", "HEAD")
    target.write_text("export const value = 2;\n", encoding="utf-8")
    git("add", "src/analysis-demo.ts")
    tree_sha = git("write-tree")
    prepared_sha = git(
        "commit-tree", tree_sha, "-p", base_sha, "-m", "evo(reverse): prepared candidate"
    )

    remote = {"sha": base_sha}
    real_run = git_sync._run
    def fake_run(args, cwd, timeout=30):
        if args[:1] == ["ls-remote"]:
            return SimpleNamespace(
                returncode=0, stdout=remote["sha"] + "\trefs/heads/main\n", stderr=""
            )
        if args[:1] == ["push"]:
            remote["sha"] = args[2].split(":", 1)[0]
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return real_run(args, cwd=cwd, timeout=timeout)

    monkeypatch.setattr(git_sync, "_run", fake_run)
    settings = {
        "security": {
            "evolution_enabled": True,
            "max_changed_files": 1,
            "protected_paths": ["aether/core/", "aether/storage/"],
            "allowed_evolution_paths": ["src/**/analysis-*.ts"],
        }
    }
    result = git_sync.commit_evolution(
        repo,
        ["src/analysis-demo.ts"],
        "prepared candidate",
        base_sha,
        settings,
        expected_tree_sha=tree_sha,
        prepared_commit_sha=prepared_sha,
    )
    assert result == prepared_sha
    assert remote["sha"] == prepared_sha
    assert git("rev-parse", "HEAD") == base_sha


def test_test_evolution_publishes_only_to_a_disposable_ref(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import aether.core.git_sync as git_sync
    sha = "a" * 40
    candidate = "b" * 40
    branch = "aether-test-evolution/" + "c" * 32
    calls = []
    responses = [
        SimpleNamespace(returncode=0, stdout=sha + "\trefs/heads/main\n", stderr=""),
        SimpleNamespace(returncode=0, stdout=sha + "\n", stderr=""),
        SimpleNamespace(returncode=0, stdout="evo(reverse): isolated test\n", stderr=""),
        SimpleNamespace(returncode=0, stdout="", stderr=""),
        SimpleNamespace(returncode=0, stdout=candidate + "\trefs/heads/" + branch + "\n", stderr=""),
    ]
    def fake_run(args, cwd=None, timeout=30):
        calls.append(args)
        return responses.pop(0)
    monkeypatch.setattr(git_sync, "_run", fake_run)
    result = publish_test_candidate(tmp_path, candidate, sha, branch)
    assert result["verified"] is True
    assert calls[-2] == ["push", "origin", f"{candidate}:refs/heads/{branch}"]
    assert calls[0] == ["ls-remote", "origin", "refs/heads/main"]


def test_test_evolution_branch_cleanup_is_verified_without_touching_main(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import aether.core.git_sync as git_sync
    branch = "aether-test-evolution/" + "d" * 32
    calls = []
    responses = [
        SimpleNamespace(returncode=0, stdout="", stderr=""),
        SimpleNamespace(returncode=0, stdout="", stderr=""),
    ]
    def fake_run(args, cwd=None, timeout=30):
        calls.append(args)
        return responses.pop(0)
    monkeypatch.setattr(git_sync, "_run", fake_run)
    result = delete_test_candidate_branch(tmp_path, branch)
    assert result["verified"] is True
    assert calls[0] == ["push", "origin", "--delete", branch]
    assert calls[1] == ["ls-remote", "origin", f"refs/heads/{branch}"]


def test_remote_checks_reject_non_test_non_main_refs(monkeypatch):
    import aether.core.git_sync as git_sync
    monkeypatch.setenv("GITHUB_REPOSITORY", "ecooorg/Aether_Reverse")
    monkeypatch.setenv("GH_TOKEN", "test-token")
    result = git_sync.dispatch_required_checks("a" * 40, ref="feature/untrusted")
    assert result["ok"] is False
    assert "disposable test-evolution refs" in result["reason"]


def test_test_evolution_requires_global_evolution_to_remain_disabled(monkeypatch):
    import aether.core.evolution as evolution
    hypothesis = ConsciousHypothesis(target_component="src/analysis-x.ts", intervention="reduce work", expected_effect="latency", risk_factors=[])
    monkeypatch.setattr(evolution, "load_settings", lambda: {"security": {
        "evolution_enabled": True, "test_evolution_enabled": True, "critic_min_score": 0.70
    }})
    result = evolution.run_evolution(hypothesis, {"approved": True, "approval_score": 0.99}, test_mode=True)
    assert result["status"] == "test_evolution_disabled"


def test_test_evolution_mode_is_available_without_enabling_global_evolution(monkeypatch):
    import aether.core.evolution as evolution
    hypothesis = ConsciousHypothesis(target_component="src/analysis-x.ts", intervention="reduce work", expected_effect="latency", risk_factors=[])
    monkeypatch.setattr(evolution, "load_settings", lambda: {"security": {
        "evolution_enabled": False, "test_evolution_enabled": True, "critic_min_score": 0.70
    }})
    result = evolution.run_evolution(hypothesis, {"approved": True, "approval_score": 0.69}, test_mode=True)
    assert result["status"] == "rejected_critic_score"


def test_preregistration_at_current_head_is_valid_base(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "test"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=repo, check=True)
    (repo / "seed.txt").write_text("seed", encoding="utf-8")
    subprocess.run(["git", "add", "seed.txt"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "seed"], cwd=repo, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()
    result = _verify_preregistration_base(head, head, repo_root=repo)
    assert result["is_ancestor"] is True
    assert result["reason"] == "prediction_is_current_base"


def test_patch_parser_requires_one_complete_unified_diff_file_header():
    with pytest.raises(ValueError, match="Headerless candidate"):
        _patch_paths("@@ -1 +1 @@\n+replacement\n")
    with pytest.raises(ValueError, match="exactly one complete unified-diff"):
        _patch_paths("--- a/src/analysis-a.ts\n")
    hunk_only = "\n".join(["@@ -1 +1 @@", "-old", "+new"]) + "\n"
    assert _patch_paths(hunk_only, expected_target="src/analysis-a.ts") == [
        "src/analysis-a.ts"
    ]
    complete = "\n".join([
        "diff --git a/src/analysis-a.ts b/src/analysis-a.ts",
        "--- a/src/analysis-a.ts",
        "+++ b/src/analysis-a.ts",
        "@@ -1 +1 @@",
        "-old",
        "+new",
    ]) + "\n"
    assert _patch_paths(complete) == ["src/analysis-a.ts"]


def test_evolution_rejects_altered_intent_before_candidate_generation(monkeypatch):
    from types import SimpleNamespace
    import aether.core.evolution as evolution
    from aether.core import evidence, trace_preregistration

    target = "src/analysis-binary.ts"
    hypothesis = ConsciousHypothesis(
        target_component=target,
        intervention="remove repeated parsing",
        expected_effect="reduce latency",
        metric_id="M-03",
        risk_factors=["parser compatibility"],
    )
    monkeypatch.setattr(evolution, "load_settings", lambda: {
        "security": {
            "evolution_enabled": False,
            "test_evolution_enabled": True,
            "critic_min_score": 0.70,
            "protected_paths": ["aether/core/", "aether/storage/", ".github/workflows/"],
            "allowed_evolution_paths": ["src/**/analysis-*.ts"],
            "max_changed_files": 1,
        }
    })
    monkeypatch.setattr(evolution, "path_decision", lambda *_args: (True, "allowlisted"))
    monkeypatch.setattr(evolution, "_only_mutable_state_is_dirty", lambda: [])
    monkeypatch.setattr(
        evolution.subprocess, "run",
        lambda *_args, **_kwargs: SimpleNamespace(stdout="a" * 40, returncode=0),
    )
    monkeypatch.setattr(
        trace_preregistration, "verify_prediction_chain",
        lambda: {"verified": True, "status": "verified"},
    )
    monkeypatch.setattr(
        trace_preregistration, "load_prediction_record",
        lambda _prediction_id: {
            "target_path": target,
            "candidate_hash": "sha256:" + "b" * 64,
        },
    )
    monkeypatch.setattr(
        trace_preregistration, "candidate_intent_hash",
        lambda _hypothesis: "sha256:" + "a" * 64,
    )
    monkeypatch.setattr(evidence, "evidence_for_edge", lambda _ids: [{"id": "ev-1"}])
    generated = {"called": False}
    monkeypatch.setattr(
        evolution, "generate",
        lambda *_args, **_kwargs: generated.update(called=True),
    )

    result = evolution.run_evolution(
        hypothesis,
        {
            "approved": True,
            "approval_score": 0.95,
            "trace_preregistration": {
                "prediction_id": "pred-1",
                "evidence_ids": ["ev-1"],
            },
        },
        test_mode=True,
    )
    assert result["status"] == "rejected_t2_03"
    assert result["reason"] == "prediction_intent_hash_mismatch"
    assert generated["called"] is False


def test_evolution_worktree_check_ignores_only_python_bytecode_artifacts(monkeypatch):
    from types import SimpleNamespace
    import aether.core.evolution as evolution

    monkeypatch.setattr(
        evolution.subprocess, "run",
        lambda *_args, **_kwargs: SimpleNamespace(
            stdout="?? aether/__pycache__/module.cpython-312.pyc" + chr(10) + "?? src/analysis-new.ts" + chr(10)
        ),
    )
    assert evolution._only_mutable_state_is_dirty() == ["src/analysis-new.ts"]


def test_sandbox_build_and_both_test_suites_share_one_container(tmp_path, monkeypatch):
    import json
    import aether.core.evolution as evolution

    steps = {
        "build": {"ok": True, "seconds": 1.0},
        "format_check": {"ok": True, "seconds": 0.5},
        "node_tests": {"ok": True, "seconds": 2.0},
        "capability_check": {"ok": True, "seconds": 2.5},
        "python_tests": {"ok": True, "seconds": 3.0},
    }
    def fake_run(args, workspace, timeout):
        assert args[:2] == ["python", "-c"]
        assert "npm" in args[2] and "pytest" in args[2]
        assert timeout == 300
        return {
            "ok": True,
            "seconds": 6.0,
            "stdout": "AETHER_VALIDATION_RESULT=" + json.dumps(steps),
            "stderr": "",
        }

    monkeypatch.setattr(evolution, "_run", fake_run)
    result = evolution._validate_sandbox_tree(tmp_path)
    assert result["ok"] is True
    assert set(result["steps"]) == {"build", "format_check", "node_tests", "capability_check", "python_tests"}
    assert result["seconds"] == 6.0


def test_sandbox_validation_completeness_matches_the_commands_it_runs(monkeypatch, tmp_path):
    """Attempt 56 (48763989905): 4.7.0 added format_check but kept a three-step completeness set,
    so every baseline validation reported ok=false although all four steps passed."""
    import json
    import re

    import aether.core.evolution as evolution

    source = open(evolution.__file__, encoding="utf-8").read()
    block = source[source.index("commands = {"):source.index("results = {}")]
    assert tuple(re.findall(r'"(\w+)": \[', block)) == evolution.SANDBOX_VALIDATION_STEPS

    def result_for(names, ok=True):
        steps = {name: {"ok": ok, "seconds": 1.0} for name in names}
        return lambda args, workspace, timeout: {
            "ok": True, "seconds": 4.0, "stdout": "AETHER_VALIDATION_RESULT=" + json.dumps(steps), "stderr": "",
        }

    monkeypatch.setattr(evolution, "_run", result_for(evolution.SANDBOX_VALIDATION_STEPS))
    assert evolution._validate_sandbox_tree(tmp_path)["ok"] is True
    monkeypatch.setattr(evolution, "_run", result_for(("build", "node_tests", "python_tests")))
    assert evolution._validate_sandbox_tree(tmp_path)["ok"] is False
    without_capabilities = tuple(name for name in evolution.SANDBOX_VALIDATION_STEPS if name != "capability_check")
    monkeypatch.setattr(evolution, "_run", result_for(without_capabilities))
    assert evolution._validate_sandbox_tree(tmp_path)["ok"] is False
    monkeypatch.setattr(evolution, "_run", result_for(evolution.SANDBOX_VALIDATION_STEPS, ok=False))
    assert evolution._validate_sandbox_tree(tmp_path)["ok"] is False


def test_sandbox_validation_preserves_concise_node_failure_names():
    import aether.core.evolution as evolution

    source = open(evolution.__file__, encoding="utf-8").read()
    assert 'line.lstrip().startswith("not ok ")' in source
    assert '"failure_summary": failure_summary' in source
    assert 'completed.stdout[-500:]' in source



def test_candidate_patch_application_is_atomic_and_scoped(tmp_path):
    from aether.core.evolution import _apply_candidate_patch

    repo = tmp_path / "repo"
    repo.mkdir()
    _git(["init", "-q", "-b", "main"], cwd=repo)
    _git(["config", "user.name", "test"], cwd=repo)
    _git(["config", "user.email", "test@example.invalid"], cwd=repo)
    target = repo / "src" / "analysis-demo.ts"
    target.parent.mkdir()
    target.write_text("export const value = 1;\n", encoding="utf-8")
    _git(["add", "src/analysis-demo.ts"], cwd=repo)
    _git(["commit", "-qm", "baseline"], cwd=repo)

    candidate = tmp_path / "candidate"
    _git(["worktree", "add", "--detach", str(candidate), "HEAD"], cwd=repo)
    candidate_target = candidate / "src" / "analysis-demo.ts"
    good = "--- a/src/analysis-demo.ts\n+++ b/src/analysis-demo.ts\n@@ -1 +1 @@\n-export const value = 1;\n+export const value = 2;\n"
    _apply_candidate_patch(candidate, good, "src/analysis-demo.ts")
    assert candidate_target.read_text(encoding="utf-8") == "export const value = 2;\n"
    assert target.read_text(encoding="utf-8") == "export const value = 1;\n"
    assert _git(["diff", "--name-only"], cwd=candidate) == "src/analysis-demo.ts"
    assert not (candidate / ".aether-candidate.patch").exists()

    _git(["restore", "--worktree", "--", "src/analysis-demo.ts"], cwd=candidate)
    drifted = good.replace("value = 1", "value = 9")
    before = candidate_target.read_text(encoding="utf-8")
    with pytest.raises(RuntimeError, match="does not apply cleanly"):
        _apply_candidate_patch(candidate, drifted, "src/analysis-demo.ts")
    assert candidate_target.read_text(encoding="utf-8") == before
    assert target.read_text(encoding="utf-8") == "export const value = 1;\n"
    assert _git(["diff", "--name-only"], cwd=candidate) == ""
    assert not (candidate / ".aether-candidate.patch").exists()
    _git(["worktree", "remove", "--force", str(candidate)], cwd=repo)

def test_disposable_ref_cleanup_failure_is_not_reported_as_verified(monkeypatch, tmp_path):
    from types import SimpleNamespace
    import aether.core.git_sync as git_sync

    branch = "aether-test-evolution/" + "e" * 32
    calls = []

    def fake_run(args, cwd=None, timeout=30):
        calls.append(args)
        if args[:3] == ["push", "origin", "--delete"]:
            return SimpleNamespace(returncode=1, stdout="", stderr="remote rejected")
        return SimpleNamespace(
            returncode=0,
            stdout="f" * 40 + "\trefs/heads/" + branch + "\n",
            stderr="",
        )

    monkeypatch.setattr(git_sync, "_run", fake_run)
    result = git_sync.delete_test_candidate_branch(tmp_path, branch)
    assert result["verified"] is False
    assert result["branch"] == branch
    assert calls[0] == ["push", "origin", "--delete", branch]
    assert calls[1] == ["ls-remote", "origin", f"refs/heads/{branch}"]


def test_sandbox_runs_the_capability_suite_after_node_tests_build_it():
    """Attempt 59 (48767457755): the candidate passed npm test and pytest in the sandbox and failed only the
    remote Capabilities check (benchmark timeout must stop further repetitions)."""
    import aether.core.evolution as evolution

    steps = evolution.SANDBOX_VALIDATION_STEPS
    assert steps.index("node_tests") < steps.index("capability_check")
    source = open(evolution.__file__, encoding="utf-8").read()
    assert '"dist-tests/capabilities.check.js"' in source
    assert "--test-concurrency=1" in source[source.index("commands = {"):source.index("results = {}")]


def _run_sandbox_script_in_process(monkeypatch, outcome):
    """Execute the real in-container script with stubbed commands and return what the sandbox would keep."""
    import contextlib
    import io
    import subprocess

    import aether.core.evolution as evolution

    def fake_run(argv, **kwargs):
        ok, size = outcome(argv)
        noise = "".join(f"not ok {index} - AssertionError ERR_X {'x' * 150}\n" for index in range(size))
        return subprocess.CompletedProcess(argv, 0 if ok else 1, stdout=noise + "y" * size * 40, stderr="z" * size * 20)

    buffer = io.StringIO()
    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", fake_run)
        with contextlib.redirect_stdout(buffer), contextlib.suppress(SystemExit):
            exec(compile(evolution._SANDBOX_VALIDATION_SCRIPT, "sandbox", "exec"), {"__name__": "__main__"})
    captured = buffer.getvalue().encode("utf-8")[:8192].decode("utf-8", "ignore")  # output limiter
    return captured[-2500:]  # _run keeps the tail


def test_sandbox_result_line_survives_the_output_caps_even_when_every_step_fails(monkeypatch, tmp_path):
    """Attempt 60 (48769122582): five verbose steps made the result line longer than the kept tail, so the
    marker was cut off and a passing baseline was reported failed with `steps: {}`."""
    import aether.core.evolution as evolution

    for outcome, expected in (
        (lambda argv: (True, 50), True),
        (lambda argv: (False, 50), False),
        (lambda argv: ("capabilities" not in " ".join(argv), 50), False),
    ):
        kept = _run_sandbox_script_in_process(monkeypatch, outcome)
        monkeypatch.setattr(evolution, "_run", lambda args, workspace, timeout, kept=kept: {
            "ok": expected, "seconds": 1.0, "stdout": kept, "stderr": ""})
        result = evolution._validate_sandbox_tree(tmp_path)
        assert set(result["steps"]) == set(evolution.SANDBOX_VALIDATION_STEPS)
        assert result["ok"] is expected
        line = next(item for item in kept.splitlines() if item.startswith("AETHER_VALIDATION_RESULT="))
        assert len(line) <= 2000
        if not expected:
            failed = [name for name, item in result["steps"].items() if not item["ok"]]
            assert failed and all("exit_code" in result["steps"][name] for name in failed)



def test_sandbox_summary_names_the_files_with_format_drift(monkeypatch, tmp_path):
    """Attempt 89 (48854719616): format_check failed after canonical formatting and the kept tail was cut base64,
    so the drifting file was unknown; the summary now lists the file names without the payload."""
    import contextlib
    import io
    import subprocess

    import aether.core.evolution as evolution

    def fake_run(argv, **kwargs):
        if "format-check.mjs" in " ".join(argv):
            err = ("TypeScript formatting drift in 1 file(s):" + chr(10) + "src/benchmark-engine.ts" + chr(10)
                   + "FORMAT_BASE64 src/benchmark-engine.ts " + "QUJD" * 200 + chr(10))
            return subprocess.CompletedProcess(argv, 1, stdout="", stderr=err)
        return subprocess.CompletedProcess(argv, 0, stdout="ok", stderr="")

    buffer = io.StringIO()
    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", fake_run)
        with contextlib.redirect_stdout(buffer), contextlib.suppress(SystemExit):
            exec(compile(evolution._SANDBOX_VALIDATION_SCRIPT, "sandbox", "exec"), {"__name__": "__main__"})
    monkeypatch.setattr(evolution, "_run", lambda args, workspace, timeout: {
        "ok": False, "seconds": 1.0, "stdout": buffer.getvalue(), "stderr": ""})
    result = evolution._validate_sandbox_tree(tmp_path)
    assert result["ok"] is False
    assert result["steps"]["format_check"]["failure_summary"] == ["format drift: src/benchmark-engine.ts"]
