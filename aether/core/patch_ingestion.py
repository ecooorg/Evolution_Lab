"""Safe ingestion of Gemini candidate patch response formats."""
import json
import re
from pathlib import Path

MAX_PATCH_BYTES = 100_000
FENCE = re.compile(r"^\s*\x60{3}(?:diff|patch|text)?\s*\n([\s\S]*?)\n\x60{3}\s*$", re.IGNORECASE)


def _response_text(value):
    if isinstance(value, dict):
        if set(value) == {"patch"} and isinstance(value["patch"], str):
            return value["patch"]
        candidates = value.get("candidates")
        if isinstance(candidates, list) and len(candidates) == 1:
            candidate = candidates[0]
            content = candidate.get("content") if isinstance(candidate, dict) else None
            parts = content.get("parts") if isinstance(content, dict) else None
            if isinstance(parts, list) and len(parts) == 1 and isinstance(parts[0], dict):
                if isinstance(parts[0].get("text"), str):
                    return parts[0]["text"]
        raise ValueError("Ambiguous candidate response object")
    if not isinstance(value, str):
        raise ValueError("Candidate response must be text or a documented response object")
    text = value.strip()
    if not text:
        raise ValueError("Candidate patch is empty")
    if text.startswith("{"):
        try:
            decoded = json.loads(text)
        except json.JSONDecodeError:
            decoded = None
        if decoded is not None:
            return _response_text(decoded)
    match = FENCE.fullmatch(text)
    return match.group(1).strip() if match else text


def _safe_path(path, expected_target):
    if not path or path == "/dev/null" or path.startswith("/") or "\\" in path:
        raise ValueError("Unsafe candidate path")
    for prefix in ("./", "workspace/", "repo/", "candidate/"):
        if path.startswith(prefix):
            path = path[len(prefix):]
            break
    parts = Path(path).parts
    if not parts or any(part in {"", ".", ".."} for part in parts):
        raise ValueError("Unsafe candidate path")
    if path != expected_target:
        raise ValueError("Candidate path does not match the prevalidated target")
    return path


def _validate_hunk_counts(lines):
    """Reject truncated or internally inconsistent unified-diff hunks."""
    index = 0
    hunk = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
    while index < len(lines):
        line = lines[index]
        if not line.startswith("@@ "):
            index += 1
            continue
        match = hunk.match(line)
        if match is None:
            raise ValueError("Malformed unified-diff hunk header")
        expected_old = int(match.group(2) or "1")
        expected_new = int(match.group(4) or "1")
        actual_old = 0
        actual_new = 0
        index += 1
        while index < len(lines) and not lines[index].startswith("@@ "):
            item = lines[index]
            if item.startswith(("diff --git ", "--- a/", "+++ b/")):
                break
            if item.startswith(" "):
                actual_old += 1
                actual_new += 1
            elif item.startswith("-"):
                actual_old += 1
            elif item.startswith("+"):
                actual_new += 1
            elif item.startswith("\\ No newline at end of file"):
                pass
            else:
                raise ValueError("Malformed unified-diff hunk body")
            index += 1
        if actual_old != expected_old or actual_new != expected_new:
            raise ValueError("Unified-diff hunk line counts do not match its header")

def extract_candidate_patch(response, expected_target):
    """Normalize documented wrappers and path prefixes to one safe unified diff."""
    if (not isinstance(expected_target, str) or not expected_target
            or expected_target.startswith("/") or "\\" in expected_target
            or ".." in Path(expected_target).parts):
        raise ValueError("Invalid prevalidated candidate target")
    patch = _response_text(response).replace("\r\n", "\n").replace("\r", "\n")
    if len(patch.encode("utf-8")) > MAX_PATCH_BYTES:
        raise ValueError("Patch exceeds the 100 KB safety limit")
    lines = patch.splitlines()
    if not any(line.startswith("@@ ") for line in lines):
        raise ValueError("Candidate does not contain a unified-diff hunk")
    _validate_hunk_counts(lines)
    if any(line.startswith(("GIT binary patch", "Binary files ", "rename from ",
                            "rename to ", "new file mode ", "deleted file mode ",
                            "old mode ", "new mode ")) for line in lines):
        raise ValueError("Binary, rename and file-mode patches are rejected")
    old = [line[4:].split("\t", 1)[0] for line in lines if line.startswith("--- ")]
    new = [line[4:].split("\t", 1)[0] for line in lines if line.startswith("+++ ")]
    if not old and not new:
        return f"--- a/{expected_target}\n+++ b/{expected_target}\n" + patch.rstrip("\n") + "\n"
    if len(old) != 1 or len(new) != 1:
        raise ValueError("Candidate must contain exactly one old/new file header")
    old_path = _safe_path(old[0].removeprefix("a/"), expected_target)
    new_path = _safe_path(new[0].removeprefix("b/"), expected_target)
    if old_path != new_path:
        raise ValueError("Renames and cross-file diffs are rejected")
    normalized = []
    for line in lines:
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) != 4:
                raise ValueError("Malformed Git diff header")
            git_old = _safe_path(parts[2].removeprefix("a/"), expected_target)
            git_new = _safe_path(parts[3].removeprefix("b/"), expected_target)
            if git_old != git_new:
                raise ValueError("Git diff header targets multiple files")
            normalized.append("diff --git a/" + git_old + " b/" + git_new)
        elif line.startswith("--- "):
            normalized.append("--- a/" + old_path)
        elif line.startswith("+++ "):
            normalized.append("+++ b/" + new_path)
        else:
            normalized.append(line)
    return "\n".join(normalized).rstrip("\n") + "\n"
