"""Sanitized deterministic compatibility corpus for generated patch formats."""
import pytest

from aether.core.patch_ingestion import extract_candidate_patch

TARGET = "src/analysis-demo.ts"
VALID = "--- a/src/analysis-demo.ts\n+++ b/src/analysis-demo.ts\n@@ -1 +1 @@\n-old\n+new\n"

# Sanitized historical failure shapes; each fixture has an explicit disposition.
PATCH_FORMAT_CORPUS = [
    ("unified_single_file", VALID, True),
    ("hunk_only", "@@ -1 +1 @@\n-old\n+new\n", True),
    ("code_fence", "\x60\x60\x60diff\n" + VALID + "\x60\x60\x60", True),
    ("workspace_prefix", VALID.replace("a/src/", "a/workspace/src/").replace("b/src/", "b/workspace/src/"), True),
    ("repo_prefix", VALID.replace("a/src/", "a/repo/src/").replace("b/src/", "b/repo/src/"), True),
    ("git_header_prefix", "diff --git a/workspace/src/analysis-demo.ts b/workspace/src/analysis-demo.ts\n" + VALID, True),
    ("context_drift", VALID.replace("-old", "-stale-context"), True),
    ("multi_file", VALID + VALID.replace("analysis-demo", "analysis-other"), False),
    ("duplicate_paths", VALID.replace("--- a/", "--- a/src/analysis-demo.ts\n--- a/"), False),
    ("binary", "GIT binary patch\n", False),
    ("rename", "rename from src/analysis-demo.ts\nrename to src/analysis-new.ts\n" + VALID, False),
    ("traversal", VALID.replace("src/analysis-demo.ts", "../outside.ts"), False),
    ("absolute_path", VALID.replace("src/analysis-demo.ts", "/tmp/outside.ts"), False),
    ("unexpected_target", VALID.replace("analysis-demo", "analysis-other"), False),
    ("malformed_hunk_counts", "--- a/src/analysis-demo.ts\n+++ b/src/analysis-demo.ts\n@@ -1,4 +1,4 @@\n-old\n+new\n", False),
]


@pytest.mark.parametrize("case,patch,accepted", PATCH_FORMAT_CORPUS)
def test_patch_format_compatibility_corpus(case, patch, accepted):
    if accepted:
        assert extract_candidate_patch(patch, TARGET)
    else:
        with pytest.raises(ValueError):
            extract_candidate_patch(patch, TARGET)


def test_documented_response_wrappers_and_path_prefixes_are_normalized():
    import json

    body = VALID
    variants = [
        body,
        "\x60\x60\x60diff\n" + body + "\x60\x60\x60",
        '{"patch":' + json.dumps(body) + "}",
        {"candidates": [{"content": {"parts": [{"text": body}]}}]},
    ]
    for variant in variants:
        assert extract_candidate_patch(variant, TARGET) == body
