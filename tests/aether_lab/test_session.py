import json
import tempfile
import unittest
from pathlib import Path

from aether_lab.session import choose_next_task, TASKS


class SessionPlannerTests(unittest.TestCase):
    def test_missing_previous_report_retries_with_safe_task(self):
        with tempfile.TemporaryDirectory() as directory:
            task, decision = choose_next_task(Path(directory))
        self.assertEqual(task, TASKS["retry"])
        self.assertEqual(decision["decision"], "retry")

    def test_correctness_failure_selects_correctness_task(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "evolution-report.json").write_text(json.dumps({
                "cycle_id": "cycle-1", "status": "rejected",
                "correctness": "fail", "performance_gate": "pass"
            }))
            task, decision = choose_next_task(Path(directory))
        self.assertEqual(task, TASKS["correctness"])
        self.assertEqual(decision["decision"], "correctness")
        self.assertEqual(decision["previous_cycle_id"], "cycle-1")

    def test_performance_failure_selects_performance_task(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "evolution-report.json").write_text(json.dumps({
                "status": "rejected", "correctness": "pass",
                "performance_gate": "not improved by at least 5 percent"
            }))
            task, decision = choose_next_task(Path(directory))
        self.assertEqual(task, TASKS["performance"])

    def test_accepted_candidate_selects_exploration_not_promotion(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "evolution-report.json").write_text(json.dumps({
                "cycle_id": "cycle-2", "status": "accepted",
                "correctness": "pass", "performance_gate": "pass"
            }))
            task, decision = choose_next_task(Path(directory))
        self.assertEqual(task, TASKS["explore"])
        self.assertIn("no autonomous repository edits", decision["policy"])


if __name__ == "__main__":
    unittest.main()


class FailureEvidenceTests(unittest.TestCase):
    def test_a_failed_experiment_writes_a_classifiable_error_file_and_fails_the_run(self):
        import sys
        from unittest import mock

        from aether_lab import session

        def failing_proposer(source, task):
            raise RuntimeError("Gemini proposal failed after 2 configured key(s); sanitized attempts: key1:HTTP_503")

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "out"
            with mock.patch.object(session, "propose_source", failing_proposer), \
                    mock.patch.object(sys, "argv", ["session", "--output-dir", str(out)]):
                with self.assertRaises(SystemExit) as raised:
                    session.main()
            self.assertEqual(raised.exception.code, 1)
            error = json.loads((out / "experiment-error.json").read_text(encoding="utf-8"))
            self.assertEqual(error["error_type"], "RuntimeError")
            self.assertTrue((out / "diagnostics.jsonl").is_file())
            from aether_lab.control import classify_failure
            self.assertEqual(classify_failure(error["error_type"], error["message"])[0], "temporary")
