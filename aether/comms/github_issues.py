import os
import subprocess

COMMANDS={"/status","/sleep","/experiment","/graph","/ledger","/measure","/coverage","/why"}


def authorized(sender_login,repository_owner,actor=None):
    return bool(sender_login and repository_owner and sender_login.casefold()==repository_owner.casefold()
                and (not actor or actor.casefold()!="github-actions[bot]"))


def parse_command(body):
    text=(body or "").strip()
    parts=text.split(maxsplit=1)
    command=parts[0] if parts else ""
    return (command,parts[1] if len(parts)>1 else "") if command in COMMANDS else ("/message",text)


def _gh(args):
    try:
        proc=subprocess.run(["gh",*args],capture_output=True,text=True,timeout=25,check=False,env=os.environ.copy())
        return {"ok":proc.returncode==0,"stdout":proc.stdout[-16000:],"stderr":proc.stderr[-2000:]}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {"ok":False,"error":str(exc)}


def fetch_issue(number,sender_login,repository_owner,actor=None):
    if not authorized(sender_login,repository_owner,actor):
        return {"ok":False,"reason":"sender must be repository owner and not Actions bot"}
    result=_gh(["issue","view",str(int(number)),"--json","title,body,comments"])
    if not result["ok"]: return result
    import json
    try: result["issue"]=json.loads(result.pop("stdout"))
    except json.JSONDecodeError: return {"ok":False,"reason":"GitHub CLI returned invalid issue JSON"}
    return result


def publish_comment(number,body,sender_login,repository_owner,actor=None):
    if not authorized(sender_login,repository_owner,actor):
        return {"ok":False,"reason":"sender must be repository owner and not Actions bot"}
    return _gh(["issue","comment",str(int(number)),"--body",body])
