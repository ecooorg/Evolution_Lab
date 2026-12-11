from aether.storage.schemas import Signal,ConsciousHypothesis
from aether.core.attention import compete, generate_codelets
from aether.core.critic import mental_simulation
from aether.core.homeostasis import update_drives


def test_owner_signal_wins_workspace():
    owner=Signal(source="owner",content="help",urgency=1,novelty=1,drive_alignment=1)
    idle=Signal(source="idle",content="inspect",urgency=.2,novelty=.2,drive_alignment=.2)
    assert compete([idle,owner],1)[0].source=="owner"


def test_workspace_capacity_is_enforced():
    signals=[Signal(source=str(i),content="x",urgency=i/4,novelty=.5,drive_alignment=.5) for i in range(4)]
    assert len(compete(signals,3))==3


def test_homeostasis_is_bounded():
    result=update_drives({"curiosity":.99,"coherence":.01,"efficiency":.5,"reverse_mastery":.5},
                         idle=True,contradiction=True)
    assert all(0<=result[k]<=1 for k in ("curiosity","coherence","efficiency","reverse_mastery"))


def test_critic_allows_only_explicit_safe_target():
    settings={"security":{"protected_paths":["aether/core/",".github/workflows/"],
                          "allowed_evolution_paths":["src/analysis-*.ts"]}}
    hypothesis=ConsciousHypothesis(target_component="src/analysis-x.ts",intervention="change",
                                   expected_effect="accuracy",risk_factors=[])
    assert mental_simulation(hypothesis,settings)["approved"]
    blocked=hypothesis.model_copy(update={"target_component":".github/workflows/ci.yml"})
    assert not mental_simulation(blocked,settings)["approved"]


def test_novelty_scorer_uses_bounded_jaccard_window():
    from aether.core.attention import novelty_score
    assert novelty_score("alpha beta", ["alpha beta", "gamma"]) == 0.0
    assert novelty_score("alpha beta", ["gamma delta"]) == 1.0


def test_reverse_anomaly_codelet_ignores_hypothesis_only_failures():
    from aether.core.attention import reverse_anomaly_summary
    result = reverse_anomaly_summary({
        "observations": [
            {"status": "failed", "provenance": "hypothesis"},
            {"status": "completed", "provenance": "measured"},
        ],
        "contradictions": [{"status": "open", "origin": "hypothesis"}],
    })
    assert result["failure_count"] == 0
    assert result["open_contradiction_count"] == 0
    assert result["anomaly"] is False


def test_reverse_anomaly_codelet_counts_measured_failures_and_contradictions():
    from aether.core.attention import reverse_anomaly_summary
    result = reverse_anomaly_summary({
        "observations": [
            {"status": "failed", "provenance": "measured"},
            {"status": "timeout", "provenance": "measured"},
        ],
        "contradictions": [{"status": "open", "origin": "measured"}],
    })
    assert result["failure_count"] == 2
    assert result["failure_streak"] == 2
    assert result["open_contradiction_count"] == 1


def test_codelet_shadow_report_never_changes_legacy_authority():
    from aether.core.attention import generate_shadow_codelets, shadow_codelet_report
    legacy = generate_codelets(owner_message=True)
    shadow = generate_shadow_codelets(owner_message=True)
    report = shadow_codelet_report(legacy, shadow, capacity=3)
    assert report["mode"] == "shadow"
    assert report["selection_authority"] == "legacy"
    assert report["owner_wins_legacy"] is True
    assert report["owner_wins_shadow"] is True


def test_drive_derivation_is_bounded_and_keeps_competencies_separate():
    from aether.core.homeostasis import derive_drives
    result = derive_drives(
        observations=[{"status": "completed", "provenance": "measured"},
                      {"status": "failed", "provenance": "measured"}],
        graph={"knowledge_gaps": [{"id": "gap"}], "indexed_ratio": 0.7},
        allowlist_ratio=0.9,
    )
    assert result["efficiency"] == 0.5
    assert result["reverse_mastery"] == 0.7
    assert result["allowlist_mastery"] == 0.9
    assert result["mode"] == "shadow"



def test_g5_07_active_codelets_require_soak_and_preserve_owner_priority():
    from aether.core.attention import (
        generate_codelets, generate_shadow_codelets, select_codelet_winners,
    )
    legacy = generate_codelets(owner_message=True)
    shadow = generate_shadow_codelets(owner_message=True)
    blocked, blocked_report = select_codelet_winners(
        legacy, shadow, mode="active", iteration_gate_passed=False, owner_message=True, activation_authorized=True,
    )
    assert blocked == legacy
    assert blocked_report["selection_authority"] == "legacy"
    active, active_report = select_codelet_winners(
        legacy, shadow, mode="active", iteration_gate_passed=True, owner_message=True, activation_authorized=True,
    )
    assert active == shadow
    assert active_report["selection_authority"] == "shadow"
    assert active_report["activation_gate"] == "passed"


def test_g5_07_active_mode_falls_back_if_owner_would_lose():
    from aether.core.attention import select_codelet_winners
    owner = Signal(source="OwnerCodelet", content="owner", urgency=1,
                   novelty=1, drive_alignment=1)
    other = Signal(source="OtherCodelet", content="other", urgency=0.1,
                   novelty=0.1, drive_alignment=0.1)
    blocked, report = select_codelet_winners(
        [owner], [other], mode="active", iteration_gate_passed=True, owner_message=True, activation_authorized=True,
    )
    assert blocked == [owner]
    assert report["activation_gate"] == "blocked"

def test_reverse_anomaly_severity_increases_with_measured_failure_evidence():
    from aether.core.attention import reverse_anomaly_summary
    mild = reverse_anomaly_summary({
        "observations": [{"status": "failed", "provenance": "measured"}],
    })
    severe = reverse_anomaly_summary({
        "observations": [
            {"status": "failed", "provenance": "measured"},
            {"status": "timeout", "provenance": "measured"},
            {"status": "rejected", "provenance": "measured"},
        ],
        "contradictions": [{"status": "open", "origin": "measured"}],
    })
    assert 0 < mild["severity"] < severe["severity"] <= 1


def test_drive_derivation_requires_fresh_e1_and_behavioral_evidence():
    from datetime import datetime, timedelta, timezone
    from aether.core.homeostasis import derive_drives

    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    fresh = (now - timedelta(days=1)).isoformat()
    stale = (now - timedelta(days=45)).isoformat()
    graph = {
        "nodes": [
            {"id": "module:mastered", "type": "module", "path": "src/a.ts",
             "origin": "structural", "evidence_ids": ["e1", "e2"]},
            {"id": "module:unverified", "type": "module", "path": "src/b.ts",
             "origin": "structural", "evidence_ids": ["e3"]},
            {"id": "module:hypothesis", "type": "module", "path": "src/c.ts",
             "origin": "hypothesis", "evidence_ids": ["e4", "e5"]},
        ],
        "hyperedges": [],
    }
    evidence = {
        "e1": {"class": "E1", "created_at": fresh},
        "e2": {"class": "E2", "created_at": fresh},
        "e3": {"class": "E1", "created_at": stale},
        "e4": {"class": "E1", "created_at": fresh},
        "e5": {"class": "E2", "created_at": fresh},
    }
    result = derive_drives(
        graph=graph, evidence_by_id=evidence, allowlist_paths=["src/*.ts"], now=now,
    )
    assert result["reverse_mastery"] == 0.333333
    # E2 evidence contributes to mastery, but not to tested/transitive coverage.
    assert result["allowlist_mastery"] == 0.0
    assert result["sample_counts"]["allowlisted_direct_tested_modules"] == 0
    assert result["sample_counts"]["allowlisted_transitively_exercised_modules"] == 0
    assert result["sample_counts"]["mastered_modules"] == 1


def test_g5_07_active_mode_requires_explicit_owner_authorization():
    from aether.core.attention import (
        generate_codelets, generate_shadow_codelets, select_codelet_winners,
    )
    legacy = generate_codelets(owner_message=False)
    shadow = generate_shadow_codelets(owner_message=False)
    winners, report = select_codelet_winners(
        legacy, shadow, mode="active", iteration_gate_passed=True,
        activation_authorized=False,
    )
    assert winners == legacy
    assert report["selection_authority"] == "legacy"
    assert report["activation_gate"] == "blocked"


def test_legacy_and_shadow_drive_estimates_are_compared_without_mutation():
    from aether.core.homeostasis import compare_drive_estimates
    legacy = {
        "curiosity": .2, "coherence": .8, "efficiency": .9,
        "reverse_mastery": .3, "allowlist_mastery": .4,
    }
    shadow = {
        "curiosity": .4, "coherence": .7, "efficiency": .8,
        "reverse_mastery": .5, "allowlist_mastery": .6,
        "mode": "shadow",
    }
    result = compare_drive_estimates(legacy, shadow)
    assert result["status"] == "compared"
    assert result["deltas"] == {
        "curiosity": .2, "coherence": -.1, "efficiency": -.1,
        "reverse_mastery": .2, "allowlist_mastery": .2,
    }
    assert result["selection_authority"] == "legacy"
    assert legacy["curiosity"] == .2


def test_shadow_report_requires_independent_determinism_replay():
    from aether.core.attention import generate_codelets, generate_shadow_codelets, shadow_codelet_report

    legacy = generate_codelets(owner_message=True)
    shadow = generate_shadow_codelets(owner_message=True)
    replay_legacy = generate_codelets(owner_message=True)
    replay_shadow = generate_shadow_codelets(owner_message=True)
    signature = lambda items: [
        (item.source, item.content, item.salience) for item in items
    ]
    replayed = (
        signature(legacy) == signature(replay_legacy)
        and signature(shadow) == signature(replay_shadow)
    )
    report = shadow_codelet_report(
        legacy, shadow, capacity=3, determinism_verified=replayed,
    )
    assert report["determinism_verified"] is True
    unverified = shadow_codelet_report(legacy, shadow, capacity=3)
    assert unverified["determinism_verified"] is False



def test_allowlist_mastery_credits_transitive_exercise_at_half_weight():
    from datetime import datetime, timezone
    from aether.core.homeostasis import derive_drives

    now = datetime(2026, 12, 9, tzinfo=timezone.utc)
    graph = {
        "nodes": [
            {"id": "module:src/analysis-direct.ts", "type": "module", "path": "src/analysis-direct.ts", "origin": "structural", "evidence_ids": ["e1"]},
            {"id": "module:src/benchmark-indirect.ts", "type": "module", "path": "src/benchmark-indirect.ts", "origin": "structural", "evidence_ids": ["e2"]},
            {"id": "module:src/providers-none.ts", "type": "module", "path": "src/providers-none.ts", "origin": "structural", "evidence_ids": ["e3"]},
        ],
        "hyperedges": [
            {"sources": ["module:src/analysis-direct.ts"], "targets": ["test:direct"], "relation": "tested_by", "status": "active", "evidence_ids": ["edge1"]},
            {"sources": ["module:src/benchmark-indirect.ts"], "targets": ["test:indirect"], "relation": "exercised_by", "status": "active", "evidence_ids": ["edge2"]},
        ],
    }
    evidence = {key: {"class": "E1", "created_at": now.isoformat()} for key in ("e1", "e2", "e3")}
    report = derive_drives(graph=graph, evidence_by_id=evidence,
        allowlist_paths=["src/analysis-*.ts", "src/benchmark-*.ts", "src/providers-*.ts"], now=now)
    assert report["allowlist_mastery"] == 0.5
    assert report["sample_counts"]["allowlisted_direct_tested_modules"] == 1
    assert report["sample_counts"]["allowlisted_transitively_exercised_modules"] == 1



def test_g5_novelty_rejects_unbounded_shapes_and_oversized_text():
    from aether.core.attention import novelty_score

    assert novelty_score("alpha beta", "not-a-sequence") == 0.0
    assert novelty_score("x" * 4097, []) == 0.0
    assert novelty_score("alpha beta", ["x" * 4097]) == 1.0
    assert novelty_score("alpha beta", ["alpha beta"], window=1) == 0.0


def test_g5_anomaly_summary_uses_only_latest_bounded_ledger_window():
    from aether.core.attention import reverse_anomaly_summary

    observations = [{"status": "completed", "provenance": "measured"}] * 1000
    observations.extend([
        {"status": "failed", "provenance": "measured"},
        {"status": "timeout", "provenance": "hypothesis"},
    ])
    report = reverse_anomaly_summary({
        "observations": observations,
        "contradictions": [{"status": "open", "origin": "hypothesis"}] * 1001
        + [{"status": "open", "origin": "measured"}],
    })
    assert report["sample_window"] == 1000
    assert report["observation_count"] == 999
    assert report["failure_count"] == 1
    assert report["failure_streak"] == 1
    assert report["open_contradiction_count"] == 1
