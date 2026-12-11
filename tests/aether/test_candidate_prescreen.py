"""B3/CG-06: several candidates per hypothesis, chosen by a shadow E4 pre-screen in the test lane."""
from aether.core import candidate_prescreen
from aether.core.candidate_prescreen import alternative_context, prescreen_candidates


def _base(tmp_path):
    base = tmp_path / "base"
    (base / "src").mkdir(parents=True, exist_ok=True)
    (base / "src" / "x.ts").write_text("original\n", encoding="utf-8")
    return base


def test_best_measured_candidate_is_chosen_and_trees_are_removed(tmp_path, monkeypatch):
    seen = []
    effects = {"slow": -0.2, "same": 0.0, "fast": 0.3}

    def fake_measure(baseline, tree, work, run, *, metric_id, min_effect):
        text = (tree / "src" / "x.ts").read_text(encoding="utf-8")
        seen.append((text, (baseline / "src" / "x.ts").read_text(encoding="utf-8"), metric_id))
        status = "e4_produced" if text == "fast" else "rejected"
        return {"status": status, "measurements": {"effect": effects[text], "noise_floor": 0.05}}

    monkeypatch.setattr(candidate_prescreen, "measure_candidate_e4", fake_measure)
    generations = [{"updated": "same"}, {"updated": "fast"}, {"updated": "slow"}, {"patch": "only a diff"}]
    report = prescreen_candidates(generations, _base(tmp_path), "src/x.ts", tmp_path / "w", None,
                                  metric_id="M-06", min_effect=0.05)
    assert report["chosen"] == 1 and report["evolution_authority"] is False
    assert [row["status"] for row in report["candidates"]] == ["rejected", "e4_produced", "rejected", "unavailable"]
    assert {item[1] for item in seen} == {"original\n"} and {item[2] for item in seen} == {"M-06"}
    assert not (tmp_path / "w" / "prescreen").exists()


def test_ties_failures_and_nothing_measured_keep_the_first_candidate(tmp_path, monkeypatch):
    monkeypatch.setattr(candidate_prescreen, "measure_candidate_e4",
                        lambda *a, **k: {"status": "unavailable", "reason": "build_failed"})
    report = prescreen_candidates([{"updated": "a"}, {"updated": "b"}], _base(tmp_path), "src/x.ts",
                                  tmp_path / "w", None, metric_id="M-03", min_effect=0.05)
    assert report["chosen"] == 0
    monkeypatch.setattr(candidate_prescreen, "measure_candidate_e4", lambda *a, **k: 1 / 0)
    crashed = prescreen_candidates([{"updated": "a"}, {"updated": "b"}], _base(tmp_path), "src/x.ts",
                                   tmp_path / "w", None, metric_id="M-03", min_effect=0.05)
    assert crashed["chosen"] == 0 and crashed["candidates"][1]["reason"].startswith("prescreen_failed:")
    escaped = prescreen_candidates([{"updated": "a"}], _base(tmp_path), "../outside.ts",
                                   tmp_path / "w", None, metric_id="M-03", min_effect=0.05)
    assert escaped["candidates"][0]["reason"] == "target_outside_tree"


def test_alternative_context_wraps_earlier_diffs_as_untrusted_data():
    text = alternative_context("M-03 is measured as X.", ["d" * 5000, "second"], 2, 3)
    assert text.startswith("M-03 is measured as X. Alternative 3 of 3")
    assert '<untrusted_data source="earlier candidate diffs">' in text and text.endswith("</untrusted_data>")
    assert "d" * 1501 not in text and "second" in text


def test_prescreen_count_is_off_unless_configured_and_measurable():
    from aether.core.evolution import _prescreen_count

    assert _prescreen_count({}, "M-03") == 1
    assert _prescreen_count({"grounding": {"candidate_prescreen_count": 3}}, "M-01") == 1
    assert _prescreen_count({"grounding": {"candidate_prescreen_count": 3}}, "M-04") == 3
    assert _prescreen_count({"grounding": {"candidate_prescreen_count": 9}}, "M-04") == 3
    assert _prescreen_count({"grounding": {"candidate_prescreen_count": True}}, "M-04") == 1


def test_prescreen_runs_only_in_the_test_lane_before_any_gate():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[2] / "aether/core/evolution.py").read_text(encoding="utf-8")
    call = source.index("generation,prescreen=_prescreen_alternatives(")
    assert "if test_mode and _prescreen_count(" in source[call - 200:call]
    assert call < source.index("decision=validate_changed_paths(paths,settings)")
    assert call < source.index("baseline_validation=_baseline_validation_with_cache(baseline_root,head,test_mode)")


def test_ev07_exact_ops_evidence_outranks_wall_time_evidence(tmp_path, monkeypatch):
    table = {"noisy": ("e4_produced", 0.4, "rejected", 0.0), "exact": ("rejected", 0.01, "e4_produced", 0.2),
             "worse": ("rejected", -0.1, "rejected", -0.3)}

    def fake_measure(baseline, tree, work, run, *, metric_id, min_effect):
        status, effect, ops_status, ops_effect = table[(tree / "src" / "x.ts").read_text(encoding="utf-8")]
        return {"status": status, "measurements": {"effect": effect, "noise_floor": 0.05},
                "ops": {"status": ops_status, "measurements": {"effect": ops_effect}}}

    monkeypatch.setattr(candidate_prescreen, "measure_candidate_e4", fake_measure)
    report = prescreen_candidates([{"updated": "noisy"}, {"updated": "exact"}, {"updated": "worse"}],
                                  _base(tmp_path), "src/x.ts", tmp_path / "w", None, metric_id="M-04", min_effect=0.05)
    assert report["chosen"] == 1
    assert [row["ops_status"] for row in report["candidates"]] == ["rejected", "e4_produced", "rejected"]


def test_attempt_82_candidate_that_changes_behaviour_is_never_preferred(tmp_path, monkeypatch):
    table = {"broken": (0.999, False), "honest": (0.02, True), "same": (0.0, True)}

    def fake_measure(baseline, tree, work, run, *, metric_id, min_effect):
        effect, correct = table[(tree / "src" / "x.ts").read_text(encoding="utf-8")]
        return {"status": "rejected", "measurements": {"effect": effect, "correctness_unchanged": correct},
                "ops": {"status": "rejected", "measurements": {"effect": effect, "correctness_unchanged": correct}}}

    monkeypatch.setattr(candidate_prescreen, "measure_candidate_e4", fake_measure)
    report = prescreen_candidates([{"updated": "broken"}, {"updated": "honest"}, {"updated": "same"}],
                                  _base(tmp_path), "src/x.ts", tmp_path / "w", None, metric_id="M-04", min_effect=0.05)
    assert report["chosen"] == 1
    assert [row["correctness_unchanged"] for row in report["candidates"]] == [False, True, True]


def test_attempt_88_candidate_with_an_overlong_line_is_never_preferred(tmp_path, monkeypatch):
    long_fast = "x" * 141

    def fake_measure(baseline, tree, work, run, *, metric_id, min_effect):
        text = (tree / "src" / "x.ts").read_text(encoding="utf-8")
        fast = text == long_fast
        return {"status": "e4_produced" if fast else "rejected",
                "measurements": {"effect": 0.9 if fast else 0.0, "noise_floor": 0.05}}

    monkeypatch.setattr(candidate_prescreen, "measure_candidate_e4", fake_measure)
    report = prescreen_candidates([{"updated": "same"}, {"updated": long_fast}], _base(tmp_path), "src/x.ts",
                                  tmp_path / "w", None, metric_id="M-03", min_effect=0.05)
    assert report["chosen"] == 0 and [row["style_ok"] for row in report["candidates"]] == [True, False]
    ok_line = prescreen_candidates([{"updated": "same"}, {"updated": "y" * 140}], _base(tmp_path), "src/x.ts",
                                   tmp_path / "w", None, metric_id="M-03", min_effect=0.05)
    assert ok_line["candidates"][1]["style_ok"] is True
