import unittest

from aether_lab import ledger, research, targets


def _entry(run, target, status, sha=None):
    return {"run_id": str(run), "target": target, "status": status, "candidate_sha256": sha, "speedup_min": 2.0 if status == "accepted" else None,
            "failure_class": "none", "recorded_at": f"2026-12-13T00:00:{run:02d}+00:00"}


class AuditRuleTests(unittest.TestCase):
    def test_summary_counts_distinct_accepted_candidates(self):
        sha = "a" * 64
        entries = [_entry(i, "unique_sorted", "accepted", sha) for i in range(1, 6)] + [_entry(9, "unique_sorted", "accepted", "b" * 64)]
        item = ledger._by_target(entries)["unique_sorted"]
        self.assertEqual((item["accepted"], item["distinct_accepted"]), (6, 2))
        self.assertNotIn("_accepted_shas", item)

    def test_a_target_without_any_accept_is_parked_and_repeats_are_penalised(self):
        by_target = {t: {"entries": 5, "accepted": 4, "distinct_accepted": 4, "best_speedup_min": 2.0, "since_last_accepted": 0, "recent": []}
                     for t in targets.ids()}
        by_target["uniques_in_order"] = {"entries": 40, "accepted": 0, "distinct_accepted": 0, "best_speedup_min": None,
                                         "since_last_accepted": 40, "recent": []}
        by_target["first_repeat"] = {"entries": 40, "accepted": 39, "distinct_accepted": 1, "best_speedup_min": 2.0,
                                     "since_last_accepted": 0, "recent": []}
        ranking = research.opportunities(research.analyse({"by_target": by_target}, {}))
        terms = {row["target"]: row["terms"] for row in ranking}
        self.assertEqual(terms["uniques_in_order"]["parked_penalty"], -4.0)
        self.assertEqual(terms["first_repeat"]["duplicate_penalty"], -1.5)
        self.assertNotIn(ranking[0]["target"], ("uniques_in_order", "first_repeat"))


if __name__ == "__main__":
    unittest.main()
