import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from aether_lab import ledger, research, strategy, targets
from aether_lab.agent import load_source, run_cycle, validate_source

GOOD = {
    "unique_sorted": "def unique_sorted(values):\n    return sorted(set(values))\n",
    "dedupe_stable": ("def dedupe_stable(values):\n    seen = set()\n    result = []\n    for value in values:\n"
                      "        if value not in seen:\n            seen.add(value)\n            result.append(value)\n    return result\n"),
    "count_distinct": "def count_distinct(values):\n    return len(set(values))\n",
}


def summary(**per_target):
    return {"entries": sum(v.get("entries", 0) for v in per_target.values()), "by_target": per_target}


def stats(entries=0, accepted=0, best=None, since=None, recent=()):
    return {"entries": entries, "accepted": accepted, "best_speedup_min": best,
            "since_last_accepted": entries - accepted if since is None else since, "recent": list(recent)}


class RegistryTests(unittest.TestCase):
    def test_registry_is_complete_and_baselines_meet_their_own_contract(self):
        self.assertEqual(targets.validate_registry(), [])
        self.assertGreaterEqual(len(targets.ids()), 3)
        for target in targets.REGISTRY.values():
            baseline = load_source(target.baseline_source(), target)
            for fixture in list(target.fixtures) + [(5, 1, 5, -3, 1)]:
                self.assertEqual(baseline(list(fixture)), target.reference(list(fixture)), target.id)

    def test_unknown_or_malformed_target_ids_are_refused(self):
        for bad in ("nope", "../x", "Unique", "", "a b"):
            with self.assertRaises(KeyError):
                targets.get(bad)

    def test_each_policy_accepts_its_reference_solution_and_rejects_foreign_code(self):
        for target_id, source in GOOD.items():
            validate_source(source, targets.get(target_id))
        with self.assertRaises(ValueError):  # a solution for another target is not accepted under this contract
            validate_source(GOOD["unique_sorted"], targets.get("count_distinct"))
        with self.assertRaises(ValueError):
            validate_source(GOOD["count_distinct"].replace("count_distinct", "dedupe_stable"), targets.get("dedupe_stable"))
        with self.assertRaises(ValueError):  # sorted is not allowed for dedupe_stable
            validate_source("def dedupe_stable(values):\n    return sorted(values)\n", targets.get("dedupe_stable"))
        with self.assertRaises(ValueError):  # seen.add is not allowed for unique_sorted
            validate_source("def unique_sorted(values):\n    seen = set()\n    seen.add(1)\n    return sorted(seen)\n")
        for hostile in ("def count_distinct(values):\n    return __import__('os')\n",
                        "def count_distinct(values):\n    return open('x')\n",
                        "def count_distinct(values):\n    return values.__class__\n"):
            with self.assertRaises(ValueError):
                validate_source(hostile, targets.get("count_distinct"))

    def test_builtins_are_limited_to_what_the_policy_calls(self):
        namespace = targets.get("count_distinct").safe_builtins()
        self.assertEqual(set(namespace), {"set", "list", "len", "int"})

    def test_contract_prompt_names_the_function_and_identifiers(self):
        text = targets.get("dedupe_stable").contract_prompt()
        self.assertIn("dedupe_stable", text)
        self.assertIn("seen.add", text)
        self.assertNotIn("unique_sorted", text)


class SelectionTests(unittest.TestCase):
    def rank(self, data, previous=None):
        return research.opportunities(research.analyse(data, previous or {}))

    def test_without_any_experience_the_registry_order_decides(self):
        ranking = self.rank({})
        self.assertEqual([row["target"] for row in ranking], targets.ids())

    def test_untried_targets_are_preferred_over_a_target_with_history(self):
        ranking = self.rank(summary(unique_sorted=stats(6, 4, 48.0)))
        self.assertNotEqual(ranking[0]["target"], "unique_sorted")

    def test_the_previous_target_is_not_repeated_while_others_are_equal(self):
        ranking = self.rank({}, {"target": "unique_sorted"})
        self.assertEqual(ranking[0]["target"], "dedupe_stable")

    def test_a_saturated_target_is_deprioritised(self):
        data = summary(unique_sorted=stats(5, 4, 48.0), dedupe_stable=stats(2, 1, 20.0), count_distinct=stats(2, 1, 20.0))
        self.assertEqual(self.rank(data)[-1]["target"], "unique_sorted")

    def test_a_stagnating_target_is_deprioritised_but_not_removed(self):
        data = summary(unique_sorted=stats(4, 0, None, 4), dedupe_stable=stats(4, 1, 5.0, 1), count_distinct=stats(4, 1, 5.0, 1))
        ranking = self.rank(data)
        self.assertEqual(ranking[-1]["target"], "unique_sorted")
        self.assertIn("unique_sorted", [row["target"] for row in ranking])
        self.assertLess(ranking[-1]["terms"]["stagnation_penalty"], 0)

    def test_a_target_that_keeps_failing_after_early_accepts_is_deprioritised(self):
        data = summary(count_distinct=stats(31, 2, 46.0, 20), unique_sorted=stats(5, 3, 55.0, 0))
        row = next(r for r in self.rank(data) if r["target"] == "count_distinct")
        self.assertLess(row["terms"]["futility_penalty"], 0)
        self.assertNotEqual(self.rank(data)[0]["target"], "count_distinct")

    def test_selection_is_deterministic_and_explains_itself(self):
        data = summary(unique_sorted=stats(3, 2, 40.0))
        first, second = research.decide(data, {}), research.decide(data, {})
        self.assertEqual(first[2], second[2])
        decision = first[2]
        self.assertEqual(decision["target"], decision["ranking"][0]["target"])
        self.assertEqual(set(decision["ranking"][0]["terms"]), {"exploration", "unproven", "headroom", "repeat_penalty",
                                                                "stagnation_penalty", "futility_penalty", "saturation_penalty", "parked_penalty", "duplicate_penalty"})

    def test_a_broken_or_hostile_summary_means_no_experience(self):
        with tempfile.TemporaryDirectory() as directory:
            for text in ("", "not json", "[1]", '{"by_target": 3}'):
                path = Path(directory, "s.json")
                path.write_text(text)
                self.assertEqual(research.load_summary(path), {})
            self.assertEqual(research.load_summary(Path(directory, "missing.json")), {})
            self.assertEqual(research.load_summary(None), {})
        hostile = {"by_target": {"unique_sorted": {"entries": "x"}}}
        with self.assertRaises(ValueError):
            research.analyse(hostile, {})

    def test_unknown_targets_in_the_summary_are_ignored(self):
        data = summary(ghost=stats(9, 9, 99.0), unique_sorted=stats(1, 1, 3.0))
        self.assertEqual({row["target"] for row in self.rank(data)}, set(targets.ids()))


class PlanningTests(unittest.TestCase):
    def test_hypotheses_rotate_with_experience(self):
        target = targets.get("dedupe_stable")
        first = research.hypothesis(target, {"entries": 0, "accepted": 0})
        later = research.hypothesis(target, {"entries": 1, "accepted": 1})
        self.assertNotEqual(first["statement"], later["statement"])
        self.assertTrue(first["id"].endswith("h1") and later["id"].endswith("h2"))

    def test_experiment_kind_follows_the_previous_report_of_the_same_target_only(self):
        target = targets.get("unique_sorted")
        hyp = research.hypothesis(target, {"entries": 2, "accepted": 1})
        bad = {"correctness": "fail"}
        self.assertEqual(research.plan(target, bad, "unique_sorted", hyp)[0], "correctness")
        self.assertEqual(research.plan(target, {"correctness": "pass", "performance_gate": "slow"}, "unique_sorted", hyp)[0], "performance")
        self.assertEqual(research.plan(target, bad, "dedupe_stable", hyp)[0], "explore")  # feedback is about another target
        fresh = research.hypothesis(target, {"entries": 0, "accepted": 0})
        self.assertEqual(research.plan(target, {}, None, fresh)[0], "first")
        task = research.plan(target, bad, "unique_sorted", hyp)[1]
        self.assertIn("unique_sorted", task)
        self.assertIn("Hypothesis to test", task)

    def test_next_choice_counts_the_experiment_just_run(self):
        others = {name: stats(1, 1, 30.0) for name in targets.ids() if name != "unique_sorted"}  # whatever the registry holds
        data = summary(unique_sorted=stats(2, 2, 48.0), **others)
        choice = research.next_plan(data, {"status": "accepted", "min_speedup": 50.0}, "unique_sorted")
        self.assertIn(choice["next_target"], set(others))
        self.assertEqual(data["by_target"]["unique_sorted"]["entries"], 2)  # the input is not modified

    def test_cycle_record_lists_eleven_steps(self):
        decision = research.decide({}, {})[2]
        record = research.cycle_record(decision, {"status": "accepted", "correctness": "pass", "benchmark": {}},
                                       None, {"next_target": "dedupe_stable"})
        self.assertEqual([step["n"] for step in record["steps"]], list(range(1, 12)))
        self.assertEqual(record["outcome"], "accepted")
        failed = research.cycle_record(decision, None, "RuntimeError", None)
        self.assertEqual(failed["outcome"], "error")
        self.assertEqual(failed["steps"][5]["status"], "failed")


class LedgerPerTargetTests(unittest.TestCase):
    def entry(self, run_id, target, status, speed=None):
        data = {"schema": ledger.ENTRY_SCHEMA, "run_id": run_id, "cycle": 1, "recorded_at": f"2026-12-12T00:00:{run_id[-2:]}+00:00",
                "target": target, "task_kind": "explore", "status": status, "correctness": "pass" if status != "failed" else "none",
                "baseline_sha256": None, "candidate_sha256": None, "speedup_median": speed, "speedup_min": speed, "noise": 0.01,
                "spread": 0.01, "benchmark_verdict": "accepted" if status == "accepted" else "rejected", "benchmark_reasons": [],
                "failure_class": "none", "failure_reason": "", "stop_reason": "", "api": {}, "api_status_counts": {}}
        source = None
        if status == "accepted":
            source = GOOD[target]
            import hashlib
            data["candidate_sha256"] = hashlib.sha256(source.encode()).hexdigest()
        return data, source

    def test_summary_has_per_target_experience_that_selection_can_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for number, (target, status, speed) in enumerate([("unique_sorted", "accepted", 40.0), ("dedupe_stable", "rejected", None),
                                                              ("dedupe_stable", "accepted", 12.0), ("count_distinct", "failed", None)], start=10):
                entry, source = self.entry(f"1{number}", target, status, speed)
                self.assertEqual(ledger.append(root, entry, source), "added")
            data = json.loads((root / "summary.json").read_text())
        by_target = data["by_target"]
        self.assertEqual(by_target["dedupe_stable"]["entries"], 2)
        self.assertEqual(by_target["dedupe_stable"]["accepted"], 1)
        self.assertEqual(by_target["dedupe_stable"]["best_speedup_min"], 12.0)
        self.assertEqual(by_target["dedupe_stable"]["since_last_accepted"], 0)
        self.assertEqual(by_target["count_distinct"]["failed"], 1)
        ranking = research.opportunities(research.analyse(data, {}))
        self.assertEqual(len(ranking), len(targets.ids()))

    def test_entry_target_comes_from_the_decision_and_is_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "task-decision.json").write_text(json.dumps({"target": "count_distinct", "decision": "first",
                                                                "hypothesis": {"statement": "x" * 500}}))
            entry, _ = ledger.build_entry(root, "123")
            self.assertEqual(entry["target"], "count_distinct")
            self.assertLessEqual(len(entry["hypothesis"]), 200)
            (root / "task-decision.json").write_text(json.dumps({"target": "../evil"}))
            entry, _ = ledger.build_entry(root, "124")
            self.assertEqual(entry["target"], "unique_sorted")
        bad, _ = self.entry("150", "unique_sorted", "rejected")
        bad["target"] = "../evil"
        self.assertTrue(any("target" in error for error in ledger.validate_entry(bad)))


class EndToEndTests(unittest.TestCase):
    def test_every_target_runs_through_the_isolated_cycle(self):
        for target_id, source in GOOD.items():
            target = targets.get(target_id)
            with tempfile.TemporaryDirectory() as directory:
                report = run_cycle(lambda _s, _t, source=source: source, Path(directory), "task", target=target)
            self.assertEqual(report["target"], target_id)
            self.assertEqual(report["correctness"], "pass", target_id)
            self.assertTrue(report["isolation"]["verified_by_parent"], target_id)
            self.assertEqual(report["status"], "accepted", (target_id, report["performance_gate"]))

    def test_a_candidate_for_the_wrong_contract_is_not_executed_at_all(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                run_cycle(lambda _s, _t: GOOD["unique_sorted"], Path(directory), "task", target=targets.get("count_distinct"))

    def test_wrong_int_type_is_rejected_by_the_independent_check(self):
        # a list where an int is required passes syntax, fails the parent's typed comparison
        source = "def count_distinct(values):\n    return list(set(values))\n"
        with tempfile.TemporaryDirectory() as directory:
            report = run_cycle(lambda _s, _t: source, Path(directory), "task", target=targets.get("count_distinct"))
        self.assertEqual(report["status"], "rejected")
        self.assertEqual(report["correctness"], "fail")

    def test_session_writes_decision_and_the_eleven_step_record(self):
        import sys
        from unittest import mock

        from aether_lab import session

        def proposer(source, task, contract=None):
            return GOOD["unique_sorted"] if contract is None else GOOD[contract_target(contract)]

        def contract_target(contract):
            return next(name for name in GOOD if f"function {name}(" in contract)

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "out"
            summary_path = Path(directory) / "summary.json"
            summary_path.write_text(json.dumps(summary(unique_sorted=stats(5, 5, 48.0), dedupe_stable=stats(2, 1, 20.0))))
            with mock.patch.object(session, "propose_source", proposer), \
                    mock.patch.object(sys, "argv", ["session", "--output-dir", str(out), "--ledger-summary", str(summary_path)]):
                session.main()
            decision = json.loads((out / "task-decision.json").read_text())
            record = json.loads((out / "research-cycle.json").read_text())
            report = json.loads((out / "evolution-report.json").read_text())
        self.assertEqual(decision["target"], "count_distinct")  # the only untried target
        self.assertEqual(report["target"], "count_distinct")
        self.assertEqual(record["outcome"], report["status"])
        self.assertEqual(len(record["steps"]), 11)
        self.assertIn("next_target", record["next"])


if __name__ == "__main__":
    unittest.main()


class KnowledgeReuseTests(unittest.TestCase):
    def setup_dir(self, directory, source, name=None):
        import hashlib

        sha = hashlib.sha256(source.encode()).hexdigest()
        root = Path(directory)
        (root / "candidates").mkdir()
        (root / "candidates" / f"{name or sha}.py").write_text(source, encoding="utf-8")
        return root / "candidates", sha

    def data(self, sha, target="unique_sorted"):
        return {"entries": 1, "by_target": {target: {**stats(1, 1, 40.0), "best_candidate_sha256": sha}}}

    def test_a_valid_accepted_source_is_recalled_and_added_to_the_task(self):
        with tempfile.TemporaryDirectory() as directory:
            candidates, sha = self.setup_dir(directory, GOOD["unique_sorted"])
            known = research.recall(self.data(sha), targets.get("unique_sorted"), candidates)
            self.assertEqual(known["candidate_sha256"], sha)
            data = {**self.data(sha), "by_target": {**self.data(sha)["by_target"],
                                                    **{name: stats(1, 1, 5.0) for name in targets.ids() if name != "unique_sorted"}}}
            legacy = {"id": strategy.strategy_id(strategy.SEEDS[0]), "genome": dict(strategy.SEEDS[0]), "how": "test", "population": 4}
            with mock.patch.object(strategy, "choose", return_value=legacy):  # the legacy control keeps the pre-4.85 prompt
                target, task, decision = research.decide(data, {"target": "count_distinct"}, candidates)
        self.assertEqual(target.id, "unique_sorted")
        self.assertIn("Known accepted implementation", task)
        self.assertIn("return sorted(set(values))", task)
        self.assertEqual(decision["knowledge"]["candidate_sha256"], sha)

    def test_nothing_is_recalled_when_the_file_is_missing_altered_foreign_or_huge(self):
        with tempfile.TemporaryDirectory() as directory:
            candidates, sha = self.setup_dir(directory, GOOD["unique_sorted"])
            unique = targets.get("unique_sorted")
            self.assertIsNone(research.recall(self.data(sha), unique, None))
            self.assertIsNone(research.recall(self.data("0" * 64), unique, candidates))  # file missing
            self.assertIsNone(research.recall(self.data("../../etc/passwd"), unique, candidates))  # not a sha
            self.assertIsNone(research.recall({}, unique, candidates))
            (candidates / f"{sha}.py").write_text(GOOD["unique_sorted"] + "# changed\n")  # hash no longer matches
            self.assertIsNone(research.recall(self.data(sha), unique, candidates))
        with tempfile.TemporaryDirectory() as directory:
            candidates, sha = self.setup_dir(directory, GOOD["count_distinct"])
            self.assertIsNone(research.recall(self.data(sha, "unique_sorted"), targets.get("unique_sorted"), candidates))  # foreign
        with tempfile.TemporaryDirectory() as directory:
            huge = "def unique_sorted(values):\n    return sorted(set(values))\n" + "#" * 9000
            candidates, sha = self.setup_dir(directory, huge)
            self.assertIsNone(research.recall(self.data(sha), targets.get("unique_sorted"), candidates))

    def test_the_summary_names_the_best_candidate_of_each_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            helper = LedgerPerTargetTests()
            for number, speed in enumerate([10.0, 30.0, 20.0], start=20):
                entry, source = helper.entry(f"1{number}", "unique_sorted", "accepted", speed)
                entry["candidate_sha256"] = __import__("hashlib").sha256(source.encode()).hexdigest()
                ledger.append(root, entry, source)
            data = json.loads((root / "summary.json").read_text())
        self.assertEqual(data["by_target"]["unique_sorted"]["best_speedup_min"], 30.0)
        self.assertEqual(len(data["by_target"]["unique_sorted"]["best_candidate_sha256"]), 64)

    def test_workflow_fetches_only_valid_hashes_with_the_read_only_token(self):
        from tests.aether_lab.test_workflows import WORKER, step

        reading = step(WORKER, "Read the experience summary from the lab-ledger branch (read-only)")
        self.assertIn("candidates/$sha.py?ref=lab-ledger", reading)
        self.assertIn('"${#sha}" -eq 64', reading)
        self.assertIn("tr -d '0-9a-f'", reading)
