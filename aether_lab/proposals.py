"""LAB-P3: architecture proposals from the lab, checked independently before a pull request is opened.

A proposal is one JSON file (``aether-lab-proposal@1``) with complete new file contents. This module never trusts it:

* static rules: bounded size, an allowlist of paths and operations, no secrets, no dangerous imports;
* the only change allowed to an existing file is adding research targets to ``aether_lab/targets.py`` (checked on the
  syntax tree: every existing entry and the rest of the module must be unchanged, new policies may not widen what a
  candidate can call);
* dynamic check in a throw-away copy of the repository with a stripped environment: registry self-check, the new
  baselines against their own reference, and the whole laboratory test suite.

Nothing is merged here. ``lab-proposal.yml`` pushes a branch and opens a pull request; accepting it into the protected
branch stays with the owner. Gates, limits, workflows, the control logic, isolation, benchmark and ledger code cannot be
proposed for change through this path.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCHEMA = "aether-lab-proposal@1"
ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,40}$")
RUN_ID = re.compile(r"^[0-9]{1,20}$")
MAX_FILES = 5
MAX_FILE_BYTES = 32_000  # targets.py reached 16 000 bytes on 2026-12-15 and blocked every proposal
MAX_TOTAL_BYTES = 64_000
MAX_NEW_TARGETS = 2
ADD_PATHS = (
    re.compile(r"^aether_lab/baselines/[a-z][a-z0-9_]{0,40}\.py$"),
    re.compile(r"^tests/aether_lab/test_[a-z][a-z0-9_]{0,40}\.py$"),
    re.compile(r"^docs/proposals/[a-z0-9][a-z0-9-]{2,40}\.md$"),
)
MODIFY_PATHS = {"aether_lab/targets.py"}
BANNED_IMPORTS = {"socket", "subprocess", "urllib", "http", "requests", "ctypes", "multiprocessing", "shutil", "ssl", "asyncio"}
BANNED_CALLS = {"eval", "exec", "__import__", "compile"}
SAFE_CALLS = {"sorted", "set", "list", "len", "int"}
SAFE_METHOD_ATTRS = {"append", "sort", "add"}
_SECRET = re.compile(r"AIza[0-9A-Za-z_\-]{20,}|gh[pousr]_[0-9A-Za-z]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY")
NESTED = "AETHER_LAB_PROPOSAL_NESTED"
IGNORE = shutil.ignore_patterns(".git", "node_modules", "archive", "__pycache__", "*.pyc", ".pytest_cache")


# Every proposal states before verification what would prove it wrong (specification "Evolutionary Autonomous Improvement",
# section 3.2, adopted 2026-12-12): the control it is compared with, the metric, the refutation and the stop condition.
HYPOTHESIS_KEYS = ("claim", "control", "metric", "falsified_if", "stop_if")


class ProposalError(ValueError):
    """The proposal is not acceptable; the message names the rule."""


def _problems_static(proposal: object) -> list[str]:
    problems: list[str] = []
    if not isinstance(proposal, dict):
        return ["proposal is not an object"]
    if proposal.get("schema") != SCHEMA:
        problems.append("wrong schema")
    if not ID.match(str(proposal.get("id", ""))):
        problems.append("id must match [a-z0-9-], 3-41 characters")
    for key, limit in (("title", 100), ("rationale", 1000)):
        value = proposal.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            problems.append(f"{key} must be a non-empty string up to {limit} characters")
    hypothesis = proposal.get("hypothesis")
    if not isinstance(hypothesis, dict) or set(hypothesis) != set(HYPOTHESIS_KEYS) or not all(
            isinstance(hypothesis[key], str) and 0 < len(hypothesis[key].strip()) <= 240 for key in HYPOTHESIS_KEYS):
        problems.append("hypothesis must state " + ", ".join(HYPOTHESIS_KEYS) + " (non-empty, up to 240 characters each)")
    evidence = proposal.get("evidence")
    if not isinstance(evidence, list) or not evidence or len(evidence) > 10 or not all(RUN_ID.match(str(item)) for item in evidence):
        problems.append("evidence must list 1-10 ledger run ids (digits)")
    changes = proposal.get("changes")
    if not isinstance(changes, list) or not changes or len(changes) > MAX_FILES:
        return problems + [f"changes must list 1-{MAX_FILES} files"]
    seen: set[str] = set()
    total = 0
    for change in changes:
        if not isinstance(change, dict) or set(change) != {"path", "op", "content"}:
            problems.append("each change needs exactly path, op and content")
            continue
        path, op, content = change["path"], change["op"], change["content"]
        if not isinstance(path, str) or not isinstance(content, str) or op not in {"add", "modify"}:
            problems.append("bad change types")
            continue
        if path in seen:
            problems.append(f"{path}: listed twice")
        seen.add(path)
        if "\x00" in content or len(content.encode("utf-8", "replace")) > MAX_FILE_BYTES:
            problems.append(f"{path}: binary or larger than {MAX_FILE_BYTES} bytes")
        total += len(content.encode("utf-8", "replace"))
        if ".." in path.split("/") or path.startswith("/") or "\\" in path:
            problems.append(f"{path}: path escapes the repository")
        elif op == "add" and not any(rule.match(path) for rule in ADD_PATHS):
            problems.append(f"{path}: adding files here is not allowed")
        elif op == "modify" and path not in MODIFY_PATHS:
            problems.append(f"{path}: this file cannot be modified through a proposal")
        if _SECRET.search(content):
            problems.append(f"{path}: contains something that looks like a credential")
        if path.endswith(".py"):
            problems += _python_problems(path, content)
    if total > MAX_TOTAL_BYTES:
        problems.append(f"total size above {MAX_TOTAL_BYTES} bytes")
    if _SECRET.search(json.dumps({k: proposal.get(k) for k in ("title", "rationale")})):
        problems.append("title or rationale contains something that looks like a credential")
    return problems


def _python_problems(path: str, content: str) -> list[str]:
    try:
        tree = ast.parse(content)
    except SyntaxError as exc:
        return [f"{path}: syntax error ({exc.msg})"]
    problems = []
    for node in ast.walk(tree):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        for name in names:
            if name.split(".")[0] in BANNED_IMPORTS:
                problems.append(f"{path}: imports {name}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in BANNED_CALLS and not path.endswith("targets.py"):
            problems.append(f"{path}: calls {node.func.id}")
    return problems


def _registry_node(tree: ast.Module) -> ast.Dict | None:
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "REGISTRY" and isinstance(node.value, ast.Dict):
            return node.value
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "REGISTRY" for t in node.targets) and isinstance(node.value, ast.Dict):
            return node.value
    return None


def _entries(registry: ast.Dict) -> dict[str, str] | None:
    result: dict[str, str] = {}
    for key, value in zip(registry.keys, registry.values):
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            return None
        result[key.value] = ast.dump(value)
    return result


def check_targets_change(old_source: str, new_source: str) -> list[str]:
    """The new targets.py may differ from the old one only by added REGISTRY entries (and they stay within safe policies)."""
    try:
        old_tree, new_tree = ast.parse(old_source), ast.parse(new_source)
    except SyntaxError as exc:
        return [f"targets.py: syntax error ({exc.msg})"]
    old_registry, new_registry = _registry_node(old_tree), _registry_node(new_tree)
    if old_registry is None or new_registry is None:
        return ["targets.py: REGISTRY dictionary not found"]
    old_entries, new_entries = _entries(old_registry), _entries(new_registry)
    if old_entries is None or new_entries is None:
        return ["targets.py: REGISTRY keys must be string constants"]
    problems = []
    for key, dumped in old_entries.items():
        if new_entries.get(key) != dumped:
            problems.append(f"targets.py: existing target {key} was changed or removed")
    added = [key for key in new_entries if key not in old_entries]
    if not added:
        problems.append("targets.py: no new target was added")
    if len(added) > MAX_NEW_TARGETS:
        problems.append(f"targets.py: more than {MAX_NEW_TARGETS} new targets")
    old_registry.keys, old_registry.values, new_registry.keys, new_registry.values = [], [], [], []
    if ast.dump(old_tree) != ast.dump(new_tree):
        problems.append("targets.py: the module changed outside the REGISTRY entries")
    return problems


def validate_proposal(proposal: object, repo: Path) -> list[str]:
    """Static rules plus the targets.py structural check. Empty list means the static part passed."""
    problems = _problems_static(proposal)
    if problems or not isinstance(proposal, dict):
        return problems
    for change in proposal["changes"]:
        path = repo / change["path"]
        if change["op"] == "add" and path.exists():
            problems.append(f"{change['path']}: already exists")
        if change["op"] == "modify":
            if not path.is_file():
                problems.append(f"{change['path']}: does not exist")
            elif change["path"] == "aether_lab/targets.py":
                problems += check_targets_change(path.read_text(encoding="utf-8"), change["content"])
    return problems


def apply_proposal(proposal: dict, repo: Path) -> list[str]:
    """Write the (already validated) files; returns the paths written."""
    written = []
    for change in proposal["changes"]:
        path = repo / change["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(change["content"], encoding="utf-8")
        written.append(change["path"])
    return written


def registry_report(repo: Path) -> dict:
    """Run inside a copy of the repository: self-check every target, including that policies stay within safe limits."""
    sys.path.insert(0, str(repo))
    from aether_lab import isolation, targets
    from aether_lab.agent import baseline_function

    problems = list(targets.validate_registry())
    fixtures = [list(item) for item in isolation.hidden_fixtures()]
    for target in targets.REGISTRY.values():
        policy = target.policy
        if not policy.calls <= SAFE_CALLS:
            problems.append(f"{target.id}: policy allows calls outside {sorted(SAFE_CALLS)}")
        if not {attr for _, attr in policy.methods} <= SAFE_METHOD_ATTRS:
            problems.append(f"{target.id}: policy allows methods outside {sorted(SAFE_METHOD_ATTRS)}")
        try:
            baseline = baseline_function(target)
            for values in [list(item) for item in target.fixtures] + fixtures:
                if baseline(list(values)) != target.reference(list(values)):
                    problems.append(f"{target.id}: baseline differs from its reference")
                    break
        except Exception as exc:  # report, never crash the checker
            problems.append(f"{target.id}: baseline failed ({type(exc).__name__}: {str(exc)[:120]})")
    problems += solvability_problems(targets.REGISTRY, repo)
    return {"targets": sorted(targets.REGISTRY), "problems": problems}


# Targets that existed before the solvability rule (4.97). Any other target must ship ``baselines/<id>_fast.py``.
LEGACY_TARGETS = frozenset({
    "unique_sorted", "dedupe_stable", "count_distinct", "duplicates_sorted", "first_repeat", "singles_sorted",
    "count_repeated", "repeated_in_order", "uniques_in_order", "elements_in_order"})


def solvability_problems(registry: dict, repo: Path) -> list[str]:
    """A target is acceptable only if a faster correct solution exists INSIDE its own policy (4.97, audit 2026-12-13:
    two targets whose policy forbade every faster solution took 46 % of 24 hours of experiments and never accepted)."""
    from aether_lab import agent, benchmark, isolation

    problems: list[str] = []
    hidden = [list(item) for item in isolation.hidden_fixtures()]
    for target in registry.values():
        fast_path = Path(repo) / "aether_lab" / "baselines" / f"{target.id}_fast.py"
        if not fast_path.is_file():
            if target.id not in LEGACY_TARGETS:
                problems.append(f"{target.id}: no baselines/{target.id}_fast.py (a faster solution inside the policy is required)")
            continue
        try:
            fast = agent.load_source(fast_path.read_text(encoding="utf-8"), target)
            baseline = agent.baseline_function(target)
            for values in [list(item) for item in target.fixtures] + hidden:
                if fast(list(values)) != target.reference(list(values)):
                    problems.append(f"{target.id}: fast solution differs from the reference")
                    break
            else:
                result = benchmark.evaluate(benchmark.measure(baseline, fast, rounds=5, warmup=1))
                if result["verdict"] != "accepted":
                    problems.append(f"{target.id}: fast solution is not faster than the baseline ({'; '.join(result['reasons'][:2])})")
        except Exception as exc:  # report, never crash the checker
            problems.append(f"{target.id}: fast solution failed ({type(exc).__name__}: {str(exc)[:120]})")
    return problems


def _child_env() -> dict[str, str]:
    from .isolation import child_environment

    env = child_environment()
    env.pop("PYTHONPATH", None)
    return env


def dynamic_check(proposal: dict, repo: Path, timeout: int = 600) -> dict:
    """Apply the proposal to a throw-away copy and run the registry self-check and the laboratory tests there."""
    with tempfile.TemporaryDirectory(prefix="lab-proposal-") as scratch:
        copy = Path(scratch) / "repo"
        shutil.copytree(repo, copy, ignore=IGNORE)
        apply_proposal(proposal, copy)
        env = _child_env()
        env["PYTHONPATH"] = str(copy)
        env[NESTED] = "1"  # the tests of this verifier would otherwise see their own proposal already applied
        report = {"registry": None, "tests": None}
        try:
            registry = subprocess.run([sys.executable, "-m", "aether_lab.proposals", "registry-report", "--repo", str(copy)],
                                      capture_output=True, text=True, timeout=120, cwd=copy, env=env, check=False)
            report["registry"] = json.loads(registry.stdout) if registry.returncode == 0 and registry.stdout.strip() else {
                "problems": [f"registry check failed: {registry.stderr[-300:]}"]}
            tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests/aether_lab"],
                                   capture_output=True, text=True, timeout=timeout, cwd=copy, env=env, check=False)
            report["tests"] = {"passed": tests.returncode == 0, "tail": (tests.stderr or tests.stdout)[-400:]}
        except subprocess.TimeoutExpired:
            report["tests"] = {"passed": False, "tail": "timeout"}
        except ValueError:
            report["registry"] = {"problems": ["registry check printed invalid output"]}
    return report


def verify(proposal_path: Path, repo: Path, dynamic: bool = True) -> dict:
    """Full independent verification. The result is always a dict with ``accepted`` and the reasons."""
    try:
        proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"accepted": False, "id": None, "problems": [f"proposal unreadable ({type(exc).__name__})"]}
    problems = validate_proposal(proposal, repo)
    result = {"accepted": False, "id": proposal.get("id") if isinstance(proposal, dict) else None, "problems": problems}
    if problems:
        return result
    if dynamic:
        report = dynamic_check(proposal, repo)
        result["dynamic"] = report
        problems += list((report.get("registry") or {}).get("problems", []))
        if not (report.get("tests") or {}).get("passed"):
            problems.append("laboratory tests failed in the copy with the proposal applied")
    result["accepted"] = not problems
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("verify")
    check.add_argument("--proposal", type=Path, required=True)
    check.add_argument("--repo", type=Path, default=Path("."))
    check.add_argument("--result", type=Path, default=None)
    check.add_argument("--static-only", action="store_true")
    apply = sub.add_parser("apply")
    apply.add_argument("--proposal", type=Path, required=True)
    apply.add_argument("--repo", type=Path, default=Path("."))
    report = sub.add_parser("registry-report")
    report.add_argument("--repo", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    if args.command == "registry-report":
        print(json.dumps(registry_report(args.repo.resolve())))
        return 0
    if args.command == "verify":
        result = verify(args.proposal, args.repo.resolve(), dynamic=not args.static_only)
        text = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.result:
            args.result.write_text(text, encoding="utf-8")
        print(text, end="")
        return 0 if result["accepted"] else 2
    result = verify(args.proposal, args.repo.resolve(), dynamic=False)
    if not result["accepted"]:
        print(json.dumps(result, indent=2))
        return 2
    print("\n".join(apply_proposal(json.loads(args.proposal.read_text(encoding="utf-8")), args.repo.resolve())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
