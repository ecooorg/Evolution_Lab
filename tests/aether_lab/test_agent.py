import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from aether_lab.agent import run_cycle


OPTIMIZED = '''\
"""Optimized implementation used by the deterministic harness test."""


def unique_sorted(values: list[int]) -> list[int]:
    return sorted(set(values))
'''


class EvolutionAgentTests(unittest.TestCase):
    def test_correct_candidate_is_measured_and_saved_without_promotion(self):
        with tempfile.TemporaryDirectory() as directory:
            result = run_cycle(lambda _source, _task: OPTIMIZED, Path(directory))
            self.assertEqual(result["correctness"], "pass")
            self.assertEqual(result["critic"], "pass")
            self.assertFalse(result["candidate_promoted"])
            self.assertTrue((Path(directory) / "candidate.py").is_file())
            self.assertTrue((Path(directory) / "evolution-report.json").is_file())

    def test_incorrect_candidate_is_rejected(self):
        broken = "def unique_sorted(values):\n    return list(values)\n"
        with tempfile.TemporaryDirectory() as directory:
            result = run_cycle(lambda _source, _task: broken, Path(directory))
            self.assertEqual(result["status"], "rejected")
            self.assertEqual(result["correctness"], "fail")
            self.assertFalse(result["candidate_promoted"])


    def test_model_credentials_are_cleared_before_candidate_evaluation(self):
        names = (
            "GEMINI_API_KEY",
            "GEMINI_API_KEY_4",
            "GEMINI_API_KEY_5",
            "GEMINI_API_KEY_6",
            "GEMINI_API_KEY_7",
            "GEMINI_API_KEY_8",
            "GEMINI_API_KEY_9",
        )
        with patch.dict(os.environ, {name: f"test-secret-{index}" for index, name in enumerate(names)}):
            with tempfile.TemporaryDirectory() as directory:
                run_cycle(lambda _source, _task: OPTIMIZED, Path(directory))
                self.assertTrue(all(name not in os.environ for name in names))

    def test_candidate_cannot_import_or_access_runtime(self):
        unsafe = "import os\ndef unique_sorted(values):\n    return sorted(set(values))\n"
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                run_cycle(lambda _source, _task: unsafe, Path(directory))


if __name__ == "__main__":
    unittest.main()
