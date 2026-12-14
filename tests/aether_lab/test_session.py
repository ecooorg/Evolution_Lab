import json
import tempfile
import unittest
from pathlib import Path

from unittest import mock

from aether_lab import research, session, targets


def _summary_favouring(target_id: str) -> dict:
    """Every other target is saturated and stagnating, so ``target_id`` wins the ranking even after a repeat penalty."""
    worn = {"entries": 50, "accepted": 5, "since_last_accepted": 20, "best_speedup_min": 30.0, "recent": []}
    return {"entries": 200, "by_target": {name: dict(worn) for name in targets.ids() if name != target_id}}


def _decide(report: dict | None, target_id: str):
    """The path ``session.main`` takes: load the previous report from a directory, then ``research.decide``."""
    with tempfile.TemporaryDirectory() as directory:
        if report is not None:
            Path(directory, "evolution-report.json").write_text(json.dumps(report))
        previous = research.load_previous_report(Path(directory))
    return research.decide(_summary_favouring(target_id), previous)


class SessionPlannerTests(unittest.TestCase):
    """These cover the planner that ``session.main`` really runs (``research.decide``); the old ``choose_next_task`` is gone."""

    def test_there_is_a_single_planner_and_main_uses_it(self):
        self.assertFalse(hasattr(session, "choose_next_task"))
        self.assertFalse(hasattr(session, "TASKS"))
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(session.research, "decide", wraps=research.decide) as spy, \
                mock.patch.object(session, "propose_source", side_effect=RuntimeError("stop after the decision")), \
                mock.patch("sys.argv", ["session", "--output-dir", str(Path(directory) / "out")]):
            with self.assertRaises(SystemExit):
                session.main()
            self.assertEqual(spy.call_count, 1)

    def test_missing_previous_report_starts_a_first_study(self):
        target, task, decision = _decide(None, targets.ids()[0])
        self.assertEqual(decision["decision"], "first")
        self.assertEqual(decision["target"], target.id)
        self.assertIn(target.function, task)

    def test_correctness_failure_of_the_same_target_selects_the_correctness_task(self):
        target_id = targets.ids()[0]
        report = {"cycle_id": "cycle-1", "target": target_id, "status": "rejected", "correctness": "fail", "performance_gate": "pass"}
        target, task, decision = _decide(report, target_id)
        self.assertEqual((target.id, decision["decision"], decision["previous_cycle_id"]), (target_id, "correctness", "cycle-1"))
        self.assertIn("failed correctness", task)

    def test_performance_failure_of_the_same_target_selects_the_performance_task(self):
        target_id = targets.ids()[0]
        report = {"target": target_id, "status": "rejected", "correctness": "pass", "performance_gate": "not improved by at least 5 percent"}
        target, task, decision = _decide(report, target_id)
        self.assertEqual(decision["decision"], "performance")
        self.assertIn("did not beat the performance gate", task)

    def test_accepted_candidate_selects_exploration_not_promotion(self):
        target_id = targets.ids()[0]
        report = {"cycle_id": "cycle-2", "target": target_id, "status": "accepted", "correctness": "pass", "performance_gate": "pass"}
        _target, _task, decision = _decide(report, target_id)
        self.assertEqual(decision["decision"], "explore")
        self.assertIn("no autonomous repository edits", decision["policy"])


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
