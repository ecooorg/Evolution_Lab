"""EV-09 operators and EV-08 attribution steering."""
from pathlib import Path

from aether.core import evolution, experiment
from aether.core.mutation_operators import OPERATORS, operator_candidates, read_file_direct, reuse_listed_size

ROOT = Path(__file__).resolve().parents[2]
# Frozen copy of src/analysis-source.ts as it was in 4.36: the operators are tested on the shape they know even
# after an operator candidate has been merged into the real file.
SOURCE = (ROOT / "tests" / "aether" / "fixtures" / "analysis-source-baseline.ts.txt").read_text(encoding="utf-8")


def test_operators_apply_once_keep_results_and_are_idempotent():
    first = reuse_listed_size(SOURCE)
    assert first and "sizes.set(f, st.size)" in first and "fh.stat()" not in first
    assert reuse_listed_size(first) is None
    second = read_file_direct(SOURCE)
    assert second and "await readFile(f, 'utf8')" in second and "fh.close()" not in second
    assert "open }" not in second and "open(" not in second  # the unused import is dropped
    assert read_file_direct(second) is None
    assert read_file_direct(first) == second
    assert [item["operator"] for item in operator_candidates("src/analysis-source.ts", SOURCE)] == [
        "reuse_listed_size", "read_file_direct"]


def test_operators_return_nothing_for_other_targets_or_unknown_shapes():
    assert operator_candidates("src/analysis-binary.ts", SOURCE) == []
    assert operator_candidates("src/analysis-source.ts", "export const x = 1;\n") == []
    assert all(operator.target.startswith("src/") for operator in OPERATORS)


def test_operator_generations_have_the_generation_shape_and_respect_type_check(monkeypatch):
    found = evolution._operator_generations("src/analysis-source.ts", SOURCE, None, 2)
    assert [item["operator"] for item in found] == ["reuse_listed_size", "read_file_direct"]
    assert all(item["mode"] == "operator" and item["patch"].startswith("--- a/src/analysis-source.ts")
               and item["updated"] for item in found)
    assert evolution._operator_generations("src/analysis-source.ts", SOURCE, None, 1)[0]["operator"] == "reuse_listed_size"
    assert evolution._operator_generations("src/analysis-source.ts", SOURCE, lambda text: ["TS2304"], 2) == []
    assert evolution._operator_generations("src/analysis-source.ts", SOURCE, None, 0) == []
    assert evolution._operator_generations("src/other.ts", SOURCE, None, 2) == []


def test_attribution_steering_keeps_only_pairs_whose_operations_are_in_the_target():
    attribution = {"status": "completed", "metrics": {
        "M-04": {"src/core-util.ts": 3772, "src/analysis-binary.ts": 3},
        "M-05": {"src/analysis-source.ts": 197, "src/core-util.ts": 1},
        "M-06": {"src/analysis-dependencies.ts": 10}}}
    pairs = {"M-03": ["src/benchmark-engine.ts"], "M-04": ["src/analysis-binary.ts"],
             "M-05": ["src/analysis-source.ts"], "M-06": ["src/analysis-dependencies.ts"]}
    assert experiment.steer_by_attribution(pairs, attribution) == {"M-05": ["src/analysis-source.ts"]}
    only_hash = {"M-04": ["src/analysis-binary.ts"], "M-06": ["src/analysis-dependencies.ts"]}
    assert experiment.steer_by_attribution(only_hash, attribution) == {}
    assert experiment.steer_by_attribution(pairs, {"status": "unavailable", "metrics": {}}) == {}
    assert experiment.steer_by_attribution(None, None) == {}


def test_steer_prefilter_falls_back_when_nothing_qualifies_and_skips_wall_time_only_pairs(monkeypatch):
    monkeypatch.setattr(experiment, "_attribute_baseline", lambda: {"status": "completed", "metrics": {
        "M-04": {"src/core-util.ts": 3772, "src/analysis-binary.ts": 3}}})
    report = {"pairs": {"M-04": ["src/analysis-binary.ts"]},
              "admitted_pairs": {"M-03": ["src/benchmark-engine.ts"], "M-04": ["src/analysis-binary.ts"]}}
    summary = experiment._steer_prefilter(report)
    # 4.39: a completed attribution without an editable hot spot drops the hopeless exact-count pair and keeps wall time.
    assert report["pairs"] == {"M-03": ["src/benchmark-engine.ts"]} and report["steered_by_attribution"] is False
    assert report["exact_ops_dropped"] is True and report["exact_ops_only"] is False
    assert summary["steered"] is False and summary["top_files"]["M-04"]["src/core-util.ts"] == 3772
    hopeless_only = {"pairs": {"M-04": ["src/analysis-binary.ts"]}, "admitted_pairs": {"M-04": ["src/analysis-binary.ts"]}}
    experiment._steer_prefilter(hopeless_only)
    assert hopeless_only["pairs"] == {} and hopeless_only["exact_ops_dropped"] is True
    monkeypatch.setattr(experiment, "_attribute_baseline", lambda: {"status": "unavailable", "metrics": {}})
    unknown = {"pairs": {"M-04": ["src/analysis-binary.ts"]}, "admitted_pairs": {"M-04": ["src/analysis-binary.ts"]}}
    experiment._steer_prefilter(unknown)
    assert unknown["pairs"] == {"M-04": ["src/analysis-binary.ts"]} and unknown["exact_ops_dropped"] is False
    monkeypatch.setattr(experiment, "_attribute_baseline", lambda: {"status": "completed", "metrics": {
        "M-04": {"src/core-util.ts": 3772, "src/analysis-binary.ts": 3}}})
    wall_only = {"pairs": {"M-03": ["src/benchmark-engine.ts"]}}
    assert experiment._steer_prefilter(wall_only) is None and wall_only["pairs"] == {"M-03": ["src/benchmark-engine.ts"]}


def test_prescreen_adds_operator_candidates_before_model_alternatives(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from aether.core import candidate_prescreen

    seen = {}

    def fake_prescreen(generations, base, target, work, run, *, metric_id, min_effect):
        seen["modes"] = [item.get("mode") for item in generations]
        return {"mode": "test_lane", "chosen": 2, "candidates": [{"index": i} for i in range(len(generations))]}

    monkeypatch.setattr(candidate_prescreen, "prescreen_candidates", fake_prescreen)
    monkeypatch.setattr(evolution, "_archive_head", lambda head, dest: dest.mkdir(parents=True))
    monkeypatch.setattr(evolution, "generate_candidate_patch",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no model call expected")))
    hypothesis = SimpleNamespace(metric_id="M-05", min_effect=0.05, model_dump=lambda: {})
    first = {"patch": "model patch", "mode": "search_replace"}
    chosen, report = evolution._prescreen_alternatives(first, "src/analysis-source.ts", hypothesis, SOURCE, None,
                                                       tmp_path, "HEAD", 3)
    assert seen["modes"] == ["search_replace", "operator", "operator"]  # operators fill the budget, no model call
    assert chosen["operator"] == "read_file_direct" and report["chosen_operator"] == "read_file_direct"
    assert [row["operator"] for row in report["candidates"]] == [None, "reuse_listed_size", "read_file_direct"]
