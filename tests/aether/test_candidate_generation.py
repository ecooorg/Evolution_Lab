import json
import subprocess
from pathlib import Path

import pytest

from aether.core.candidate_generation import (
    EDIT_SCHEMA, CandidateGenerationError, EditError, apply_edits, build_unified_diff,
    generate_candidate_patch, parse_edits,
)
from aether.core.evolution import _apply_candidate_patch

TARGET = "src/analysis-demo.ts"
SOURCE = "".join(f"export const value{i} = {i};\n" for i in range(30))
ROOT = Path(__file__).resolve().parents[2]


def _edit(search, replace):
    return {"edits": [{"search": search, "replace": replace}]}


def _git(args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)


def _repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / TARGET).write_text(SOURCE, encoding="utf-8")
    _git(["init", "-q"], repo)
    _git(["-c", "user.name=t", "-c", "user.email=t@example.invalid", "add", "."], repo)
    _git(["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "base"], repo)
    return repo


def test_schema_requires_edits_array():
    assert EDIT_SCHEMA["required"] == ["edits"]
    assert EDIT_SCHEMA["properties"]["edits"]["type"] == "ARRAY"


def test_parse_edits_accepts_dict_and_json_string_and_ignores_diffs():
    payload = _edit("a", "b")
    assert parse_edits(payload) == [{"search": "a", "replace": "b"}]
    assert parse_edits(json.dumps(payload)) == [{"search": "a", "replace": "b"}]
    assert parse_edits("--- a/x\n+++ b/x\n") is None
    assert parse_edits("{not json") is None
    assert parse_edits({"other": 1}) is None


@pytest.mark.parametrize("payload", [
    {"edits": []}, {"edits": "x"}, {"edits": [1]}, {"edits": [{"search": "", "replace": "x"}]},
    {"edits": [{"search": "a"}]}, {"edits": [{"search": "a", "replace": 3}]},
    {"edits": [{"search": "a", "replace": "b"}] * 9},
    {"edits": [{"search": "a" * 20_001, "replace": "b"}]},
])
def test_parse_edits_rejects_malformed(payload):
    with pytest.raises(EditError):
        parse_edits(payload)


def test_apply_edits_exact_and_error_categories():
    out = apply_edits(SOURCE, [{"search": "value3 = 3;\n", "replace": "value3 = 33;\n"}])
    assert "value3 = 33;" in out and out.count("\n") == SOURCE.count("\n")
    cases = [
        ([{"search": "missing", "replace": "x"}], "search_not_found"),
        ([{"search": "export const", "replace": "x"}], "search_ambiguous"),
        ([{"search": "value1 = 1;\nexport const value2", "replace": "x"},
          {"search": "value2 = 2;\nexport const value3", "replace": "y"}], "edits_overlap"),
        ([{"search": "value1 = 1;", "replace": "value1 = 1;"}], "no_change"),
    ]
    for edits, category in cases:
        with pytest.raises(EditError) as caught:
            apply_edits(SOURCE, edits)
        assert caught.value.category == category


def test_apply_edits_rejects_crlf_and_missing_final_newline():
    for text in ("a\r\nb\r\n", "a\nb"):
        with pytest.raises(EditError) as caught:
            apply_edits(text, [{"search": "a", "replace": "c"}])
        assert caught.value.category == "unsupported_text"


def test_local_diff_applies_with_git_in_worktree(tmp_path):
    repo = _repo(tmp_path)
    updated = apply_edits(SOURCE, [
        {"search": "value2 = 2;\n", "replace": "value2 = 22;\nexport const extra = 1;\n"},
        {"search": "value25 = 25;\n", "replace": ""},
    ])
    patch = build_unified_diff(TARGET, SOURCE, updated)
    worktree = tmp_path / "wt"
    _git(["worktree", "add", "--detach", str(worktree), "HEAD"], repo)
    _apply_candidate_patch(worktree, patch, TARGET)
    assert (worktree / TARGET).read_text(encoding="utf-8") == updated


def test_repair_loop_succeeds_on_second_attempt():
    calls = []

    def fake(prompt, deep=False, response_schema=None):
        calls.append((prompt, deep, response_schema))
        return _edit("nope", "x") if len(calls) == 1 else _edit("value4 = 4;", "value4 = 44;")

    result = generate_candidate_patch(TARGET, {"h": 1}, SOURCE, fake)
    assert result["attempts"] == 2 and result["mode"] == "search_replace"
    assert result["repair_categories"] == ["search_not_found"]
    assert "does not occur" in calls[1][0] and calls[0][1] is True and calls[0][2] is EDIT_SCHEMA
    assert "<untrusted_data" in calls[0][0] and "+export const value4 = 44;" in result["patch"]


def test_repair_loop_is_bounded_and_reports_categories():
    calls = []

    def fake(prompt, deep=False, response_schema=None):
        calls.append(prompt)
        return _edit("nope", "x")

    with pytest.raises(CandidateGenerationError) as caught:
        generate_candidate_patch(TARGET, {}, SOURCE, fake)
    assert len(calls) == 3 and caught.value.categories == ["search_not_found"] * 3
    calls.clear()
    with pytest.raises(CandidateGenerationError):
        generate_candidate_patch(TARGET, {}, SOURCE, fake, max_repairs=0)
    assert len(calls) == 1


@pytest.mark.parametrize("bad", [True, -1, 4, "2", 1.5])
def test_invalid_max_repairs_is_rejected(bad):
    with pytest.raises(ValueError):
        generate_candidate_patch(TARGET, {}, SOURCE, lambda *a, **k: {}, max_repairs=bad)


def test_transport_errors_propagate_without_retry():
    calls = []

    def fake(prompt, deep=False, response_schema=None):
        calls.append(1)
        raise TimeoutError("boom")

    with pytest.raises(TimeoutError):
        generate_candidate_patch(TARGET, {}, SOURCE, fake)
    assert len(calls) == 1


def test_legacy_unified_diff_fallback():
    updated = SOURCE.replace("value4 = 4;", "value4 = 44;")
    diff = build_unified_diff(TARGET, SOURCE, updated)
    result = generate_candidate_patch(TARGET, {}, SOURCE, lambda *a, **k: diff)
    assert result["mode"] == "unified_diff" and result["attempts"] == 1


def test_garbage_response_is_repaired_then_fails_closed():
    with pytest.raises(CandidateGenerationError) as caught:
        generate_candidate_patch(TARGET, {}, SOURCE, lambda *a, **k: "I cannot help")
    assert set(caught.value.categories) == {"invalid_patch"}


def test_patch_for_other_path_is_not_accepted_from_legacy_diff():
    other = build_unified_diff("src/other.ts", SOURCE, SOURCE.replace("value4 = 4;", "value4 = 5;"))
    with pytest.raises(CandidateGenerationError):
        generate_candidate_patch(TARGET, {}, SOURCE, lambda *a, **k: other, max_repairs=0)


def test_evolution_checks_applicability_before_baseline_sandbox():
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    apply_at = source.index("_apply_candidate_patch(worktree, patch, target)")
    baseline_at = source.index("baseline_validation=_baseline_validation_with_cache(baseline_root,head,test_mode)")
    assert apply_at < baseline_at
    assert "generate_candidate_patch(" in source
    assert "approved: " not in source.split("Generated patch path rejected")[0][-200:]


def test_type_check_failure_is_repaired_before_any_sandbox_run():
    """CG-13: diagnostics from verify_fn become a bounded, untrusted-data repair round."""
    calls = []

    def fake(prompt, **_kwargs):
        calls.append(prompt)
        replace = "const value = 1;\nconst value = 2;\n" if len(calls) == 1 else "const value = 2;\n"
        return json.dumps({"edits": [{"search": "const value = 1;\n", "replace": replace}]})

    def verify(text):
        return ["src/x.ts(2,7): TS2451: Cannot redeclare block-scoped variable 'value'."] \
            if text.count("const value") > 1 else []

    source = "const value = 1;\nexport { value };\n"
    result = generate_candidate_patch("src/x.ts", {}, source, fake, verify_fn=verify)
    assert result["attempts"] == 2 and result["repair_categories"] == ["type_check_failed"]
    assert '<untrusted_data source="typescript diagnostics">' in calls[1] and "TS2451" in calls[1]


def test_type_check_failure_exhausts_repairs_with_diagnostics():
    from aether.core.candidate_generation import CandidateGenerationError

    def fake(prompt, **_kwargs):
        return json.dumps({"edits": [{"search": "a\n", "replace": "b\n"}]})

    with pytest.raises(CandidateGenerationError) as info:
        generate_candidate_patch("src/x.ts", {}, "a\n", fake, max_repairs=1, verify_fn=lambda text: ["d" * 500] * 9)
    assert info.value.categories == ["type_check_failed", "type_check_failed"]
    assert len(info.value.diagnostics) == 5


def test_real_typescript_check_reports_only_target_errors_and_restores_the_file(tmp_path):
    import shutil
    from aether.core import evolution

    if not shutil.which("node") or not (evolution.ROOT / "node_modules/typescript/bin/tsc").is_file():
        pytest.skip("TypeScript compiler not installed")
    (tmp_path / "src").mkdir()
    (tmp_path / "tsconfig.json").write_text(
        json.dumps({"compilerOptions": {"strict": True, "types": [], "noEmit": True}, "include": ["src"]}),
        encoding="utf-8")
    original = "export const value: number = 1;\n"
    (tmp_path / "src/x.ts").write_text(original, encoding="utf-8")
    broken = evolution._typecheck_candidate(tmp_path, "src/x.ts", "const b = 1;\nconst b = 2;\nexport { b };\n")
    assert broken and all(line.startswith("src/x.ts(") and "TS2451" in line for line in broken)
    assert evolution._typecheck_candidate(tmp_path, "src/x.ts", "export const value = 2;\n") == []
    assert (tmp_path / "src/x.ts").read_text(encoding="utf-8") == original
    assert not (tmp_path / "node_modules").exists()
    assert evolution._typecheck_candidate(tmp_path, "src/x.py", "x") is None


def test_measurement_context_reaches_the_edit_prompt():
    from aether.core.e4_sandbox import METRIC_NAMES, measurement_context

    prompts = []

    def fake(prompt, **_kwargs):
        prompts.append(prompt)
        return json.dumps({"edits": [{"search": "a\n", "replace": "b\n"}]})

    generate_candidate_patch("src/x.ts", {}, "a\n", fake, context=measurement_context("M-03"))
    assert "Measurement: M-03 is measured as the wall time of one `reverse benchmark" in prompts[0]
    generate_candidate_patch("src/x.ts", {}, "a\n", fake)
    assert "Measurement:" not in prompts[1]
    assert all(measurement_context(metric) for metric in METRIC_NAMES)
    assert measurement_context("M-01") is None


def test_search_replace_generation_returns_the_updated_text():
    result = generate_candidate_patch("src/x.ts", {}, "a\n", lambda *a, **k: json.dumps(
        {"edits": [{"search": "a\n", "replace": "b\n"}]}))
    assert result["updated"] == "b\n" and result["mode"] == "search_replace"
