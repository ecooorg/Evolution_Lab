import json
from types import SimpleNamespace

from aether.bridge import reverse_adapter
from aether.bridge.profiles import list_profiles
from aether.bridge.reverse_adapter import SAFE_COMMANDS, run_reverse


def test_reverse_adapter_is_read_only():
    assert SAFE_COMMANDS == {"doctor", "analyzers", "--help"}
    assert run_reverse("optimize")["status"] == "rejected"


def test_measurement_profiles_are_separate_from_the_legacy_command_allowlist():
    profiles = list_profiles()
    assert [profile.name for profile in profiles] == [
        "analyzers",
        "bench_cli",
        "binary_header",
        "compare_runs",
        "dependencies",
        "health",
        "source_inventory",
        "validate_golden",
    ]
    assert SAFE_COMMANDS == {"doctor", "analyzers", "--help"}
    assert {profile.command for profile in profiles} - SAFE_COMMANDS == {
        "source",
        "dependencies",
        "binary",
        "compare",
        "benchmark",
        "validate",
    }
    assert run_reverse("optimize")["status"] == "rejected"


def test_legacy_run_reverse_default_call_and_response_shape_are_unchanged(monkeypatch):
    captured = {}

    def fake_run(argv, **kwargs):
        captured["argv"] = argv
        captured["kwargs"] = kwargs
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"operation": "doctor", "status": "completed"}),
            stderr="",
        )

    monkeypatch.setattr(reverse_adapter.subprocess, "run", fake_run)
    result = run_reverse()

    assert result == {
        "status": "completed",
        "exit_code": 0,
        "result": {"operation": "doctor", "status": "completed"},
        "stderr": "",
    }
    assert captured["argv"] == [
        "node",
        str(reverse_adapter.ROOT / "dist" / "cli-main.js"),
        "doctor",
    ]
    assert captured["kwargs"]["cwd"] == reverse_adapter.ROOT
    assert captured["kwargs"]["timeout"] == 45
    assert captured["kwargs"]["check"] is False


def test_legacy_run_reverse_timeout_remains_clamped(monkeypatch):
    captured = {}

    def fake_run(argv, **kwargs):
        captured["timeout"] = kwargs["timeout"]
        return SimpleNamespace(returncode=0, stdout="{}", stderr="")

    monkeypatch.setattr(reverse_adapter.subprocess, "run", fake_run)
    run_reverse("analyzers", timeout=500)
    assert captured["timeout"] == 120
