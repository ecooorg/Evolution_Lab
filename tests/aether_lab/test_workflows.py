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

    def test_a_normally_ended_session_hands_back_to_the_conductor_without_force(self):
        block = step(WORKER, "Hand the next session back to the conductor")
        self.assertIn("gh workflow run lab-conductor.yml", block)
        self.assertIn("-f force=false", block)
        self.assertNotIn("force=true", WORKER)
        self.assertIn("steps.continuation.outputs.notify_owner != 'true'", block)  # a stop that needs the owner stays stopped
        self.assertIn("steps.gate.outputs.active != 'true'", block)
        self.assertEqual(WORKER.count("gh workflow run lab-conductor.yml"), 1)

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


class ResearchRegistryWiringTests(unittest.TestCase):
    def test_summary_is_read_with_a_read_only_token_before_the_experiment(self):
        reading = step(WORKER, "Read the experience summary from the lab-ledger branch (read-only)")
        self.assertIn("ref=lab-ledger", reading)
        self.assertIn("continue-on-error: true", reading)
        self.assertLess(WORKER.index("Read the experience summary"), WORKER.index("Choose next task from previous evidence"))
        self.assertRegex(WORKER, r"(?s)permissions:\s+contents: read\s+actions: write")
        self.assertNotIn("contents: write", WORKER)

    def test_the_experiment_step_has_model_keys_but_no_github_token(self):
        experiment = step(WORKER, "Choose next task from previous evidence and run one experiment")
        self.assertIn("--ledger-summary aether-lab-ledger/summary.json", experiment)
        self.assertIn("GEMINI_API_KEY", experiment)
        self.assertNotIn("GH_TOKEN", experiment)
        self.assertNotIn("github.token", experiment)

    def test_the_summary_file_is_not_uploaded_as_evidence(self):
        upload = step(WORKER, "Upload cycle evidence and session state")
        self.assertIn("path: aether-lab-output/", upload)
        self.assertNotIn("aether-lab-ledger", upload)


class LedgerWorkflowTests(unittest.TestCase):
    def test_every_step_that_reads_a_shell_variable_defines_it(self):
        # 4.87 used $RUN_ID in a step without `env: RUN_ID`; every ledger run failed with "unbound variable" for 10 minutes.
        text = (ROOT / ".github/workflows/lab-ledger.yml").read_text(encoding="utf-8")
        for step in re.split(r"(?m)^      - ", text)[1:]:
            if re.search(r"\$RUN_ID|\$\{RUN_ID", step):
                self.assertRegex(step, r"(?m)^\s+RUN_ID: ", step.splitlines()[0])
