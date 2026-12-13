import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from aether_lab import ledger

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "def unique_sorted(values):\n    return sorted(set(values))\n"
SHA = hashlib.sha256(SOURCE.encode()).hexdigest()


def write_artifact(directory: Path, *, status="accepted", with_report=True, error=None, decision=None):
    if with_report:
        report = {"status": status, "correctness": "pass" if status != "failed" else "fail",
                  "baseline_sha256": "b" * 64, "candidate_sha256": SHA,
                  "benchmark_evaluation": {"verdict": "accepted" if status == "accepted" else "rejected",
                                            "reasons": [] if status == "accepted" else ["mixed: median ratio 1.010 below required 1.132"],
                                            "min_median_ratio": 40.5, "median_of_median_ratios": 200.0,
                                            "max_noise": 0.05, "worst_spread": 0.2}}
        (directory / "evolution-report.json").write_text(json.dumps(report), encoding="utf-8")
        (directory / "candidate.py").write_text(SOURCE, encoding="utf-8")
    (directory / "decision.json").write_text(json.dumps(decision or {"cycle": 3, "class": "none", "reason": "", "stop_reason": ""}), encoding="utf-8")
    (directory / "api-usage.json").write_text(json.dumps({"requests": 2, "retries": 1, "estimated_tokens": 900, "reported_total_tokens": 800, "status_counts": {"http_429": 1, "ok": 1}}), encoding="utf-8")
    (directory / "task-decision.json").write_text(json.dumps({"decision": "explore"}), encoding="utf-8")
    if error:
        (directory / "experiment-error.json").write_text(json.dumps(error), encoding="utf-8")


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.artifact, self.ledger = self.root / "artifact", self.root / "ledger"
        self.artifact.mkdir()
        self.ledger.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def entry(self, run_id="1001", **kwargs):
        write_artifact(self.artifact, **kwargs)
        return ledger.build_entry(self.artifact, run_id)

    def test_accepted_run_is_stored_with_its_candidate_and_summary(self):
        entry, source = self.entry()
        self.assertEqual(ledger.append(self.ledger, entry, source), "added")
        self.assertTrue((self.ledger / "entries/1001.json").is_file())
        self.assertEqual((self.ledger / "candidates" / f"{SHA}.py").read_text(), SOURCE)
        summary = json.loads((self.ledger / "summary.json").read_text())
        self.assertEqual((summary["entries"], summary["best"]["speedup_min"], summary["api_requests_total"]), (1, 40.5, 2))

    def test_append_is_idempotent_and_never_rewrites_an_existing_entry(self):
        entry, source = self.entry()
        ledger.append(self.ledger, entry, source)
        before = (self.ledger / "entries/1001.json").read_text()
        changed = dict(entry, speedup_min=999.0)
        self.assertEqual(ledger.append(self.ledger, changed, source), "duplicate")
        self.assertEqual((self.ledger / "entries/1001.json").read_text(), before)

    def test_failed_run_without_a_report_records_class_and_reason(self):
        entry, source = self.entry(with_report=False, error={"message": "key1:HTTP_503"},
                                   decision={"cycle": 2, "class": "temporary", "reason": "http_503", "stop_reason": ""})
        self.assertEqual((entry["status"], entry["failure_class"], entry["failure_reason"]), ("failed", "temporary", "http_503"))
        self.assertIsNone(source)
        ledger.append(self.ledger, entry, source)
        self.assertEqual(json.loads((self.ledger / "summary.json").read_text())["failure_reasons"], {"http_#": 1})

    def test_a_correct_rejected_run_keeps_its_source_for_the_archive(self):
        # 4.85 (owner request): every correct candidate is a stepping stone, not only accepted ones (was: no candidate file)
        entry, source = self.entry(status="rejected")
        self.assertEqual(source, SOURCE)
        self.assertTrue(entry["niche"].startswith("set+sorted|"))
        ledger.append(self.ledger, entry, source)
        self.assertTrue((self.ledger / "candidates" / f"{SHA}.py").exists())
        summary = json.loads((self.ledger / "summary.json").read_text())
        self.assertEqual(summary["archive"]["unique_sorted"]["elites"][entry["niche"]]["candidate_sha256"], SHA)

    def test_an_incorrect_candidate_is_never_stored(self):
        entry, source = self.entry(status="rejected")
        wrong = dict(entry, correctness="fail")
        self.assertTrue(ledger.validate_entry(wrong, source))
        write_artifact(self.artifact, status="failed")
        entry, source = ledger.build_entry(self.artifact, "1002")
        self.assertIsNone(source)

    def test_schema_rejects_bad_entries(self):
        entry, source = self.entry()
        bad = [dict(entry, schema="other"), dict(entry, run_id="abc/../x"), dict(entry, status="great"),
               dict(entry, candidate_sha256="xyz"), dict(entry, speedup_min=-1), dict(entry, speedup_min=True),
               dict(entry, failure_class="weird"), dict(entry, cycle=-1)]
        for item in bad:
            self.assertTrue(ledger.validate_entry(item, source), item)
        self.assertEqual(ledger.validate_entry(entry, source), [])
        self.assertTrue(ledger.validate_entry("not an object"))

    def test_accepted_entry_needs_matching_source_and_a_passing_benchmark(self):
        entry, source = self.entry()
        self.assertTrue(ledger.validate_entry(entry, None))
        self.assertTrue(ledger.validate_entry(entry, SOURCE + "# changed\n"))
        self.assertTrue(ledger.validate_entry(dict(entry, benchmark_verdict="rejected"), source))

    def test_credential_like_text_is_refused(self):
        entry, source = self.entry()
        leaking = dict(entry, failure_reason="AIza" + "A" * 30)
        self.assertTrue(any("credential" in e for e in ledger.validate_entry(leaking, source)))
        with self.assertRaises(ValueError):
            ledger.append(self.ledger, leaking, source)
        self.assertFalse((self.ledger / "entries").exists())

    def test_oversized_entry_or_candidate_is_refused(self):
        entry, source = self.entry()
        self.assertTrue(ledger.validate_entry(dict(entry, benchmark_reasons=["x" * 30000]), source))
        self.assertTrue(ledger.validate_entry(entry, SOURCE + "#" * 9000))

    def test_summary_is_rebuilt_from_entries_and_ignores_corrupt_files(self):
        for run_id in ("1", "2"):
            entry, source = self.entry(run_id=run_id)
            ledger.append(self.ledger, entry, source)
        (self.ledger / "entries" / "9.json").write_text("{broken", encoding="utf-8")
        self.assertEqual(ledger.rebuild_summary(self.ledger)["entries"], 2)

    def test_command_line_writes_the_ledger(self):
        import subprocess, sys
        write_artifact(self.artifact)
        done = subprocess.run([sys.executable, "-m", "aether_lab.ledger", "--artifact-dir", str(self.artifact),
                               "--ledger-dir", str(self.ledger), "--run-id", "77"], cwd=ROOT, capture_output=True, text=True,
                              env={"PYTHONPATH": str(ROOT), "PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("added 77", done.stdout)


class LedgerWorkflowTests(unittest.TestCase):
    text = (ROOT / ".github/workflows/lab-ledger.yml").read_text(encoding="utf-8")
    worker = (ROOT / ".github/workflows/lab-session-worker.yml").read_text(encoding="utf-8")

    def test_ledger_writer_is_the_only_workflow_with_contents_write_and_runs_trusted_code(self):
        self.assertIn("contents: write", self.text)
        self.assertIn("ref: main", self.text)
        self.assertIn("workflow_dispatch:", self.text)
        self.assertNotIn("workflow_run:", self.text)
        self.assertIn("lab-ledger", self.text)
        for other in (ROOT / ".github/workflows").glob("lab-session-*.yml"):
            self.assertNotIn("contents: write", other.read_text(encoding="utf-8"))

    def test_ledger_writer_never_runs_candidate_code_or_receives_model_keys(self):
        self.assertNotIn("GEMINI", self.text)
        self.assertNotIn("candidate.py", self.text)
        self.assertNotIn("aether_lab.session", self.text)
        self.assertNotIn("secrets.", self.text)

    def test_worker_has_no_contents_write_and_keeps_no_git_credentials(self):
        self.assertIn("contents: read", self.worker)
        self.assertIn("persist-credentials: false", self.worker)

    def test_ledger_run_id_is_checked_to_be_a_worker_run_on_main(self):
        self.assertIn("run_id must be digits", self.text)
        self.assertIn(".github/workflows/lab-session-worker.yml main workflow_dispatch", self.text)
        self.assertLess(self.text.index("is a worker run on main"), self.text.index("Check out trusted code"))

    def test_worker_records_every_stored_artifact_in_the_ledger_without_blocking_the_session(self):
        start = self.worker.index("Record the experiment in the lab ledger")
        block = self.worker[start:self.worker.index("- name:", start + 10)]
        self.assertIn("steps.upload.outcome == 'success'", block)
        self.assertIn("continue-on-error: true", block)
        self.assertIn("gh workflow run lab-ledger.yml", block)
        self.assertGreater(start, self.worker.index("Upload cycle evidence"))

    def test_only_trusted_paths_are_committed_and_the_artifact_is_data(self):
        self.assertIn("git push -q origin HEAD:lab-ledger", self.text)
        self.assertNotIn("origin main", self.text)
        self.assertIn("--ledger-dir ../ledger", self.text)


if __name__ == "__main__":
    unittest.main()
