"""Isolated, gated source evolution. Disabled unless explicitly enabled in settings."""
import hashlib
import json
import os
import re
import shutil
import shlex
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from aether.core.critic import path_decision
from aether.core.git_sync import (EvolutionPublishedError,commit_evolution,delete_test_candidate_branch,dispatch_required_checks,publish_test_candidate,rollback_evolution,validate_changed_paths)
from aether.config_loader import load_settings
from aether.llm.gemini_client import generate
from aether.core.candidate_generation import CandidateGenerationError, generate_candidate_patch
from aether.core.publication_gate import evaluate_publication_gate
from aether.storage.db import connect,reflect

ROOT=Path(__file__).resolve().parents[2]


SANDBOX_ENV_ALLOWLIST = frozenset({
    "REVERSE_MODE", "REVERSE_COMMAND_ALLOWLIST", "REVERSE_CWD_ROOT", "REVERSE_HOME", "AETHER_SEEDED_REGRESSION"
})


def _run(command,cwd,timeout=300,sandbox_env=None):
    """Run untrusted candidate validation in a credential-free, networkless Docker sandbox."""
    extra_env = sandbox_env or {}
    if not isinstance(extra_env, dict):
        raise ValueError("sandbox_env must be a dictionary of approved environment values")
    for key, value in extra_env.items():
        if key not in SANDBOX_ENV_ALLOWLIST:
            raise ValueError(f"Sandbox environment key is not allowlisted: {key}")
        if not isinstance(value, str) or any(ch in value for ch in ("\0", "\n", "\r")):
            raise ValueError(f"Invalid sandbox environment value for {key}")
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
    copy_source = ("import shutil; from pathlib import Path; "
                   "ignore=lambda src,names: (set(names) & {'.git','node_modules'} | "
                   "({name for name in names if name.startswith('.env')})) | "
                   "({'memory','state'} if Path(src).as_posix() == '/input/aether' else set()); "
                   "shutil.copytree('/input','/workspace',dirs_exist_ok=True,ignore=ignore)")
    shell_command=("python -c "+shlex.quote(copy_source)+" && "
                   "ln -s /opt/aether/node_modules /workspace/node_modules && exec python -c "+
                   shlex.quote(output_limiter)+" "+str(int(timeout))+" "+shlex.join(command))
    # Use an unprivileged identity distinct from the host checkout owner.
    # This independently blocks writes to /input if a runtime ignores bind-mount RO.
    uid=65534
    gid=65534
    docker_command=[
        "docker","run","--pull=never","--rm","--init","--network=none","--read-only","--cap-drop=ALL",
        "--security-opt=no-new-privileges","--stop-timeout=2","--pids-limit=128","--memory=2g","--memory-swap=2g","--cpus=2",
        "--ulimit=nofile=1024:1024","--tmpfs",f"/tmp:rw,nosuid,nodev,noexec,size=512m,uid={uid},gid={gid},mode=1777",
        "--tmpfs",f"/workspace:rw,nosuid,nodev,size=1g,uid={uid},gid={gid},mode=1777",
        "--ipc=private","--user",f"{uid}:{gid}",
        "--mount",f"type=bind,src={workspace},dst=/input,readonly",
        "--workdir","/workspace","--env","HOME=/tmp/aether-home",
        "--env","CI=true","--env","PYTHONPATH=/workspace"
    ]
    for key, value in sorted(extra_env.items()):
        docker_command.extend(["--env", f"{key}={value}"])
    docker_command.extend([image,"/bin/sh","-lc",shell_command])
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


def _patch_paths(patch, expected_target=None):
    if len(patch.encode("utf-8")) > 100_000:
        raise ValueError("Patch exceeds the 100 KB safety limit")
    lines = patch.splitlines()
    old_headers = [line for line in lines if line.startswith("--- a/")]
    new_headers = [line for line in lines if line.startswith("+++ b/")]
    if not old_headers and not new_headers:
        if (
            not isinstance(expected_target, str)
            or not expected_target
            or expected_target.startswith("/")
            or "\\" in expected_target
            or ".." in Path(expected_target).parts
            or not any(line.startswith("@@ ") for line in lines)
            or any(line.startswith(("diff --git ", "index ", "new file mode ", "deleted file mode ")) for line in lines)
        ):
            raise ValueError("Headerless candidate must be a unified hunk bound to the prevalidated target")
        patch = f"--- a/{expected_target}\n+++ b/{expected_target}\n" + patch
    old_paths=[]
    new_paths=[]
    for line in patch.splitlines():
        if line.startswith("+++ /dev/null") or line.startswith("--- /dev/null"):
            raise ValueError("File creation/deletion is not allowed")
        if line.startswith("--- a/"): old_paths.append(line[6:])
        if line.startswith("+++ b/"):
            path=line[6:]
            if path not in new_paths: new_paths.append(path)
    if len(old_paths) != 1 or len(new_paths) != 1:
        raise ValueError("Candidate must contain exactly one complete unified-diff file header")
    if old_paths != new_paths:
        raise ValueError("Renames and cross-file diffs are rejected")
    if any(line.startswith(("old mode ","new mode ")) for line in patch.splitlines()):
        raise ValueError("File-mode changes are rejected")
    if "GIT binary patch" in patch or "rename from " in patch or "new file mode " in patch:
        raise ValueError("Binary, rename and file-mode patches are rejected")
    if any(path.startswith("/") or "\\" in path or ".." in Path(path).parts for path in new_paths):
        raise ValueError("Unsafe patch path")
    return new_paths


_CANONICAL_TS_SCRIPT = (
    "import ts from 'typescript-api'; import fs from 'node:fs';"
    "const file = process.argv[1]; const text = fs.readFileSync(file, 'utf8');"
    "const source = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);"
    "const printer = ts.createPrinter({ newLine: ts.NewLineKind.LineFeed, removeComments: false });"
    "let out = printer.printFile(source); if (!out.endsWith('\\n')) out += '\\n';"
    "if (out !== text) { fs.writeFileSync(file, out, 'utf8'); console.log('changed'); }"
    "else { console.log('same'); }"
)


def _canonicalize_typescript_target(worktree, target):
    """Rewrite the single TypeScript target to the repository's canonical printer output.

    The repository's format gate accepts only that output, so a semantically valid candidate must not be
    rejected for whitespace. Only the already prevalidated target inside the disposable worktree is touched.
    """
    if not str(target).endswith(".ts"):
        return {"changed": False, "reason": "not_typescript"}
    file = (Path(worktree)/target).resolve()
    if Path(worktree).resolve() not in file.parents or not file.is_file() or file.is_symlink():
        raise RuntimeError("Canonical formatting target is outside the disposable worktree")
    done = subprocess.run(["node", "--input-type=module", "-e", _CANONICAL_TS_SCRIPT, str(file)],
                          cwd=ROOT, capture_output=True, text=True, timeout=60, check=False)
    if done.returncode != 0:
        raise RuntimeError("Canonical TypeScript formatting failed: " + done.stderr[-500:])
    return {"changed": done.stdout.strip() == "changed"}


_TSC_DIAGNOSTIC=re.compile(r"^(?P<file>[^\s(]+)\((?P<line>\d+),(?P<col>\d+)\): error (?P<code>TS\d+): (?P<msg>.*)$")


def _typecheck_candidate(worktree, target, updated_text):
    """CG-13: type-check ``updated_text`` as ``target`` in the disposable worktree; return target diagnostics.

    The TypeScript compiler only parses and checks; nothing from the candidate is executed on the host. The
    original file is restored afterwards. An environment problem (no compiler, errors only in other files,
    timeout) returns None so the unchanged sandbox validation decides, as before.
    """
    if not str(target).endswith(".ts"):
        return None
    root=Path(worktree).resolve()
    file=(root/target).resolve()
    tsc=ROOT/"node_modules"/"typescript"/"bin"/"tsc"
    if root not in file.parents or not file.is_file() or file.is_symlink() or not tsc.is_file():
        return None
    link=root/"node_modules"
    original=file.read_text(encoding="utf-8")
    created_link=False
    try:
        if not link.exists():
            link.symlink_to(ROOT/"node_modules",target_is_directory=True)
            created_link=True
        file.write_text(updated_text,encoding="utf-8")
        done=subprocess.run(["node",str(tsc),"--noEmit","-p","tsconfig.json"],cwd=root,
                            capture_output=True,text=True,timeout=180,check=False)
    except (OSError,subprocess.SubprocessError):
        return None
    finally:
        file.write_text(original,encoding="utf-8")
        if created_link:
            link.unlink(missing_ok=True)
    if done.returncode==0:
        return []
    diagnostics=[]
    for line in (done.stdout+done.stderr).splitlines():
        match=_TSC_DIAGNOSTIC.match(line.strip())
        if match and match.group("file").replace("\\","/")==target:
            diagnostics.append(f"{target}({match.group('line')},{match.group('col')}): "
                               f"{match.group('code')}: {match.group('msg')[:150]}")
    return diagnostics or None


def _prescreen_count(settings, metric_id):
    """B3: number of candidates to pre-screen in the test lane; 1 (off) unless configured and E4-measurable."""
    from aether.core.candidate_prescreen import MAX_CANDIDATES
    from aether.core.e4_sandbox import METRIC_NAMES
    grounding=settings.get("grounding") if isinstance(settings.get("grounding"),dict) else {}
    count=grounding.get("candidate_prescreen_count",1)
    if isinstance(count,bool) or not isinstance(count,int) or metric_id not in METRIC_NAMES:
        return 1
    return max(1,min(MAX_CANDIDATES,count))


def _archive_head(head,destination):
    destination.mkdir(parents=True)
    archive=subprocess.run(["git","archive",head],cwd=ROOT,capture_output=True,check=True,timeout=60)
    subprocess.run(["tar","-xf","-","-C",str(destination)],input=archive.stdout,capture_output=True,check=True,timeout=60)


def _edit_context(test_mode,metric_id,temp_root,head):
    """EV-04/EV-06: measurement sentence plus, in the test lane, the baseline CPU profile (never raises)."""
    from aether.core.e4_sandbox import measurement_context, profile_baseline, profile_context
    context=measurement_context(metric_id)
    if not test_mode or context is None:
        return context,None
    base=temp_root/"profile-base"
    try:
        _archive_head(head,base)
        profile=profile_baseline(base,temp_root,_run,metric_id=metric_id)
    except Exception as exc:
        profile={"status":"unavailable","reason":"profile_failed:"+type(exc).__name__,"top":[]}
    finally:
        shutil.rmtree(base,ignore_errors=True)
    extra=profile_context(profile)
    return (context+"\n"+extra if extra else context),profile


def _operator_generations(target,source_text,verify,room):
    """EV-09: deterministic operator candidates in the shape of ``generate_candidate_patch`` (never raises)."""
    from aether.core.candidate_generation import build_unified_diff
    from aether.core.mutation_operators import operator_candidates
    from aether.core.patch_ingestion import extract_candidate_patch
    found=[]
    try:
        for item in operator_candidates(target,source_text)[:max(0,room)]:
            updated=item["updated"]
            if verify is not None and verify(updated):
                continue
            patch=extract_candidate_patch(build_unified_diff(target,source_text,updated),target)
            found.append({"patch":patch,"attempts":0,"mode":"operator","repair_categories":[],
                          "updated":updated,"operator":item["operator"]})
    except Exception:
        return []
    return found


def _canonical_text(target,text,temp_root):
    """EV-09: the text the canonical printer would leave in the worktree, or None when it cannot be computed."""
    if not isinstance(text,str) or not str(target).endswith(".ts"):
        return None
    scratch=Path(temp_root)/"canonical"
    try:
        file=scratch/target
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_text(text,encoding="utf-8")
        _canonicalize_typescript_target(scratch,target)
        return file.read_text(encoding="utf-8")
    except Exception:
        return None
    finally:
        shutil.rmtree(scratch,ignore_errors=True)


def _canonicalize_generations(generations,target,temp_root):
    """Measure and style-check candidates in the exact form that will land (the later formatting is idempotent)."""
    for generation in generations:
        canonical=_canonical_text(target,generation.get("updated") if isinstance(generation,dict) else None,temp_root)
        if canonical is not None and canonical!=generation["updated"]:
            generation["updated_unformatted"]=generation["updated"]
            generation["updated"]=canonical
    return generations


def _prescreen_alternatives(first,target,hypothesis,source_text,verify,temp_root,head,count,base_context=None):
    """Generate alternative edits and keep the one the shadow E4 pre-screen measures best (never raises)."""
    from aether.core.candidate_prescreen import alternative_context, prescreen_candidates
    from aether.core.e4_sandbox import measurement_context
    generations=[first]
    base_context=base_context or measurement_context(hypothesis.metric_id)
    generations.extend(_operator_generations(target,source_text,verify,count-1))
    for index in range(len(generations),count):
        try:
            generations.append(generate_candidate_patch(
                target,hypothesis.model_dump(),source_text,generate,verify_fn=verify,
                context=alternative_context(base_context,[item["patch"] for item in generations],index,count)))
        except Exception:
            continue
    if len(generations)<2:
        return first,{"mode":"test_lane","chosen":0,"candidates":[],"reason":"no_alternative_generated"}
    _canonicalize_generations(generations,target,temp_root)
    base=temp_root/"prescreen-base"
    try:
        _archive_head(head,base)
        report=prescreen_candidates(generations,base,target,temp_root,_run,metric_id=hypothesis.metric_id,
                                    min_effect=float(hypothesis.min_effect or 0.0))
    except Exception as exc:
        report={"mode":"test_lane","chosen":0,"candidates":[],"reason":"prescreen_failed:"+type(exc).__name__}
    finally:
        shutil.rmtree(base,ignore_errors=True)
    report["generated"]=len(generations)
    for row in report.get("candidates",[]):
        row["operator"]=generations[row["index"]].get("operator") if row.get("index",-1)<len(generations) else None
    report["chosen_operator"]=generations[report["chosen"]].get("operator")
    return generations[report["chosen"]],report


def _apply_candidate_patch(worktree, patch, target):
    """Apply a validated single-file patch from inside the disposable worktree."""
    root = Path(worktree).resolve()
    if not root.is_dir():
        raise ValueError("Candidate worktree does not exist")
    dirty = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=root, capture_output=True, text=True, timeout=15, check=True,
    ).stdout
    if dirty.strip():
        raise RuntimeError("Candidate worktree must be clean before patch application")
    if _patch_paths(patch, target) != [target]:
        raise ValueError("Candidate patch does not match the single prevalidated target")
    patch_file = root / ".aether-candidate.patch"
    try:
        patch_file.write_text(patch, encoding="utf-8")
        check = subprocess.run(["git", "apply", "--check", patch_file.name],
            cwd=root, capture_output=True, text=True, timeout=30, check=False)
        if check.returncode != 0:
            raise RuntimeError("Patch does not apply cleanly: " + check.stderr[-1000:])
        applied = subprocess.run(["git", "apply", patch_file.name],
            cwd=root, capture_output=True, text=True, timeout=30, check=False)
        if applied.returncode != 0:
            raise RuntimeError("Patch application failed: " + applied.stderr[-1000:])
        changed = subprocess.run(["git", "diff", "--name-only"], cwd=root,
            capture_output=True, text=True, timeout=15, check=True).stdout.splitlines()
        if changed != [target]:
            raise RuntimeError("Candidate changed unexpected paths: " + str(changed))
    except Exception:
        subprocess.run(["git", "restore", "--worktree", "--source=HEAD", "--", target],
            cwd=root, capture_output=True, text=True, timeout=15, check=False)
        raise
    finally:
        patch_file.unlink(missing_ok=True)

def _last_completed_phase(phase_timings):
    """Name of the last phase whose duration was recorded (CG-11), or None."""
    phases=[key[:-len("_seconds")] for key in phase_timings
            if key.endswith("_seconds") and not key.startswith("full_verification_cycle")]
    return phases[-1] if phases else None


def _gate_rejection_summary(gate):
    """Compact, numeric-only view of a T2-03 gate decision for the ledger (EV-01 diagnosis)."""
    trace=gate.get("trace_gate") if isinstance(gate,dict) else None
    trace=trace if isinstance(trace,dict) else {}
    uncertainty=trace.get("uncertainty") if isinstance(trace.get("uncertainty"),dict) else {}
    family=uncertainty.get("family") if isinstance(uncertainty.get("family"),dict) else {}
    leave_one_out=[item for item in trace.get("leave_one_out") or [] if isinstance(item,dict)]
    weakest=max(leave_one_out,key=lambda item:item.get("nominal_delta") or 0.0,default={})
    return {
        "reason":gate.get("reason") if isinstance(gate,dict) else None,
        "gate":trace.get("gate"),
        "psi":uncertainty.get("psi"),
        "confidence":family.get("nominal"),
        "robustness":trace.get("robustness"),
        "evidence_count":trace.get("evidence_count"),
        "most_influential_evidence_id":weakest.get("excluded_evidence_id"),
        "most_influential_nominal_delta":weakest.get("nominal_delta"),
    }


def _phase_details(phase_timings):
    return {"phase_timings":dict(phase_timings),"last_completed_phase":_last_completed_phase(phase_timings)}


def _log(target,hypothesis,status,details):
    with connect() as db:
        db.execute("INSERT INTO evolution_log(target,hypothesis,status,details) VALUES(?,?,?,?)",
                   (target,json.dumps(hypothesis,ensure_ascii=False),status,json.dumps(details,ensure_ascii=False)))


def _record_safety_ledger(prediction_id, candidate_hash, target, diff_digest, verdict):
    ledger_id = "evo_" + uuid.uuid4().hex
    with connect() as db:
        db.execute(
            """INSERT INTO evolution_ledger(
                id,prediction_id,candidate_hash,target_path,diff_digest,level,status,
                verdict_json,created_at
            ) VALUES(?,?,?,?,?,'A0','proposed',?,?)""",
            (ledger_id, prediction_id, candidate_hash, target, diff_digest,
             json.dumps(verdict, ensure_ascii=False, sort_keys=True),
             datetime.now(timezone.utc).isoformat()),
        )
    return ledger_id


# The ledger CHECK constraint predates the isolated test lane. Test-lane outcomes are stored under the
# nearest non-authoritative status and keep their own name in the verdict; the test lane never uses
# "accepted" or "applied", so a test result cannot be mistaken for a production acceptance.
_TEST_LANE_LEDGER_STATUS = {
    "test_candidate_published": "shadow_validated",
    "test_validated": "shadow_validated",
    "test_rolled_back": "rolled_back",
    "test_candidate_unverified": "rejected",
}


def _ledger_status_and_verdict(status, verdict):
    mapped = _TEST_LANE_LEDGER_STATUS.get(status)
    if mapped is None:
        return status, verdict
    return mapped, {"test_lane_status": status, "verdict": verdict}


def _update_safety_ledger(ledger_id, status, verdict, pushed_sha=None, close=False):
    if not ledger_id:
        return
    status, verdict = _ledger_status_and_verdict(status, verdict)
    with connect() as db:
        db.execute(
            """UPDATE evolution_ledger SET status=?,pushed_sha=COALESCE(?,pushed_sha),
               verdict_json=?,closed_at=? WHERE id=?""",
            (status, pushed_sha, json.dumps(verdict, ensure_ascii=False, sort_keys=True),
             datetime.now(timezone.utc).isoformat() if close else None, ledger_id),
        )


# Every step the in-container script runs; a result is complete only if all of them reported.
# capability_check runs the behavioural capability suite (built by node_tests) locally, so a candidate that
# passes unit tests but breaks documented behaviour is refused before any remote check is spent (attempt 59).
SANDBOX_VALIDATION_STEPS = ("build", "format_check", "node_tests", "capability_check", "python_tests")


_SANDBOX_VALIDATION_SCRIPT = """import json
import subprocess
import sys
import time

commands = {
    "build": ["npm", "run", "build"],
    "format_check": ["node", "tests/format-check.mjs"],
    "node_tests": ["npm", "test"],
    "capability_check": [
        "node", "--test", "--test-concurrency=1", "--test-timeout=200000", "dist-tests/capabilities.check.js"
    ],
    "python_tests": ["python", "-m", "pytest", "-q", "tests/aether", "tests/reverse"],
}
results = {}
for name, argv in commands.items():
    started = time.monotonic()
    try:
        completed = subprocess.run(
            argv, capture_output=True, text=True, timeout=240, check=False
        )
        failure_summary = [
            line.strip()[:160]
            for line in completed.stdout.splitlines()
            if line.lstrip().startswith("not ok ")
            or "AssertionError" in line
            or "ERR_" in line
        ][:5]
        drift = [line.split()[1] for line in (completed.stdout + chr(10) + completed.stderr).splitlines()
                 if line.startswith("FORMAT_BASE64 ") and len(line.split()) > 2]
        if drift:
            failure_summary = ["format drift: " + ", ".join(drift)[:140]] + failure_summary[:4]
        results[name] = {
            "ok": completed.returncode == 0,
            "exit_code": completed.returncode,
            "seconds": round(time.monotonic() - started, 3),
            "failure_summary": failure_summary,
            "stdout": completed.stdout[-500:],
            "stderr": completed.stderr[-500:],
        }
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        results[name] = {
            "ok": False,
            "exit_code": None,
            "seconds": round(time.monotonic() - started, 3),
            "error": str(exc)[:500],
        }
# The sandbox keeps only the first 8 KiB of output and the caller keeps its last 2500 characters, so the
# marker line must stay well below that. Detail is shed in a fixed order until it fits (attempt 60).
def compact(include_tails, summary_items):
    out = {}
    for step, item in results.items():
        entry = {key: item[key] for key in ("ok", "exit_code", "seconds") if key in item}
        entry["failure_summary"] = [line[:120] for line in item.get("failure_summary", [])][:summary_items]
        if "error" in item:
            entry["error"] = item["error"][:160]
        if include_tails and not item["ok"]:
            entry["tail"] = (item.get("stdout", "") + item.get("stderr", ""))[-200:]
        out[step] = entry
    return "AETHER_VALIDATION_RESULT=" + json.dumps(out, sort_keys=True)

for include_tails, summary_items in ((True, 3), (False, 3), (False, 1), (False, 0)):
    line = compact(include_tails, summary_items)
    if len(line) <= 2000:
        break
print(line)
sys.exit(0 if all(item["ok"] for item in results.values()) else 1)
"""


def _validate_sandbox_tree(workspace):
    """Build and run both test suites in one disposable container/workspace."""
    result = _run(["python", "-c", _SANDBOX_VALIDATION_SCRIPT], workspace, timeout=300)
    marker = "AETHER_VALIDATION_RESULT="
    payload = next(
        (line[len(marker):] for line in result.get("stdout", "").splitlines()
         if line.startswith(marker)),
        None,
    )
    try:
        steps = json.loads(payload) if payload else {}
    except (TypeError, ValueError):
        steps = {}
    complete = set(steps) == set(SANDBOX_VALIDATION_STEPS)
    return {
        "ok": bool(result.get("ok")) and complete
        and all(item.get("ok") is True for item in steps.values()),
        "seconds": float(result.get("seconds", 0.0)),
        "steps": steps,
        "stdout": str(result.get("stdout", ""))[-1000:],
        "stderr": str(result.get("stderr", ""))[-1000:],
    }


BASELINE_CACHE_MAX_REUSE=2
BASELINE_CACHE_MAX_AGE_SECONDS=24*3600
BASELINE_CACHE_STATE=ROOT/"aether"/"state"/"test_evolution_trial.json"
LAST_BASELINE_CACHE={"updated":False,"entry":None}


def _baseline_cache_key(head):
    """B2/CG-05: digest of everything the baseline sandbox run depends on, except the state files Aether rewrites
    after every attempt (aether/state, aether/memory), plus the validation script itself."""
    listing=subprocess.run(["git","ls-tree","-r",head],cwd=ROOT,capture_output=True,text=True,check=True,timeout=60).stdout
    kept=[line for line in listing.splitlines() if not line.split("\t",1)[-1].startswith(("aether/state/","aether/memory/"))]
    return hashlib.sha256(("\n".join(kept)+"\n"+_SANDBOX_VALIDATION_SCRIPT).encode("utf-8")).hexdigest()


def _baseline_cache_hit(key,entry,now=None):
    """The cached passing baseline when the key matches, it is fresh and it was reused fewer than MAX_REUSE times."""
    if not isinstance(entry,dict) or entry.get("key")!=key or entry.get("ok") is not True or not key:
        return None
    if int(entry.get("reuse_count",0))>=BASELINE_CACHE_MAX_REUSE:
        return None
    try:
        recorded=datetime.fromisoformat(str(entry.get("recorded_at")))
    except ValueError:
        return None
    age=((now or datetime.now(timezone.utc))-recorded).total_seconds()
    return entry if 0<=age<=BASELINE_CACHE_MAX_AGE_SECONDS else None


def _baseline_validation_with_cache(baseline_root,head,test_mode):
    """Validate the baseline in the sandbox, reusing an identical earlier pass in the test lane (never in production).

    Candidate validation is never cached. The cache holds only a pass, is reused at most BASELINE_CACHE_MAX_REUSE
    times and expires after a day, so runner or image drift is re-verified regularly.
    """
    LAST_BASELINE_CACHE.update(updated=False,entry=None)
    if not test_mode:
        return _validate_sandbox_tree(baseline_root)
    try:
        key=_baseline_cache_key(head)
        previous=json.loads(BASELINE_CACHE_STATE.read_text(encoding="utf-8")).get("baseline_validation_cache")
    except (OSError,ValueError,subprocess.SubprocessError):
        key,previous=None,None
    hit=_baseline_cache_hit(key,previous)
    if hit:
        LAST_BASELINE_CACHE.update(updated=True,entry={**hit,"reuse_count":int(hit.get("reuse_count",0))+1})
        return {"ok":True,"seconds":float(hit["seconds"]),"steps":hit.get("steps",{}),"stdout":"","stderr":"","cached":True}
    result=_validate_sandbox_tree(baseline_root)
    entry=None
    if key and result["ok"]:
        entry={"key":key,"ok":True,"seconds":result["seconds"],"reuse_count":0,
               "recorded_at":datetime.now(timezone.utc).isoformat(),
               "steps":{name:{"ok":True,"seconds":item.get("seconds")} for name,item in result["steps"].items()}}
    LAST_BASELINE_CACHE.update(updated=True,entry=entry)
    return result


def _only_mutable_state_is_dirty():
    status=subprocess.run(["git","status","--porcelain","--untracked-files=all"],cwd=ROOT,
                          capture_output=True,text=True,check=True).stdout.splitlines()
    dirty=[]
    for line in status:
        path=line[3:].split(" -> ")[-1]
        if (
            path.startswith("aether/state/")
            or path.startswith("aether/memory/")
            or "__pycache__" in Path(path).parts
            or path.endswith(".pyc")
        ):
            continue
        dirty.append(path)
    return dirty


def _verify_preregistration_base(prediction_commit_sha, head_sha, repo_root=None):
    """Accept the registered current base; candidate commits are checked strictly later."""
    root = Path(repo_root or ROOT)
    valid = lambda value: (
        isinstance(value, str) and len(value) == 40
        and all(char in "0123456789abcdef" for char in value)
    )
    if not valid(prediction_commit_sha) or not valid(head_sha):
        return {"status": "rejected", "is_ancestor": False, "reason": "invalid_commit_sha"}
    if prediction_commit_sha == head_sha:
        exists = subprocess.run(
            ["git", "cat-file", "-e", prediction_commit_sha + "^{commit}"],
            cwd=root, capture_output=True, text=True, timeout=10, check=False,
        )
        if exists.returncode == 0:
            return {"status": "verified", "is_ancestor": True, "reason": "prediction_is_current_base"}
        return {"status": "undetermined", "is_ancestor": False, "reason": "base_commit_not_found"}
    from aether.core.trace_preregistration import verify_prediction_ancestor
    return verify_prediction_ancestor(prediction_commit_sha, head_sha, root)


def run_evolution(hypothesis,critic_result,test_mode=False):
    settings=load_settings()
    security=settings["security"]
    if test_mode:
        if security.get("evolution_enabled") is True or security.get("test_evolution_enabled") is not True:
            return {"status":"test_evolution_disabled","note":"The isolated test lane must be explicitly enabled while global evolution remains disabled."}
    elif not security.get("evolution_enabled",False):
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

    trace_binding = critic_result.get("trace_preregistration")
    if not isinstance(trace_binding, dict):
        return {"status":"rejected_t2_03","reason":"preregistration_binding_required"}
    prediction_id = trace_binding.get("prediction_id")
    evidence_ids = trace_binding.get("evidence_ids")
    if not isinstance(prediction_id, str) or not isinstance(evidence_ids, list) or not evidence_ids:
        return {"status":"rejected_t2_03","reason":"preregistration_binding_invalid"}
    head=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    try:
        from aether.core.evidence import evidence_for_edge
        from aether.core.trace_preregistration import (
            candidate_intent_hash, load_prediction_record,
            verify_prediction_chain,
        )
        chain = verify_prediction_chain()
        if chain.get("verified") is not True:
            return {"status":"rejected_t2_03","reason":"prediction_chain_not_verified","chain":chain}
        if (
            len(evidence_ids) > 128
            or any(not isinstance(item, str) or not item for item in evidence_ids)
            or len(set(evidence_ids)) != len(evidence_ids)
        ):
            return {"status":"rejected_t2_03","reason":"preregistration_evidence_ids_invalid"}
        registered_evidence = evidence_for_edge(sorted(evidence_ids))
        if len(registered_evidence) != len(evidence_ids):
            return {"status":"rejected_t2_03","reason":"preregistration_evidence_not_found"}
        prediction = load_prediction_record(prediction_id)
        if not isinstance(prediction, dict):
            return {"status":"rejected_t2_03","reason":"prediction_not_found"}
        if prediction.get("target_path") != target:
            return {"status":"rejected_t2_03","reason":"prediction_target_mismatch"}
        if prediction.get("candidate_hash") != candidate_intent_hash(hypothesis):
            return {"status":"rejected_t2_03","reason":"prediction_intent_hash_mismatch"}
        from aether.core.metrics import load_metric_registry
        metric_ids = prediction.get("metric_ids")
        correctness_ids = prediction.get("correctness_metric_ids")
        if not isinstance(metric_ids, list) or not metric_ids:
            return {"status":"rejected_t2_03","reason":"prediction_metrics_invalid"}
        if not isinstance(correctness_ids, list):
            return {"status":"rejected_t2_03","reason":"prediction_correctness_metrics_invalid"}
        registry = load_metric_registry()
        selected = [registry.get(metric_id) for metric_id in metric_ids]
        correctness = [registry.get(metric_id) for metric_id in correctness_ids]
        if any(item is None for item in selected):
            return {"status":"rejected_t2_03","reason":"preregistered_metric_unavailable"}
        if any(item is None or item.get("kind") != "correctness" for item in correctness):
            return {"status":"rejected_t2_03","reason":"preregistered_correctness_metric_unavailable"}
        if any(item.get("direction") != prediction.get("direction") for item in selected):
            return {"status":"rejected_t2_03","reason":"preregistered_metric_direction_changed"}
        ancestry = _verify_preregistration_base(prediction.get("commit_sha"), head, ROOT)
        if ancestry.get("is_ancestor") is not True:
            return {"status":"rejected_t2_03","reason":"preregistration_not_current_head_ancestor","ancestry":ancestry}
    except Exception:
        return {"status":"rejected_t2_03","reason":"preregistration_binding_invalid"}

    source_text=source.read_text(encoding="utf-8")
    temp_root=None
    worktree=None
    worktree_added=False
    published_commit=""
    remote_checks=None
    ledger_id=None
    preview_tree_sha=""
    preview_commit_sha=""
    test_branch=None
    test_publication=None
    cycle_started=time.monotonic()
    phase_timings={}
    rejection_context={}
    try:
        temp_root=Path(tempfile.mkdtemp(prefix="aether-evolution-"))
        worktree=temp_root/"candidate"
        add=subprocess.run(["git","worktree","add","--detach",str(worktree),head],cwd=ROOT,
                           capture_output=True,text=True,timeout=60,check=False)
        if add.returncode!=0: raise RuntimeError("Cannot create isolated worktree: "+add.stderr[-1000:])
        worktree_added=True
        phase_started=time.monotonic()
        # CG-13: a candidate that does not type-check gets a bounded repair before any sandbox run.
        verify=lambda text: _typecheck_candidate(worktree,target,text)  # noqa: E731
        profile_started=time.monotonic()
        edit_context,baseline_profile=_edit_context(test_mode,hypothesis.metric_id,temp_root,head)
        phase_timings["baseline_profile_seconds"]=round(time.monotonic()-profile_started,3)
        rejection_context["baseline_profile"]=baseline_profile
        phase_started=time.monotonic()
        try:
            generation=generate_candidate_patch(target,hypothesis.model_dump(),source_text,generate,verify_fn=verify,
                                                context=edit_context)
        except CandidateGenerationError as exc:
            if getattr(exc,"diagnostics",None):
                rejection_context["type_check"]={"diagnostics":exc.diagnostics,"categories":exc.categories}
            raise
        phase_timings["candidate_generation_seconds"]=round(time.monotonic()-phase_started,3)
        phase_timings["candidate_generation_attempts"]=generation["attempts"]
        phase_timings["candidate_type_check_repairs"]=generation["repair_categories"].count("type_check_failed")
        prescreen=None
        if test_mode and _prescreen_count(settings,hypothesis.metric_id)>1:
            phase_started=time.monotonic()
            generation,prescreen=_prescreen_alternatives(
                generation,target,hypothesis,source_text,verify,temp_root,head,_prescreen_count(settings,hypothesis.metric_id),
                base_context=edit_context)
            phase_timings["candidate_prescreen_seconds"]=round(time.monotonic()-phase_started,3)
            rejection_context["candidate_prescreen"]=prescreen
        patch=generation["patch"]
        paths=_patch_paths(patch, target)
        decision=validate_changed_paths(paths,settings)
        if not decision["approved"]:
            raise RuntimeError("Generated patch path rejected by policy: "+json.dumps(decision["rejected"],sort_keys=True))
        if paths!=[target]:
            raise RuntimeError("Generated patch changes "+json.dumps(paths)+" instead of the prevalidated target "+json.dumps(target))
        if len(paths)>int(security.get("max_changed_files",1)):
            raise RuntimeError("Generated patch exceeds max_changed_files")
        # Cheap, deterministic applicability checks run before the expensive baseline sandbox run,
        # so a patch that cannot apply no longer costs a full build and both test suites.
        phase_started=time.monotonic()
        _apply_candidate_patch(worktree, patch, target)
        changed=subprocess.run(["git","diff","--name-only"],cwd=worktree,capture_output=True,text=True,check=True).stdout.splitlines()
        if changed!=[target]: raise RuntimeError("Candidate changed unexpected paths: "+str(changed))
        phase_timings["candidate_application_seconds"]=round(time.monotonic()-phase_started,3)
        phase_started=time.monotonic()
        formatting=_canonicalize_typescript_target(worktree,target)
        phase_timings["candidate_formatting_seconds"]=round(time.monotonic()-phase_started,3)
        phase_timings["candidate_formatting_changed"]=formatting["changed"]
        changed=subprocess.run(["git","diff","--name-only"],cwd=worktree,capture_output=True,text=True,check=True).stdout.splitlines()
        if changed!=[target]: raise RuntimeError("Candidate has no effective change after canonical formatting: "+str(changed))
        baseline_root=temp_root/"baseline"
        baseline_root.mkdir()
        archive=subprocess.run(["git","archive",head],cwd=ROOT,capture_output=True,check=True)
        subprocess.run(["tar","-xf","-","-C",str(baseline_root)],input=archive.stdout,
                       capture_output=True,check=True,timeout=60)
        if (baseline_root/".git").exists():
            raise RuntimeError("Baseline snapshot unexpectedly contains Git metadata")
        phase_started=time.monotonic()
        baseline_validation=_baseline_validation_with_cache(baseline_root,head,test_mode)
        phase_timings["baseline_validation_seconds"]=round(time.monotonic()-phase_started,3)
        phase_timings["baseline_cache_hit"]=1 if baseline_validation.get("cached") else 0
        if not baseline_validation["ok"]:
            failures = {
                name: result for name, result in baseline_validation["steps"].items()
                if not result.get("ok")
            }
            raise RuntimeError(
                "Sandbox baseline validation failed; refusing candidate: "
                + json.dumps(failures or baseline_validation, sort_keys=True)
            )

        phase_started=time.monotonic()
        stage=subprocess.run(["git","add","--",*changed],cwd=worktree,capture_output=True,text=True,timeout=30,check=False)
        if stage.returncode!=0: raise RuntimeError("Cannot stage isolated candidate for exact-SHA review: "+stage.stderr[-1000:])
        tree_result=subprocess.run(["git","write-tree"],cwd=worktree,capture_output=True,text=True,timeout=30,check=False)
        if tree_result.returncode!=0: raise RuntimeError("Cannot resolve isolated candidate tree: "+tree_result.stderr[-1000:])
        preview_tree_sha=tree_result.stdout.strip()
        commit_message="evo(reverse): "+hypothesis.intervention[:120]
        preview=subprocess.run(
            ["git","-c","user.name=github-actions[bot]",
             "-c","user.email=41898282+github-actions[bot]@users.noreply.github.com",
             "commit-tree",preview_tree_sha,"-p",head,"-m",commit_message],
            cwd=worktree,capture_output=True,text=True,timeout=30,check=False,
        )
        if preview.returncode!=0: raise RuntimeError("Cannot create exact candidate preview SHA: "+preview.stderr[-1000:])
        preview_commit_sha=preview.stdout.strip()
        phase_timings["candidate_preparation_seconds"]=round(time.monotonic()-phase_started,3)
        canonical_diff=subprocess.run(
            ["git","diff","--binary",head,preview_commit_sha,"--",target],
            cwd=worktree,capture_output=True,text=True,timeout=30,check=False,
        )
        if canonical_diff.returncode!=0:
            raise RuntimeError("Cannot calculate exact candidate diff digest: "+canonical_diff.stderr[-800:])
        diff_digest="sha256:"+hashlib.sha256(canonical_diff.stdout.encode("utf-8")).hexdigest()
        ledger_id=_record_safety_ledger(
            prediction_id, prediction["candidate_hash"], target, diff_digest,
            {"prediction_id":prediction_id,"candidate_intent_hash":prediction["candidate_hash"],
             "candidate_diff_digest":diff_digest,"candidate_base_sha":head,
             "candidate_sha":preview_commit_sha,"candidate_tree_sha":preview_tree_sha},
        )
        from aether.core.trace_critic import evaluate_preregistered_candidate_gate
        from aether.core.independent_critic import evaluate_independent_candidate_gate
        phase_started=time.monotonic()
        t2_gate=evaluate_preregistered_candidate_gate(
            prediction_id,preview_commit_sha,evidence_ids,repo_root=worktree
        )
        phase_timings["t2_03_gate_seconds"]=round(time.monotonic()-phase_started,3)
        if t2_gate.get("candidate_gate_passed") is not True:
            rejection_context["t2_03_gate"]=_gate_rejection_summary(t2_gate)
            raise RuntimeError("T2-03 candidate gate rejected: "+str(t2_gate.get("reason")))
        phase_started=time.monotonic()
        independent_gate=evaluate_independent_candidate_gate(
            hypothesis,preview_commit_sha,prediction_id,evidence_ids,settings,diff_digest=diff_digest,repo_root=worktree
        )
        phase_timings["independent_critic_seconds"]=round(time.monotonic()-phase_started,3)
        if independent_gate.get("validation_eligible") is not True:
            raise RuntimeError("Independent Critic rejected candidate: "+str(independent_gate.get("reason")))
        _update_safety_ledger(
            ledger_id,"shadow_validated",
            {"t2_03":t2_gate,"independent_critic":independent_gate,
             "candidate_sha":preview_commit_sha,"candidate_tree_sha":preview_tree_sha},
        )

        phase_started=time.monotonic()
        candidate_validation=_validate_sandbox_tree(worktree)
        phase_timings["candidate_validation_seconds"]=round(time.monotonic()-phase_started,3)
        if not candidate_validation["ok"]:
            failures = {
                name: result for name, result in candidate_validation["steps"].items()
                if not result.get("ok")
            }
            raise RuntimeError(
                "Candidate validation failed; isolated worktree will be discarded: "
                + json.dumps(failures or candidate_validation, sort_keys=True)
            )
        baseline_seconds=baseline_validation["seconds"]
        candidate_seconds=candidate_validation["seconds"]
        if candidate_seconds>max(30.0,baseline_seconds*2.0):
            raise RuntimeError("Candidate validation runtime regressed by more than 2x")
        e4_shadow=None
        if test_mode:
            # B1 (4.24): measure baseline versus candidate with the E4 producer, shadow only; never changes
            # the outcome of this attempt and is not read by any gate.
            phase_started=time.monotonic()
            try:
                from aether.core.e4_sandbox import measure_candidate_e4
                e4_shadow=measure_candidate_e4(baseline_root,worktree,temp_root,_run,
                                               metric_id=hypothesis.metric_id,
                                               min_effect=float(hypothesis.min_effect or 0.0))
            except Exception as exc:
                e4_shadow={"mode":"shadow","status":"unavailable","reason":type(exc).__name__}
            phase_timings["e4_shadow_seconds"]=round(time.monotonic()-phase_started,3)
        if test_mode:
            test_branch="aether-test-evolution/"+uuid.uuid4().hex
            test_publication=publish_test_candidate(worktree,preview_commit_sha,head,test_branch)
            commit_sha=preview_commit_sha
        else:
            # Publication to main needs post-execution E4 evidence (T2-03-D1). No producer exists yet
            # (NEXT.md CG-09), so this fails closed; the isolated test lane above is not affected.
            publication_gate=evaluate_publication_gate(None,None)
            if publication_gate.get("publication_gate_passed") is not True:
                raise RuntimeError("Publication gate rejected candidate: "+str(publication_gate.get("reason")))
            try:
                commit_sha=commit_evolution(
                    worktree,changed,commit_message,head,settings,
                    expected_tree_sha=preview_tree_sha,prepared_commit_sha=preview_commit_sha,
                )
            except EvolutionPublishedError as exc:
                published_commit=exc.commit_sha
                raise
        published_commit=commit_sha
        _update_safety_ledger(
            ledger_id,"test_candidate_published" if test_mode else "applied",
            {"candidate_sha":commit_sha,"t2_03":"passed","independent_critic":"passed",
             "test_branch":test_branch},pushed_sha=commit_sha,
        )
        remote_started=time.monotonic()
        remote_checks=dispatch_required_checks(commit_sha,settings,ref=test_branch or "main")
        phase_timings["remote_required_checks_seconds"]=round(time.monotonic()-remote_started,3)
        phase_timings["full_verification_cycle_seconds"]=round(time.monotonic()-cycle_started,3)
        phase_timings["full_verification_cycle_wall_minutes"]=round(phase_timings["full_verification_cycle_seconds"]/60,4)
        details={"commit":commit_sha,"target":target,"baseline_seconds":baseline_seconds,
                 "candidate_seconds":candidate_seconds,"gates":"T2-03 + independent Critic + sandbox baseline/candidate build/npm/pytest",
                 "safety_ledger_id":ledger_id,"t2_03_gate":t2_gate,
                 "independent_critic":independent_gate,"verification_cycle":phase_timings,
                 "last_completed_phase":_last_completed_phase(phase_timings),
                 "remote_checks":remote_checks,"test_evolution":test_mode,
                 "test_branch":test_branch,"test_publication":test_publication,"e4_shadow":e4_shadow,
                 "candidate_prescreen":prescreen,"baseline_profile":baseline_profile,
                 "global_evolution_enabled":bool(security.get("evolution_enabled",False))}
        if test_mode:
            cleanup=delete_test_candidate_branch(worktree,test_branch)
            details["test_branch_cleanup"]=cleanup
            if remote_checks.get("ok") is True and cleanup.get("verified") is True:
                _update_safety_ledger(ledger_id,"test_validated",details,pushed_sha=commit_sha,close=True)
                _log(target,hypothesis.model_dump(),"test_validated",details)
                return {"status":"test_validated","commit":commit_sha,"details":details}
            rollback=remote_checks.get("rollback",{})
            if cleanup.get("verified") is True and (rollback.get("verified") is True or remote_checks.get("ok") is False):
                _update_safety_ledger(ledger_id,"test_rolled_back",details,pushed_sha=commit_sha,close=True)
                _log(target,hypothesis.model_dump(),"test_rolled_back",details)
                return {"status":"test_rolled_back","commit":commit_sha,"details":details}
            _update_safety_ledger(ledger_id,"test_candidate_unverified",details,pushed_sha=commit_sha,close=True)
            _log(target,hypothesis.model_dump(),"test_candidate_unverified",details)
            return {"status":"test_candidate_unverified","commit":commit_sha,"details":details}
        if remote_checks.get("ok") is True:
            _update_safety_ledger(ledger_id,"applied",details,pushed_sha=commit_sha,close=True)
            _log(target,hypothesis.model_dump(),"applied_verified",details)
            return {"status":"applied_verified","commit":commit_sha,"details":details}
        rollback=remote_checks.get("rollback",{})
        if rollback.get("verified") is True:
            _update_safety_ledger(ledger_id,"rolled_back",details,pushed_sha=commit_sha,close=True)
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
        if published_commit and test_mode:
            if remote_checks is None:
                try:
                    remote_checks=dispatch_required_checks(published_commit,settings,ref=test_branch or "main")
                except Exception as remote_exc:
                    remote_checks={"ok":False,"reason":"Test-lane remote checks raised: "+str(remote_exc)[:1000]}
            cleanup=delete_test_candidate_branch(worktree,test_branch) if worktree is not None and test_branch else {"verified":True,"reason":"candidate_ref_not_created"}
            details={"reason":str(exc)[:1500],"commit":published_commit,"remote_checks":remote_checks,
                     "test_branch":test_branch,"test_branch_cleanup":cleanup,
                     "global_evolution_enabled":False,
                     "publication_state":"isolated test ref only; main was not modified",**_phase_details(phase_timings)}
            if cleanup.get("verified") is True:
                _update_safety_ledger(ledger_id,"test_rolled_back",details,pushed_sha=published_commit,close=True)
                _log(target,hypothesis.model_dump(),"test_rolled_back",details)
                return {"status":"test_rolled_back","commit":published_commit,"details":details}
            _update_safety_ledger(ledger_id,"test_candidate_unverified",details,pushed_sha=published_commit,close=True)
            _log(target,hypothesis.model_dump(),"test_candidate_unverified",details)
            return {"status":"test_candidate_unverified","commit":published_commit,"details":details}
        if published_commit:
            if remote_checks is None:
                try:
                    remote_checks=dispatch_required_checks(published_commit,settings)
                except Exception as remote_exc:
                    remote_checks={"ok":False,"reason":"Remote check dispatch raised: "+str(remote_exc)[:1000]}
            details={"reason":str(exc)[:1500],"commit":published_commit,"remote_checks":remote_checks,
                     "publication_state":"commit may be present on origin; reconcile checks and rollback before claiming recovery",
                     **_phase_details(phase_timings)}
            rollback=remote_checks.get("rollback",{})
            try:
                if rollback.get("verified") is True:
                    _update_safety_ledger(ledger_id,"rolled_back",details,pushed_sha=published_commit,close=True)
                    details["rollback_commit"]=rollback.get("rollback_commit")
                    _log(target,hypothesis.model_dump(),"rolled_back",details)
                    reflect("Evolution candidate remote rollback verified: "+published_commit,"rolled_back")
                    return {"status":"rolled_back","commit":published_commit,"details":details}
                if remote_checks.get("ok") is True:
                    _update_safety_ledger(ledger_id,"applied",details,pushed_sha=published_commit,close=True)
                    _log(target,hypothesis.model_dump(),"applied_unlogged",details)
                    return {"status":"applied_unlogged","commit":published_commit,"details":details}
                details["publication_state"]="published or ambiguous; remote rollback was not verified"
                _update_safety_ledger(ledger_id,"applied",details,pushed_sha=published_commit,close=True)
                _log(target,hypothesis.model_dump(),"applied_unverified",details)
                reflect("Evolution commit may be published but remote validation/rollback is unverified: "+published_commit,
                        "applied_unverified")
                return {"status":"applied_unverified","commit":published_commit,"details":details}
            except Exception as bookkeeping_exc:
                details["bookkeeping_error"]=str(bookkeeping_exc)[:1000]
                return {"status":"applied_unlogged","commit":published_commit,"details":details}
        details={"reason":str(exc)[:1500],"rollback":"isolated worktree discarded; main was not modified",
                 **_phase_details(phase_timings),**rejection_context}
        try:
            _update_safety_ledger(ledger_id,"rejected",details,close=True)
        except Exception:
            pass
        try:
            _log(target,hypothesis.model_dump(),"rolled_back",details)
            reflect("Evolution candidate rolled back: "+str(exc)[:500],"rolled_back")
        except Exception:
            pass
        return {"status":"rolled_back","details":details}
    finally:
        if test_mode and test_branch and worktree is not None:
            delete_test_candidate_branch(worktree,test_branch)
        if worktree_added and worktree is not None:
            if head: rollback_evolution(worktree,head)
            subprocess.run(["git","worktree","remove","--force",str(worktree)],cwd=ROOT,
                           capture_output=True,text=True,timeout=60,check=False)
        if temp_root is not None: shutil.rmtree(temp_root,ignore_errors=True)
