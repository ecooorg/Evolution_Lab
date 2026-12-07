from aether.config_loader import load_settings


def test_aether_settings_are_loaded_from_package_directory():
    settings=load_settings()
    assert settings["runtime"]["global_workspace_capacity"]==3
    assert settings["security"]["evolution_enabled"] is False
