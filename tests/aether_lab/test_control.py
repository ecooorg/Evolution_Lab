import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aether_lab import control

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
ACCEPTED = {"status": "accepted", "candidate_sha256": "aaa"}


def step(state, **overrides):
    arguments = dict(tests_ok=True, experiment_ok=True, upload_ok=True, report=ACCEPTED, error=None, now=NOW,
                     deadline=NOW + timedelta(hours=1), max_experiments=10, previous_expected=False, restored=True)
    arguments.update(overrides)
    return control.decide(state, **arguments)


def failure(message, error_type="RuntimeError"):
    return {"experiment_ok": False, "report": None, "error": {"error_type": error_type, "message": message}}


class ClassificationTests(unittest.TestCase):
    def test_http_codes_are_split_into_temporary_and_critical(self):
        for code in (429, 500, 503):
            self.assertEqual(control.classify_failure("RuntimeError", f"key1:HTTP_{code}")[0], "temporary")
        for code in (400, 401, 403, 404):
            self.assertEqual(control.classify_failure("RuntimeError", f"key1:HTTP_{code}")[0], "critical")
        self.assertEqual(control.classify_failure("RuntimeError", "key1:HTTP_429, key2:HTTP_404")[0], "critical")

    def test_network_missing_key_policy_rejection_and_unknown(self):
        self.assertEqual(control.classify_failure("RuntimeError", "key1:URLError")[0], "temporary")
        self.assertEqual(control.classify_failure("RuntimeError", "No Gemini key is configured; set it")[0], "critical")
        self.assertEqual(control.classify_failure("ValueError", "candidate references a name outside the lab's safe subset")[0], "experimental")
        self.assertEqual(control.classify_failure("KeyError", "x")[0], "system")


class DecisionTests(unittest.TestCase):
    def test_accepted_experiment_continues_and_resets_counters(self):
        state, decision = step(control.empty_state())
        self.assertTrue(decision["continue"])
        self.assertEqual((state["cycle"], state["consecutive_system_errors"]), (1, 0))

    def test_three_consecutive_system_errors_stop_the_session(self):
        state = control.empty_state()
        for index, kind in enumerate(("KeyError", "IndexError", "TypeError")):
            state, decision = step(state, **failure("boom", kind))
            self.assertEqual(decision["continue"], index < 2)
        self.assertEqual(decision["stop_reason"], "three_consecutive_system_errors")

    def test_the_same_system_error_twice_is_not_repeated_a_third_time(self):
        state, decision = step(control.empty_state(), **failure("boom", "KeyError"))
        self.assertTrue(decision["continue"])
        _, decision = step(state, **failure("boom", "KeyError"))
        self.assertEqual(decision["stop_reason"], "repeated_same_failure")

    def test_success_between_errors_resets_the_counter(self):
        state = control.empty_state()
        state, _ = step(state, **failure("a", "KeyError"))
        state, _ = step(state, **failure("b", "IndexError"))
        state, _ = step(state)
        state, decision = step(state, **failure("c", "KeyError"))
        self.assertTrue(decision["continue"])
        self.assertEqual(state["consecutive_system_errors"], 1)

    def test_critical_errors_stop_at_once_and_auth_errors_notify_the_owner(self):
        _, decision = step(control.empty_state(), **failure("key1:HTTP_404"))
        self.assertEqual((decision["continue"], decision["notify_owner"]), (False, False))
        _, decision = step(control.empty_state(), **failure("key1:HTTP_403"))
        self.assertEqual((decision["continue"], decision["notify_owner"]), (False, True))

    def test_temporary_errors_may_repeat_but_only_three_times(self):
        state = control.empty_state()
        for index in range(3):
            state, decision = step(state, **failure("key1:HTTP_429"))
            self.assertEqual(decision["continue"], index < 2)
        self.assertEqual(decision["stop_reason"], "three_consecutive_system_errors")

    def test_an_identical_rejected_candidate_twice_in_a_row_is_not_repeated_again(self):
        rejected = {"status": "rejected", "candidate_sha256": "same"}
        state, decision = step(control.empty_state(), report=rejected)
        self.assertTrue(decision["continue"])
        state, decision = step(state, report=rejected)
        self.assertEqual((decision["continue"], decision["stop_reason"]), (False, "repeated_same_failure"))
        state, decision = step(control.empty_state(), report=rejected)
        state, decision = step(state, report={"status": "rejected", "candidate_sha256": "other"})
        self.assertTrue(decision["continue"])

    def test_failed_regression_tests_missing_report_and_failed_upload_stop_or_count(self):
        _, decision = step(control.empty_state(), tests_ok=False, experiment_ok=False, report=None)
        self.assertEqual(decision["stop_reason"], "regression_tests_failed")
        state, decision = step(control.empty_state(), report=None)
        self.assertEqual((decision["outcome"], state["consecutive_system_errors"]), ("report_missing", 1))
        _, decision = step(control.empty_state(), upload_ok=False)
        self.assertEqual(decision["stop_reason"], "artifact_upload_failed")

    def test_experiment_failure_is_never_treated_as_success(self):
        _, decision = step(control.empty_state(), **failure("x", "KeyError"))
        self.assertEqual(decision["outcome"], "experiment_failed")
        self.assertNotEqual(decision["class"], "none")

    def test_budget_and_deadline_stop_the_session(self):
        state = {**control.empty_state(), "total_experiments": 9}
        _, decision = step(state, max_experiments=10)
        self.assertEqual(decision["stop_reason"], "max_experiments_reached")
        _, decision = step(control.empty_state(), deadline=NOW)
        self.assertEqual(decision["stop_reason"], "duration_elapsed")

    def test_missing_previous_state_stops_instead_of_guessing_the_budget(self):
        _, decision = step(control.empty_state(), previous_expected=True, restored=False)
        self.assertEqual(decision["stop_reason"], "state_not_restored")
        _, decision = step(control.empty_state(), previous_expected=False, restored=False)
        self.assertTrue(decision["continue"])


class StateRestoreTests(unittest.TestCase):
    def test_state_round_trips_and_corrupt_files_are_not_trusted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(control.load_state(root), (control.empty_state(), False))
            state, _ = step(control.empty_state())
            (root / "session-state.json").write_text(json.dumps(state), encoding="utf-8")
            restored, ok = control.load_state(root)
            self.assertTrue(ok)
            self.assertEqual(restored["cycle"], 1)
            (root / "session-state.json").write_text("{not json", encoding="utf-8")
            self.assertFalse(control.load_state(root)[1])
            (root / "session-state.json").write_text(json.dumps({"schema": "other"}), encoding="utf-8")
            self.assertFalse(control.load_state(root)[1])

    def test_history_is_bounded(self):
        state = control.empty_state()
        for _ in range(40):
            state, _ = step(state, max_experiments=1000)
        self.assertLessEqual(len(state["history"]), control.HISTORY_LIMIT)


if __name__ == "__main__":
    unittest.main()
