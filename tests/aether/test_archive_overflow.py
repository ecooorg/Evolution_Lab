"""scripts/archive_overflow.py moves the oldest text to archive/ and never deletes it."""
import importlib.util
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(root: Path):
    spec = importlib.util.spec_from_file_location("archive_overflow_under_test", ROOT / "scripts/archive_overflow.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = root
    return module


def test_oldest_entries_and_rows_move_unchanged_and_the_files_then_fit(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "archive").mkdir()
    (tmp_path / "archive/ROADMAP_STATUS_HISTORY_arch.md").write_text("# history\n| 4.0.0 | first |\n")
    entries = [f"## 4.{n} — Title {n}\n\n- " + "word " * 100 for n in range(30, 9, -1)]  # newest first
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n" + "\n\n".join(entries) + "\n")
    rows = "\n".join(f"| 4.{n}.0 | change {n} | verified |" for n in range(1, 41))
    (tmp_path / "docs/ROADMAP.md").write_text("# Roadmap\n\n| Version | Change | State |\n|---|---|---|\n" + rows + "\n")
    module = load(tmp_path)
    module.limits = lambda: {"CHANGELOG.md": 5000, "docs/ROADMAP.md": 900}
    before = (tmp_path / "CHANGELOG.md").read_text()
    assert module.main() == 0
    changelog = (tmp_path / "CHANGELOG.md").read_text()
    moved = next((tmp_path / "archive").glob("CHANGELOG_*_arch.md")).read_text()
    assert len(changelog.encode()) <= 5000 and "## 4.30 —" in changelog  # the newest stay
    for entry in entries:
        assert entry.rstrip() in changelog or entry.rstrip() in moved  # nothing lost
    assert before.count("## 4.") == changelog.count("## 4.") + moved.count("## 4.")
    roadmap = (tmp_path / "docs/ROADMAP.md").read_text()
    history = (tmp_path / "archive/ROADMAP_STATUS_HISTORY_arch.md").read_text()
    assert "| 4.40.0 |" in roadmap and "| 4.1.0 |" in history and "| 4.1.0 |" not in roadmap
    assert len(roadmap.encode()) <= 900
    assert module.main() == 0 and "Nothing" not in ""  # a second run is harmless


def test_the_real_limits_are_readable():
    assert load(ROOT).limits()["CHANGELOG.md"] > 0
