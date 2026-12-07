import json
import os
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SAFE_COMMANDS={"doctor","analyzers","--help"}


def run_reverse(command="doctor",args=None,timeout=45):
    if command not in SAFE_COMMANDS:
        return {"status":"rejected","errors":["Command is not allowlisted"]}
    argv=[os.getenv("REVERSE_NODE","node"),str(ROOT/"dist/cli-main.js"),command]+(args or [])
    try:
        proc=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=max(1,min(int(timeout),120)),check=False)
        try: result=json.loads(proc.stdout)
        except json.JSONDecodeError: result={"stdout":proc.stdout[-4000:]}
        return {"status":"completed" if proc.returncode==0 else "failed","exit_code":proc.returncode,
                "result":result,"stderr":proc.stderr[-2000:]}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {"status":"unavailable","errors":[str(exc)]}
