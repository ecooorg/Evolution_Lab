import json
from pathlib import Path

import pytest

from aether.bridge.profiles import PROFILE_DEFINITIONS, get_profile, list_profiles


ROOT = Path(__file__).resolve().parents[2]


def test_profile_registry_matches_the_verified_g0_golden_inventory():
    golden = json.loads(
        (ROOT / "tests/reverse/samples/cli-profiles.json").read_text(encoding="utf-8")
    )

    assert set(PROFILE_DEFINITIONS) == set(golden)
    assert [profile.name for profile in list_profiles()] == sorted(golden)


def test_profiles_are_fixed_bounded_and_use_only_documented_modes():
    profiles = list_profiles()

    assert all(profile.mode in {"read-only", "controlled-exec"} for profile in profiles)
    assert all(1 <= profile.timeout_seconds <= 120 for profile in profiles)
    assert all(1 <= profile.max_output_bytes <= 1_048_576 for profile in profiles)
    assert get_profile("health").command == "doctor"
    assert get_profile("analyzers").command == "analyzers"
    assert get_profile("source_inventory").target_scope == "repository"
    assert get_profile("binary_header").target_scope == "corpus"
    assert get_profile("bench_cli").mode == "controlled-exec"
    assert get_profile("validate_golden").mode == "controlled-exec"


def test_profile_registry_excludes_unstable_or_arbitrary_command_surfaces():
    names = set(PROFILE_DEFINITIONS)

    assert "hotspots" not in names
    assert "fixtures" not in names
    assert "processes" not in names
    assert "workspace" not in names
    assert "mcp" not in names
    with pytest.raises(KeyError, match="Unknown Aether Reverse profile"):
        get_profile("run-anything")


def test_profile_reads_are_defensive_copies():
    first = get_profile("health")
    first.description = "caller mutation"
    second = get_profile("health")

    assert second.description != "caller mutation"
    assert PROFILE_DEFINITIONS["health"].description != "caller mutation"
