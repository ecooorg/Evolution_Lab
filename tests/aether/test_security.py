from aether.core.critic import path_decision


def test_every_workflow_is_protected():
    settings={"security":{"protected_paths":["aether/core/"],"allowed_evolution_paths":["src/*.ts"]}}
    assert not path_decision(".github/workflows/ci.yml",settings)[0]
    assert not path_decision(".github/workflows/aether_pulse.yml",settings)[0]


def test_allowlist_is_required():
    settings={"security":{"protected_paths":["aether/core/"],"allowed_evolution_paths":["src/analysis-*.ts"]}}
    assert path_decision("src/analysis-x.ts",settings)[0]
    assert not path_decision("src/cli-main.ts",settings)[0]
    assert not path_decision("aether/core/critic.py",settings)[0]
