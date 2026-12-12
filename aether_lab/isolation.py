"""Run model-generated candidates in a separate, resource-limited process and verify the result independently.

The parent never executes candidate code. The child gets a stripped environment (no credentials), a scratch working
directory, limits on memory, CPU time, open files, file size and process count, and a wall-clock timeout. The parent
caps what it reads back, then recomputes the expected outputs itself with a reference that does not come from the child
and applies the acceptance rule to the raw measurements, so a lying child cannot make a candidate pass.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

MAX_SOURCE_BYTES = 8192
MAX_SOURCE_LINES = 200
MAX_OUTPUT_BYTES = 4 * 1024 * 1024
HIDDEN_FIXTURE_COUNT = 24


class IsolationError(ValueError):
    """The candidate or the child violated an isolation rule."""


@dataclass(frozen=True)
class Limits:
    wall_seconds: float = 120.0
    cpu_seconds: int = 100
    memory_bytes: int = 768 * 1024 * 1024
    open_files: int = 32
    file_size_bytes: int = 0
    processes: int = 64


def check_source_size(source: str) -> None:
    """Reject oversized candidates before any parsing."""
    if "\x00" in source:
        raise IsolationError("candidate contains a NUL byte")
    if len(source.encode("utf-8", "replace")) > MAX_SOURCE_BYTES:
        raise IsolationError(f"candidate is larger than {MAX_SOURCE_BYTES} bytes")
    if source.count("\n") + 1 > MAX_SOURCE_LINES:
        raise IsolationError(f"candidate has more than {MAX_SOURCE_LINES} lines")


def hidden_fixtures(seed: int = 20260101) -> list[list[int]]:
    """Inputs the candidate never sees as text: seeded random lists with duplicates, negatives and extremes."""
    rng = random.Random(seed)
    fixtures: list[list[int]] = [[], [0], [7, 7, 7], [2**31, -(2**31), 0, 2**31]]
    for _ in range(HIDDEN_FIXTURE_COUNT):
        size = rng.choice([1, 2, 5, 20, 100, 400])
        span = rng.choice([3, 20, 1000, 10**9])
        fixtures.append([rng.randint(-span, span) for _ in range(size)])
    return fixtures


def reference(values: list[int]) -> list[int]:
    """Independent specification of the task: sorted unique integers."""
    return sorted(set(values))


def _limit_function(limits: Limits) -> Callable[[], None]:
    def apply() -> None:
        import resource

        os.setsid()
        resource.setrlimit(resource.RLIMIT_AS, (limits.memory_bytes, limits.memory_bytes))
        resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_seconds, limits.cpu_seconds + 5))
        resource.setrlimit(resource.RLIMIT_NOFILE, (limits.open_files, limits.open_files))
        resource.setrlimit(resource.RLIMIT_FSIZE, (limits.file_size_bytes, limits.file_size_bytes))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (limits.processes, limits.processes))
        except (ValueError, OSError):
            pass

    return apply


def child_environment() -> dict[str, str]:
    """Only what a Python child needs; nothing that looks like a credential."""
    env = {"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8"}
    repo = str(Path(__file__).resolve().parents[1])
    env["PYTHONPATH"] = repo
    if os.environ.get("LD_LIBRARY_PATH"):  # hosted-toolcache Python on GitHub runners needs it; it is not a credential
        env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
    return env


def run_child(payload: dict, *, limits: Limits = Limits(), command: list[str] | None = None) -> dict:
    """Start the child, feed it ``payload`` as JSON, return its JSON answer or a structured failure."""
    command = command or [sys.executable, "-m", "aether_lab.sandbox_child"]
    data = json.dumps(payload).encode()
    with tempfile.TemporaryDirectory(prefix="lab-candidate-") as scratch:
        try:
            completed = subprocess.run(  # noqa: S603 - fixed argv, no shell, stripped environment
                command, input=data, capture_output=True, timeout=limits.wall_seconds, env=child_environment(),
                cwd=scratch, preexec_fn=_limit_function(limits), check=False)  # noqa: PLW1509
        except subprocess.TimeoutExpired:
            return {"status": "failed", "reason": "wall_timeout", "limits": asdict(limits)}
    if len(completed.stdout) > MAX_OUTPUT_BYTES:
        return {"status": "failed", "reason": "output_too_large", "limits": asdict(limits)}
    if completed.returncode != 0:
        reason = "killed_by_limit" if completed.returncode < 0 else "child_error"
        return {"status": "failed", "reason": reason, "returncode": completed.returncode,
                "stderr_tail": completed.stderr.decode("utf-8", "replace")[-500:], "limits": asdict(limits)}
    try:
        answer = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"status": "failed", "reason": "bad_child_output", "limits": asdict(limits)}
    if not isinstance(answer, dict):
        return {"status": "failed", "reason": "bad_child_output", "limits": asdict(limits)}
    return answer


def verify_outputs(inputs: dict[str, list[int]], outputs: object, expected: Callable[[list[int]], object] = reference,
                   kind: str = "list") -> list[dict]:
    """Compare the child's outputs with the independent reference; return mismatches (empty means verified)."""
    mismatches: list[dict] = []
    if not isinstance(outputs, dict) or set(outputs) != set(inputs):
        return [{"input": "*", "problem": "output set does not match the inputs"}]
    for name, values in inputs.items():
        actual = outputs[name]
        if kind == "int":
            well_typed = type(actual) is int
        else:
            well_typed = isinstance(actual, list) and all(type(item) is int for item in actual)
        if not well_typed or actual != expected(list(values)):
            mismatches.append({"input": name, "size": len(values), "problem": "differs from the independent reference"})
    return mismatches
