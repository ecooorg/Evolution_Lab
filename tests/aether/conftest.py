"""Session-wide isolation for Aether tests.

Set storage paths before importing product modules: their path constants are
resolved at import time. A final integrity check prevents tests from silently
modifying the checked-in memory or state snapshots.
"""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_TEST_STATE = tempfile.TemporaryDirectory(prefix="aether-pytest-")
_STATE_ROOT = Path(_TEST_STATE.name)
os.environ["AETHER_DB_PATH"] = str(_STATE_ROOT / "memory.db")
os.environ["AETHER_GRAPH_PATH"] = str(_STATE_ROOT / "knowledge_graph.json")
os.environ["AETHER_WORKSPACE_PATH"] = str(_STATE_ROOT / "workspace.json")
os.environ["AETHER_DRIVES_PATH"] = str(_STATE_ROOT / "homeostasis.json")
for _name in ("workspace.json", "homeostasis.json", "strategies.json", "knowledge_graph.json"):
    _directory = "aether/memory" if _name == "knowledge_graph.json" else "aether/state"
    _source = _REPO_ROOT / _directory / _name
    if _source.is_file():
        shutil.copy2(_source, _STATE_ROOT / _name)


def _tree_digest(path):
    digest = hashlib.sha256()
    if not path.exists():
        return digest.hexdigest()
    for item in sorted(path.rglob("*")):
        if item.is_file() and not item.is_symlink():
            digest.update(item.relative_to(path).as_posix().encode("utf-8"))
            digest.update(item.read_bytes())
    return digest.hexdigest()


@pytest.fixture(scope="session", autouse=True)
def protect_checked_in_aether_state():
    protected = (_REPO_ROOT / "aether/memory", _REPO_ROOT / "aether/state")
    before = {path: _tree_digest(path) for path in protected}
    yield
    changed = [path.relative_to(_REPO_ROOT).as_posix()
               for path in protected if _tree_digest(path) != before[path]]
    try:
        assert not changed, (
            "Aether tests modified checked-in production state: " + ", ".join(changed)
        )
    finally:
        _TEST_STATE.cleanup()
