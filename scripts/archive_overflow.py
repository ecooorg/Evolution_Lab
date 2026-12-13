"""Move the oldest CHANGELOG entries and ROADMAP version rows to archive/ until the documents fit their size limits.

Nothing is deleted: the moved text is copied unchanged. Run after a version bump when tests/aether/test_docs_budget.py reports
that CHANGELOG.md or docs/ROADMAP.md is over its limit:  python scripts/archive_overflow.py
CHANGELOG entries (``## 4.x`` headings, newest first) go to a new file archive/CHANGELOG_<oldest>_to_<newest>_arch.md; the oldest
rows of the version table (``| 4.x.0 |``) are appended to archive/ROADMAP_STATUS_HISTORY_arch.md. The newest MIN_KEEP entries and
rows stay. Exit code 0 when everything fits afterwards, 1 when it cannot be made to fit.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_KEEP = 5
MARGIN = 1500  # bytes of headroom, so the next bump does not immediately overflow again
ENTRY = re.compile(r"^## (4\.\d+)\b")
ROW = re.compile(r"^\| (4\.\d+)\.\d+ \|")


def limits() -> dict[str, int]:
    text = (ROOT / "tests/aether/test_docs_budget.py").read_text(encoding="utf-8")
    return {name: int(value) for name, value in re.findall(r'"([^"]+)":\s*(\d+)', text)}


def size(path: Path) -> int:
    return path.stat().st_size


def archive_changelog(limit: int) -> list[str]:
    path = ROOT / "CHANGELOG.md"
    if size(path) <= limit:
        return []
    lines = path.read_text(encoding="utf-8").split("\n")
    starts = [n for n, line in enumerate(lines) if ENTRY.match(line)]
    moved: list[str] = []
    while len(starts) > MIN_KEEP and len("\n".join(lines).encode()) > limit - MARGIN:
        start = starts.pop()
        moved.insert(0, "\n".join(lines[start:]).rstrip())
        lines = lines[:start]
    if not moved:
        return []
    versions = [ENTRY.match(block.split("\n", 1)[0]).group(1) for block in moved]  # type: ignore[union-attr]
    name = f"CHANGELOG_{versions[-1]}_to_{versions[0]}_arch.md"
    target = ROOT / "archive" / name
    counter = 1
    while target.exists():
        counter += 1
        target = ROOT / "archive" / name.replace("_arch.md", f"_{counter}_arch.md")
    target.write_text(f"# Changelog entries {versions[-1]} to {versions[0]} (moved from CHANGELOG.md, text unchanged)\n\n" + "\n\n".join(moved) + "\n", encoding="utf-8")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return [f"CHANGELOG.md: {len(moved)} entries -> archive/{target.name}"]


def archive_roadmap(limit: int) -> list[str]:
    path = ROOT / "docs/ROADMAP.md"
    if size(path) <= limit:
        return []
    lines = path.read_text(encoding="utf-8").split("\n")
    rows = [n for n, line in enumerate(lines) if ROW.match(line)]
    moved: list[str] = []
    while len(rows) > MIN_KEEP and len("\n".join(lines).encode()) > limit - MARGIN:
        index = rows.pop(0)  # the table is oldest first
        moved.append(lines.pop(index))
        rows = [n - 1 if n > index else n for n in rows]
    if not moved:
        return []
    history = ROOT / "archive/ROADMAP_STATUS_HISTORY_arch.md"
    history.write_text(history.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(moved) + "\n", encoding="utf-8")
    path.write_text("\n".join(lines), encoding="utf-8")
    return [f"docs/ROADMAP.md: {len(moved)} rows -> archive/{history.name}"]


def main() -> int:
    found = limits()
    report = archive_changelog(found["CHANGELOG.md"]) + archive_roadmap(found["docs/ROADMAP.md"])
    print("\n".join(report) if report else "Nothing to move.")
    fits = size(ROOT / "CHANGELOG.md") <= found["CHANGELOG.md"] and size(ROOT / "docs/ROADMAP.md") <= found["docs/ROADMAP.md"]
    return 0 if fits else 1


if __name__ == "__main__":
    sys.exit(main())
