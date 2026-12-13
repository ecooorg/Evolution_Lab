"""Archive of stepping stones (MAP-Elites): every correct candidate is kept, the best one per niche is an elite.

Accepting only the single best candidate is greedy hill-climbing and stalls (4.80: count_distinct, two accepts and
then about twenty rejections). The archive keeps diverse correct implementations, grouped by a behavioural niche read
from the source's syntax tree (which builtins and methods it calls, how many loops, how long it is). A new experiment
starts from a parent chosen from the archive and may see other elites as inspirations.

Nothing here executes candidate code: niches come from ``ast.parse`` only, and sources are re-validated against the
target's own policy before they are shown to the model as data. Acceptance rules are unchanged.
"""

from __future__ import annotations

import ast
import hashlib
import random
import re
from pathlib import Path

from . import isolation, targets

NICHE = re.compile(r"^[a-z0-9_.+|]{1,120}$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
MAX_INSPIRATIONS = 2


def niche(source: str) -> str | None:
    """Behavioural descriptor of a source: called names and methods, loop count bucket, size bucket. None if unparsable."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    calls: set[str] = set()
    loops = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.add("." + node.func.attr)
        if isinstance(node, (ast.For, ast.While, ast.comprehension)):
            loops += 1
    size = len(source.encode())
    size_bucket = "s" if size < 120 else "m" if size < 300 else "l"
    names = "+".join(sorted(re.sub(r"[^a-z0-9_.]", "", c.lower())[:20] for c in calls)[:8]) or "none"
    value = f"{names}|loops{min(loops, 2)}|{size_bucket}"
    return value[:120] if NICHE.match(value[:120]) else None


def quality(item: dict) -> float:
    value = item.get("speedup_min")
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value else 0.0


def build(entries: list[dict]) -> dict:
    """Per target: elites by niche and the number of children each source has had (entries sorted oldest first)."""
    result: dict[str, dict] = {}
    for entry in entries:
        target = entry.get("target", targets.DEFAULT_TARGET)
        slot = result.setdefault(target, {"elites": {}, "children": {}, "correct": 0})
        parent = entry.get("parent_sha256")
        if isinstance(parent, str) and _SHA.match(parent):
            slot["children"][parent] = slot["children"].get(parent, 0) + 1
        if entry.get("correctness") != "pass" or not entry.get("niche") or not entry.get("candidate_sha256"):
            continue
        slot["correct"] += 1
        current = slot["elites"].get(entry["niche"])
        if current is None or quality(entry) > quality(current):
            slot["elites"][entry["niche"]] = {"candidate_sha256": entry["candidate_sha256"], "speedup_min": entry.get("speedup_min"),
                                              "status": entry.get("status"), "run_id": entry.get("run_id")}
    for slot in result.values():
        slot["elites"] = dict(sorted(slot["elites"].items()))
        slot["children"] = dict(sorted(slot["children"].items()))
    return dict(sorted(result.items()))


def load(candidates_dir: Path | None, sha: str, target: targets.Target) -> str | None:
    """A stored source, only if its hash matches and it still meets the target's policy (shown as data, never run here)."""
    if candidates_dir is None or not _SHA.match(sha):
        return None
    try:
        source = (candidates_dir / f"{sha}.py").read_text(encoding="utf-8")
        from .agent import validate_source

        if hashlib.sha256(source.encode()).hexdigest() != sha or len(source.encode()) > isolation.MAX_SOURCE_BYTES:
            return None
        validate_source(source, target)
    except (OSError, ValueError):
        return None
    return source


def select(summary: dict, target: targets.Target, candidates_dir: Path | None, mode: str, inspirations: int,
           rng: random.Random) -> dict:
    """Choose a parent (and up to two inspirations from other niches) for the next experiment.

    Modes: ``best`` the highest-quality elite; ``curious`` weighted towards good elites that have had few children;
    ``random_niche`` uniform over niches; ``none`` no parent (start from the baseline).
    """
    slot = ((summary.get("archive") or {}).get(target.id) or {}) if isinstance(summary, dict) else {}
    elites = slot.get("elites") if isinstance(slot.get("elites"), dict) else {}
    children = slot.get("children") if isinstance(slot.get("children"), dict) else {}
    pool = []
    for name, item in sorted(elites.items()):
        if isinstance(item, dict) and isinstance(item.get("candidate_sha256"), str):
            source = load(candidates_dir, item["candidate_sha256"], target)
            if source is not None:
                pool.append({"niche": name, "sha": item["candidate_sha256"], "quality": quality(item), "source": source,
                             "children": int(children.get(item["candidate_sha256"], 0) or 0)})
    choice = {"mode": mode, "niches": len(elites), "usable": len(pool), "parent": None, "inspirations": []}
    if not pool or mode == "none":
        return choice
    if mode == "best":
        parent = max(pool, key=lambda p: (p["quality"], p["sha"]))
    elif mode == "curious":
        top = max(p["quality"] for p in pool) or 1.0
        weights = [(0.2 + p["quality"] / top) / (1 + p["children"]) for p in pool]
        parent = rng.choices(pool, weights=weights, k=1)[0]
    else:
        parent = rng.choice(pool)
    others = [p for p in pool if p["niche"] != parent["niche"]]
    picked = rng.sample(others, k=min(len(others), max(0, min(inspirations, MAX_INSPIRATIONS))))
    choice["parent"] = {k: parent[k] for k in ("niche", "sha", "quality", "children", "source")}
    choice["inspirations"] = [{k: p[k] for k in ("niche", "sha", "quality", "source")} for p in picked]
    return choice


def public(choice: dict) -> dict:
    """The selection without source text, for the decision record and the ledger."""
    parent = choice.get("parent")
    return {"mode": choice.get("mode"), "niches": choice.get("niches", 0), "usable": choice.get("usable", 0),
            "parent_sha256": None if not parent else parent["sha"], "parent_niche": None if not parent else parent["niche"],
            "inspiration_sha256": [p["sha"] for p in choice.get("inspirations", [])]}
