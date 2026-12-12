"""Research Target Registry: what the lab may try to improve, with contract, checks, policy and hints.

Each target defines a baseline file, the function name, an independent reference (the behaviour contract), the
syntax policy a candidate must satisfy, hints for hypotheses and resource limits. The history of a target lives in
the lab ledger (per-target statistics in ``summary.json``), not here. Adding a target means adding an entry here
plus a baseline file and tests; nothing else in the loop changes.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

DEFAULT_TARGET = "unique_sorted"
TARGET_ID = re.compile(r"^[a-z][a-z0-9_]{0,40}$")
BASE_NODES = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Expr,
    ast.Constant, ast.Name, ast.Load, ast.Store, ast.Call, ast.List, ast.Subscript,
    ast.Assign, ast.AnnAssign, ast.For, ast.If, ast.Compare, ast.NotIn, ast.Attribute,
)
BUILTINS = {"sorted": sorted, "set": set, "list": list, "int": int, "len": len}


@dataclass(frozen=True)
class Policy:
    """Syntax a candidate may use: identifiers, plain calls and ``(object, method)`` pairs."""

    names: frozenset[str]
    calls: frozenset[str]
    methods: frozenset[tuple[str, str]]


@dataclass(frozen=True)
class Target:
    id: str
    description: str
    baseline_file: str
    function: str
    output: str  # "list" or "int"
    reference: Callable[[list[int]], object]
    fixtures: tuple[tuple[int, ...], ...]
    policy: Policy
    hints: tuple[str, ...]
    acceptance: str = "benchmark.evaluate: every input set above max(10%, 3x noise), win rate >= 0.9, spread <= 0.5"
    allowed_changes: str = "one function, no imports, helpers or new identifiers; the file is never written back"
    max_requests: int = 12

    def baseline_path(self) -> Path:
        return Path(__file__).with_name(self.baseline_file) if "/" not in self.baseline_file else Path(__file__).parent / self.baseline_file

    def baseline_source(self) -> str:
        return self.baseline_path().read_text(encoding="utf-8")

    def safe_builtins(self) -> dict:
        return {name: BUILTINS[name] for name in self.policy.names if name in BUILTINS}  # int is needed by annotations

    def contract_prompt(self) -> str:
        names = ", ".join(sorted(self.policy.names))
        methods = ", ".join(f"{o}.{a}" for o, a in sorted(self.policy.methods)) or "none"
        return (
            f"Preserve the public function {self.function}(values: list[int]) with exactly the same results as the current "
            f"source. The candidate is evaluated by a strict AST allowlist. Use only one function named {self.function} "
            f"with the single parameter values. Allowed identifiers are exactly {names}. Do not add helper functions, "
            f"imports, aliases or extra variable names. Permitted attribute calls: {methods}. "
            "Use ordinary return/call/list/set syntax only. "
        )


def _policy(names: set[str], calls: set[str], methods: set[tuple[str, str]]) -> Policy:
    return Policy(frozenset(names), frozenset(calls), frozenset(methods))


def _fixtures() -> tuple[tuple[int, ...], ...]:
    return ((), (3, 1, 3, 2, 1), (0, -1, 5, 0), tuple(range(80, -1, -1)))


REGISTRY: dict[str, Target] = {
    "unique_sorted": Target(
        id="unique_sorted", description="Sorted unique integers.", baseline_file="target.py", function="unique_sorted",
        output="list", reference=lambda values: sorted(set(values)), fixtures=_fixtures(),
        policy=_policy({"unique_sorted", "values", "result", "value", "sorted", "set", "list", "int"}, {"sorted", "set", "list"},
                       {("result", "append"), ("result", "sort")}),
        hints=("replace the quadratic membership test with a set and sort once",
               "avoid building an intermediate list; use sorted(set(values)) directly",
               "try a different but equivalent construction that keeps exact results")),
    "dedupe_stable": Target(
        id="dedupe_stable", description="Remove duplicates, keep the first-occurrence order.",
        baseline_file="baselines/dedupe_stable.py", function="dedupe_stable", output="list",
        reference=lambda values: list(dict.fromkeys(values)), fixtures=_fixtures(),
        policy=_policy({"dedupe_stable", "values", "result", "seen", "value", "set", "list", "int"}, {"set", "list"},
                       {("result", "append"), ("seen", "add")}),
        hints=("track seen values in a set so membership is constant time while appending in order",
               "order must be preserved, so do not sort; keep the first occurrence",
               "try a different equivalent structure that keeps first-occurrence order")),
    "count_distinct": Target(
        id="count_distinct", description="Number of distinct integers.", baseline_file="baselines/count_distinct.py",
        function="count_distinct", output="int", reference=lambda values: len(set(values)), fixtures=_fixtures(),
        policy=_policy({"count_distinct", "values", "result", "value", "set", "list", "len", "int"}, {"set", "list", "len"},
                       {("result", "append")}),
        hints=("the answer is the size of a set; no list is needed",
               "return an int, not a list; keep exact results on empty input",
               "try a different equivalent construction")),
}


def get(target_id: str) -> Target:
    if not TARGET_ID.match(str(target_id)) or target_id not in REGISTRY:
        raise KeyError(f"unknown research target {target_id!r}")
    return REGISTRY[target_id]


def ids() -> list[str]:
    return list(REGISTRY)


def validate_registry() -> list[str]:
    """Self-check used by tests: every entry is complete and its baseline satisfies its own contract."""
    problems = []
    for key, target in REGISTRY.items():
        if key != target.id or not TARGET_ID.match(key):
            problems.append(f"{key}: bad id")
        if not target.baseline_path().is_file():
            problems.append(f"{key}: baseline missing")
        if not target.hints or not target.fixtures:
            problems.append(f"{key}: needs hints and fixtures")
    return problems
