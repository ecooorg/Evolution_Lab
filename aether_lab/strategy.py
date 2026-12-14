"""Meta-evolution of the proposer: how the lab asks for a candidate is itself under selection.

A strategy is a small genome: the prompt ``style``, how the ``parent`` is taken from the archive and how many
``inspirations`` from other niches are shown. Its fitness is NEW accepted candidates per attempt (4.99): an accepted run whose candidate was already accepted earlier
is a replay, not knowledge, and earns nothing (in the 48-hour trial one strategy collected 355 accepted runs from 21 distinct
candidates). Runs that failed before a report (API errors, quota) are not the strategy's fault and are not counted.

Each experiment picks a strategy by Thompson sampling over Beta(1 + accepted, 1 + rejected). With probability
``MUTATION_RATE`` the strategy with the best posterior mean is copied with one gene changed, which adds a new member to
the population (at most ``MAX_POPULATION``). ``legacy`` reproduces the pre-4.85 prompt exactly and stays in the
population as the control, so the comparison "selected strategies versus the fixed one" is measured on the same
targets, model and acceptance rule. The choice is deterministic for a given ledger state and seed.

Nothing here touches acceptance, the AST policy, isolation, budgets or the target registry.
"""

from __future__ import annotations

import hashlib
import json
import random
import re

GENES = {
    "style": ("legacy", "refine_parent", "rethink", "crossover", "minimal"),
    "parent": ("best", "curious", "random_niche", "none"),
    "inspirations": (0, 1, 2),
}
SEEDS = (
    {"style": "legacy", "parent": "best", "inspirations": 0},
    {"style": "refine_parent", "parent": "curious", "inspirations": 1},
    {"style": "rethink", "parent": "none", "inspirations": 0},
    {"style": "crossover", "parent": "random_niche", "inspirations": 2},
)
MUTATION_RATE = 0.25
MAX_SHARE = 0.35  # no strategy may take more than this share of all trials once SHARE_FROM trials exist
SHARE_FROM = 100
MAX_POPULATION = 12
STRATEGY_ID = re.compile(r"^s-[0-9a-f]{10}$")
STYLE_TEXT = {
    "refine_parent": "Start from the parent implementation below and make it faster with small, targeted changes; keep exact results.",
    "rethink": "Do not micro-optimise: choose a different algorithm or data structure than any implementation you have seen.",
    "crossover": "Combine the strongest ideas of the parent and the inspirations below into one implementation; keep exact results.",
    "minimal": "Prefer the shortest implementation that relies on the fastest allowed builtins.",
}


def valid_genome(genome: object) -> bool:
    return (isinstance(genome, dict) and set(genome) == set(GENES)
            and all(genome[key] in values and type(genome[key]) is type(values[0]) for key, values in GENES.items()))


def strategy_id(genome: dict) -> str:
    return "s-" + hashlib.sha256(json.dumps(genome, sort_keys=True).encode()).hexdigest()[:10]


def stats(entries: list[dict]) -> dict:
    """Per strategy: genome, trials and accepted, from ledger entries (failed runs are not counted)."""
    result: dict[str, dict] = {}
    for genome in SEEDS:
        result[strategy_id(genome)] = {"genome": dict(genome), "trials": 0, "accepted": 0, "accepted_total": 0, "correct": 0}
    seen: set[str] = set()  # entries are oldest first; the first accepted run of a candidate is the only novel one
    for entry in entries:
        item = entry.get("strategy")
        if not isinstance(item, dict) or not valid_genome(item.get("genome")) or item.get("id") != strategy_id(item["genome"]):
            continue
        row = result.setdefault(item["id"], {"genome": dict(item["genome"]), "trials": 0, "accepted": 0, "accepted_total": 0, "correct": 0})
        if entry.get("status") in ("accepted", "rejected"):
            row["trials"] += 1
            row["correct"] += entry.get("correctness") == "pass"
            if entry["status"] == "accepted":
                digest = entry.get("candidate_sha256")
                row["accepted_total"] += 1
                if not digest or digest not in seen:
                    row["accepted"] += 1
                if digest:
                    seen.add(digest)
    for row in result.values():
        row["accepted_per_attempt"] = round(row["accepted"] / row["trials"], 4) if row["trials"] else None
    return dict(sorted(result.items()))


def _population(summary: dict) -> dict:
    table = summary.get("strategies") if isinstance(summary, dict) else None
    population = {}
    for key, row in (table or {}).items() if isinstance(table, dict) else ():
        if isinstance(row, dict) and valid_genome(row.get("genome")) and key == strategy_id(row["genome"]):
            population[key] = {"genome": dict(row["genome"]), "trials": max(0, int(row.get("trials", 0) or 0)),
                               "accepted": max(0, int(row.get("accepted", 0) or 0))}
    for genome in SEEDS:
        population.setdefault(strategy_id(genome), {"genome": dict(genome), "trials": 0, "accepted": 0})
    for row in population.values():
        row["accepted"] = min(row["accepted"], row["trials"])
    return dict(sorted(population.items()))


def mutate(genome: dict, rng: random.Random) -> dict:
    gene = rng.choice(sorted(GENES))
    options = [value for value in GENES[gene] if value != genome[gene]]
    child = dict(genome)
    child[gene] = rng.choice(options)
    return child


def choose(summary: dict, rng: random.Random) -> dict:
    """Pick the strategy for the next experiment; may add a mutant. Returns id, genome, how it was chosen and the draws."""
    population = _population(summary)
    draws = {key: rng.betavariate(1 + row["accepted"], 1 + row["trials"] - row["accepted"]) for key, row in population.items()}
    if len(population) < MAX_POPULATION and rng.random() < MUTATION_RATE:
        best = max(population, key=lambda key: ((1 + population[key]["accepted"]) / (2 + population[key]["trials"]), key))
        child = mutate(population[best]["genome"], rng)
        key = strategy_id(child)
        how = f"mutant of {best}" if key not in population else f"mutation of {best} gave existing {key}"
        return {"id": key, "genome": child, "how": how, "population": len(population) + (key not in population)}
    total = sum(row["trials"] for row in population.values())
    eligible = [k for k in draws if total < SHARE_FROM or population[k]["trials"] <= MAX_SHARE * total] or list(draws)
    key = max(eligible, key=lambda k: (draws[k], k))
    return {"id": key, "genome": dict(population[key]["genome"]), "how": "thompson", "population": len(population),
            "draw": round(draws[key], 4)}


def seed_for(summary: dict, previous_cycle_id: object) -> random.Random:
    entries = summary.get("entries", 0) if isinstance(summary, dict) else 0
    digest = hashlib.sha256(f"{entries}:{previous_cycle_id}".encode()).hexdigest()
    return random.Random(int(digest[:16], 16))
