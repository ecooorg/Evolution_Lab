import unittest

from aether_lab import agent, targets

FAST = '''def {name}(values: list[int]) -> list[int]:
    seen: set[int] = set()
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
'''


class SolvableTargetTests(unittest.TestCase):
    def test_ordered_unique_targets_accept_a_set_based_solution(self):
        for target_id in ("uniques_in_order", "elements_in_order"):
            target = targets.get(target_id)
            source = FAST.format(name=target_id)
            agent.validate_source(source, target)
            fn = agent.baseline_function(target)
            self.assertEqual(fn([3, 1, 3, 2, 1]), target.reference([3, 1, 3, 2, 1]))


if __name__ == "__main__":
    unittest.main()
