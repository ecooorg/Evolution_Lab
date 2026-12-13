"""LAB-P5: the lab proposes a new research target when the existing ones are exhausted.

The model never writes repository files. It answers a small JSON form (id, description, reference expression, baseline
source, syntax policy, hints). This module checks every field, builds the ``Target`` registry entry itself from a fixed
template, inserts it at the end of ``REGISTRY`` and writes ``proposal.json`` (``aether-lab-proposal@1``). The trusted
``lab-proposal.yml`` verifies it independently (``proposals.py``) before any pull request exists; the owner merges.
Nothing here runs a candidate, and a bad answer produces no proposal at all.
"""

from __future__ import annotations

import argparse
import ast
import builtins
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

from . import proposals, research, targets

DRAFT_ATTEMPTS = 5  # model calls per proposal turn; each refused form is sent back with the validator's reason
PROPOSE_EVERY = 6  # ledger entries between two attempts: about one session apart (owner decision 2026-12-12), not on every run
MIN_SATURATED_SHARE = 2 / 3
ID = re.compile(r"^[a-z][a-z0-9_]{2,30}$")
IDENT = re.compile(r"^[a-z][a-z0-9_]{0,20}$")
REFERENCE_NAMES = {"values", "sorted", "set", "list", "len", "sum", "min", "max", "abs", "int", "tuple", "reversed", "any", "all", "dict", "range", "enumerate", "zip", "next"}
REFERENCE_NODES = (ast.Expression, ast.Call, ast.Name, ast.Load, ast.Store, ast.Constant, ast.BinOp, ast.Add, ast.Sub, ast.Mult,
                   ast.Mod, ast.FloorDiv, ast.Compare, ast.Eq, ast.NotEq, ast.In, ast.NotIn, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.ListComp,
                   ast.SetComp, ast.GeneratorExp, ast.comprehension, ast.IfExp, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.USub,
                   ast.Not, ast.Subscript, ast.Slice, ast.Tuple, ast.List, ast.Attribute, ast.keyword)
REFERENCE_ATTRS = {("dict", "fromkeys"), ("values", "count"), ("values", "index")}  # side-effect free
OUTPUTS = {"list", "int"}
METHODS = {("result", "append"), ("result", "sort"), ("seen", "add")}
CALLS = proposals.SAFE_CALLS
NAME_BUDGET = 14


class ProposalDraftError(ValueError):
    """The model's answer cannot be turned into a proposal; the message says why (no secrets, no model text)."""


def saturated_ids(summary: dict) -> list[str]:
    by_target = summary.get("by_target") if isinstance(summary, dict) and isinstance(summary.get("by_target"), dict) else {}
    result = []
    for target_id in targets.ids():
        item = by_target.get(target_id) if isinstance(by_target.get(target_id), dict) else {}
        if (item.get("accepted") or 0) >= research.SATURATED_ACCEPTS and (item.get("best_speedup_min") or 0) >= research.SATURATED_SPEEDUP:
            result.append(target_id)
    return result


def ready(summary: dict) -> tuple[bool, str]:
    """Propose only when most targets are saturated, and only every PROPOSE_EVERY ledger entries."""
    entries = summary.get("entries", 0) if isinstance(summary, dict) else 0
    # The ledger write of the previous experiment can land after the next worker read the summary (observed: two workers
    # read 47), so the turn is a multiple of PROPOSE_EVERY or the entry right after it; one open PR bounds the duplicates.
    if not isinstance(entries, int) or entries < PROPOSE_EVERY or entries % PROPOSE_EVERY > 1:
        return False, f"not a proposal turn (entries {entries}, every {PROPOSE_EVERY})"
    done = saturated_ids(summary)
    if len(done) < MIN_SATURATED_SHARE * len(targets.ids()):
        return False, f"only {len(done)} of {len(targets.ids())} targets are saturated"
    return True, f"{len(done)} of {len(targets.ids())} targets saturated"


def build_prompt(summary: dict) -> str:
    existing = ", ".join(targets.ids())
    example = targets.get("dedupe_stable")
    return (
        "You are Aether Lab, proposing ONE new research target for a code-speed benchmark. A target is a small pure Python "
        "function over a list of integers that returns a list or an int. The baseline must be correct but slow (for example "
        "a quadratic membership test); the lab asks a model to make it faster without changing results.\n"
        f"Existing target ids (do not reuse): {existing}.\n"
        "Return ONLY one JSON object with exactly these keys: "
        '"id" (snake_case, 3-31 chars, also the function name), "description" (one sentence), "output" ("list" or "int"), '
        '"reference" (ONE Python expression over `values` that is the correct result; allowed names: '
        f"{', '.join(sorted(REFERENCE_NAMES))}; no attributes or method calls except dict.fromkeys, values.count and "
        "values.index; comprehensions, comparisons including `in`/`not in`, conditional expressions, slices "
        "and + - * % // are allowed; integers up to 1000; examples: sorted(set(values)), "
        "[v for v in values if values.count(v) > 1]; NOT allowed: sorted(values, key=...), str or set methods), "
        '"baseline" (complete source of one function named like the id with parameter `values: list[int]`, the slow correct version, '
        "no imports, at most 20 lines; syntax limited to def, annotated or plain assignment, for, if, the single comparison `not in`, "
        "calls, list literals and subscripts, return; NO arithmetic, no other comparison operators, no while, no comprehensions, no and/or; every name it uses must be in `names`; "
        "so choose a task that needs only membership tests, e.g. values that occur more than once, distinct values in reverse order, "
        "the first value that repeats; a task that needs < or + cannot be written in this subset), "
        '"fast" (complete source of a FASTER correct version of the same function, same syntax limits as the baseline, e.g. using a set '
        "named seen with seen.add; it proves the task is solvable inside the policy and must be at least 10% faster than the baseline), "
        '"names" (list of identifiers the candidate may use: the function name, values, and any local variables and builtins), '
        '"calls" (subset of sorted, set, list, len, int), "methods" (subset of "result.append", "result.sort", "seen.add"), '
        '"hints" (3 short strings that guide an optimiser).\n'
        f"Example for the existing target {example.id}: reference list(dict.fromkeys(values)), baseline:\n"
        f"{example.baseline_source()}\n"
        f"Ledger so far: {summary.get('entries', 0)} entries, saturated targets: {', '.join(saturated_ids(summary)) or 'none'}."
    )


def _json(text: str) -> dict:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    try:
        data = json.loads(text[start:end + 1])
    except ValueError as exc:
        raise ProposalDraftError("the answer is not JSON") from exc
    if not isinstance(data, dict):
        raise ProposalDraftError("the answer is not an object")
    return data


def _reference_expression(expression: str) -> str:
    if not isinstance(expression, str) or not 0 < len(expression) <= 160:
        raise ProposalDraftError("reference must be a short expression")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ProposalDraftError("reference is not an expression") from exc
    bound = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    for node in ast.walk(tree):
        if not isinstance(node, REFERENCE_NODES):
            raise ProposalDraftError(f"reference uses {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id not in REFERENCE_NAMES | bound:
            raise ProposalDraftError(f"reference uses the name {node.id}")
        if isinstance(node, ast.Constant) and not (node.value is None or isinstance(node.value, (bool, str)) or
                                                   (isinstance(node.value, int) and abs(node.value) <= 1000)):
            raise ProposalDraftError("reference constants must be small integers")
        if isinstance(node, ast.Attribute) and not (isinstance(node.value, ast.Name) and (node.value.id, node.attr) in REFERENCE_ATTRS):
            raise ProposalDraftError("reference attributes: only " + ", ".join(f"{o}.{a}" for o, a in sorted(REFERENCE_ATTRS)))
    return expression


def _check_reference_runs(expression: str, output: str) -> None:
    namespace = {"__builtins__": {name: getattr(builtins, name) for name in REFERENCE_NAMES - {"values"}}}
    function = eval(compile(ast.parse(f"lambda values: {expression}", mode="eval"), "<reference>", "eval"), namespace)  # noqa: S307
    for values in targets.get("unique_sorted").fixtures:
        try:
            value = function(list(values))
        except Exception as exc:  # the model's expression failing on a fixture is a refusal, not a crash
            raise ProposalDraftError(f"reference raised {type(exc).__name__} on the fixture {list(values)[:6]}") from exc
        if output == "int" and not isinstance(value, int) or output == "list" and not isinstance(value, list):
            raise ProposalDraftError("reference does not return the declared output type")


def _names(raw, function: str) -> list[str]:
    if not isinstance(raw, list) or not 2 <= len(raw) <= NAME_BUDGET or not all(isinstance(n, str) and IDENT.match(n) for n in raw):
        raise ProposalDraftError("names must be 2-14 identifiers")
    names = sorted(set(raw) | {function, "values"})
    if any(name.startswith("__") for name in names):
        raise ProposalDraftError("dunder names are not allowed")
    return names


def draft_entry(raw: dict) -> dict:
    """Validate the model's form and return the pieces: id, entry text, baseline source, description."""
    keys = {"id", "description", "output", "reference", "baseline", "fast", "names", "calls", "methods", "hints"}
    if set(raw) != keys:
        raise ProposalDraftError("the form must have exactly the requested keys")
    target_id = raw["id"]
    if not isinstance(target_id, str) or not ID.match(target_id) or target_id in targets.REGISTRY:
        raise ProposalDraftError("bad or reused id")
    description = raw["description"]
    if not isinstance(description, str) or not 5 <= len(description) <= 120 or "\n" in description:
        raise ProposalDraftError("description must be one line of 5-120 characters")
    output = raw["output"]
    if output not in OUTPUTS:
        raise ProposalDraftError("output must be list or int")
    expression = _reference_expression(raw["reference"])
    _check_reference_runs(expression, output)
    baseline = raw["baseline"]
    if not isinstance(baseline, str) or len(baseline) > 1500 or baseline.count("\n") > 20:
        raise ProposalDraftError("baseline too large")
    try:
        module = ast.parse(baseline)
    except SyntaxError as exc:
        raise ProposalDraftError("baseline has a syntax error") from exc
    if len(module.body) != 1 or not isinstance(module.body[0], ast.FunctionDef) or module.body[0].name != target_id:
        raise ProposalDraftError("baseline must be exactly one function named like the id")
    names = _names(raw["names"], target_id)
    outside = sorted({type(node).__name__ for node in ast.walk(module) if not isinstance(node, targets.BASE_NODES)})
    if outside:
        raise ProposalDraftError("baseline syntax outside the lab subset: " + ", ".join(outside[:4]))
    used = {node.id for node in ast.walk(module) if isinstance(node, ast.Name)}
    names = sorted(set(names) | (used & {"list", "int"}))  # annotation builtins the baseline uses must be in the policy too
    unknown = sorted(used - set(names))
    if unknown:
        raise ProposalDraftError("baseline uses names that the policy does not list: " + ", ".join(unknown[:4]))
    fast = raw["fast"]
    if not isinstance(fast, str) or len(fast) > 1500 or fast.count("\n") > 20:
        raise ProposalDraftError("fast solution too large")
    try:
        fast_module = ast.parse(fast)
    except SyntaxError as exc:
        raise ProposalDraftError("fast solution has a syntax error") from exc
    if len(fast_module.body) != 1 or not isinstance(fast_module.body[0], ast.FunctionDef) or fast_module.body[0].name != target_id:
        raise ProposalDraftError("fast solution must be exactly one function named like the id")
    fast_outside = sorted({type(node).__name__ for node in ast.walk(fast_module) if not isinstance(node, targets.BASE_NODES)})
    if fast_outside:
        raise ProposalDraftError("fast solution syntax outside the lab subset: " + ", ".join(fast_outside[:4]))
    fast_unknown = sorted({node.id for node in ast.walk(fast_module) if isinstance(node, ast.Name)} - set(names))
    if fast_unknown:
        raise ProposalDraftError("fast solution uses names that the policy does not list: " + ", ".join(fast_unknown[:4]))
    calls = raw["calls"]
    methods = raw["methods"]
    if not isinstance(calls, list) or not set(calls) <= CALLS or not isinstance(methods, list) or not all(
            isinstance(m, str) and tuple(m.split(".", 1)) in METHODS for m in methods):
        raise ProposalDraftError("calls or methods outside the safe set")
    hints = raw["hints"]
    if not isinstance(hints, list) or not 3 <= len(hints) <= 4 or not all(isinstance(h, str) and 5 <= len(h) <= 120 and "\n" not in h for h in hints):
        raise ProposalDraftError("hints must be 3-4 short strings")
    method_pairs = sorted(tuple(m.split(".", 1)) for m in methods)
    entry = (
        f"    {target_id!r}: Target(\n"
        f"        id={target_id!r}, description={description!r}, baseline_file={'baselines/' + target_id + '.py'!r},\n"
        f"        function={target_id!r}, output={output!r}, reference=lambda values: {expression}, fixtures=_fixtures(),\n"
        f"        policy=_policy({set(names)!r}, {set(calls)!r}, {set(method_pairs)!r}),\n"
        f"        hints={tuple(hints)!r}),\n"
    )
    return {"id": target_id, "entry": entry, "baseline": baseline if baseline.endswith("\n") else baseline + "\n",
            "fast": fast if fast.endswith("\n") else fast + "\n", "description": description}


def insert_entry(targets_source: str, entry: str) -> str:
    tree = ast.parse(targets_source)
    registry = None
    for node in tree.body:
        if isinstance(node, (ast.AnnAssign, ast.Assign)) and isinstance(node.value, ast.Dict):
            target = node.target if isinstance(node, ast.AnnAssign) else node.targets[0]
            if isinstance(target, ast.Name) and target.id == "REGISTRY":
                registry = node.value
    if registry is None:
        raise ProposalDraftError("REGISTRY not found")
    lines = targets_source.splitlines(keepends=True)
    close = registry.end_lineno - 1  # index of the line holding the closing brace
    if lines[close].strip() != "}":
        raise ProposalDraftError("unexpected REGISTRY layout")
    return "".join(lines[:close]) + entry + "".join(lines[close:])


def precheck(proposal: dict, repo: Path) -> None:
    """Run the verifier's registry self-check (baseline against reference, policy limits) on a throw-away copy, so a refusal
    can go back to the model within the same turn. The independent verifier repeats it with the full test suite."""
    with tempfile.TemporaryDirectory(prefix="lab-draft-") as scratch:
        copy = Path(scratch) / "repo"
        shutil.copytree(repo, copy, ignore=proposals.IGNORE)
        proposals.apply_proposal(proposal, copy)
        env = proposals._child_env()
        env["PYTHONPATH"] = str(copy)
        try:
            run = subprocess.run([sys.executable, "-m", "aether_lab.proposals", "registry-report", "--repo", str(copy)],
                                 capture_output=True, text=True, timeout=120, cwd=copy, env=env, check=False)
            report = json.loads(run.stdout) if run.returncode == 0 and run.stdout.strip() else {"problems": ["registry check failed"]}
        except (subprocess.TimeoutExpired, ValueError):
            report = {"problems": ["registry check failed"]}
    if report.get("problems"):
        raise ProposalDraftError("; ".join(str(item) for item in report["problems"])[:300])


def hypothesis(target_id: str) -> dict:
    """The testable claim behind a new target, fixed before any verification (see proposals.HYPOTHESIS_KEYS)."""
    from .benchmark import MIN_IMPROVEMENT
    from .research import STAGNATION

    return {
        "claim": f"The lab can learn {target_id}: an agent candidate beats the slow baseline while staying correct.",
        "control": f"The proposed baseline of {target_id}, measured on the same input sets in the same run.",
        "metric": f"Accepted ledger entries for {target_id}: correctness digest equal, speed ratio >= {1 + MIN_IMPROVEMENT:.2f} on every input set.",
        "falsified_if": f"{4 * STAGNATION} experiments on {target_id} after the merge end without an accepted entry.",
        "stop_if": f"The research selector marks {target_id} futile, or the daily worker budget or the ledger ceiling is reached.",
    }


def make_proposal(raw_text: str, summary: dict, run_id: str, repo: Path, check: bool = True) -> dict:
    draft = draft_entry(_json(raw_text))
    current = (repo / "aether_lab/targets.py").read_text(encoding="utf-8")
    run = str(run_id) if re.match(r"^[0-9]{1,20}$", str(run_id)) else "0"
    proposal = {
        "schema": proposals.SCHEMA,
        "id": f"add-{draft['id'].replace('_', '-')}",
        "title": f"Add research target {draft['id']}",
        "rationale": (f"Existing targets are saturated ({', '.join(saturated_ids(summary))}); "
                      f"{draft['description']} Generated by the lab from ledger run {run}.")[:1000],
        "hypothesis": hypothesis(draft["id"]),
        "evidence": [run],
        "changes": [
            {"path": f"aether_lab/baselines/{draft['id']}.py", "op": "add", "content": draft["baseline"]},
            {"path": f"aether_lab/baselines/{draft['id']}_fast.py", "op": "add", "content": draft["fast"]},
            {"path": "aether_lab/targets.py", "op": "modify", "content": insert_entry(current, draft["entry"])},
        ],
    }
    problems = proposals.validate_proposal(proposal, repo)
    if problems:
        raise ProposalDraftError("; ".join(problems)[:300])
    if check:
        precheck(proposal, repo)
    return proposal


def generate(summary: dict, run_id: str, repo: Path, ask: Callable[[str], str]) -> tuple[dict | None, str]:
    """Returns (proposal or None, reason). At most DRAFT_ATTEMPTS model calls: a form refused by the validator is returned
    to the model with the refusal reason (the validator itself is unchanged); every failure is a reason, never an exception."""
    go, reason = ready(summary)
    if not go:
        return None, reason
    prompt = build_prompt(summary)
    refusals: list[str] = []
    for _ in range(DRAFT_ATTEMPTS):
        try:
            return make_proposal(ask(prompt), summary, run_id, repo), f"proposal written (attempt {len(refusals) + 1})"
        except ProposalDraftError as exc:
            refusals.append(str(exc)[:200])
            prompt = (build_prompt(summary) + "\nYour previous answer was refused by the validator: "
                      f"{refusals[-1]}. Return the complete corrected JSON object.")
        except Exception as exc:  # a model or network error must not fail the experiment
            return None, f"model call failed: {type(exc).__name__}"
    return None, "draft refused: " + " | ".join(refusals)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger-summary", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=Path("aether-lab-output"))
    parser.add_argument("--repo", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    from . import gemini

    summary = research.load_summary(args.ledger_summary)
    proposal, reason = generate(summary, os.environ.get("GITHUB_RUN_ID", "0"), args.repo.resolve(), gemini.complete)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if proposal is not None or "model call" in reason or "draft refused" in reason:
        (args.output_dir / "proposal-usage.json").write_text(json.dumps(gemini.usage(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (args.output_dir / "proposal-decision.json").write_text(json.dumps({"written": proposal is not None, "reason": reason}, indent=2) + "\n", encoding="utf-8")
    if proposal is not None:
        (args.output_dir / "proposal.json").write_text(json.dumps(proposal, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
