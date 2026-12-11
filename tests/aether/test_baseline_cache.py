"""B2/CG-05 baseline validation cache and EV-09 canonical candidates."""
import json
from datetime import datetime, timedelta, timezone

from aether.core import evolution


def _entry(key="k", **extra):
    return {"key": key, "ok": True, "seconds": 52.0, "reuse_count": 0,
            "recorded_at": (datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat(), "steps": {"build": {"ok": True, "seconds": 3.0}}, **extra}


def test_cache_hit_needs_same_key_pass_freshness_and_reuse_budget():
    now = datetime.now(timezone.utc)
    assert evolution._baseline_cache_hit("k", _entry(), now) is not None
    assert evolution._baseline_cache_hit("other", _entry(), now) is None
    assert evolution._baseline_cache_hit("k", _entry(ok=False), now) is None
    assert evolution._baseline_cache_hit("k", _entry(reuse_count=evolution.BASELINE_CACHE_MAX_REUSE), now) is None
    old = (now - timedelta(seconds=evolution.BASELINE_CACHE_MAX_AGE_SECONDS + 5)).isoformat()
    assert evolution._baseline_cache_hit("k", _entry(recorded_at=old), now) is None
    assert evolution._baseline_cache_hit("k", _entry(recorded_at="garbage"), now) is None
    assert evolution._baseline_cache_hit("", _entry(key=""), now) is None
    assert evolution._baseline_cache_hit("k", None, now) is None


def _setup(monkeypatch, tmp_path, previous, key="k"):
    state = tmp_path / "state.json"
    if previous is not None:
        state.write_text(json.dumps({"baseline_validation_cache": previous}), encoding="utf-8")
    monkeypatch.setattr(evolution, "BASELINE_CACHE_STATE", state)
    monkeypatch.setattr(evolution, "_baseline_cache_key", lambda head: key)
    calls = []

    def fake_validate(root):
        calls.append(root)
        return {"ok": True, "seconds": 40.0, "steps": {"build": {"ok": True, "seconds": 2.0}}, "stdout": "", "stderr": ""}

    monkeypatch.setattr(evolution, "_validate_sandbox_tree", fake_validate)
    return calls


def test_hit_skips_the_sandbox_and_counts_the_reuse(monkeypatch, tmp_path):
    calls = _setup(monkeypatch, tmp_path, _entry())
    result = evolution._baseline_validation_with_cache(tmp_path, "HEAD", True)
    assert calls == [] and result["cached"] is True and result["ok"] is True and result["seconds"] == 52.0
    assert evolution.LAST_BASELINE_CACHE["updated"] is True and evolution.LAST_BASELINE_CACHE["entry"]["reuse_count"] == 1


def test_miss_runs_the_sandbox_and_stores_a_fresh_pass(monkeypatch, tmp_path):
    calls = _setup(monkeypatch, tmp_path, _entry(key="stale"))
    result = evolution._baseline_validation_with_cache(tmp_path, "HEAD", True)
    entry = evolution.LAST_BASELINE_CACHE["entry"]
    assert len(calls) == 1 and not result.get("cached")
    assert entry["key"] == "k" and entry["reuse_count"] == 0 and entry["seconds"] == 40.0


def test_failed_baseline_is_never_cached_and_production_never_uses_the_cache(monkeypatch, tmp_path):
    calls = _setup(monkeypatch, tmp_path, _entry())
    monkeypatch.setattr(evolution, "_validate_sandbox_tree",
                        lambda root: calls.append(root) or {"ok": False, "seconds": 9.0, "steps": {}, "stdout": "", "stderr": ""})
    evolution._baseline_validation_with_cache(tmp_path, "HEAD", False)
    assert len(calls) == 1 and evolution.LAST_BASELINE_CACHE == {"updated": False, "entry": None}
    monkeypatch.setattr(evolution, "_baseline_cache_key", lambda head: "other")
    result = evolution._baseline_validation_with_cache(tmp_path, "HEAD", True)
    assert result["ok"] is False and evolution.LAST_BASELINE_CACHE == {"updated": True, "entry": None}


def test_cache_key_ignores_state_files_but_not_source_or_the_validation_script(monkeypatch):
    listings = {"a": "100644 blob 1\tsrc/x.ts\n100644 blob 2\taether/state/s.json\n100644 blob 3\taether/memory/m.db\n",
                "b": "100644 blob 1\tsrc/x.ts\n100644 blob 9\taether/state/s.json\n100644 blob 8\taether/memory/m.db\n",
                "c": "100644 blob 7\tsrc/x.ts\n100644 blob 2\taether/state/s.json\n"}

    class Done:
        def __init__(self, head):
            self.stdout = listings[head]

    monkeypatch.setattr(evolution.subprocess, "run", lambda args, **kw: Done(args[-1]))
    key = evolution._baseline_cache_key
    before = key("a")
    assert before == key("b") and before != key("c")
    monkeypatch.setattr(evolution, "_SANDBOX_VALIDATION_SCRIPT", "changed")
    assert key("a") != before


def test_canonical_candidates_are_measured_in_the_form_that_will_land(monkeypatch, tmp_path):
    def fake_canonicalize(worktree, target):
        file = worktree / target
        file.write_text(file.read_text(encoding="utf-8").replace("  ", " "), encoding="utf-8")
        return {"changed": True}

    monkeypatch.setattr(evolution, "_canonicalize_typescript_target", fake_canonicalize)
    generations = [{"updated": "const  a = 1;\n"}, {"patch": "diff only"}, {"updated": "same\n"}]
    evolution._canonicalize_generations(generations, "src/x.ts", tmp_path)
    assert generations[0]["updated"] == "const a = 1;\n" and generations[0]["updated_unformatted"] == "const  a = 1;\n"
    assert "updated" not in generations[1] and generations[2]["updated"] == "same\n"
    assert "updated_unformatted" not in generations[2] and not (tmp_path / "canonical").exists()
    monkeypatch.setattr(evolution, "_canonicalize_typescript_target", lambda *a: 1 / 0)
    broken = [{"updated": "keep  me\n"}]
    evolution._canonicalize_generations(broken, "src/x.ts", tmp_path)
    assert broken[0]["updated"] == "keep  me\n"
    assert evolution._canonical_text("src/x.md", "text", tmp_path) is None
