from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent


def load_settings():
    return yaml.safe_load((ROOT / "config/settings.yaml").read_text(encoding="utf-8"))


def grounding_settings(settings):
    """Return safe GROUND flags; legacy configs default to fully disabled."""
    configured = settings.get("grounding") if isinstance(settings, dict) else None
    if not isinstance(configured, dict) or configured.get("mode") != "shadow":
        return {"enabled": False, "mode": "disabled"}
    enabled = configured.get("enabled") is True
    return {"enabled": enabled, "mode": "shadow" if enabled else "disabled"}
