import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKER = (ROOT / ".github/workflows/lab-session-worker.yml").read_text(encoding="utf-8")
START = (ROOT / ".github/workflows/lab-session-start.yml").read_text(encoding="utf-8")
STOP = (ROOT / ".github/workflows/lab-session-stop.yml").read_text(encoding="utf-8")


def step(text, name):
    start = text.index(f"- name: {name}")
    nxt = text.find("\n      - name:", start + 1)
    return text[start:nxt if nxt != -1 else len(text)]


class EventDrivenWorkerTests(unittest.TestCase):
    def test_runner_never_waits(self):
        for text in (WORKER, START, STOP):
            self.assertNotRegex(text, r"(?m)^\s*(run:\s*)?sleep\b")
            self.assertNotIn("Wait configured interval", text)
        self.assertNotIn("interval_minutes", WORKER + START)
        timeout = int(re.search(r"timeout-minutes: (\d+)", WORKER).group(1))
        self.assertLessEqual(timeout, 30)

    def test_one_experiment_per_run(self):
        self.assertEqual(WORKER.count("python -m aether_lab.session"), 1)
        self.assertEqual(WORKER.count("gh workflow run lab-session-worker.yml"), 1)

    def test_decision_uses_the_experiment_result_and_runs_after_failures(self):
        block = step(WORKER, "Decide whether to continue")
        self.assertIn("always()", block)
        self.assertIn("steps.experiment.outcome", block)
        self.assertIn("steps.tests.outcome", block)
        self.assertIn("python -m aether_lab.control", block)
        self.assertNotIn("continue-on-error", block)

    def test_next_run_needs_a_continue_decision_and_a_stored_artifact(self):
        block = step(WORKER, "Dispatch the next experiment")
        self.assertIn("steps.continuation.outputs.continue == 'true'", block)
        self.assertIn("steps.upload.outcome == 'success'", block)
        self.assertLess(WORKER.index("Decide whether to continue"), WORKER.index("Upload cycle evidence"))
        self.assertLess(WORKER.index("Upload cycle evidence"), WORKER.index("Dispatch the next experiment"))

    def test_state_and_diagnostics_are_uploaded_even_after_failure(self):
        block = step(WORKER, "Upload cycle evidence")
        self.assertIn("always()", block)
        self.assertIn("aether-lab-output/", block)

    def test_session_has_a_bounded_budget_a_stop_and_one_session_at_a_time(self):
        self.assertIn("max_experiments", START)
        self.assertIn("between 1 and 200", START)
        self.assertIn("already queued or running", START)
        self.assertIn("cancel", STOP)
        self.assertIn("concurrency", WORKER)


if __name__ == "__main__":
    unittest.main()
