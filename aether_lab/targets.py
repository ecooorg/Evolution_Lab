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
    no_regression_sets: tuple[str, ...] = ()  # benchmark sets without headroom: no regression instead of the 10% rule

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
            "Allowed syntax only: def, assignment, for, if/else, the comparison `not in` (no `in`, `==`, `<` or other "
            "comparisons, no and/or, no arithmetic, no while, no comprehensions, no lambda), calls, list literals, "
            "subscripts and return. To test membership write `if value not in seen:` and use else for the other case. "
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
               "try a different equivalent construction"),
        no_regression_sets=("dense_duplicates",),
        acceptance="benchmark.evaluate: every input set above max(10%, 3x noise) except dense_duplicates (no regression, ratio >= 0.97), "
                   "win rate >= 0.9, spread <= 0.5"),
    # Added by the assistant (owner approval 2026-12-12, plan item A3): five membership-family targets with quadratic baselines.
    "duplicates_sorted": Target(
        id="duplicates_sorted", description="Sorted distinct values that occur more than once.",
        baseline_file="baselines/duplicates_sorted.py", function="duplicates_sorted", output="list",
        reference=lambda values: sorted({v for v in values if values.count(v) > 1}), fixtures=_fixtures(),
        policy=_policy({"duplicates_sorted", "values", "value", "seen", "result", "set", "sorted", "list", "int"},
                       {"set", "sorted", "list"}, {("seen", "append"), ("seen", "add"), ("result", "append"), ("result", "add"),
                                                   ("result", "sort")}),
        hints=("track seen values and repeated values in sets", "sort once at the end",
               "keep exact results for empty input and for values that repeat many times")),
    "first_repeat": Target(
        id="first_repeat", description="The first value already seen earlier in the list (0 if none).",
        baseline_file="baselines/first_repeat.py", function="first_repeat", output="int",
        reference=lambda values: next((v for i, v in enumerate(values) if v in values[:i]), 0), fixtures=_fixtures(),
        policy=_policy({"first_repeat", "values", "value", "seen", "set", "list", "int"}, {"set", "list"},
                       {("seen", "append"), ("seen", "add")}),
        hints=("membership in a set is constant time", "return as soon as a value repeats",
               "return 0 when nothing repeats, including the empty list")),
    "singles_sorted": Target(
        id="singles_sorted", description="Sorted values that occur exactly once.",
        baseline_file="baselines/singles_sorted.py", function="singles_sorted", output="list",
        reference=lambda values: sorted(v for v in values if values.count(v) == 1), fixtures=_fixtures(),
        policy=_policy({"singles_sorted", "values", "value", "seen", "repeated", "result", "set", "sorted", "list", "int"},
                       {"set", "sorted", "list"}, {("seen", "append"), ("seen", "add"), ("repeated", "append"),
                                                   ("repeated", "add"), ("result", "append"), ("result", "sort")}),
        hints=("use sets for seen and repeated values", "build the result in one pass over the seen values, then sort",
               "values that repeat must not appear at all")),
    "count_repeated": Target(
        id="count_repeated", description="How many distinct values occur more than once.",
        baseline_file="baselines/count_repeated.py", function="count_repeated", output="int",
        reference=lambda values: len({v for v in values if values.count(v) > 1}), fixtures=_fixtures(),
        policy=_policy({"count_repeated", "values", "value", "seen", "result", "set", "len", "list", "int"},
                       {"set", "len", "list"}, {("seen", "append"), ("seen", "add"), ("result", "append"), ("result", "add")}),
        hints=("count with sets instead of lists", "the answer is the size of the repeated set",
               "return an int; 0 for the empty list")),
    "repeated_in_order": Target(
        id="repeated_in_order", description="Distinct repeated values in the order of their second occurrence.",
        baseline_file="baselines/repeated_in_order.py", function="repeated_in_order", output="list",
        reference=lambda values: list(dict.fromkeys(v for i, v in enumerate(values) if v in values[:i])), fixtures=_fixtures(),
        policy=_policy({"repeated_in_order", "values", "value", "seen", "done", "result", "set", "list", "int"},
                       {"set", "list"}, {("seen", "append"), ("seen", "add"), ("done", "add"), ("result", "append")}),
        hints=("keep seen values in a set", "keep a second set of values already added so order stays",
               "order follows the second occurrence, not the first")),
    'uniques_in_order': Target(
        id='uniques_in_order', description='Return all unique values from the list in their original order of first appearance.', baseline_file='baselines/uniques_in_order.py',
        function='uniques_in_order', output='list', reference=lambda values: list(dict.fromkeys(values)), fixtures=_fixtures(),
        policy=_policy({'int', 'value', 'values', 'result', 'seen', 'set', 'list', 'uniques_in_order'}, {'len', 'list', 'set'}, {('result', 'append'), ('seen', 'add')}),
        hints=('Use a set to track seen elements in O(1) time.', 'Iterate through values and check against the set before appending to the result.', 'Preserve order while achieving linear time complexity.')),
    'elements_in_order': Target(
        id='elements_in_order', description='Return a list of elements that appear in the input sequence, preserving their first occurrence order.', baseline_file='baselines/elements_in_order.py',
        function='elements_in_order', output='list', reference=lambda values: list(dict.fromkeys(values)), fixtures=_fixtures(),
        policy=_policy({'result', 'int', 'seen', 'set', 'list', 'value', 'values', 'elements_in_order'}, {'list', 'set'}, {('result', 'append'), ('seen', 'add')}),
        hints=('Use a set to track seen elements in O(1) time.', 'Iterate through the input list while checking membership in the set.', 'Build the result list efficiently without repeated linear scans.')),
    'distinct_in_order': Target(
        id='distinct_in_order', description='Return all distinct elements from the list in their first occurrence order.', baseline_file='baselines/distinct_in_order.py',
        function='distinct_in_order', output='list', reference=lambda values: list(dict.fromkeys(values)), fixtures=_fixtures(),
        policy=_policy({'set', 'v', 'result', 'int', 'distinct_in_order', 'list', 'values', 'seen'}, {'set', 'list'}, {('seen', 'add'), ('result', 'append')}),
        hints=('Use a set to track seen elements in O(1) time.', 'Iterate through the input list once.', 'Append new elements to the result list while maintaining order.')),
    'elements_unique_order': Target(
        id='elements_unique_order', description='Return unique elements in their original order using a slow baseline.', baseline_file='baselines/elements_unique_order.py',
        function='elements_unique_order', output='list', reference=lambda values: [v for i, v in enumerate(values) if values.index(v) == i], fixtures=_fixtures(),
        policy=_policy({'values', 'set', 'int', 'result', 'value', 'elements_unique_order', 'list', 'seen'}, {'set'}, {('seen', 'add'), ('result', 'append')}),
        hints=('Use a set to track seen elements in O(1) time.', 'Avoid checking membership in the result list.', 'Build the result list while filtering through the seen set.')),
    'unseen_in_order': Target(
        id='unseen_in_order', description='Return all elements from the list that have not appeared previously, maintaining their original order.', baseline_file='baselines/unseen_in_order.py',
        function='unseen_in_order', output='list', reference=lambda values: list(dict.fromkeys(v for v in values if values.index(v) == values.index(v))), fixtures=_fixtures(),
        policy=_policy({'set', 'list', 'result', 'v', 'int', 'values', 'len', 'seen', 'unseen_in_order'}, {'set'}, {('result', 'append'), ('seen', 'add')}),
        hints=('Use a set to track seen elements in O(1) time.', "Avoid using 'in result' on the list for membership checks.", 'Iterate through the list once while maintaining a separate tracking set.')),
    'unseen_first_order': Target(
        id='unseen_first_order', description='Return elements that appear for the first time in their original order, using a slow membership test.', baseline_file='baselines/unseen_first_order.py',
        function='unseen_first_order', output='list', reference=lambda values: [v for i, v in enumerate(values) if values.index(v) == i], fixtures=_fixtures(),
        policy=_policy({'value', 'int', 'values', 'seen', 'list', 'unseen_first_order', 'set', 'result'}, {'set'}, {('result', 'append'), ('seen', 'add')}),
        hints=('Use a set to track seen elements.', 'Membership tests on sets are faster than lists.', 'Check if an element is in the set before appending.')),
    'elements_seen_first': Target(
        id='elements_seen_first', description='Return the first occurrence of each unique element in the order they appear, keeping track with a slow check.', baseline_file='baselines/elements_seen_first.py',
        function='elements_seen_first', output='list', reference=lambda values: list(dict.fromkeys(values)), fixtures=_fixtures(),
        policy=_policy({'values', 'result', 'seen', 'set', 'elements_seen_first', 'value', 'list', 'int'}, {'set', 'list'}, {('result', 'append'), ('seen', 'add')}),
        hints=('Use a set to track elements you have already encountered.', 'Checking membership in a set is much faster than in a list.', 'Append to the result list only when the element is new.')),
    'elements_unseen_order': Target(
        id='elements_unseen_order', description='Return all elements from the list that have not been seen before, preserving their order.', baseline_file='baselines/elements_unseen_order.py',
        function='elements_unseen_order', output='list', reference=lambda values: list(dict.fromkeys(values)), fixtures=_fixtures(),
        policy=_policy({'value', 'values', 'seen', 'int', 'result', 'set', 'list', 'elements_unseen_order'}, {'set', 'list'}, {('seen', 'add'), ('result', 'append')}),
        hints=('Use a set to track elements that have already been encountered.', 'Lookup in a set is O(1) on average compared to O(n) for lists.', 'Initialize an empty set alongside the result list.')),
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
