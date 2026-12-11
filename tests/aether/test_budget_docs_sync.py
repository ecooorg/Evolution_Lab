from pathlib import Path

from aether.config_loader import load_settings

ROOT = Path(__file__).resolve().parents[2]


def test_documented_pulse_budget_matches_settings():
    runtime = load_settings()["runtime"]
    calls, tokens = runtime["max_api_calls_per_pulse"], runtime["max_tokens_per_pulse"]
    architecture = (ROOT / "docs/AETHER_ARCHITECTURE.md").read_text(encoding="utf-8")
    capabilities = (ROOT / "docs/CAPABILITIES.md").read_text(encoding="utf-8")
    assert f"{calls}-request and {tokens:,}-token" in architecture
    assert f"{calls}-request / {tokens:,}-token" in capabilities
    assert "14-request and 12,000-token" not in architecture
    assert "14-request / 12,000-token" not in capabilities
