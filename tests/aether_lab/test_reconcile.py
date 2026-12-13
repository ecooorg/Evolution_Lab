import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aether_lab import reconcile

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[2]


def run(number, minutes_ago, status="completed", conclusion="success", **extra):
    created = (NOW - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": number, "status": status, "conclusion": conclusion, "created_at": created, "head_branch": "main",
            "event": "workflow_dispatch", **extra}


class SelectTests(unittest.TestCase):
    def test_a_lost_dispatch_is_recovered_by_the_next_one_oldest_first(self):
        runs = [run(104, 1, status="in_progress", conclusion=None), run(103, 3), run(102, 5), run(101, 7)]
        # 101 was recorded; 102 and 103 lost their dispatches (cancelled by the concurrency group); 104 is the run asked for
        self.assertEqual(reconcile.select(runs, {"101"}, set(), NOW, "104"), ["102", "103", "104"])

    def test_nothing_is_selected_twice_or_for_runs_that_cannot_be_recorded(self):
        runs = [run(5, 10), run(4, 20, conclusion="cancelled"), run(3, 30, conclusion="timed_out"), run(2, 40, status="in_progress", conclusion=None),
                run(1, 50, head_branch="feature")]
        self.assertEqual(reconcile.select(runs, set(), set(), NOW, ""), ["5"])
        self.assertEqual(reconcile.select(runs, {"5"}, set(), NOW, ""), [])
        self.assertEqual(reconcile.select(runs, set(), {"5"}, NOW, ""), [])  # skipped.txt: no artifact or refused, never retried

    def test_only_recent_runs_are_reconciled_but_the_asked_run_is_always_kept(self):
        old = run(7, reconcile.WINDOW_HOURS * 60 + 5)
        self.assertEqual(reconcile.select([old], set(), set(), NOW, ""), [])
        self.assertEqual(reconcile.select([old], set(), set(), NOW, "7"), ["7"])
        self.assertEqual(reconcile.select([], set(), set(), NOW, "9"), ["9"])  # a gap in the API list does not drop it
        self.assertEqual(reconcile.select([], {"9"}, set(), NOW, "9"), [])
        self.assertEqual(reconcile.select([], set(), set(), NOW, "x; rm -rf"), [])

    def test_one_pass_is_bounded_and_the_asked_run_still_gets_in(self):
        runs = [run(1000 + i, 100 + i) for i in range(reconcile.LIMIT + 10)]
        ids = reconcile.select(runs, set(), set(), NOW, "1000")
        self.assertEqual(len(ids), reconcile.LIMIT + 1)  # the oldest LIMIT runs, then the asked run (the newest) beyond the limit
        self.assertEqual(ids[-1], "1000")
        ids = reconcile.select(runs + [run(9, 1, status="in_progress", conclusion=None)], set(), set(), NOW, "9")
        self.assertIn("9", ids)
        self.assertLessEqual(len(ids), reconcile.LIMIT + 1)

    def test_command_line_reads_the_ledger_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger"
            (ledger / "entries").mkdir(parents=True)
            (ledger / "entries" / "11.json").write_text("{}")
            (ledger / "skipped.txt").write_text("12 no-artifact\n13 refused\n")
            runs = Path(tmp) / "runs.json"
            runs.write_text(json.dumps([run(14, 5), run(13, 10), run(12, 15), run(11, 20)]))
            import io
            from contextlib import redirect_stdout
            out = io.StringIO()
            with redirect_stdout(out):
                reconcile.main(["--runs", str(runs), "--ledger-dir", str(ledger), "--input-run-id", "14", "--now", "2026-12-13T12:00:00Z"])
            self.assertEqual(out.getvalue().split(), ["14"])


class WorkflowTests(unittest.TestCase):
    def test_the_ledger_workflow_records_the_backlog_and_never_executes_candidates(self):
        text = (ROOT / ".github/workflows/lab-ledger.yml").read_text(encoding="utf-8")
        self.assertIn("python -m aether_lab.reconcile", text)
        self.assertIn("gh run download", text)
        self.assertIn("skipped.txt", text)
        self.assertIn("cancel-in-progress: false", text)
        self.assertNotRegex(text, r"aether_lab\.session|aether_lab\.agent|contents: write\n.*pull-requests")


if __name__ == "__main__":
    unittest.main()


class RetryAndPaginationTests(unittest.TestCase):
    def test_runs_are_read_from_json_lines_as_printed_by_gh_paginate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "runs.ndjson"
            lines = [json.dumps(run(i, 10 + i)) for i in range(1, 251)]  # 250 runs: three pages of 100 are read, not one
            path.write_text("\n".join(lines) + "\nnot json\n")
            runs = reconcile.read_runs(path)
            self.assertEqual(len(runs), 250)
            self.assertEqual(len(reconcile.backlog(runs, set(), set(), NOW)), 250)
            path.write_text(json.dumps([run(1, 5)]))
            self.assertEqual(len(reconcile.read_runs(path)), 1)
            self.assertEqual(reconcile.read_runs(Path(tmp) / "missing"), [])

    def test_the_backlog_beyond_one_pass_is_reported_and_continued(self):
        runs = [run(1000 + i, 100 + i) for i in range(reconcile.LIMIT + 7)]
        first = reconcile.select(runs, set(), set(), NOW, "")
        self.assertEqual(len(first), reconcile.LIMIT)
        second = reconcile.select(runs, set(first), set(), NOW, "")
        self.assertEqual(len(second), 7)
        self.assertEqual(set(first) | set(second), {str(r["id"]) for r in runs})

    def test_a_temporary_failure_is_counted_then_cleared_and_never_skipped_early(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp)
            for attempt in range(1, reconcile.MAX_ATTEMPTS):
                self.assertEqual(reconcile.bump_retry(ledger, "55"), attempt)
            self.assertEqual(reconcile.skipped_ids(ledger), set())  # still tried again
            reconcile.clear_retry(ledger, "55")
            self.assertFalse((ledger / "retries.json").exists())
            self.assertEqual(reconcile.bump_retry(ledger, "55"), 1)

    def test_after_the_last_attempt_the_run_is_written_to_skipped_and_stays_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp)
            for _ in range(reconcile.MAX_ATTEMPTS):
                reconcile.bump_retry(ledger, "56")
            self.assertEqual(reconcile.skipped_ids(ledger), {"56"})
            self.assertIn("56 retry-exhausted", (ledger / "skipped.txt").read_text())
            self.assertEqual(reconcile.select([run(56, 5)], set(), reconcile.skipped_ids(ledger), NOW, ""), [])

    def test_command_line_counts_and_clears(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(reconcile.main(["--ledger-dir", tmp, "--bump-retry", "77"]), 0)
            self.assertEqual(reconcile.load_retries(Path(tmp)), {"77": 1})
            self.assertEqual(reconcile.main(["--ledger-dir", tmp, "--clear-retry", "77"]), 0)
            self.assertEqual(reconcile.load_retries(Path(tmp)), {})
            self.assertEqual(reconcile.load_retries(Path(tmp) / "nowhere"), {})

    def test_the_workflow_reads_every_page_and_tells_a_temporary_error_from_a_missing_artifact(self):
        text = (ROOT / ".github/workflows/lab-ledger.yml").read_text(encoding="utf-8")
        self.assertIn("--paginate", text)
        self.assertNotIn("per_page=100\\' ", text)
        self.assertIn("retry_to runs.ndjson", text)
        self.assertIn("--bump-retry", text)
        self.assertIn("--clear-retry", text)
        self.assertIn("actions/runs/$id/artifacts", text)  # an absent artifact is read from the list, not guessed from a failed download
        self.assertRegex(text, r"(?s)no artifact \(never uploaded or expired\).*no-artifact")
        # a failed download alone must never write to skipped.txt
        download = text[text.index("gh run download"):text.index("refused by validation")]
        self.assertNotIn("skipped.txt", download.split("python -m aether_lab.ledger")[0])
