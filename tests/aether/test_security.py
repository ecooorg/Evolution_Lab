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


def test_recursive_globs_match_path_segments():
    settings={"security":{
        "protected_paths":["aether/core/"],
        "allowed_evolution_paths":["src/**/analysis-*.ts"]
    }}
    assert path_decision("src/analysis-root.ts",settings)[0]
    assert path_decision("src/nested/analysis-one.ts",settings)[0]
    assert path_decision("src/nested/deep/analysis-two.ts",settings)[0]
    assert not path_decision("src/nested/deep/other.ts",settings)[0]


def test_single_star_never_crosses_a_directory():
    settings={"security":{
        "protected_paths":[],
        "allowed_evolution_paths":["src/*.ts"]
    }}
    assert path_decision("src/analysis.ts",settings)[0]
    assert not path_decision("src/nested/analysis.ts",settings)[0]


def test_path_matcher_rejects_ambiguous_or_traversal_paths():
    settings={"security":{
        "protected_paths":[],
        "allowed_evolution_paths":["src/**/analysis-*.ts"]
    }}
    for unsafe in ("../src/analysis-x.ts", "src/../src/analysis-x.ts",
                   "src//analysis-x.ts", "/src/analysis-x.ts",
                   "src\\\\nested\\\\analysis-x.ts"):
        assert not path_decision(unsafe,settings)[0]
