"""Documentation budget: stops documents from growing without bound and from going stale.

The limits sit just above the current sizes. To add text to a document that is at its limit, first remove
or condense older text in the same document (git history is the archive), then raise nothing.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIMITS = {
    "AGENTS.md": 47000,
    "NEXT.md": 40000,
    "README.md": 18000,
    "CHANGELOG.md": 25000,
    "aether/AETHER.md": 21000,
    "docs/AETHER_ARCHITECTURE.md": 9000,
    "docs/AETHER_CHAT_GUIDE.md": 2000,
    "docs/AETHER_EVOLUTION.md": 21000,
    "docs/AETHER_GROUNDING_DECISIONS.md": 11000,
    "docs/AETHER_GROUNDING_ROADMAP.md": 31000,
    "docs/AETHER_GROUNDING_SPEC.md": 20000,
    "docs/AETHER_MOTIVATION.md": 19000,
    "docs/AETHER_OPERATIONS.md": 5000,
    "docs/AETHER_TRACE_DECISIONS.md": 12000,
    "docs/AETHER_TRACE_ROADMAP.md": 34000,
    "docs/AETHER_TRACE_SCORECARD.md": 3000,
    "docs/AETHER_TRACE_SPEC.md": 24000,
    "docs/AETHER_UI.md": 3000,
    "docs/ARCHITECTURE.md": 34000,
    "docs/AUDIT.md": 43000,
    "docs/BENCHMARKS.md": 5000,
    "docs/CAPABILITIES.md": 35000,
    "docs/EXECUTION_STATE.md": 4000,
    "docs/GITHUB.md": 10000,
    "docs/INDEX.md": 4000,
    "docs/ITERATION_READINESS.md": 1000,
    "docs/MCP.md": 25000,
    "docs/PRODUCT_AND_ITERATION_PLAN.md": 1000,
    "docs/ROADMAP.md": 53000,
    "docs/SECURITY.md": 13000,
    "docs/TRACE.md": 15000,
}
MAX_CHANGELOG_ENTRY = 2500


def test_every_document_fits_its_size_limit():
    for relative, limit in LIMITS.items():
        path = ROOT / relative
        if path.exists():
            assert path.stat().st_size <= limit, f"{relative} is {path.stat().st_size} bytes, limit {limit}; for CHANGELOG.md and docs/ROADMAP.md run: python scripts/archive_overflow.py"


def test_every_docs_file_is_registered_in_the_index_and_has_a_limit():
    index = (ROOT / "docs/INDEX.md").read_text(encoding="utf-8")
    for path in sorted((ROOT / "docs").glob("*.md")):
        relative = f"docs/{path.name}"
        assert relative in index or path.name == "INDEX.md", f"{relative} is not listed in docs/INDEX.md"
        assert relative in LIMITS or path.name == "INDEX.md", f"{relative} has no size limit in test_docs_budget.py"
    nested = {p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").rglob("*.md") if p.parent != ROOT / "docs"}
    assert nested <= {"docs/research/skill-investigation.md"}, nested


def test_changelog_has_one_short_entry_per_version_and_only_4x():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.split(r"(?m)^## ", text)[1:]
    versions = []
    for entry in entries:
        title = entry.split("\n", 1)[0]
        if title.startswith("Older releases"):
            continue
        match = re.match(r"(4\.\d+)\b", title)
        assert match, f"CHANGELOG entry is not a 4.x release: {title}"
        versions.append(match.group(1))
        assert len(entry) <= MAX_CHANGELOG_ENTRY, f"CHANGELOG entry {title!r} is {len(entry)} characters"
    assert len(versions) == len(set(versions)), "duplicate CHANGELOG version"


def test_archive_is_documented_and_condensed_documents_point_to_their_originals():
    assert (ROOT / "archive/README_arch.md").exists()
    for relative in ("docs/AUDIT.md", "docs/CAPABILITIES.md", "docs/ARCHITECTURE.md"):
        original = "archive/" + relative.replace(".md", "_arch.md")
        assert original in (ROOT / relative).read_text(encoding="utf-8"), relative
        assert (ROOT / original).exists(), relative


def test_every_archive_file_carries_the_arch_suffix_and_the_freeze_rule_is_documented():
    """The archive is frozen: files keep unique names (NAME_arch.EXT) and are never edited or deleted."""
    files = [p for p in (ROOT / "archive").rglob("*") if p.is_file()]
    assert files
    for path in files:
        assert path.stem.endswith("_arch"), f"{path.relative_to(ROOT)} lacks the _arch suffix"
    for relative in ("AGENTS.md", "docs/INDEX.md"):
        text = (ROOT / relative).read_text(encoding="utf-8")
        assert "never edited or deleted" in text and "_arch" in text, relative


def test_documents_do_not_state_a_stale_product_version_as_current():
    """DOC-01/02: NEXT.md, ARCHITECTURE.md and README.md must not call an old version the current one."""
    import json
    import re
    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    short = ".".join(version.split(".")[:2])
    marker = re.compile(r"current release|semver carriers|what exists today|project status|state as of", re.IGNORECASE)
    for relative in ("NEXT.md", "docs/ARCHITECTURE.md", "README.md", "docs/ROADMAP.md"):
        for number, line in enumerate((ROOT / relative).read_text(encoding="utf-8").splitlines(), 1):
            hit = marker.search(line)
            if not hit:
                continue
            for found in re.findall(r"(?<![\w.])(\d+\.\d+(?:\.\d+)?)(?![\w.]*\d)", line[hit.start():hit.end() + 80]):
                assert found in (version, short), f"{relative}:{number} names version {found}, package.json has {version}"


def test_task_ids_have_one_ledger_in_next_md():
    """Protocol (docs/INDEX.md rule 2): ids cited elsewhere exist in NEXT.md; delivered ids are done there."""
    import re
    task_id = re.compile(r"\b(?:EV|CG|WF)-\d+\b")
    next_text = (ROOT / "NEXT.md").read_text(encoding="utf-8")
    status = {}
    for line in next_text.splitlines():
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            for found in task_id.findall(" ".join(cells[:2])):
                status.setdefault(found, cells[-1])
        elif line.startswith("- Done:"):
            for found in task_id.findall(line):
                status.setdefault(found, "done")
    for relative in ("docs/ROADMAP.md", "docs/EXECUTION_STATE.md", "docs/AETHER_EVOLUTION.md"):
        for found in sorted(set(task_id.findall((ROOT / relative).read_text(encoding="utf-8")))):
            assert found in status, f"{relative} cites {found}, which has no row or Done line in NEXT.md"
    state = (ROOT / "docs/EXECUTION_STATE.md").read_text(encoding="utf-8")
    delivered = state.split("## Delivered", 1)[1].split("\n## ", 1)[0]
    for found in sorted(set(task_id.findall(delivered))):
        assert status[found].lower().startswith("done"), f"EXECUTION_STATE lists {found} as delivered; NEXT.md says: {status[found][:40]}"


def test_review_versions_match_package_version():
    """Audit 2026-12-13: docs/INDEX.md claimed 4.18.0 for months. The review line of each map must equal package.json."""
    import json
    import re
    version = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"]
    for relative in ("AGENTS.md", "docs/INDEX.md"):
        text = (ROOT / relative).read_text(encoding="utf-8")
        found = re.findall(r"Last reviewed against product version \*\*(\d+\.\d+\.\d+)\*\*", text)
        assert found == [version], f"{relative}: {found} != {version}"
