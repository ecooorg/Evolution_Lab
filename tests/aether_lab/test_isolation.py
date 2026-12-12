import sys
import tempfile
import unittest
from pathlib import Path

from aether_lab import isolation
from aether_lab.agent import run_cycle, validate_source

FAST = isolation.Limits(wall_seconds=10, cpu_seconds=5, memory_bytes=256 * 1024 * 1024)


def child(script: str, limits: isolation.Limits = FAST) -> dict:
    return isolation.run_child({}, limits=limits, command=[sys.executable, "-c", script])


class SourceLimits(unittest.TestCase):
    def test_oversized_and_binary_sources_are_rejected_before_parsing(self):
        with self.assertRaises(isolation.IsolationError):
            isolation.check_source_size("x = 1\n" * 2000)
        with self.assertRaises(isolation.IsolationError):
            isolation.check_source_size("x" * (isolation.MAX_SOURCE_BYTES + 1))
        with self.assertRaises(isolation.IsolationError):
            isolation.check_source_size("def unique_sorted(values):\n    return values\x00")
        with self.assertRaises(isolation.IsolationError):
            validate_source("#" * (isolation.MAX_SOURCE_BYTES + 1))
        isolation.check_source_size("def unique_sorted(values):\n    return sorted(set(values))\n")


class ChildLimits(unittest.TestCase):
    def test_normal_child_answer_is_returned(self):
        self.assertEqual(child("print('{\"status\": \"ok\"}')"), {"status": "ok"})

    def test_infinite_loop_is_stopped_by_the_wall_clock(self):
        answer = child("while True: pass", isolation.Limits(wall_seconds=1, cpu_seconds=50, memory_bytes=256 * 1024 * 1024))
        self.assertEqual((answer["status"], answer["reason"]), ("failed", "wall_timeout"))

    def test_cpu_limit_kills_a_busy_child(self):
        answer = child("while True: pass", isolation.Limits(wall_seconds=30, cpu_seconds=1, memory_bytes=256 * 1024 * 1024))
        self.assertEqual(answer["status"], "failed")
        self.assertIn(answer["reason"], {"killed_by_limit", "wall_timeout"})

    def test_memory_bomb_fails_instead_of_exhausting_the_host(self):
        answer = child("x = bytearray(2 * 1024 ** 3)\nprint('{}')", isolation.Limits(wall_seconds=10, cpu_seconds=5, memory_bytes=200 * 1024 * 1024))
        self.assertEqual(answer["status"], "failed")
        self.assertEqual(answer["reason"], "child_error")

    def test_output_flood_is_capped(self):
        answer = child(f"import sys\nsys.stdout.write('a' * {isolation.MAX_OUTPUT_BYTES + 10})")
        self.assertEqual(answer["reason"], "output_too_large")

    def test_garbage_output_is_not_trusted(self):
        self.assertEqual(child("print('not json')")["reason"], "bad_child_output")
        self.assertEqual(child("print('[1, 2]')")["reason"], "bad_child_output")

    def test_child_gets_no_credentials_and_cannot_write_files(self):
        script = ("import os, json\n"
                  "leaked = [k for k in os.environ if any(w in k.upper() for w in ('KEY', 'TOKEN', 'SECRET', 'GEMINI'))]\n"
                  "try:\n    handle = open('out.txt', 'w'); handle.write('x'); handle.flush(); wrote = True\nexcept OSError:\n    wrote = False\n"
                  "print(json.dumps({'status': 'ok', 'leaked': leaked, 'wrote': wrote}))")
        import os
        os.environ["GEMINI_API_KEY"] = "secret-value-for-test"
        try:
            answer = child(script)
        finally:
            del os.environ["GEMINI_API_KEY"]
        self.assertEqual(answer["leaked"], [])
        self.assertFalse(answer["wrote"])

    def test_child_runs_in_a_scratch_directory_that_is_removed(self):
        answer = child("import os, json\nprint(json.dumps({'status': 'ok', 'cwd': os.getcwd()}))")
        self.assertFalse(Path(answer["cwd"]).exists())
        self.assertNotEqual(Path(answer["cwd"]), Path.cwd())


class IndependentVerification(unittest.TestCase):
    def test_hidden_fixtures_are_deterministic_and_varied(self):
        first, second = isolation.hidden_fixtures(), isolation.hidden_fixtures()
        self.assertEqual(first, second)
        self.assertIn([], first)
        self.assertTrue(any(2**31 in item for item in first))
        self.assertGreater(len({len(item) for item in first}), 4)

    def test_reference_is_sorted_unique(self):
        self.assertEqual(isolation.reference([3, 1, 3, -2]), [-2, 1, 3])

    def test_verify_outputs_catches_a_lying_child(self):
        inputs = {"a": [3, 1, 3], "b": []}
        self.assertEqual(isolation.verify_outputs(inputs, {"a": [1, 3], "b": []}), [])
        self.assertEqual(len(isolation.verify_outputs(inputs, {"a": [1, 3, 3], "b": []})), 1)
        self.assertEqual(len(isolation.verify_outputs(inputs, {"a": [1, 3]})), 1)  # missing key
        self.assertEqual(len(isolation.verify_outputs(inputs, {"a": [1, 3], "b": [], "c": []})), 1)  # extra key
        self.assertEqual(len(isolation.verify_outputs(inputs, {"a": [1.0, 3.0], "b": []})), 1)  # wrong type
        self.assertEqual(len(isolation.verify_outputs(inputs, {"a": [True, 3], "b": []})), 1)
        self.assertEqual(len(isolation.verify_outputs(inputs, "ok")), 1)

    def test_a_candidate_that_is_wrong_only_on_a_hidden_input_is_rejected(self):
        source = ("def unique_sorted(values):\n    result = []\n    for value in values:\n"
                  "        if value not in result:\n            if value not in [2147483648]:\n                result.append(value)\n"
                  "    result.sort()\n    return result\n")
        with tempfile.TemporaryDirectory() as directory:
            report = run_cycle(lambda _s, _t: source, Path(directory))
        self.assertEqual(report["status"], "rejected")
        self.assertEqual(report["correctness"], "fail")
        self.assertTrue(any(str(item["fixture_index"]).startswith("hidden_") for item in report["mismatches"]))
        self.assertFalse(report["isolation"]["verified_by_parent"])

    def test_a_good_candidate_is_verified_by_the_parent(self):
        source = "def unique_sorted(values):\n    return sorted(set(values))\n"
        with tempfile.TemporaryDirectory() as directory:
            report = run_cycle(lambda _s, _t: source, Path(directory))
        self.assertEqual(report["status"], "accepted")
        self.assertTrue(report["isolation"]["verified_by_parent"])
        self.assertEqual(report["isolation"]["process"], "separate")
        self.assertGreater(report["isolation"]["independent_inputs"], 30)

    def test_the_parent_process_never_executes_the_candidate(self):
        marker = "def unique_sorted(values):\n    return sorted(set(values))\n"
        import aether_lab.agent as agent
        calls = []
        original = agent.load_source
        agent.load_source = lambda source, target=None: calls.append(source) or original(source, target)
        try:
            with tempfile.TemporaryDirectory() as directory:
                run_cycle(lambda _s, _t: marker, Path(directory))
        finally:
            agent.load_source = original
        self.assertTrue(all(marker != source for source in calls))  # only the trusted baseline is executed in the parent


if __name__ == "__main__":
    unittest.main()
