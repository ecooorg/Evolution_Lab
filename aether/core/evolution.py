"""Isolated, gated source evolution. Disabled unless explicitly enabled in settings."""
import json
import os
import shutil
import shlex
import subprocess
import tempfile
import time
from pathlib import Path

from aether.core.critic import path_decision
from aether.core.git_sync import EvolutionPublishedError,commit_evolution,dispatch_required_checks,rollback_evolution,validate_changed_paths
from aether.config_loader import load_settings
from aether.llm.gemini_client import generate
from aether.storage.db import connect,reflect

ROOT=Path(__file__).resolve().parents[2]


def _run(command,cwd,timeout=300):
    """Run untrusted candidate validation in a credential-free, networkless Docker sandbox."""
    started=time.monotonic()
    workspace=Path(cwd).resolve()
    image="aether-evolution-sandbox:node22-python312"
    if not workspace.is_dir():
        return {"ok":False,"seconds":0.0,"stderr":"Sandbox workspace does not exist","exit_code":-1}
    output_limiter=(
        "import os,signal,subprocess,sys,threading\n"
        "p=subprocess.Popen(sys.argv[2:],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)\n"
        "b=bytearray()\n"
        "def drain():\n"
        " while True:\n"
        "  chunk=p.stdout.read(4096)\n"
        "  if not chunk: break\n"
        "  if len(b)<8192: b.extend(chunk[:8192-len(b)])\n"
        "t=threading.Thread(target=drain,daemon=True); t.start()\n"
        "try: r=p.wait(timeout=float(sys.argv[1]))\n"
        "except subprocess.TimeoutExpired:\n"
        " os.killpg(p.pid,signal.SIGKILL); p.wait(); r=124\n"
        "t.join(); sys.stdout.buffer.write(b); sys.exit(r)"
    )
    shell_command=("cp -R /input/. /workspace/ && rm -rf /workspace/.git && "
                   "mkdir -p /workspace/tmp && "
                   "ln -s /opt/aether/node_modules /workspace/node_modules && exec python -c "+
                   shlex.quote(output_limiter)+" "+str(int(timeout))+" "+shlex.join(command))
    uid=os.getuid() if hasattr(os,"getuid") else 1000
    gid=os.getgid() if hasattr(os,"getgid") else 1000
    docker_command=[
        "docker","run","--pull=never","--rm","--init","--network=none","--read-only","--cap-drop=ALL",
        "--security-opt=no-new-privileges","--stop-timeout=2","--pids-limit=128","--memory=2g","--memory-swap=2g","--cpus=2",
        "--ulimit=nofile=1024:1024","--tmpfs",f"/tmp:rw,nosuid,nodev,noexec,size=512m,uid={uid},gid={gid},mode=1777",
        "--tmpfs",f"/workspace:rw,nosuid,nodev,size=1g,uid={uid},gid={gid},mode=1777",
        "--ipc=private","--user",f"{uid}:{gid}",
        "--mount",f"type=bind,src={workspace},dst=/input,readonly",
        "--workdir","/workspace","--env","HOME=/tmp/aether-home","--env","TMPDIR=/workspace/tmp",
        "--env","CI=true","--env","PYTHONPATH=/workspace",
        image,"/bin/sh","-lc",shell_command
    ]
    try:
        result=subprocess.run(docker_command,cwd="/",capture_output=True,text=True,
                              timeout=timeout+30,check=False,
                              env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LANG":"C.UTF-8"})
        return {"ok":result.returncode==0,"seconds":time.monotonic()-started,
                "stdout":result.stdout[-2500:],"stderr":result.stderr[-2500:],
                "exit_code":result.returncode,"sandbox":"docker-network-none"}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {"ok":False,"seconds":time.monotonic()-started,"stderr":str(exc),
                "exit_code":-1,"sandbox":"docker-network-none"}


def _patch_paths(patch):
    if len(patch.encode("utf-8")) > 100_000:
        raise ValueError("Patch exceeds the 100 KB safety limit")
    old_paths=[]
    new_paths=[]
    for line in patch.splitlines():
        if line.startswith("+++ /dev/null") or line.startswith("--- /dev/null"):
            raise ValueError("File creation/deletion is not allowed")
        if line.startswith("--- "):
            path=line[4:].split("\t",1)[0]
            if path.startswith("a/"): path=path[2:]
            old_paths.append(path)
        if line.startswith("+++ "):
            path=line[4:].split("\t",1)[0]
            if path.startswith("b/"): path=path[2:]
            if path not in new_paths: new_paths.append(path)
    if old_paths and old_paths!=new_paths:
        raise ValueError("Renames and cross-file diffs are rejected")
    if any(line.startswith(("old mode ","new mode ")) for line in patch.splitlines()):
        raise ValueError("File-mode changes are rejected")
    if "GIT binary patch" in patch or "rename from " in patch or "new file mode " in patch:
        raise ValueError("Binary, rename and file-mode patches are rejected")
    if any(path.startswith("/") or "\\" in path or ".." in Path(path).parts for path in new_paths):
        raise ValueError("Unsafe patch path")
    return new_paths


def _normalize_unified_diff_headers(patch,target):
    """Normalize standard unprefixed headers to git-apply's a/ and b/ form."""
    lines=[]
    for line in patch.splitlines():
        if line.startswith("--- ") and not line.startswith("--- a/"):
            suffix=line[4:]
            path=suffix.split("\t",1)[0]
            if path!=target:
                raise ValueError("Unprefixed old-file header does not match the candidate target")
            line="--- a/"+suffix
        elif line.startswith("+++ ") and not line.startswith("+++ b/"):
            suffix=line[4:]
            path=suffix.split("\t",1)[0]
            if path!=target:
                raise ValueError("Unprefixed new-file header does not match the candidate target")
            line="+++ b/"+suffix
        lines.append(line)
    normalized="\n".join(lines)
    return normalized+("\n" if patch.endswith("\n") else "")


def _log(target,hypothesis,status,details):
    with connect() as db:
        db.execute("INSERT INTO evolution_log(target,hypothesis,status,details) VALUES(?,?,?,?)",
                   (target,json.dumps(hypothesis,ensure_ascii=False),status,json.dumps(details,ensure_ascii=False)))


def _only_mutable_state_is_dirty():
    status=subprocess.run(["git","status","--porcelain","--untracked-files=all"],cwd=ROOT,
                          capture_output=True,text=True,check=True).stdout.splitlines()
    dirty=[]
    for line in status:
        path=line[3:].split(" -> ")[-1]
        if not (path.startswith("aether/state/") or path.startswith("aether/memory/")):
            dirty.append(path)
    return dirty


def run_evolution(hypothesis,critic_result):
    settings=load_settings()
    security=settings["security"]
    if not security.get("evolution_enabled",False):
        return {"status":"disabled_by_default","note":"No source files changed; evolution_enabled is false."}
    if critic_result.get("approved") is not True:
        return {"status":"rejected_by_critic","critic":critic_result}
    try:
        critic_score=float(critic_result.get("approval_score",0.0))
    except (TypeError,ValueError):
        critic_score=0.0
    minimum_score=float(security.get("critic_min_score",0.70))
    if not (0.0 <= critic_score <= 1.0) or critic_score < minimum_score:
        return {"status":"rejected_critic_score","critic_score":critic_score,
                "minimum_score":minimum_score,"critic":critic_result}
    if not hypothesis.target_component.strip() or not hypothesis.intervention.strip() or not hypothesis.expected_effect.strip():
        return {"status":"rejected_incomplete_hypothesis",
                "note":"Target, intervention and expected effect must all be non-empty."}
    if not isinstance(hypothesis.risk_factors,list):
        return {"status":"rejected_incomplete_hypothesis","note":"Risk factors must be a list."}
    target=hypothesis.target_component
    allowed,reason=path_decision(target,settings)
    if not allowed: return {"status":"rejected_path","reason":reason}
    source=ROOT/target
    if source.is_symlink():
        return {"status":"rejected_target","reason":"Symbolic-link targets are not eligible for evolution"}
    if not source.is_file() or ROOT not in source.resolve().parents:
        return {"status":"rejected_target","reason":"Target must be an existing file inside the repository"}
    if source.stat().st_size>50000:
        return {"status":"rejected_target","reason":"Target file exceeds the 50 KB evolution cap"}
    dirty=_only_mutable_state_is_dirty()
    if dirty: return {"status":"rejected_worktree","paths":dirty}

    schema={"type":"OBJECT","properties":{"patch":{"type":"STRING"}},"required":["patch"]}
    prompt=(
        "Generate one minimal unified diff for exactly the target file. Do not include explanations or code fences. "
        "Do not change tests, workflows, package metadata, Aether or any other file. "
        f"Target: {target}\nHypothesis: {hypothesis.model_dump()}\n"
        f"Current file:\n{source.read_text(encoding='utf-8')}"
    )
    temp_root=None
    worktree=None
    worktree_added=False
    head=""
    published_commit=""
    remote_checks=None
    try:
        response=json.loads(generate(prompt,deep=True,response_schema=schema))
        patch=str(response.get("patch",""))
        paths=_patch_paths(patch)
        decision=validate_changed_paths(paths,settings)
        if not decision["approved"] or paths!=[target]:
            raise RuntimeError("Generated patch paths rejected: "+str(decision))
        if len(paths)>int(security.get("max_changed_files",1)):
            raise RuntimeError("Generated patch exceeds max_changed_files")
        patch=_normalize_unified_diff_headers(patch,target)
        head=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()

        temp_root=Path(tempfile.mkdtemp(prefix="aether-evolution-"))
        baseline_root=temp_root/"baseline"
        baseline_root.mkdir()
        archive=subprocess.run(["git","archive",head],cwd=ROOT,capture_output=True,check=True)
        subprocess.run(["tar","-xf","-","-C",str(baseline_root)],input=archive.stdout,
                       capture_output=True,check=True,timeout=60)
        if (baseline_root/".git").exists():
            raise RuntimeError("Baseline snapshot unexpectedly contains Git metadata")
        baseline_build=_run(["npm","run","build"],baseline_root)
        baseline_tests=_run(["npm","test"],baseline_root)
        baseline_py=_run(["python","-m","pytest","-q","tests/aether","tests/reverse"],baseline_root)
        if not (baseline_build["ok"] and baseline_tests["ok"] and baseline_py["ok"]):
            raise RuntimeError("Sandbox baseline validation failed; refusing candidate")

        worktree=temp_root/"candidate"
        patch_file=temp_root/"candidate.patch"
        patch_file.write_text(patch,encoding="utf-8")
        add=subprocess.run(["git","worktree","add","--detach",str(worktree),head],cwd=ROOT,
                           capture_output=True,text=True,timeout=60,check=False)
        if add.returncode!=0: raise RuntimeError("Cannot create isolated worktree: "+add.stderr[-1000:])
        worktree_added=True
        check=_run(["git","apply","--check",str(patch_file)],worktree)
        if not check["ok"]: raise RuntimeError("Patch does not apply cleanly: "+check["stderr"])
        apply=_run(["git","apply",str(patch_file)],worktree)
        if not apply["ok"]: raise RuntimeError("Patch application failed: "+apply["stderr"])
        changed=subprocess.run(["git","diff","--name-only"],cwd=worktree,capture_output=True,text=True,check=True).stdout.splitlines()
        if changed!=[target]: raise RuntimeError("Candidate changed unexpected paths: "+str(changed))
        candidate_build=_run(["npm","run","build"],worktree)
        candidate_tests=_run(["npm","test"],worktree)
        candidate_py=_run(["python","-m","pytest","-q","tests/aether","tests/reverse"],worktree)
        if not (candidate_build["ok"] and candidate_tests["ok"] and candidate_py["ok"]):
            raise RuntimeError("Candidate validation failed; isolated worktree will be discarded")
        baseline_seconds=baseline_build["seconds"]+baseline_tests["seconds"]+baseline_py["seconds"]
        candidate_seconds=candidate_build["seconds"]+candidate_tests["seconds"]+candidate_py["seconds"]
        if candidate_seconds>max(30.0,baseline_seconds*2.0):
            raise RuntimeError("Candidate validation runtime regressed by more than 2x")
        try:
            commit_sha=commit_evolution(worktree,changed,"evo(reverse): "+hypothesis.intervention[:120],head,settings)
        except EvolutionPublishedError as exc:
            published_commit=exc.commit_sha
            raise
        published_commit=commit_sha
        remote_checks=dispatch_required_checks(commit_sha,settings)
        details={"commit":commit_sha,"target":target,"baseline_seconds":baseline_seconds,
                 "candidate_seconds":candidate_seconds,"gates":"sandbox baseline/candidate build/npm/pytest passed",
                 "remote_checks":remote_checks}
        if remote_checks.get("ok") is True:
            _log(target,hypothesis.model_dump(),"applied_verified",details)
            return {"status":"applied_verified","commit":commit_sha,"details":details}
        rollback=remote_checks.get("rollback",{})
        if rollback.get("verified") is True:
            details["rollback_commit"]=rollback.get("rollback_commit")
            _log(target,hypothesis.model_dump(),"rolled_back",details)
            reflect("Evolution candidate failed remote validation and remote rollback was verified: "+commit_sha,
                    "rolled_back")
            return {"status":"rolled_back","commit":commit_sha,"details":details}
        _log(target,hypothesis.model_dump(),"applied_unverified",details)
        reflect("Evolution commit published but remote checks or rollback could not be verified: "+commit_sha,
                "applied_unverified")
        return {"status":"applied_unverified","commit":commit_sha,"details":details}
    except Exception as exc:
        if published_commit:
            if remote_checks is None:
                try:
                    remote_checks=dispatch_required_checks(published_commit,settings)
                except Exception as remote_exc:
                    remote_checks={"ok":False,"reason":"Remote check dispatch raised: "+str(remote_exc)[:1000]}
            details={"reason":str(exc)[:1500],"commit":published_commit,"remote_checks":remote_checks,
                     "publication_state":"commit may be present on origin; reconcile checks and rollback before claiming recovery"}
            rollback=remote_checks.get("rollback",{})
            try:
                if rollback.get("verified") is True:
                    details["rollback_commit"]=rollback.get("rollback_commit")
                    _log(target,hypothesis.model_dump(),"rolled_back",details)
                    reflect("Evolution candidate remote rollback verified: "+published_commit,"rolled_back")
                    return {"status":"rolled_back","commit":published_commit,"details":details}
                if remote_checks.get("ok") is True:
                    _log(target,hypothesis.model_dump(),"applied_unlogged",details)
                    return {"status":"applied_unlogged","commit":published_commit,"details":details}
                details["publication_state"]="published or ambiguous; remote rollback was not verified"
                _log(target,hypothesis.model_dump(),"applied_unverified",details)
                reflect("Evolution commit may be published but remote validation/rollback is unverified: "+published_commit,
                        "applied_unverified")
                return {"status":"applied_unverified","commit":published_commit,"details":details}
            except Exception as bookkeeping_exc:
                details["bookkeeping_error"]=str(bookkeeping_exc)[:1000]
                return {"status":"applied_unlogged","commit":published_commit,"details":details}
        details={"reason":str(exc)[:1500],"rollback":"isolated worktree discarded; main was not modified"}
        try:
            _log(target,hypothesis.model_dump(),"rolled_back",details)
            reflect("Evolution candidate rolled back: "+str(exc)[:500],"rolled_back")
        except Exception:
            pass
        return {"status":"rolled_back","details":details}
    finally:
        if worktree_added and worktree is not None:
            if head: rollback_evolution(worktree,head)
            subprocess.run(["git","worktree","remove","--force",str(worktree)],cwd=ROOT,
                           capture_output=True,text=True,timeout=60,check=False)
        if temp_root is not None: shutil.rmtree(temp_root,ignore_errors=True)
