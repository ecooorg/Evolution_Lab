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


def _fake_run(times, built=(True, True), exit_code=0, seen=None, digests=None, ops=None):
    def run(command, cwd, timeout):
        spec = json.loads(command[-1])
        schedule = spec["schedule"]
        work = Path(cwd)
        if seen is not None:
            seen.update({"a": sorted(p.name for p in (work / "a").iterdir()), "metric_id": spec["metric_id"],
                         "b": (work / "b" / "src" / "x.ts").read_text(encoding="utf-8"), "timeout": timeout})
        digest = digests or {}
        rows = [[step["arm"], step["pair"], times[step["arm"]], exit_code, "completed",
                 digest.get(step["arm"], "same")] for step in schedule]
        payload = {"built": list(built), "obs": rows if all(built) else []}
        if ops is not None:
            payload["ops_obs"] = [[step["arm"], step["pair"], ops[step["arm"]], 0, "completed", "same"]
                                  for step in schedule]
        return {"ok": True, "stdout": e4_sandbox.MARKER + json.dumps(payload), "exit_code": 0, "seconds": 3.0}
    return run


def test_faster_candidate_produces_e4_in_shadow(tmp_path):
    baseline, candidate = _trees(tmp_path)
    seen = {}
    times = {"baseline": 100.0, "candidate": 70.0, "control": 100.0}
    result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work", _fake_run(times, seen=seen),
                                             metric_id="M-04", min_effect=0.05,
                                             created_at="2026-12-11T00:00:00+00:00")
    assert result["status"] == "e4_produced" and result["mode"] == "shadow"
    assert result["evolution_authority"] is False and result["observation_count"] == 21
    assert {item["class"] for item in result["evidence"]} == {"E4"}
    assert seen["metric_id"] == "M-04" and result["metric"] == "analyze_binary_call_ms"
    assert seen["a"] == ["src"] and seen["b"] == "candidate"  # .git and node_modules are not copied
    assert not (tmp_path / "work" / "e4-measure").exists()


def test_same_code_and_slower_candidate_produce_no_e4(tmp_path):
    baseline, candidate = _trees(tmp_path)
    for candidate_ms in (100.0, 130.0):
        times = {"baseline": 100.0, "candidate": candidate_ms, "control": 100.0}
        result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work", _fake_run(times),
                                                 metric_id="M-03", min_effect=0.05, created_at="t")
        assert result["status"] == "rejected" and result["evidence"] == []


def test_failures_are_structured_and_never_raise(tmp_path):
    baseline, candidate = _trees(tmp_path)
    times = {"baseline": 100.0, "candidate": 70.0, "control": 100.0}
    failed_build = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", _fake_run(times, built=(True, False)),
        metric_id="M-03", min_effect=0.05)
    assert failed_build["status"] == "unavailable" and failed_build["reason"] == "build_failed"
    crashed = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", lambda *a, **k: 1 / 0, metric_id="M-03", min_effect=0.05)
    assert crashed["status"] == "unavailable" and crashed["reason"].startswith("setup_failed:")
    no_marker = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", lambda *a, **k: {"stdout": "noise", "exit_code": 1},
        metric_id="M-03", min_effect=0.05)
    assert no_marker["reason"] == "marker_missing"
    failed_cli = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", _fake_run(times, exit_code=1), metric_id="M-03", min_effect=0.05)
    assert failed_cli["status"] == "rejected" and failed_cli["evidence"] == []


def test_payload_rows_are_validated():
    assert e4_sandbox.observations_from_payload({"obs": [["other", 0, 1.0, 0, "x", "d"]]}) is None
    assert e4_sandbox.observations_from_payload({"obs": [["baseline", 0, 1.0, 0, "x"]]}) is None
    assert e4_sandbox.parse_marker(e4_sandbox.MARKER + "{broken") is None
    rows = [[s["arm"], s["pair"], 1.0, 0, "completed", "d"] for s in interleaved_schedule(1)]
    assert [o["arm"] for o in e4_sandbox.observations_from_payload({"obs": rows})] == [
        "baseline", "candidate", "control"]


def test_sandbox_script_output_fits_the_marker_budget():
    rows = [[s["arm"], s["pair"], 123456.78, 0, "completed", "0123456789abcdef"] for s in interleaved_schedule(7)]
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


def test_behaviour_change_and_unmeasurable_metrics_yield_no_e4(tmp_path):
    baseline, candidate = _trees(tmp_path)
    times = {"baseline": 100.0, "candidate": 60.0, "control": 100.0}
    changed = e4_sandbox.measure_candidate_e4(
        baseline, candidate, tmp_path / "w", _fake_run(times, digests={"candidate": "other"}),
        metric_id="M-05", min_effect=0.05)
    assert changed["status"] == "rejected" and changed["measurements"]["correctness_unchanged"] is False
    for metric_id in ("M-01", "M-02", "M-07", "M-08", None):
        result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "w", _fake_run(times),
                                                 metric_id=metric_id, min_effect=0.05)
        assert result["status"] == "unavailable" and result["reason"] == "metric_not_sandbox_measurable"


def test_in_process_harness_is_used_for_analysis_metrics():
    """EV-05: M-04..M-06 time the analysis function in-process; M-03 times the CLI process."""
    script = e4_sandbox.E4_MEASURE_SCRIPT
    for module, function in (("analysis-binary.js", "analyzeBinary"), ("analysis-source.js", "analyzeSource"),
                             ("analysis-dependencies.js", "analyzeDependencies")):
        assert f'("{module}", "{function}"' in script
    assert "--input-type=module" in script and "last.findings" in script
    assert '"benchmark", "--command", "node"' in script
    assert "in-process" in e4_sandbox.measurement_context("M-04")
    assert "process (CLI start" in e4_sandbox.measurement_context("M-03")


def test_baseline_profile_parses_marker_and_builds_untrusted_context(tmp_path):
    """EV-06: the baseline CPU profile reaches the edit prompt only as bounded untrusted data."""
    baseline, _candidate = _trees(tmp_path)
    rows = [["update", "node:internal/crypto/hash", 0.31], ["analyzeBinary", "analysis-binary.js", 0.2]]
    seen = {}

    def run(command, cwd, timeout):
        seen.update({"metric": json.loads(command[-1])["metric_id"], "a": (Path(cwd) / "a").is_dir()})
        return {"stdout": e4_sandbox.PROFILE_MARKER + json.dumps({"status": "completed", "top": rows + [["x"]]})}

    profile = e4_sandbox.profile_baseline(baseline, tmp_path / "w", run, metric_id="M-04")
    assert profile["status"] == "completed" and profile["top"] == rows and seen == {"metric": "M-04", "a": True}
    assert not (tmp_path / "w" / "e4-profile").exists()
    context = e4_sandbox.profile_context(profile)
    assert '<untrusted_data source="baseline cpu profile">' in context
    assert "31.0% update (node:internal/crypto/hash)" in context and context.endswith("</untrusted_data>")
    assert e4_sandbox.profile_context({"status": "unavailable", "top": rows}) is None
    assert e4_sandbox.profile_baseline(baseline, tmp_path / "w", run, metric_id="M-01")["top"] == []
    broken = e4_sandbox.profile_baseline(baseline, tmp_path / "w", lambda *a, **k: 1 / 0, metric_id="M-04")
    assert broken["status"] == "unavailable" and broken["reason"].startswith("setup_failed:")
    assert e4_sandbox.profile_baseline(baseline, tmp_path / "w", lambda *a, **k: {"stdout": "x"},
                                       metric_id="M-04")["reason"] == "marker_missing"


def test_correctness_digest_covers_evidence_without_run_specific_fields():
    script = e4_sandbox.E4_MEASURE_SCRIPT
    assert "evidence: ev" in script and "k !== 'artifactPath'" in script
    assert "sha256: e.sha256" in script and "observedAt" not in script


def test_ev07_deterministic_ops_give_noise_free_e4_even_when_wall_time_is_noisy(tmp_path):
    baseline, candidate = _trees(tmp_path)
    times = {"baseline": 100.0, "candidate": 101.0, "control": 100.0}  # wall time: no effect
    ops = {"baseline": 3777, "candidate": 1900, "control": 3777}  # exact work count: halved
    result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work",
                                             _fake_run(times, ops=ops), metric_id="M-04", min_effect=0.05,
                                             created_at="2026-12-11T00:00:00+00:00")
    assert result["status"] == "rejected"
    assert result["ops"]["metric"] == "analyze_binary_ops" and result["ops"]["status"] == "e4_produced"
    assert result["ops"]["measurements"]["noise_floor"] == 0.0
    assert result["ops"]["measurements"]["sign_test_wins"] == 7
    assert {item["class"] for item in result["ops"]["evidence"]} == {"E4"}
    assert result["evolution_authority"] is False


def test_ev07_ops_equal_or_higher_and_missing_ops_give_no_e4(tmp_path):
    baseline, candidate = _trees(tmp_path)
    times = {"baseline": 100.0, "candidate": 70.0, "control": 100.0}
    for candidate_ops in (3777, 5000):
        ops = {"baseline": 3777, "candidate": candidate_ops, "control": 3777}
        result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work",
                                                 _fake_run(times, ops=ops), metric_id="M-05", min_effect=0.05, created_at="t")
        assert result["ops"]["status"] == "rejected" and result["ops"]["evidence"] == []
    result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work", _fake_run(times),
                                             metric_id="M-06", min_effect=0.05, created_at="t")
    assert result["ops"] == {"status": "unavailable", "reason": "ops_observations_missing"}
    result = e4_sandbox.measure_candidate_e4(baseline, candidate, tmp_path / "work", _fake_run(times),
                                             metric_id="M-03", min_effect=0.05, created_at="t")
    assert result["ops"] == {"status": "unavailable", "reason": "metric_has_no_ops_count"}


def test_ev07_script_counts_only_after_warm_up_and_keeps_the_digest_hash_unwrapped():
    script = e4_sandbox.E4_MEASURE_SCRIPT
    assert "c.fs = 0; c.h = 0; c.b = 0;" in script and "realHash('sha256')" in script
    assert "syncBuiltinESMExports" in script and "ops_obs" in script
    assert "M-04" in e4_sandbox.measurement_context("M-04") and "deterministically" in e4_sandbox.measurement_context("M-04")
    assert "deterministically" not in e4_sandbox.measurement_context("M-03")
