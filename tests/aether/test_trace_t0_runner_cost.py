import json
import subprocess
import sys
from pathlib import Path


_SCRIPT = Path(__file__).with_name("trace_t0_runner_cost.py")


def _run_probe(output: Path) -> dict:
    subprocess.run(
        [
            sys.executable,
            str(_SCRIPT),
            "--trials",
            "4",
            "--variables",
            "6",
            "--output",
            str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return json.loads(output.read_text(encoding="utf-8"))


def test_t0_cost_probe_is_deterministic_and_bounded(tmp_path):
    first = _run_probe(tmp_path / "first.json")
    second = _run_probe(tmp_path / "second.json")

    assert first["trials"] == 4
    assert first["variables_per_world"] == 6
    assert first["states_per_history"] == 64
    assert first["seed_digest_sha256"] == second["seed_digest_sha256"]
    assert first["measurements"]["max_posterior_normalization_error"] < 1e-12
    assert first["projection"]["trials"] == 1000
    assert "not production retrodiction" in first["scope"]


def test_t0_cost_probe_rejects_worlds_above_exact_enumeration_limit(tmp_path):
    output = tmp_path / "invalid.json"
    result = subprocess.run(
        [
            sys.executable,
            str(_SCRIPT),
            "--trials",
            "1",
            "--variables",
            "13",
            "--output",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode != 0
    assert "variables must be between 1 and 12" in result.stderr
    assert not output.exists()
