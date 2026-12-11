from aether.config_loader import load_settings


def test_aether_settings_are_loaded_from_package_directory():
    settings=load_settings()
    assert settings["runtime"]["global_workspace_capacity"]==3
    assert settings["runtime"]["max_api_calls_per_pulse"] == 98
    assert settings["runtime"]["max_tokens_per_pulse"] == 84000
    assert settings["security"]["evolution_enabled"] is False


def test_grounding_settings_enable_shadow_mode_only():
    from aether.config_loader import grounding_settings

    settings = load_settings()
    assert grounding_settings(settings) == {"enabled": True, "mode": "shadow"}


def test_legacy_settings_without_grounding_remain_disabled():
    from aether.config_loader import grounding_settings

    assert grounding_settings({"runtime": {}, "security": {}}) == {
        "enabled": False,
        "mode": "disabled",
    }


def test_grounding_active_mode_fails_closed():
    from aether.config_loader import grounding_settings

    assert grounding_settings({"grounding": {"enabled": True, "mode": "active"}}) == {
        "enabled": False,
        "mode": "disabled",
    }
    assert grounding_settings({"grounding": {"enabled": False, "mode": "shadow"}}) == {
        "enabled": False,
        "mode": "disabled",
    }
