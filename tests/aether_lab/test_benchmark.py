import tempfile
import unittest
from pathlib import Path

from aether_lab import benchmark
from aether_lab.agent import run_cycle
from aether_lab.target import unique_sorted


class FakeClock:
    """Deterministic timer: each function call costs a scripted duration, read back by the timer."""

    def __init__(self):
        self.now = 0.0
        self.cost = 0.0

    def timer(self):
        return self.now

    def wrap(self, seconds_for_round):
        def function(values):
            self.now += seconds_for_round()
            return sorted(set(values))
        return function


def run(baseline_cost, candidate_cost, rounds=7):
    clock = FakeClock()
    sets = {"a": [1, 2, 2], "b": [3, 3, 1]}
    base = clock.wrap(baseline_cost)
    cand = clock.wrap(candidate_cost)
    return benchmark.measure(base, cand, rounds=rounds, warmup=1, timer=clock.timer, sets=sets)


class MeasureTests(unittest.TestCase):
    def test_all_three_functions_run_in_rotating_order_with_warmup(self):
        calls = []
        def make(label):
            def function(values):
                calls.append(label)
                return sorted(set(values))
            return function
        # baseline and control share one function, so distinguish by call position instead
        benchmark.measure(make("b"), make("c"), rounds=3, warmup=2, sets={"x": [1]})
        self.assertEqual(len(calls), 3 * 2 + 3 * 3)
        self.assertEqual(calls[:6], ["b", "c", "b"] * 2)  # warm-up
        timed = calls[6:]
        self.assertEqual(timed[:3], ["b", "c", "b"])      # round 1: baseline, candidate, control
        self.assertEqual(timed[3:6], ["c", "b", "b"])     # round 2 rotated
        self.assertEqual(timed[6:9], ["b", "b", "c"])     # round 3 rotated

    def test_clear_improvement_is_accepted_with_all_measurements_kept(self):
        measurement = run(lambda: 1.0, lambda: 0.5)
        verdict = benchmark.evaluate(measurement)
        # baseline and control both cost 1.0, candidate 0.5, so ratio 2.0
        self.assertEqual(verdict["verdict"], "accepted")
        self.assertAlmostEqual(verdict["min_median_ratio"], 2.0)
        self.assertEqual(len(measurement["sets"]["a"]["rounds"]), 7)

    def test_identical_implementation_is_rejected_as_noise(self):
        verdict = benchmark.evaluate(run(lambda: 1.0, lambda: 1.0))
        self.assertEqual(verdict["verdict"], "rejected")

    def test_small_improvement_below_the_minimum_is_rejected(self):
        verdict = benchmark.evaluate(run(lambda: 1.0, lambda: 0.95))
        self.assertEqual(verdict["verdict"], "rejected")
        self.assertTrue(any("below required" in reason for reason in verdict["reasons"]))

    def test_improvement_within_measured_noise_is_rejected(self):
        state = {"n": 0}
        def noisy():
            state["n"] += 1
            return 1.0 + (0.4 if state["n"] % 2 else 0.0)  # large control spread
        verdict = benchmark.evaluate(run(noisy, lambda: 0.85))
        self.assertEqual(verdict["verdict"], "rejected")

    def test_winning_on_one_set_only_is_rejected(self):
        measurement = run(lambda: 1.0, lambda: 0.5)
        measurement["sets"]["b"]["median_ratio"] = 1.0
        measurement["sets"]["b"]["win_rate"] = 0.4
        verdict = benchmark.evaluate(measurement)
        self.assertEqual(verdict["verdict"], "rejected")
        self.assertTrue(any(reason.startswith("b:") for reason in verdict["reasons"]))

    def test_a_set_without_headroom_only_needs_no_regression(self):
        """Owner decision 2026-12-14: count_distinct cannot beat the baseline on dense duplicates (ratio about 1.0)."""
        measurement = run(lambda: 1.0, lambda: 0.5)
        measurement["sets"]["b"].update(median_ratio=1.0, win_rate=0.4)  # no better, no worse
        self.assertEqual(benchmark.evaluate(measurement)["verdict"], "rejected")  # the default rule still applies everywhere
        self.assertEqual(benchmark.evaluate(measurement, ("b",))["verdict"], "accepted")

    def test_a_regression_on_a_no_headroom_set_is_still_rejected(self):
        measurement = run(lambda: 1.0, lambda: 0.5)
        measurement["sets"]["b"].update(median_ratio=0.9, win_rate=0.2)
        verdict = benchmark.evaluate(measurement, ("b",))
        self.assertEqual(verdict["verdict"], "rejected")
        self.assertTrue(any(reason.startswith("b: regression") for reason in verdict["reasons"]))

    def test_the_relaxation_does_not_cover_the_other_sets(self):
        measurement = run(lambda: 1.0, lambda: 1.0)  # no improvement anywhere
        self.assertEqual(benchmark.evaluate(measurement, ("b",))["verdict"], "rejected")
        self.assertTrue(any(reason.startswith("a:") for reason in benchmark.evaluate(measurement, ("b",))["reasons"]))

    def test_only_count_distinct_declares_a_no_headroom_set(self):
        from aether_lab import targets
        declared = {name: targets.get(name).no_regression_sets for name in targets.ids() if targets.get(name).no_regression_sets}
        self.assertEqual(declared, {"count_distinct": ("dense_duplicates",)})
        self.assertIn("dense_duplicates", benchmark.input_sets())

    def test_unstable_ratios_are_rejected(self):
        measurement = run(lambda: 1.0, lambda: 0.5)
        measurement["sets"]["a"]["ratio_spread"] = 0.9
        self.assertEqual(benchmark.evaluate(measurement)["verdict"], "rejected")

    def test_spread_is_relative_median_absolute_deviation(self):
        self.assertEqual(benchmark._spread([2.0, 2.0, 2.0]), 0.0)
        self.assertAlmostEqual(benchmark._spread([1.0, 2.0, 3.0]), 0.5)

    def test_input_sets_are_several_and_deterministic(self):
        self.assertGreaterEqual(len(benchmark.input_sets()), 3)
        self.assertEqual(benchmark.input_sets(), benchmark.input_sets())


class CycleIntegrationTests(unittest.TestCase):
    def test_real_improvement_is_accepted_and_report_keeps_every_measurement(self):
        with tempfile.TemporaryDirectory() as directory:
            report = run_cycle(lambda _s, _t: "def unique_sorted(values):\n    return sorted(set(values))\n", Path(directory))
            self.assertEqual(report["status"], "accepted")
            self.assertGreater(report["min_speedup"], 1.1)
            self.assertEqual(set(report["benchmark"]["sets"]), set(benchmark.input_sets()))

    def test_candidate_identical_to_baseline_is_not_accepted(self):
        source = Path(unique_sorted.__code__.co_filename).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            report = run_cycle(lambda _s, _t: source, Path(directory))
            self.assertEqual(report["status"], "rejected")
            self.assertNotEqual(report["performance_gate"], "pass")

    def test_wrong_output_on_a_benchmark_input_is_rejected_without_timing(self):
        wrong = "def unique_sorted(values):\n    if 1500 not in values:\n        return sorted(set(values))\n    return []\n"
        with tempfile.TemporaryDirectory() as directory:
            report = run_cycle(lambda _s, _t: wrong, Path(directory))
            self.assertEqual(report["correctness"], "fail")
            self.assertEqual(report["status"], "rejected")
            self.assertIsNone(report["benchmark"])


if __name__ == "__main__":
    unittest.main()
