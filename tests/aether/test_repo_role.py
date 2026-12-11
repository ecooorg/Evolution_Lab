from pathlib import Path

import repo_role

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"


def test_production_is_never_classified_as_lab():
    if (WORKFLOWS / "aether_test_evolution.yml").is_file():
        assert repo_role.IS_LAB is False


def test_lab_requires_marker_and_missing_production_workflow():
    expected = (WORKFLOWS / "lab-session-worker.yml").is_file() and not (
        WORKFLOWS / "aether_test_evolution.yml"
    ).is_file()
    assert repo_role.IS_LAB is expected
