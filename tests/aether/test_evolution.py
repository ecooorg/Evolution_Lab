import pytest
import subprocess
from aether.config_loader import load_settings
from aether.core.evolution import _normalize_unified_diff_headers,_patch_paths,_run,run_evolution
from aether.core.git_sync import EvolutionPublishedError,commit_evolution,dispatch_required_checks,rollback_evolution,validate_changed_paths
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
    assert "--env" in command and "TMPDIR=/workspace/tmp" in command
    assert "mkdir -p /workspace/tmp" in command[-1]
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


def _fake_gh(tmp_path,commit_sha,capabilities_result="success",candidate_subject="evo(reverse): test"):
    executable=tmp_path/"gh"
    script="""#!/bin/sh
if [ "$1" = "api" ]; then
  case "$*" in
    *"commits/__SHA__"*)
      cat <<'JSON'
{"sha":"__SHA__","commit":{"message":"__SUBJECT__"}}
JSON
      ;;
    *"commits?sha=main"*)
      cat <<'JSON'
[{"sha":"rollback-sha","commit":{"message":"Revert test\\n\\nThis reverts commit __SHA__."}}]
JSON
      ;;
    *) exit 0 ;;
  esac
  exit 0
fi
if [ "$1" = "run" ]; then
  workflow=""
  while [ "$#" -gt 0 ]; do
    if [ "$1" = "--workflow" ]; then workflow="$2"; shift 2; else shift; fi
  done
  created="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  case "$workflow" in
    capabilities.yml) conclusion="__CAPS__"; id=2 ;;
    aether_rollback.yml) conclusion=success; id=99 ;;
    *) conclusion=success; id=1 ;;
  esac
  printf '[{"databaseId":%s,"headSha":"__SHA__","status":"completed","conclusion":"%s","createdAt":"%s"}]' "$id" "$conclusion" "$created"
  exit 0
fi
exit 2
"""
    executable.write_text(script.replace("__SHA__",commit_sha).replace("__CAPS__",capabilities_result).replace("__SUBJECT__",candidate_subject),encoding="utf-8")
    executable.chmod(0o755)
    return str(tmp_path)




def test_remote_check_dispatch_requires_all_four_workflows(monkeypatch,tmp_path):
    import os
    sha="a"*40
    fake=_fake_gh(tmp_path,sha)
    monkeypatch.setenv("PATH",fake+os.pathsep+os.environ.get("PATH",""))
    monkeypatch.setenv("GITHUB_REPOSITORY","ecooorg/reverse")
    monkeypatch.setenv("GH_TOKEN","test-token")
    result=dispatch_required_checks(sha,{"security":{"remote_checks_timeout_seconds":3}})
    assert result["ok"] is True
    assert set(result["checks"])=={"aether_ci.yml","capabilities.yml","structure.yml","supply-chain.yml"}


def test_remote_rollback_refuses_non_evolution_sha_before_dispatch(monkeypatch,tmp_path):
    import os
    import aether.core.git_sync as git_sync
    sha="c"*40
    fake=_fake_gh(tmp_path,sha,candidate_subject="ordinary maintenance")
    monkeypatch.setenv("PATH",fake+os.pathsep+os.environ.get("PATH",""))
    monkeypatch.setenv("GITHUB_REPOSITORY","ecooorg/reverse")
    monkeypatch.setenv("GH_TOKEN","test-token")
    result=git_sync._dispatch_rollback(sha,"ecooorg/reverse","test-token")
    assert result["verified"] is False
    assert "not an Aether evolution commit" in result["reason"]


def test_failed_remote_check_dispatches_and_verifies_rollback(monkeypatch,tmp_path):
    import os
    sha="b"*40
    fake=_fake_gh(tmp_path,sha,capabilities_result="failure")
    monkeypatch.setenv("PATH",fake+os.pathsep+os.environ.get("PATH",""))
    monkeypatch.setenv("GITHUB_REPOSITORY","ecooorg/reverse")
    monkeypatch.setenv("GH_TOKEN","test-token")
    result=dispatch_required_checks(sha,{"security":{"remote_checks_timeout_seconds":3}})
    assert result["ok"] is False
    assert result["rollback"]["verified"] is True


def test_evolution_is_disabled_by_default():
    hypothesis=ConsciousHypothesis(target_component="src/analysis-x.ts",intervention="reduce work",
                                   expected_effect="latency",risk_factors=[])
    result=run_evolution(hypothesis,{"approved":True})
    assert result["status"]=="disabled_by_default"
    assert load_settings()["security"]["evolution_enabled"] is False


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


def test_unprefixed_diff_headers_are_normalized_for_git_apply():
    patch = (
        "--- src/analysis-demo.ts\n"
        "+++ src/analysis-demo.ts\n"
        "@@ -1 +1 @@\n"
        "-old\n"
        "+new\n"
    )
    normalized = _normalize_unified_diff_headers(patch, "src/analysis-demo.ts")
    assert normalized.startswith("--- a/src/analysis-demo.ts\n+++ b/src/analysis-demo.ts\n")


def test_patch_parser_accepts_unprefixed_unified_diff_headers():
    patch = (
        "--- src/analysis-demo.ts\n"
        "+++ src/analysis-demo.ts\n"
        "@@ -1 +1 @@\n"
        "-export const value = 1;\n"
        "+/** Source inventory helper. */\n"
        "+export const value = 1;\n"
    )
    assert _patch_paths(patch) == ["src/analysis-demo.ts"]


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


def _seed_repo(tmp_path):
    bare=tmp_path/"origin.git"
    repo=tmp_path/"repo"
    _git(["init","--bare",str(bare)])
    _git(["init","-b","main",str(repo)])
    _git(["config","user.name","test"],cwd=repo)
    _git(["config","user.email","test@example.invalid"],cwd=repo)
    source=repo/"src"/"analysis-demo.ts"
    source.parent.mkdir(parents=True)
    source.write_text("export const value = 1;\\n",encoding="utf-8")
    _git(["add","src/analysis-demo.ts"],cwd=repo)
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
    _git(["config","--unset","user.name"],cwd=repo)
    _git(["config","--unset","user.email"],cwd=repo)
    script=Path(__file__).resolve().parents[2]/"scripts"/"aether-rollback-evolution.sh"
    result=subprocess.run(["bash",str(script)],cwd=repo,capture_output=True,text=True,
                          env={**os.environ,"EVOLUTION_SHA":evolution_sha},timeout=30)
    assert result.returncode==0,result.stderr
    assert "Remote rollback verified on origin/main." in result.stdout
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
