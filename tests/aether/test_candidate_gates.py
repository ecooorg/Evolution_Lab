from datetime import datetime, timezone
from pathlib import Path

import pytest

from aether.core import trace_critic
from aether.core.publication_gate import evaluate_publication_gate
from aether.core.trace_uncertainty import (
    ADMISSION_PSI_LIMIT, STAKES_PSI_LIMITS, admission_decision,
)

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime.now(timezone.utc).isoformat()


def items(klass, count, quality=1.0):
    return [
        {"id": f"ev-{klass}-{i}", "class": klass, "quality": quality, "method": f"m{i}",
         "input_hash": "sha256:" + f"{i:064x}", "created_at": NOW, "trace_origin": "ANCHORED",
         "coverage": 1.0}
        for i in range(count)
    ]


def admission(monkeypatch, evidence, preregistered=True):
    monkeypatch.setattr(trace_critic, "evidence_for_edge", lambda _ids: evidence)
    return trace_critic.evaluate_critic_trace_gate(
        [item["id"] for item in evidence], stakes="S3", metric_preregistered=preregistered, gate="admission"
    )


GOOD = {
    "candidate_tests_ok": True, "correctness_unchanged": True, "same_code_control_ok": True,
    "interleaved_runs": 7, "effect": 0.08, "min_effect": 0.05, "noise_floor": 0.02,
}


def test_stake_table_is_unchanged():
    assert STAKES_PSI_LIMITS == {"S0": 0.50, "S1": 0.30, "S2": 0.15, "S3": 0.10, "S4": 0.0}
    assert ADMISSION_PSI_LIMIT == 0.30


@pytest.mark.parametrize("klass,count", [("E1", 3), ("E3", 3), ("E3", 10)])
def test_admission_accepts_evidence_available_before_execution(monkeypatch, klass, count):
    report = admission(monkeypatch, items(klass, count))
    assert report["gate"] == "admission" and report["actionable"] is True
    assert report["reason"] == "shadow_gate_passed" and report["evolution_authority"] is False


def test_admission_rejects_weak_or_unregistered_evidence(monkeypatch):
    weak = admission(monkeypatch, items("E2", 5))
    assert weak["actionable"] is False and weak["reason"] in {
        "admission_psi_or_robustness_gate", "prior_sensitivity_undetermined"}
    assert admission(monkeypatch, items("E3", 5), preregistered=False)["actionable"] is False
    assert admission(monkeypatch, [])["reason"] == "no_evidence"


def test_admission_decision_boundaries_and_malformed_inputs():
    base = {"psi": 0.30, "undetermined": False, "confidence": 0.9, "robustness": 0.90,
            "metric_preregistered": True}
    assert admission_decision(base) is True
    assert admission_decision({**base, "psi": 0.3001}) is False
    assert admission_decision({**base, "robustness": 0.89}) is False
    assert admission_decision({**base, "confidence": 0.5}) is False
    assert admission_decision({**base, "undetermined": True}) is False
    assert admission_decision({**base, "undetermined": None}) is False
    for bad in (True, float("nan"), float("inf"), -0.1, 1.1, "0.2", None):
        assert admission_decision({**base, "psi": bad}) is False
    assert admission_decision(None) is False


def test_publication_gate_accepts_strong_measured_e4_evidence():
    report = evaluate_publication_gate(items("E4", 7), GOOD)
    assert report["publication_gate_passed"] is True
    assert report["evolution_authority"] is False and report["candidate_execution_authorized"] is False


@pytest.mark.parametrize("evidence,measurements,reason", [
    (None, None, "post_execution_evidence_missing"),
    (items("E3", 7), GOOD, "requires_only_e4_evidence_with_minimum_count"),
    (items("E4", 2), GOOD, "requires_only_e4_evidence_with_minimum_count"),
    (items("E4", 7) + items("E3", 1), GOOD, "requires_only_e4_evidence_with_minimum_count"),
    (items("E4", 7, 0.9), GOOD, "publication_psi_limit"),
    (items("E4", 7), {**GOOD, "candidate_tests_ok": False}, "candidate_tests_ok_not_true"),
    (items("E4", 7), {**GOOD, "correctness_unchanged": 1}, "correctness_unchanged_not_true"),
    (items("E4", 7), {**GOOD, "same_code_control_ok": None}, "same_code_control_ok_not_true"),
    (items("E4", 7), {**GOOD, "interleaved_runs": 6}, "too_few_interleaved_runs"),
    (items("E4", 7), {**GOOD, "interleaved_runs": True}, "too_few_interleaved_runs"),
    (items("E4", 7), {**GOOD, "effect": 0.049}, "effect_below_minimum_or_noise"),
    (items("E4", 7), {**GOOD, "effect": 0.06, "noise_floor": 0.07}, "effect_below_minimum_or_noise"),
    (items("E4", 7), {**GOOD, "effect": float("nan")}, "effect_inputs_invalid"),
    (items("E4", 7), {**GOOD, "min_effect": True}, "effect_inputs_invalid"),
])
def test_publication_gate_fails_closed(evidence, measurements, reason):
    report = evaluate_publication_gate(evidence, measurements)
    assert report["publication_gate_passed"] is False and report["reason"] == reason


def test_production_commit_is_preceded_by_the_publication_gate_and_test_lane_is_not():
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    gate_at = source.index("evaluate_publication_gate(None,None)")
    commit_at = source.index("commit_sha=commit_evolution(")
    test_publish_at = source.index("publish_test_candidate(worktree")
    assert test_publish_at < gate_at < commit_at
    assert "if test_mode:" in source[test_publish_at - 120:test_publish_at]


def test_trial_state_records_phase_timings_and_current_authorization():
    runner = (ROOT / "aether/scripts/run_test_evolution.py").read_text(encoding="utf-8")
    assert '"phase_timings": details.get("phase_timings")' in runner
    assert '"last_completed_phase"' in runner
    assert "2026-12-11-standing-authorization" in runner
    evolution = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    assert "**_phase_details(phase_timings)" in evolution


def test_every_ledger_status_written_by_evolution_satisfies_the_schema_check():
    import re

    from aether.core.evolution import _ledger_status_and_verdict

    schema = (ROOT / "aether/storage/db.py").read_text(encoding="utf-8")
    block = schema[schema.index("CREATE TABLE IF NOT EXISTS evolution_ledger"):]
    allowed = set(re.findall(r"'([a-z_]+)'", block[block.index("CHECK(status IN"):block.index(")),")]))
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    written = set(re.findall(r'_update_safety_ledger\(\s*ledger_id,\s*"([a-z_]+)"', source))
    assert {"test_candidate_published", "test_validated", "test_rolled_back"} <= written
    for status in written:
        stored, verdict = _ledger_status_and_verdict(status, {"k": 1})
        assert stored in allowed, status
        if stored != status:
            assert verdict["test_lane_status"] == status and verdict["verdict"] == {"k": 1}
    for production in ("accepted", "applied", "probation"):
        assert _ledger_status_and_verdict(production, {})[0] == production
    assert all(_ledger_status_and_verdict(s, {})[0] not in {"accepted", "applied"}
               for s in ("test_candidate_published", "test_validated", "test_rolled_back",
                         "test_candidate_unverified"))


def test_canonical_typescript_formatting_is_idempotent_and_scoped(tmp_path):
    import shutil

    import pytest

    from aether.core.evolution import _canonicalize_typescript_target

    if shutil.which("node") is None or not (ROOT / "node_modules/typescript-api").exists():
        pytest.skip("Node and the typescript-api package are required (absent in the evolution sandbox copy)")
    (tmp_path / "src").mkdir()
    messy = tmp_path / "src/analysis-demo.ts"
    messy.write_text("export const a   =  1\nexport function f( x:number ){return x+1}\n", encoding="utf-8")
    assert _canonicalize_typescript_target(tmp_path, "src/analysis-demo.ts") == {"changed": True}
    formatted = messy.read_text(encoding="utf-8")
    assert "export const a = 1;" in formatted and formatted.endswith("\n")
    assert _canonicalize_typescript_target(tmp_path, "src/analysis-demo.ts") == {"changed": False}
    assert messy.read_text(encoding="utf-8") == formatted
    assert _canonicalize_typescript_target(tmp_path, "README.md")["reason"] == "not_typescript"
    outside = tmp_path.parent / "outside.ts"
    outside.write_text("export const x   = 1\n", encoding="utf-8")
    link = tmp_path / "src/link.ts"
    link.symlink_to(outside)
    with pytest.raises(RuntimeError):
        _canonicalize_typescript_target(tmp_path, "src/link.ts")
    assert outside.read_text(encoding="utf-8") == "export const x   = 1\n"


def test_sandbox_runs_the_repository_format_gate_and_evolution_formats_before_baseline():
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    assert '"format_check": ["node", "tests/format-check.mjs"]' in source
    assert source.index("_canonicalize_typescript_target(worktree,target)") < source.index(
        "baseline_validation=_baseline_validation_with_cache(baseline_root,head,test_mode)")


def _remote_check_failure(monkeypatch, ref):
    from types import SimpleNamespace

    from aether.core import git_sync

    calls = {"main_rollback": 0, "ref_delete": 0}
    monkeypatch.setenv("GITHUB_REPOSITORY", "ecooorg/Aether_Reverse")
    monkeypatch.setenv("GH_TOKEN", "test-token")
    monkeypatch.setattr(git_sync, "_gh", lambda *_a, **_k: SimpleNamespace(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr(git_sync, "time", SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda _s: None))
    sha = "c" * 40
    monkeypatch.setattr(
        git_sync, "_list_dispatch_runs",
        lambda *_a, **_k: [{"headSha": sha, "status": "completed", "conclusion": "failure", "databaseId": 1}],
    )

    def main_rollback(*_a, **_k):
        calls["main_rollback"] += 1
        return {"verified": False}

    def ref_delete(*_a, **_k):
        calls["ref_delete"] += 1
        return {"verified": True}

    monkeypatch.setattr(git_sync, "_dispatch_rollback", main_rollback)
    monkeypatch.setattr(git_sync, "_delete_test_candidate_ref", ref_delete)
    return git_sync.dispatch_required_checks(sha, {"security": {"remote_checks_timeout_seconds": 5}}, ref=ref), calls


def test_failed_checks_on_a_test_ref_delete_that_ref_instead_of_rolling_back_main(monkeypatch):
    result, calls = _remote_check_failure(monkeypatch, "aether-test-evolution/" + "a" * 32)
    assert result["ok"] is False and result["rollback"] == {"verified": True}
    assert calls == {"main_rollback": 0, "ref_delete": 1}


def test_failed_checks_on_main_still_use_the_main_rollback(monkeypatch):
    result, calls = _remote_check_failure(monkeypatch, "main")
    assert result["ok"] is False and result["rollback"] == {"verified": False}
    assert calls == {"main_rollback": 1, "ref_delete": 0}


def test_last_completed_phase_names_a_phase_not_a_counter():
    from aether.core.evolution import _last_completed_phase, _phase_details
    timings = {
        "candidate_generation_seconds": 1.0, "candidate_generation_attempts": 2,
        "candidate_application_seconds": 0.1, "candidate_formatting_seconds": 0.2,
        "candidate_formatting_changed": False,
    }
    assert _last_completed_phase(timings) == "candidate_formatting"
    assert _last_completed_phase({}) is None
    finished = {**timings, "remote_required_checks_seconds": 9.0, "full_verification_cycle_seconds": 99.0,
                "full_verification_cycle_wall_minutes": 1.65}
    assert _last_completed_phase(finished) == "remote_required_checks"
    details = _phase_details(timings)
    assert details["last_completed_phase"] == "candidate_formatting"
    assert details["phase_timings"] == timings and details["phase_timings"] is not timings


def test_every_published_failure_path_records_phase_timings():
    """CG-11: attempt 54 ended on an exception after publication and lost its timings."""
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    handler = source[source.index("    except Exception as exc:\n        if published_commit and test_mode:"):]
    handler = handler[:handler.index("_update_safety_ledger(ledger_id,\"rejected\"")]
    assert handler.count("**_phase_details(phase_timings)") == 3


def test_t2_03_rejection_keeps_the_numbers_needed_to_diagnose_it():
    """Attempt 58 (48766506327) recorded only the reason `admission_psi_or_robustness_gate`."""
    from aether.core.evolution import _gate_rejection_summary
    gate = {
        "status": "rejected", "candidate_gate_passed": False, "reason": "admission_psi_or_robustness_gate",
        "trace_gate": {
            "gate": "admission", "robustness": 0.82, "evidence_count": 3,
            "uncertainty": {"psi": 0.41, "family": {"nominal": 0.63}},
            "leave_one_out": [
                {"excluded_evidence_id": "ev-a", "nominal_delta": 0.05},
                {"excluded_evidence_id": "ev-b", "nominal_delta": 0.18},
            ],
        },
    }
    summary = _gate_rejection_summary(gate)
    assert summary == {
        "reason": "admission_psi_or_robustness_gate", "gate": "admission", "psi": 0.41, "confidence": 0.63,
        "robustness": 0.82, "evidence_count": 3, "most_influential_evidence_id": "ev-b",
        "most_influential_nominal_delta": 0.18,
    }
    empty = _gate_rejection_summary({"reason": "prediction_not_found"})
    assert empty["reason"] == "prediction_not_found" and empty["psi"] is None
    assert _gate_rejection_summary(None)["reason"] is None
    source = (ROOT / "aether/core/evolution.py").read_text(encoding="utf-8")
    assert 'rejection_context["t2_03_gate"]=_gate_rejection_summary(t2_gate)' in source
    assert "**_phase_details(phase_timings),**rejection_context}" in source
