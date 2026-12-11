from pathlib import Path

from aether.core.evolution import _run

ROOT = Path(__file__).resolve().parents[2]
SANDBOX_ENV = {
    "REVERSE_MODE": "CONTROLLED_EXECUTION",
    "REVERSE_COMMAND_ALLOWLIST": "node",
    "REVERSE_CWD_ROOT": "/workspace/tests/reverse/grounding-corpus",
    "REVERSE_HOME": "/tmp/reverse-grounding",
}


def main():
    result = _run(
        ["node", "tests/aether/grounding_docker_acceptance.mjs"],
        ROOT,
        timeout=150,
        sandbox_env=SANDBOX_ENV,
    )
    if not result["ok"]:
        raise SystemExit(
            "G0 controlled Docker acceptance failed: "
            + result.get("stderr", "")
            + result.get("stdout", "")
        )
    output = result.get("stdout", "")
    if "AETHER_GROUND_BENCHMARK_RESULT=" not in output:
        raise SystemExit("G0 benchmark result marker missing from sandbox output")
    if "AETHER_GROUND_VALIDATE_RESULT=" not in output:
        raise SystemExit("G0 validation result marker missing from sandbox output")
    print(output)


if __name__ == "__main__":
    main()
