from aether.storage.schemas import Signal,ConsciousHypothesis
from aether.core.attention import compete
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
