"""B1: E4 producer on real sandbox trees, shadow mode."""
import json
from pathlib import Path

from aether.core import e4_sandbox
from aether.core.e4_producer import interleaved_schedule

ROOT = Path(__file__).resolve().parents[2]


def _trees(tmp_path):
    for name in ("baseline", "candidate"):
        tree = tmp_path / name
        (tree / "src").mkdir(parents=True)
        (tree / "src" / "x.ts").write_text(name, encoding="utf-8")
        (tree / "node_modules").mkdir()
        (tree / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
    return tmp_path / "baseline", tmp_path / "candidate"


def _fake_run(times, built=(True, True), exit_code=0, seen=None):
    def run(command, cwd, timeout):
        schedule = json.loads(command[-1])
        work = Path(cwd)
        if seen is not None:
            seen.update({"a": sorted(p.name for p in (work / "a").iterdir()),
                         "b": (work / "b" / "src" / "x.ts").read_text(encoding="utf-8"), "timeout": timeout})
        rows = [[step["arm"], step["pair"], times[step["arm"]], exit_code, "completed"] for step in schedule]
        payload = {"built": list(built), "obs": rows if all(built) else []}
        return {"ok": True, "stdout": e4_sandbox.MARKER + json.dumps(payload), "exit_code": 0, "seconds": 3.0}
    return run


def test_faster_candidate_produces_e4_in_shadow(tmp_path):
    baseline, candidate = _trees(tmp_path)
    seen = {}
    times = {"baseline": 100.0, "candidate": 70.0, "control": 100.0}
    result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work", _fake_run(times, seen=seen),
                                             min_effect=0.05, created_at="2026-12-11T00:00:00+00:00")
    assert result["status"] == "e4_produced" and result["mode"] == "shadow"
    assert result["evolution_authority"] is False and result["observation_count"] == 21
    assert {item["class"] for item in result["evidence"]} == {"E4"}
    assert seen["a"] == ["src"] and seen["b"] == "candidate"  # .git and node_modules are not copied
    assert not (tmp_path / "work" / "e4-measure").exists()


def test_same_code_and_slower_candidate_produce_no_e4(tmp_path):
    baseline, candidate = _trees(tmp_path)
    for candidate_ms in (100.0, 130.0):
        times = {"baseline": 100.0, "candidate": candidate_ms, "control": 100.0}
        result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work", _fake_run(times),
                                                 min_effect=0.05, created_at="t")
        assert result["status"] == "rejected" and result["evidence"] == []


def test_failures_are_structured_and_never_raise(tmp_path):
    baseline, candidate = _trees(tmp_path)
    times = {"baseline": 100.0, "candidate": 70.0, "control": 100.0}
    failed_build = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", _fake_run(times, built=(True, False)), min_effect=0.05)
    assert failed_build["status"] == "unavailable" and failed_build["reason"] == "build_failed"
    crashed = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", lambda *a, **k: 1 / 0, min_effect=0.05)
    assert crashed["status"] == "unavailable" and crashed["reason"].startswith("setup_failed:")
    no_marker = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", lambda *a, **k: {"stdout": "noise", "exit_code": 1}, min_effect=0.05)
    assert no_marker["reason"] == "marker_missing"
    failed_cli = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", _fake_run(times, exit_code=1), min_effect=0.05)
    assert failed_cli["status"] == "rejected" and failed_cli["evidence"] == []


def test_payload_rows_are_validated():
    assert e4_sandbox.observations_from_payload({"obs": [["other", 0, 1.0, 0, "x"]]}) is None
    assert e4_sandbox.observations_from_payload({"obs": [["baseline", 0, 1.0]]}) is None
    assert e4_sandbox.parse_marker(e4_sandbox.MARKER + "{broken") is None
    rows = [[s["arm"], s["pair"], 1.0, 0, "completed"] for s in interleaved_schedule(1)]
    assert [o["arm"] for o in e4_sandbox.observations_from_payload({"obs": rows})] == [
        "baseline", "candidate", "control"]


def test_sandbox_script_output_fits_the_marker_budget():
    rows = [[s["arm"], s["pair"], 123456.78, 0, "completed"] for s in interleaved_schedule(7)]
    line = e4_sandbox.MARKER + json.dumps({"built": [True, True], "obs": rows}, separators=(",", ":"))
    assert len(line) < 2000


def test_evolution_runs_e4_only_in_the_test_lane_and_never_gates_on_it():
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    call = source.index("e4_shadow=measure_candidate_e4(")
    branch = source.rindex("if test_mode:", 0, call)
    assert source.index("else:", branch) > call
    for read in ("if e4_shadow", "e4_shadow[", "e4_shadow.get", "e4_shadow and", "not e4_shadow"):
        assert read not in source  # recorded only, never read by a decision
    assert "evaluate_publication_gate(None,None)" in source  # production still fails closed
