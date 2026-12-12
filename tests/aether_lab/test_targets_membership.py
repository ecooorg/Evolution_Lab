import unittest

from aether_lab import agent, isolation, targets

NEW = ("duplicates_sorted", "first_repeat", "singles_sorted", "count_repeated", "repeated_in_order")
FAST_FIRST_REPEAT = '''def first_repeat(values: list[int]) -> int:
    seen: set[int] = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            return value
    return 0
'''


class MembershipTargetTests(unittest.TestCase):
    def test_baselines_match_references_on_visible_and_hidden_inputs(self):
        inputs = [list(item) for item in targets.get("unique_sorted").fixtures] + isolation.hidden_fixtures()
        inputs += [[3, 1, 3, 2, 1, 1], [5, -5, 5, -5, 0]]
        for target_id in NEW:
            target = targets.get(target_id)
            baseline = agent.baseline_function(target)
            for values in inputs:
                self.assertEqual(baseline(list(values)), target.reference(list(values)), (target_id, values[:8]))

    def test_known_answers(self):
        sample = [3, 1, 3, 2, 1, 1, 4]
        expected = {"duplicates_sorted": [1, 3], "first_repeat": 3, "singles_sorted": [2, 4], "count_repeated": 2,
                    "repeated_in_order": [3, 1]}
        for target_id, value in expected.items():
            self.assertEqual(targets.get(target_id).reference(sample), value, target_id)

    def test_baselines_pass_their_own_policy_and_a_set_based_candidate_is_expressible(self):
        for target_id in NEW:
            agent.validate_source(targets.get(target_id).baseline_source(), targets.get(target_id))
        agent.validate_source(FAST_FIRST_REPEAT, targets.get("first_repeat"))


if __name__ == "__main__":
    unittest.main()
