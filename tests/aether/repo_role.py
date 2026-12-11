"""Repository-role helpers for tests shared between production and the evolution lab.

Some tests assert the exact text of production-only workflows. The isolated lab has its own
workflow set, so those tests do not apply there. A test is skipped ONLY when the lab marker
workflow exists and the production evolution workflow is absent; in production neither
condition holds, so nothing is ever skipped there.
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_WORKFLOWS = ROOT / ".github" / "workflows"
IS_LAB = (_WORKFLOWS / "lab-session-worker.yml").is_file() and not (
    _WORKFLOWS / "aether_test_evolution.yml"
).is_file()

production_workflow_only = pytest.mark.skipif(
    IS_LAB, reason="asserts production-only workflow text; the isolated lab has its own workflows"
)
