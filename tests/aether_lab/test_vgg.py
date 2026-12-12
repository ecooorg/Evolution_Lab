import json
import tempfile
import unittest
from pathlib import Path

from aether_lab import vgg


def write(directory, name, **item):
    path = Path(directory, "entries")
    path.mkdir(exist_ok=True)
    (path / name).write_text(json.dumps(item), encoding="utf-8")


class VggTests(unittest.TestCase):
    def test_report_counts_targets_and_tries_to_first_accept(self):
        with tempfile.TemporaryDirectory() as directory:
            write(directory, "1.json", target="a", status="rejected", recorded_at="1", api={"estimated_tokens": 100})
            write(directory, "2.json", target="a", status="accepted", recorded_at="2", api={"estimated_tokens": 100})
            write(directory, "3.json", target="b", status="accepted", recorded_at="3", api={"estimated_tokens": 100})
            write(directory, "4.json", target="c", status="failed", recorded_at="4")
            Path(directory, "entries", "bad.json").write_text("{", encoding="utf-8")
            result = vgg.report(vgg.load_entries(Path(directory)))
        self.assertEqual((result["entries"], result["targets_tried"], result["targets_solved"]), (4, 3, 2))
        self.assertEqual([row["tries"] for row in result["tries_to_first_accept"]], [2, 1, None])
        self.assertEqual(result["tokens_per_accepted"], 150)
        self.assertEqual(result["mode"], "measurement")

    def test_empty_ledger(self):
        with tempfile.TemporaryDirectory() as directory:
            result = vgg.report(vgg.load_entries(Path(directory)))
        self.assertEqual(result["entries"], 0)
        self.assertIsNone(result["tokens_per_accepted"])


if __name__ == "__main__":
    unittest.main()


class InterventionTests(unittest.TestCase):
    def test_only_runs_a_person_started_are_counted_once_per_day_and_workflow(self):
        user, bot = {"type": "User", "login": "owner"}, {"type": "Bot", "login": "github-actions[bot]"}
        page = {"workflow_runs": [
            {"id": 1, "name": "lab-conductor", "created_at": "2026-12-12T10:00:00Z", "triggering_actor": user},
            {"id": 2, "name": "lab-session-worker", "created_at": "2026-12-12T10:05:00Z", "triggering_actor": bot},
            {"id": 3, "name": "lab-conductor", "created_at": "2026-12-13T09:00:00Z", "actor": user},
        ]}
        result = vgg.manual_interventions([page, page])
        self.assertEqual(result["runs_seen"], 3)
        self.assertEqual(result["manual_per_day"], {"2026-12-12": 1, "2026-12-13": 1})
        self.assertEqual(result["manual_per_workflow"], {"lab-conductor": 2})
