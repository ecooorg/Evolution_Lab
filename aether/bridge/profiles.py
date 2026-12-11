"""Fixed, reviewed Reverse profiles available to the Aether measurement bridge."""

from aether.storage.schemas import Profile


PROFILE_DEFINITIONS = {
    "health": Profile(
        name="health",
        command="doctor",
        mode="read-only",
        target_scope="none",
        expected_schema="doctor.v1",
        timeout_seconds=15,
        max_output_bytes=1_048_576,
        description="Read Reverse runtime and storage readiness.",
    ),
    "analyzers": Profile(
        name="analyzers",
        command="analyzers",
        mode="read-only",
        target_scope="none",
        expected_schema="analyzers.v1",
        timeout_seconds=15,
        max_output_bytes=1_048_576,
        description="List registered Reverse analysis providers.",
    ),
    "source_inventory": Profile(
        name="source_inventory",
        command="source",
        mode="read-only",
        target_scope="repository",
        expected_schema="source_inventory.v1",
        timeout_seconds=45,
        max_output_bytes=1_048_576,
        description="Inventory source files under an approved repository target.",
    ),
    "dependencies": Profile(
        name="dependencies",
        command="dependencies",
        mode="read-only",
        target_scope="repository",
        expected_schema="dependencies.v1",
        timeout_seconds=45,
        max_output_bytes=1_048_576,
        description="Resolve declared dependencies under an approved repository target.",
    ),
    "binary_header": Profile(
        name="binary_header",
        command="binary",
        mode="read-only",
        target_scope="corpus",
        expected_schema="binary_header.v1",
        timeout_seconds=30,
        max_output_bytes=1_048_576,
        description="Inspect a generated binary fixture from the controlled corpus only.",
    ),
    "compare_runs": Profile(
        name="compare_runs",
        command="compare",
        mode="read-only",
        target_scope="repository",
        expected_schema="compare_runs.v1",
        timeout_seconds=30,
        max_output_bytes=1_048_576,
        description="Compare two saved benchmark result files within the approved repository root.",
    ),
    "bench_cli": Profile(
        name="bench_cli",
        command="benchmark",
        mode="controlled-exec",
        target_scope="corpus",
        expected_schema="bench_cli.v1",
        timeout_seconds=60,
        max_output_bytes=1_048_576,
        description="Run the fixed benchmark script from the controlled corpus in Docker.",
    ),
    "validate_golden": Profile(
        name="validate_golden",
        command="validate",
        mode="controlled-exec",
        target_scope="corpus",
        expected_schema="validate_golden.v1",
        timeout_seconds=60,
        max_output_bytes=1_048_576,
        description="Validate a fixed corpus script against its committed expected JSON in Docker.",
    ),
}


def get_profile(name: str) -> Profile:
    """Return a defensive copy; unknown profile names fail closed."""
    try:
        return PROFILE_DEFINITIONS[name].model_copy(deep=True)
    except KeyError as exc:
        raise KeyError(f"Unknown Aether Reverse profile: {name}") from exc


def list_profiles() -> list[Profile]:
    """Return defensive copies in stable, deterministic name order."""
    return [get_profile(name) for name in sorted(PROFILE_DEFINITIONS)]
