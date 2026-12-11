from aether.core import independent_critic


def test_independent_critic_never_grants_execution_or_evolution_authority():
    class Hypothesis:
        target_component = "src/analysis-demo.ts"

    result = independent_critic.evaluate_independent_candidate_gate(
        Hypothesis(), "not-a-sha", "pred_missing", ["ev_missing"],
        {"security": {"protected_paths": ["aether/core/"],
                      "allowed_evolution_paths": ["src/**/analysis-*.ts"]}},
    )
    assert result["status"] == "rejected"
    assert result["validation_eligible"] is False
    assert result["candidate_execution_authorized"] is False
    assert result["evolution_authority"] is False
    assert result["reason"] == "candidate_sha_invalid"
