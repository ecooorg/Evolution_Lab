import importlib.util
import json
from pathlib import Path

CORPUS_ROOT = Path(__file__).resolve().parent / "corpus"
MINI_PROJECT = CORPUS_ROOT / "mini-project"
EXPECTED = CORPUS_ROOT / "expected"

_spec = importlib.util.spec_from_file_location(
    "aether_test_build_corpus", CORPUS_ROOT / "build_corpus.py"
)
_corpus_builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_corpus_builder)

build_corpus = _corpus_builder.build_corpus
digest_tree = _corpus_builder.digest_tree


def test_binary_header_fixtures_match_reviewed_manifest_and_repeat(tmp_path):
    expected = json.loads((EXPECTED / "binary_headers.json").read_text(encoding="utf-8"))
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"

    first = build_corpus(first_dir)
    second = build_corpus(second_dir)

    assert first == expected
    assert second == expected
    assert digest_tree(first_dir) == digest_tree(second_dir)
    assert sorted(path.name for path in first_dir.iterdir()) == [
        "sample.elf",
        "sample.exe",
        "sample.macho",
    ]


def test_generated_binary_headers_have_expected_format_signatures(tmp_path):
    build_corpus(tmp_path)
    assert (tmp_path / "sample.elf").read_bytes().startswith(b"\x7fELF")
    pe = (tmp_path / "sample.exe").read_bytes()
    assert pe.startswith(b"MZ")
    assert pe[0x80:0x84] == b"PE\0\0"
    assert (tmp_path / "sample.macho").read_bytes()[:4] == bytes.fromhex("cffaedfe")


def test_mini_project_tree_digest_matches_reviewed_value():
    expected = (EXPECTED / "mini-project.sha256").read_text(encoding="utf-8").strip()
    assert digest_tree(MINI_PROJECT) == expected


def test_mini_project_contains_nested_imports_and_duplicate_basenames():
    shared = sorted(
        path.relative_to(MINI_PROJECT).as_posix()
        for path in MINI_PROJECT.rglob("shared.ts")
    )
    assert shared == ["src/alpha/shared.ts", "src/beta/shared.ts"]

    processor = (MINI_PROJECT / "src/features/processor.ts").read_text(encoding="utf-8")
    entry = (MINI_PROJECT / "src/index.ts").read_text(encoding="utf-8")
    assert "../shared/types.js" in processor
    assert "../utils/format.js" in processor
    assert "./features/index.js" in entry
    assert len(list(MINI_PROJECT.rglob("index.ts"))) >= 4


def test_bench_scripts_are_present_but_are_not_executed_by_corpus_builder():
    bench = CORPUS_ROOT / "bench"
    assert {path.name for path in bench.glob("*.js")} == {"startup.js", "cpu.js", "io.js"}
    assert not (CORPUS_ROOT / "generated").exists()
