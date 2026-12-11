from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MIB = 1024 * 1024
DATABASE = ROOT / "aether/memory/memory.db"
GRAPH = ROOT / "aether/memory/knowledge_graph.json"

# The evolution sandbox deliberately copies the tree without aether/memory and aether/state, so
# this early-warning guard can only run in a real checkout (CI and local runs), not in the sandbox.
pytestmark = pytest.mark.skipif(
    not (DATABASE.is_file() and GRAPH.is_file()),
    reason="committed state is intentionally absent from the evolution sandbox copy",
)


def test_committed_state_stays_inside_early_warning_budget():
    # Early warning before the 8 MiB database ceiling and the 2 MiB hard graph cap are reached.
    assert DATABASE.stat().st_size <= 8 * MIB
    assert GRAPH.stat().st_size <= int(1.5 * MIB)
