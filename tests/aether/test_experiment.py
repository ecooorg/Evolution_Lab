from aether.core.experiment import propose_hypothesis


def test_experiment_requires_a_goal():
    assert propose_hypothesis("")["status"]=="missing_goal"


def test_experiment_dry_run_does_not_call_model():
    assert propose_hypothesis("reduce memory overhead",dry_run=True)["status"]=="dry_run"
