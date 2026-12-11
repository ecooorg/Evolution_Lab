"""Guarded direct-main Git operations for isolated Aether experiments."""
import subprocess
import json
import os
import time
from datetime import datetime,timedelta,timezone
from aether.core.critic import path_decision


class EvolutionPublishedError(RuntimeError):
    """A push may have reached origin; caller must reconcile by exact commit SHA."""
    def __init__(self,commit_sha,message):
        super().__init__(message)
        self.commit_sha=commit_sha


def _run(args,cwd=None,timeout=30):
    return subprocess.run(["git",*args],cwd=cwd,capture_output=True,text=True,timeout=timeout,check=False)


def validate_changed_paths(paths,settings):
    rejected=[]
    for path in paths:
        allowed,reason=path_decision(path,settings)
        if not allowed: rejected.append({"path":path,"reason":reason})
    return {"approved":not rejected,"rejected":rejected}


def commit_evolution(worktree,changed_paths,message,expected_sha,settings,expected_tree_sha=None,prepared_commit_sha=None):
    if not settings["security"].get("evolution_enabled",False):
        raise RuntimeError("Evolution commits are disabled by configuration")
    decision=validate_changed_paths(changed_paths,settings)
    if not decision["approved"]: raise RuntimeError(str(decision["rejected"]))
    if not changed_paths or len(changed_paths)>int(settings["security"].get("max_changed_files",1)):
        raise RuntimeError("Candidate exceeds max_changed_files")
    remote=_run(["ls-remote","origin","refs/heads/main"],cwd=worktree)
    if remote.returncode!=0: raise RuntimeError("Unable to read origin/main: "+remote.stderr[-500:])
    remote_sha=remote.stdout.split()[0] if remote.stdout.split() else ""
    if remote_sha!=expected_sha: raise RuntimeError("origin/main moved; refusing non-fast-forward evolution push")
    name=_run(["config","user.name","github-actions[bot]"],cwd=worktree)
    email=_run(["config","user.email","41898282+github-actions[bot]@users.noreply.github.com"],cwd=worktree)
    if name.returncode!=0 or email.returncode!=0:
        raise RuntimeError("Unable to configure evolution commit identity")
    add=_run(["add","--",*changed_paths],cwd=worktree)
    if add.returncode!=0: raise RuntimeError(add.stderr[-1000:])
    staged_tree=None
    if expected_tree_sha or prepared_commit_sha:
        staged_tree=_run(["write-tree"],cwd=worktree)
        if staged_tree.returncode!=0:
            raise RuntimeError("Unable to resolve staged candidate tree: "+staged_tree.stderr[-800:])
        if expected_tree_sha and staged_tree.stdout.strip()!=expected_tree_sha:
            raise RuntimeError("Staged candidate tree differs from the T2-03 reviewed tree")
    if prepared_commit_sha:
        commit_sha=prepared_commit_sha
        parent=_run(["rev-parse",commit_sha+"^"],cwd=worktree)
        tree=_run(["rev-parse",commit_sha+"^{tree}"],cwd=worktree)
        if parent.returncode!=0 or parent.stdout.strip()!=expected_sha:
            raise RuntimeError("Prepared candidate is not a direct child of the inspected main SHA")
        if tree.returncode!=0 or tree.stdout.strip()!=staged_tree.stdout.strip():
            raise RuntimeError("Prepared candidate tree differs from the staged candidate")
        subject=_run(["show","-s","--format=%s",commit_sha],cwd=worktree)
        if subject.returncode!=0 or not subject.stdout.strip().startswith("evo(reverse):"):
            raise RuntimeError("Prepared candidate commit subject is not an Aether evolution commit")
    else:
        commit=_run(["commit","-m",message[:180]],cwd=worktree,timeout=60)
        if commit.returncode!=0: raise RuntimeError(commit.stderr[-1500:])
        sha=_run(["rev-parse","HEAD"],cwd=worktree)
        if sha.returncode!=0: raise RuntimeError(sha.stderr[-500:])
        commit_sha=sha.stdout.strip()
        parent=_run(["rev-parse","HEAD^"],cwd=worktree)
        if parent.returncode!=0 or parent.stdout.strip()!=expected_sha:
            raise RuntimeError("Candidate commit is not a direct child of the inspected main SHA")
        if expected_tree_sha:
            tree=_run(["rev-parse","HEAD^{tree}"],cwd=worktree)
            if tree.returncode!=0 or tree.stdout.strip()!=expected_tree_sha:
                raise RuntimeError("Candidate commit tree differs from the T2-03 reviewed tree")
    try:
        push=_run(["push","origin",f"{commit_sha}:refs/heads/main"],cwd=worktree,timeout=90)
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise EvolutionPublishedError(commit_sha,"Evolution push outcome is ambiguous: "+str(exc)[:800]) from exc
    try:
        verify=_run(["ls-remote","origin","refs/heads/main"],cwd=worktree)
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise EvolutionPublishedError(commit_sha,"Cannot verify origin/main after evolution push: "+str(exc)[:800]) from exc
    published=verify.stdout.split()[0] if verify.returncode==0 and verify.stdout.split() else ""
    if verify.returncode!=0:
        raise EvolutionPublishedError(commit_sha,"Cannot verify origin/main after evolution push: "+verify.stderr[-800:])
    if published==commit_sha:
        return commit_sha
    if published:
        try:
            fetch=_run(["fetch","origin","refs/heads/main"],cwd=worktree,timeout=60)
            if fetch.returncode!=0:
                raise EvolutionPublishedError(commit_sha,"Cannot fetch origin/main before ancestry verification: "+fetch.stderr[-800:])
            remote_head=_run(["rev-parse","FETCH_HEAD"],cwd=worktree)
            if remote_head.returncode!=0 or not remote_head.stdout.strip():
                raise EvolutionPublishedError(commit_sha,"Cannot resolve fetched origin/main: "+remote_head.stderr[-800:])
            ancestor=_run(["merge-base","--is-ancestor",commit_sha,remote_head.stdout.strip()],cwd=worktree)
        except (OSError,subprocess.TimeoutExpired) as exc:
            raise EvolutionPublishedError(commit_sha,"Cannot determine whether origin/main contains the candidate: "+str(exc)[:800]) from exc
        if ancestor is not None and ancestor.returncode==0:
            raise EvolutionPublishedError(commit_sha,"Evolution commit was published but main advanced before verification")
    if push.returncode!=0:
        raise RuntimeError("Direct main push rejected: "+push.stderr[-1500:])
    raise EvolutionPublishedError(commit_sha,"Push returned success but origin/main does not contain the evolution commit at its verified tip")


_REQUIRED_WORKFLOWS=[
    ("aether_ci.yml",False),
    ("capabilities.yml",True),
    ("structure.yml",True),
    ("supply-chain.yml",False),
]


def _gh(args,token,timeout=30):
    env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"HOME":"/tmp",
         "GH_TOKEN":token,"GITHUB_TOKEN":token,"GH_PROMPT_DISABLED":"1"}
    try:
        return subprocess.run(["gh",*args],capture_output=True,text=True,timeout=timeout,
                              check=False,env=env,cwd="/")
    except (OSError,subprocess.TimeoutExpired) as exc:
        from types import SimpleNamespace
        return SimpleNamespace(returncode=127,stdout="",stderr=str(exc))


def _list_dispatch_runs(workflow,repo,token,branch="main"):
    result=_gh(["run","list","--repo",repo,"--workflow",workflow,"--branch",branch,
                "--event","workflow_dispatch","--json",
                "databaseId,headSha,status,conclusion,createdAt","--limit","50"],token)
    if result.returncode!=0:
        raise RuntimeError("Cannot inspect workflow_dispatch runs for "+workflow+": "+result.stderr[-800:])
    return json.loads(result.stdout or "[]")


def _dispatch_rollback(commit_sha,repo,token,timeout_seconds=240):
    candidate=_gh(["api",f"repos/{repo}/commits/{commit_sha}"],token)
    if candidate.returncode!=0:
        return {"verified":False,"reason":"Cannot inspect candidate commit before rollback: "+candidate.stderr[-800:]}
    try:
        subject=json.loads(candidate.stdout).get("commit",{}).get("message","").splitlines()[0]
    except (ValueError,IndexError,AttributeError):
        subject=""
    if not subject.startswith("evo(reverse):"):
        return {"verified":False,"reason":"Refusing automatic rollback: commit subject is not an Aether evolution commit"}
    started=datetime.now(timezone.utc).replace(microsecond=0)-timedelta(seconds=2)
    result=_gh(["api","--method","POST",f"repos/{repo}/actions/workflows/aether_rollback.yml/dispatches",
                "-f","ref=main","-f",f"inputs[evolution_sha]={commit_sha}"],token)
    if result.returncode!=0:
        return {"verified":False,"reason":"Rollback dispatch failed: "+result.stderr[-1000:]}
    deadline=time.monotonic()+timeout_seconds
    rollback_run=None
    while time.monotonic()<deadline:
        try:
            runs=_list_dispatch_runs("aether_rollback.yml",repo,token)
            recent=[]
            for run in runs:
                try: created=datetime.fromisoformat(run["createdAt"].replace("Z","+00:00"))
                except (KeyError,ValueError): continue
                if created>=started: recent.append(run)
            if recent:
                rollback_run=recent[0]
                if rollback_run["status"]=="completed":
                    if rollback_run.get("conclusion")!="success":
                        return {"verified":False,"run_id":rollback_run.get("databaseId"),
                                "reason":"Remote rollback workflow concluded "+str(rollback_run.get("conclusion"))}
                    break
        except Exception as exc:
            last_error=str(exc)
        time.sleep(5)
    else:
        return {"verified":False,"reason":"Timed out waiting for remote rollback workflow",
                "last_error":locals().get("last_error")}
    check=_gh(["api",f"repos/{repo}/commits?sha=main&per_page=100"],token)
    if check.returncode!=0:
        return {"verified":False,"run_id":rollback_run.get("databaseId"),
                "reason":"Cannot verify main after rollback: "+check.stderr[-800:]}
    history=json.loads(check.stdout)
    revert=next((item for item in history if f"This reverts commit {commit_sha}." in
                 item.get("commit",{}).get("message","")),None)
    if revert is None:
        return {"verified":False,"run_id":rollback_run.get("databaseId"),
                "reason":"Rollback workflow succeeded but the expected revert is absent from main history"}
    return {"verified":True,"run_id":rollback_run.get("databaseId"),"rollback_commit":revert.get("sha")}



def publish_test_candidate(worktree,commit_sha,expected_sha,branch):
    """Publish a reviewed candidate only to a disposable test ref, never to main."""
    import re
    if not isinstance(branch,str) or re.fullmatch(r"(?:aether-test-evolution/[0-9a-f]{32}|aether-acceptance-[0-9a-f]{40})",branch) is None:
        raise RuntimeError("Invalid isolated test-evolution ref")
    remote=_run(["ls-remote","origin","refs/heads/main"],cwd=worktree)
    if remote.returncode!=0:
        raise RuntimeError("Unable to read origin/main before test candidate publication")
    remote_sha=remote.stdout.split()[0] if remote.stdout.split() else ""
    if remote_sha!=expected_sha:
        raise RuntimeError("origin/main moved; refusing stale test candidate")
    parent=_run(["rev-parse",commit_sha+"^"],cwd=worktree)
    subject=_run(["show","-s","--format=%s",commit_sha],cwd=worktree)
    if parent.returncode!=0 or parent.stdout.strip()!=expected_sha:
        raise RuntimeError("Test candidate is not a direct child of the pinned main SHA")
    if subject.returncode!=0 or not subject.stdout.strip().startswith("evo(reverse):"):
        raise RuntimeError("Test candidate commit subject is not an Aether evolution commit")
    push=_run(["push","origin",f"{commit_sha}:refs/heads/{branch}"],cwd=worktree,timeout=90)
    verify=_run(["ls-remote","origin",f"refs/heads/{branch}"],cwd=worktree)
    published=verify.stdout.split()[0] if verify.returncode==0 and verify.stdout.split() else ""
    if published!=commit_sha:
        raise RuntimeError("Isolated test candidate ref publication could not be verified: "+push.stderr[-800:])
    return {"branch":branch,"commit":commit_sha,"base_sha":expected_sha,"verified":True}


def delete_test_candidate_branch(worktree,branch):
    """Delete and verify a disposable test ref; never touches main."""
    import re
    if not isinstance(branch,str) or re.fullmatch(r"aether-test-evolution/[0-9a-f]{32}",branch) is None:
        return {"verified":False,"reason":"invalid_test_evolution_ref"}
    removed=_run(["push","origin","--delete",branch],cwd=worktree,timeout=90)
    verify=_run(["ls-remote","origin",f"refs/heads/{branch}"],cwd=worktree)
    exists=bool(verify.stdout.split()) if verify.returncode==0 else True
    if not exists:
        return {"verified":True,"branch":branch,"delete_exit_code":removed.returncode}
    return {"verified":False,"branch":branch,"reason":removed.stderr[-800:] or verify.stderr[-800:]}


def _delete_test_candidate_ref(branch,repo,token):
    import re
    if re.fullmatch(r"aether-test-evolution/[0-9a-f]{32}",branch) is None:
        return {"verified":False,"reason":"invalid_test_evolution_ref"}
    deleted=_gh(["api","--method","DELETE",f"repos/{repo}/git/refs/heads/{branch}"],token)
    checked=_gh(["api",f"repos/{repo}/git/ref/heads/{branch}"],token)
    if checked.returncode != 0:
        return {"verified":True,"branch":branch,"delete_exit_code":deleted.returncode}
    return {"verified":False,"branch":branch,"reason":"test_candidate_ref_still_exists"}


def dispatch_required_checks(commit_sha,settings=None,ref="main"):
    """Dispatch every required remote gate explicitly; GITHUB_TOKEN push events are not relied upon."""
    repo=os.environ.get("GITHUB_REPOSITORY","")
    token=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not repo or not token:
        return {"ok":False,"reason":"GITHUB_REPOSITORY and GH_TOKEN are required to dispatch remote checks"}
    if ref != "main":
        import re
        if re.fullmatch(r"(?:aether-test-evolution/[0-9a-f]{32}|aether-acceptance-[0-9a-f]{40})",ref) is None:
            return {"ok":False,"reason":"non-main verification is restricted to disposable test-evolution refs"}
    def rollback_candidate():
        return (_dispatch_rollback(commit_sha,repo,token) if ref == "main"
                else _delete_test_candidate_ref(ref,repo,token))
    dispatched=[]
    for workflow,ubuntu_input in _REQUIRED_WORKFLOWS:
        args=["api","--method","POST",f"repos/{repo}/actions/workflows/{workflow}/dispatches","-f",f"ref={ref}"]
        if ubuntu_input:
            args.extend(["-f","inputs[os]=ubuntu-latest"])
        result=_gh(args,token)
        if result.returncode!=0:
            rollback=rollback_candidate()
            return {"ok":False,"reason":"Dispatch failed for "+workflow+": "+result.stderr[-1000:],
                    "dispatched":dispatched,"rollback":rollback}
        dispatched.append(workflow)

    timeout_seconds=int((settings or {}).get("security",{}).get("remote_checks_timeout_seconds",720))
    deadline=time.monotonic()+timeout_seconds
    completed={}
    while time.monotonic()<deadline:
        all_done=True
        for workflow,_ in _REQUIRED_WORKFLOWS:
            if workflow in completed: continue
            try:
                matches=[r for r in _list_dispatch_runs(workflow,repo,token,branch=ref) if r.get("headSha")==commit_sha]
            except Exception as exc:
                all_done=False
                last_error=str(exc)
                continue
            if not matches:
                all_done=False
                continue
            run=matches[0]
            if run.get("status")!="completed":
                all_done=False
                continue
            completed[workflow]={"run_id":run.get("databaseId"),"conclusion":run.get("conclusion")}
        if all_done and len(completed)==len(_REQUIRED_WORKFLOWS):
            failures={name:data for name,data in completed.items() if data.get("conclusion")!="success"}
            if not failures:
                return {"ok":True,"commit":commit_sha,"ref":ref,"checks":completed}
            rollback=_dispatch_rollback(commit_sha,repo,token)
            return {"ok":False,"reason":"One or more remote required checks failed","checks":completed,
                    "failures":failures,"rollback":rollback}
        time.sleep(8)

    rollback=_dispatch_rollback(commit_sha,repo,token)
    return {"ok":False,"reason":"Timed out or could not observe every required remote check",
            "checks":completed,"last_error":locals().get("last_error"),"rollback":rollback}


def rollback_evolution(worktree,expected_sha):
    reset=_run(["reset","--hard",expected_sha],cwd=worktree)
    clean=_run(["clean","-fd"],cwd=worktree)
    return {"success":reset.returncode==0 and clean.returncode==0,
            "reset":reset.stderr[-500:],"clean":clean.stderr[-500:]}
