from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIB = 1024 * 1024


def test_committed_state_stays_inside_early_warning_budget():
    # Early warning before the 8 MiB database ceiling and the 2 MiB hard graph cap are reached.
    assert (ROOT / "aether/memory/memory.db").stat().st_size <= 8 * MIB
    assert (ROOT / "aether/memory/knowledge_graph.json").stat().st_size <= int(1.5 * MIB)
