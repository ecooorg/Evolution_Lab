from types import SimpleNamespace

import pytest

from aether.llm import gemini_client


KEY_NAMES = (
    "GEMINI_API_KEY",
    "GEMINI_API_KEY_4",
    "GEMINI_API_KEY_5",
    "GEMINI_API_KEY_6",
    "GEMINI_API_KEY_7",
    "GEMINI_API_KEY_8",
    "GEMINI_API_KEY_9",
)


def _clear_keys(monkeypatch):
    for name in KEY_NAMES:
        monkeypatch.delenv(name, raising=False)


def _settings(max_calls=98):
    return {"runtime": {
        "max_api_calls_per_pulse": max_calls,
        "max_tokens_per_pulse": 84000,
        "fast_model": "fast",
        "deep_model": "deep",
    }}


def test_configured_keys_are_ordered_and_deduplicated(monkeypatch):
    _clear_keys(monkeypatch)
    for index, name in enumerate(KEY_NAMES):
        monkeypatch.setenv(name, "duplicate" if index == 1 else f"key-{index}")
    assert gemini_client._configured_api_keys() == [
        "key-0", "duplicate", "key-2", "key-3", "key-4", "key-5", "key-6"
    ]


def test_any_of_seven_keys_enables_gemini(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY_9", "last-project")
    assert gemini_client.has_api_key() is True


def test_no_configured_key_fails_clearly(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setattr(gemini_client, "load_settings", _settings)
    with pytest.raises(gemini_client.GeminiRequestError, match="GEMINI_API_KEY"):
        gemini_client.generate("hello")


def test_generate_falls_back_through_all_seven_projects(monkeypatch):
    _clear_keys(monkeypatch)
    keys = [f"project-{index}" for index in range(7)]
    for name, value in zip(KEY_NAMES, keys, strict=True):
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "one-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")
    monkeypatch.setattr(gemini_client, "load_settings", _settings)
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: None)
    monkeypatch.setattr(gemini_client, "record_tokens", lambda count: None)

    calls = []

    class FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.models = self

        def generate_content(self, **kwargs):
            calls.append(self.api_key)
            if self.api_key != keys[-1]:
                raise RuntimeError("simulated failure")
            return SimpleNamespace(text="last-key-ok", usage_metadata=None)

    monkeypatch.setattr("google.genai.Client", FakeClient)
    gemini_client.reset_pulse_budget()
    assert gemini_client.generate("hello") == "last-key-ok"
    assert calls == keys
    assert gemini_client._CALLS_THIS_PULSE == 7


def test_full_two_model_cascade_reaches_seventh_key(monkeypatch):
    _clear_keys(monkeypatch)
    keys = [f"project-{index}" for index in range(7)]
    for name, value in zip(KEY_NAMES, keys, strict=True):
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "model-a,model-b")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")
    monkeypatch.setattr(gemini_client, "load_settings", _settings)
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: None)
    monkeypatch.setattr(gemini_client, "record_tokens", lambda count: None)
    calls = []

    class FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.models = self

        def generate_content(self, model, **kwargs):
            calls.append((self.api_key, model))
            if self.api_key != keys[-1]:
                raise RuntimeError("simulated failure")
            return SimpleNamespace(text="last-key-ok", usage_metadata=None)

    monkeypatch.setattr("google.genai.Client", FakeClient)
    gemini_client.reset_pulse_budget()
    assert gemini_client.generate("hello") == "last-key-ok"
    assert calls == [
        (key, model) for key in keys[:-1] for model in ("model-a", "model-b")
    ] + [(keys[-1], "model-a")]
    assert gemini_client._CALLS_THIS_PULSE == 13


def test_repository_runtime_budgets_are_sevenfold(monkeypatch):
    runtime = gemini_client.load_settings()["runtime"]
    assert runtime["max_api_calls_per_pulse"] == 98
    assert runtime["max_tokens_per_pulse"] == 84000
