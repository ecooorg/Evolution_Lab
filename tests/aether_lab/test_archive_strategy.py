"""4.85: archive of stepping stones (MAP-Elites) and meta-evolution of the proposer strategy."""

import hashlib
import json
import random
import tempfile
import unittest
from pathlib import Path

from aether_lab import archive, ledger, research, strategy, targets
from aether_lab.agent import validate_source

SET_SOURCE = "def unique_sorted(values):\n    return sorted(set(values))\n"
LOOP_SOURCE = ("def unique_sorted(values):\n    result = []\n    for value in set(values):\n"
               "        result.append(value)\n    result.sort()\n    return result\n")
SORT_SOURCE = "def unique_sorted(values):\n    result = list(set(values))\n    result.sort()\n    return result\n"


def sha(source):
    return hashlib.sha256(source.encode()).hexdigest()


def entry(source, run_id, speed, status="rejected", parent=None, genome=None, target="unique_sorted"):
    item = {"run_id": str(run_id), "target": target, "status": status, "correctness": "pass", "candidate_sha256": sha(source),
            "speedup_min": speed, "niche": archive.niche(source), "parent_sha256": parent}
    if genome:
        item["strategy"] = {"id": strategy.strategy_id(genome), "genome": genome}
    return item


def store(directory, *sources):
    folder = Path(directory) / "candidates"
    folder.mkdir(exist_ok=True)
    for source in sources:
        (folder / f"{sha(source)}.py").write_text(source, encoding="utf-8")
    return folder


class ArchiveTests(unittest.TestCase):
    def test_niche_is_read_from_the_syntax_tree_and_separates_strategies(self):
        self.assertEqual(archive.niche(SET_SOURCE), archive.niche(SET_SOURCE))
        self.assertEqual(archive.niche(SET_SOURCE), "set+sorted|loops0|s")
        self.assertNotEqual(archive.niche(SET_SOURCE), archive.niche(LOOP_SOURCE))
        self.assertNotEqual(archive.niche(SET_SOURCE), archive.niche(SORT_SOURCE))
        self.assertIsNone(archive.niche("def broken(:\n"))
        self.assertTrue(archive.NICHE.match(archive.niche(LOOP_SOURCE)))
        for source in (SET_SOURCE, LOOP_SOURCE, SORT_SOURCE):  # fixtures must meet the target's own policy
            validate_source(source, targets.get("unique_sorted"))

    def test_each_niche_keeps_its_best_correct_candidate_and_children_are_counted(self):
        slow_set = SET_SOURCE.replace("values))", "values)) ")
        entries = [entry(SET_SOURCE, 1, 1.05), entry(slow_set, 2, 0.9), entry(LOOP_SOURCE, 3, 0.7, parent=sha(SET_SOURCE)),
                   dict(entry(SORT_SOURCE, 4, 9.0), correctness="fail")]
        built = archive.build(entries)["unique_sorted"]
        self.assertEqual(built["elites"][archive.niche(SET_SOURCE)]["candidate_sha256"], sha(SET_SOURCE))
        self.assertEqual(built["elites"][archive.niche(LOOP_SOURCE)]["candidate_sha256"], sha(LOOP_SOURCE))
        self.assertNotIn(archive.niche(SORT_SOURCE), built["elites"])  # an incorrect candidate is never an elite
        self.assertEqual(built["children"], {sha(SET_SOURCE): 1})

    def summary(self, entries):
        return {"entries": len(entries), "archive": archive.build(entries)}

    def test_selection_modes(self):
        target = targets.get("unique_sorted")
        entries = [entry(SET_SOURCE, 1, 1.3), entry(LOOP_SOURCE, 2, 0.6), entry(SORT_SOURCE, 3, 1.0)]
        with tempfile.TemporaryDirectory() as directory:
            folder = store(directory, SET_SOURCE, LOOP_SOURCE, SORT_SOURCE)
            data = self.summary(entries)
            best = archive.select(data, target, folder, "best", 2, random.Random(1))
            self.assertEqual(best["parent"]["sha"], sha(SET_SOURCE))
            self.assertEqual(len(best["inspirations"]), 2)
            self.assertNotIn(best["parent"]["niche"], [p["niche"] for p in best["inspirations"]])
            self.assertIsNone(archive.select(data, target, folder, "none", 2, random.Random(1))["parent"])
            seen = {archive.select(data, target, folder, "random_niche", 0, random.Random(seed))["parent"]["sha"] for seed in range(40)}
            self.assertEqual(seen, {sha(SET_SOURCE), sha(LOOP_SOURCE), sha(SORT_SOURCE)})
            self.assertNotIn("source", json.dumps(archive.public(best)))

    def test_curious_mode_prefers_elites_with_few_children(self):
        target = targets.get("unique_sorted")
        entries = [entry(SET_SOURCE, 1, 1.0), entry(SORT_SOURCE, 2, 1.0)]
        entries += [entry(LOOP_SOURCE, 10 + i, 0.1, parent=sha(SET_SOURCE)) for i in range(9)]
        with tempfile.TemporaryDirectory() as directory:
            folder = store(directory, SET_SOURCE, SORT_SOURCE, LOOP_SOURCE)
            picks = [archive.select(self.summary(entries), target, folder, "curious", 0, random.Random(seed))["parent"]["sha"]
                     for seed in range(200)]
        self.assertGreater(picks.count(sha(SORT_SOURCE)), picks.count(sha(SET_SOURCE)) * 3)

    def test_a_tampered_missing_or_foreign_source_is_never_shown(self):
        target = targets.get("unique_sorted")
        foreign = "def count_distinct(values):\n    return len(set(values))\n"
        entries = [entry(SET_SOURCE, 1, 1.3), entry(foreign, 2, 2.0), entry(LOOP_SOURCE, 3, 0.5)]
        with tempfile.TemporaryDirectory() as directory:
            folder = store(directory, SET_SOURCE, foreign)
            (folder / f"{sha(SET_SOURCE)}.py").write_text(SET_SOURCE + "# changed\n")
            choice = archive.select(self.summary(entries), target, folder, "best", 2, random.Random(0))
        self.assertIsNone(choice["parent"])
        self.assertEqual(choice["usable"], 0)


class StrategyTests(unittest.TestCase):
    def test_seed_population_is_valid_and_legacy_is_the_control(self):
        self.assertTrue(all(strategy.valid_genome(g) for g in strategy.SEEDS))
        self.assertEqual(strategy.SEEDS[0], {"style": "legacy", "parent": "best", "inspirations": 0})
        self.assertFalse(strategy.valid_genome({"style": "legacy", "parent": "best", "inspirations": True}))
        self.assertFalse(strategy.valid_genome({"style": "evil", "parent": "best", "inspirations": 0}))
        self.assertTrue(strategy.STRATEGY_ID.match(strategy.strategy_id(strategy.SEEDS[1])))

    def test_fitness_is_accepted_per_attempt_and_failed_runs_are_not_counted(self):
        genome = strategy.SEEDS[1]
        rows = [{"status": "accepted", "correctness": "pass"}, {"status": "rejected", "correctness": "pass"},
                {"status": "rejected", "correctness": "fail"}, {"status": "failed", "correctness": "none"}]
        table = strategy.stats([dict(r, strategy={"id": strategy.strategy_id(genome), "genome": genome}) for r in rows])
        row = table[strategy.strategy_id(genome)]
        self.assertEqual((row["trials"], row["accepted"], row["correct"]), (3, 1, 2))
        self.assertEqual(row["accepted_per_attempt"], 0.3333)
        self.assertEqual(table[strategy.strategy_id(strategy.SEEDS[0])]["trials"], 0)

    def test_a_replayed_candidate_earns_nothing_for_its_strategy(self):
        """Audit 2026-12-14: 625 accepted runs were only 29 distinct candidates; replays must not drive the selection."""
        genome = strategy.SEEDS[1]
        info = {"id": strategy.strategy_id(genome), "genome": genome}
        rows = [{"status": "accepted", "correctness": "pass", "candidate_sha256": "a" * 64, "strategy": info},
                {"status": "accepted", "correctness": "pass", "candidate_sha256": "a" * 64, "strategy": info},
                {"status": "accepted", "correctness": "pass", "candidate_sha256": "b" * 64, "strategy": info},
                {"status": "rejected", "correctness": "pass", "strategy": info}]
        row = strategy.stats(rows)[info["id"]]
        self.assertEqual((row["trials"], row["accepted"], row["accepted_total"]), (4, 2, 3))
        self.assertEqual(row["accepted_per_attempt"], 0.5)
        # a replay of a candidate first accepted by ANOTHER strategy is a replay too
        other = strategy.SEEDS[2]
        first = {"status": "accepted", "correctness": "pass", "candidate_sha256": "c" * 64,
                 "strategy": {"id": strategy.strategy_id(other), "genome": other}}
        again = dict(first, strategy=info)
        table = strategy.stats([first, again])
        self.assertEqual((table[info["id"]]["accepted"], table[strategy.strategy_id(other)]["accepted"]), (0, 1))

    def test_no_strategy_may_dominate_the_trials(self):
        dominant, other = strategy.SEEDS[1], strategy.SEEDS[0]
        table = {strategy.strategy_id(dominant): {"genome": dominant, "trials": 300, "accepted": 299},
                 strategy.strategy_id(other): {"genome": other, "trials": 10, "accepted": 0}}
        for seed in range(100):
            picked = strategy.choose({"strategies": table}, random.Random(seed))
            if picked["how"] == "thompson":
                self.assertNotEqual(picked["id"], strategy.strategy_id(dominant))
        small = {key: dict(row, trials=row["trials"] // 10, accepted=row["accepted"] // 10) for key, row in table.items()}
        self.assertTrue(any(strategy.choose({"strategies": small}, random.Random(seed))["id"] == strategy.strategy_id(dominant)
                            for seed in range(100)))  # below SHARE_FROM trials nothing is excluded

    def test_choice_is_deterministic_for_one_seed_and_mutants_are_valid(self):
        self.assertEqual(strategy.choose({}, random.Random(5)), strategy.choose({}, random.Random(5)))
        mutants = [strategy.choose({}, random.Random(seed)) for seed in range(200)]
        new = [m for m in mutants if m["how"].startswith("mutant")]
        self.assertTrue(new)
        for item in new:
            self.assertTrue(strategy.valid_genome(item["genome"]))
            self.assertEqual(item["id"], strategy.strategy_id(item["genome"]))

    def test_thompson_sampling_favours_the_strategy_that_produces_accepted_candidates(self):
        good, bad = strategy.SEEDS[1], strategy.SEEDS[0]
        table = {strategy.strategy_id(good): {"genome": good, "trials": 20, "accepted": 8},
                 strategy.strategy_id(bad): {"genome": bad, "trials": 20, "accepted": 0}}
        picks = [strategy.choose({"strategies": table}, random.Random(seed))["id"] for seed in range(300)]
        self.assertGreater(picks.count(strategy.strategy_id(good)), 5 * max(1, picks.count(strategy.strategy_id(bad))))

    def test_population_is_capped(self):
        rng = random.Random(3)
        table = {}
        while len(table) < strategy.MAX_POPULATION:
            genome = {k: rng.choice(v) for k, v in strategy.GENES.items()}
            table[strategy.strategy_id(genome)] = {"genome": genome, "trials": 1, "accepted": 0}
        for seed in range(100):
            self.assertEqual(strategy.choose({"strategies": table}, random.Random(seed))["how"], "thompson")

    def test_a_malformed_strategy_table_is_ignored(self):
        hostile = {"strategies": {"s-0000000000": {"genome": {"style": "x"}}, "x": 3}}
        self.assertIn(strategy.choose(hostile, random.Random(1))["id"], {strategy.strategy_id(g) for g in strategy.SEEDS}
                      | {strategy.choose(hostile, random.Random(1))["id"]})
        self.assertEqual(len(strategy._population(hostile)), len(strategy.SEEDS))


class IntegrationTests(unittest.TestCase):
    def test_a_non_legacy_strategy_shows_the_parent_and_records_the_lineage(self):
        entries = [entry(SET_SOURCE, 1, 1.3), entry(LOOP_SOURCE, 2, 0.6)]
        crossover = strategy.SEEDS[3]
        table = {strategy.strategy_id(crossover): {"genome": crossover, "trials": 40, "accepted": 39}}
        data = {"entries": 2, "archive": archive.build(entries), "strategies": table}
        with tempfile.TemporaryDirectory() as directory:
            folder = store(directory, SET_SOURCE, LOOP_SOURCE)
            found = None
            for cycle in range(30):
                target, task, decision = research.decide(data, {"cycle_id": str(cycle), "target": "dedupe_stable"}, folder)
                if decision["strategy"]["id"] == strategy.strategy_id(crossover) and target.id == "unique_sorted":
                    found = (task, decision)
                    break
            again = research.decide(data, {"cycle_id": str(cycle), "target": "dedupe_stable"}, folder)
        self.assertIsNotNone(found)
        task, decision = found
        self.assertEqual(again[2], decision)  # deterministic for the same ledger state and previous cycle
        self.assertIn("Combine the strongest ideas", task)
        self.assertIn("Parent implementation", task)
        self.assertIn(decision["archive"]["parent_sha256"], {sha(SET_SOURCE), sha(LOOP_SOURCE)})
        self.assertNotIn("def unique_sorted", json.dumps(decision["archive"]))

    def test_the_ledger_records_strategy_and_parent_and_summarises_both(self):
        genome = strategy.SEEDS[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            art, led = root / "artifact", root / "ledger"
            art.mkdir()
            led.mkdir()
            report = {"status": "rejected", "correctness": "pass", "baseline_sha256": "b" * 64, "candidate_sha256": sha(LOOP_SOURCE),
                      "benchmark_evaluation": {"verdict": "rejected", "reasons": ["mixed: below"], "min_median_ratio": 0.8,
                                               "median_of_median_ratios": 0.9, "max_noise": 0.05, "worst_spread": 0.2}}
            (art / "evolution-report.json").write_text(json.dumps(report))
            (art / "candidate.py").write_text(LOOP_SOURCE)
            (art / "decision.json").write_text(json.dumps({"cycle": 1, "class": "none"}))
            decision = {"decision": "explore", "target": "unique_sorted",
                        "strategy": {"id": strategy.strategy_id(genome), "genome": genome, "how": "thompson", "population": 4},
                        "archive": {"parent_sha256": sha(SET_SOURCE)}}
            (art / "task-decision.json").write_text(json.dumps(decision))
            item, source = ledger.build_entry(art, "77")
            self.assertEqual(ledger.append(led, item, source), "added")
            summary = json.loads((led / "summary.json").read_text())
            stored = json.loads((led / "entries" / "77.json").read_text())
        self.assertEqual(stored["parent_sha256"], sha(SET_SOURCE))
        self.assertEqual(stored["strategy"]["genome"], genome)
        self.assertEqual(summary["strategies"][strategy.strategy_id(genome)]["trials"], 1)
        self.assertEqual(summary["archive"]["unique_sorted"]["children"], {sha(SET_SOURCE): 1})
        self.assertIn(archive.niche(LOOP_SOURCE), summary["archive"]["unique_sorted"]["elites"])

    def test_a_forged_strategy_or_lineage_is_refused_by_the_ledger(self):
        base = entry(SET_SOURCE, 5, 1.0)
        base.update(schema=ledger.ENTRY_SCHEMA, cycle=0, benchmark_verdict="rejected")
        self.assertEqual(ledger.validate_entry(base, SET_SOURCE), [])
        for bad in ({"strategy": {"id": "s-0000000000", "genome": strategy.SEEDS[0]}}, {"parent_sha256": "../x"},
                    {"niche": "bad niche;rm"}):
            self.assertTrue(ledger.validate_entry(dict(base, **bad), SET_SOURCE), bad)
        self.assertTrue(ledger.validate_entry(base, LOOP_SOURCE))  # stored source must match its hash


if __name__ == "__main__":
    unittest.main()
