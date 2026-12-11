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


def _runtime(max_calls=98):
    return {
        "runtime": {
            "max_api_calls_per_pulse": max_calls,
            "max_tokens_per_pulse": 84000,
            "fast_model": "fast",
            "deep_model": "deep",
        }
    }


def _clear_keys(monkeypatch):
    for name in KEY_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_repository_runtime_budgets_are_sevenfold():
    runtime = gemini_client.load_settings()["runtime"]
    assert runtime["max_api_calls_per_pulse"] == 98
    assert runtime["max_tokens_per_pulse"] == 84000


def test_configured_keys_are_ordered_and_deduplicated(monkeypatch):
    for index, name in enumerate(KEY_NAMES):
        monkeypatch.setenv(name, "shared-key" if index == 1 else f"key-{index}")
    assert gemini_client._configured_api_keys() == [
        "key-0", "shared-key", "key-2", "key-3", "key-4", "key-5", "key-6"
    ]


def test_has_api_key_recognizes_any_numbered_carousel_secret(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY_9", "key-nine")
    assert gemini_client.has_api_key() is True


def test_has_api_key_false_when_no_key_exists(monkeypatch):
    _clear_keys(monkeypatch)
    assert gemini_client.has_api_key() is False


def test_legacy_primary_key_remains_supported(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "legacy-primary")
    assert gemini_client._configured_api_keys() == ["legacy-primary"]


def test_generate_falls_back_from_primary_to_first_secondary_key(monkeypatch):
    calls = []

    class FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.models = self

        def generate_content(self, **kwargs):
            calls.append(self.api_key)
            if self.api_key == "bad-primary":
                raise RuntimeError("invalid key")
            return SimpleNamespace(
                text="ok", usage_metadata=SimpleNamespace(total_token_count=3)
            )

    monkeypatch.setenv("GEMINI_API_KEY", "bad-primary")
    monkeypatch.setenv("GEMINI_API_KEY_4", "good-four")
    for name in KEY_NAMES[2:]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(gemini_client, "load_settings", lambda: _runtime())
    monkeypatch.setattr("google.genai.Client", FakeClient)
    recorded = []
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: recorded.append(1))
    monkeypatch.setattr(gemini_client, "record_tokens", lambda count: None)
    gemini_client.reset_pulse_budget()

    assert gemini_client.generate("hello") == "ok"
    assert calls == ["bad-primary", "good-four"]
    assert len(recorded) == 2


def test_generate_falls_back_through_all_six_secondary_keys(monkeypatch):
    calls = []
    keys = [f"credential-{index}" for index in range(7)]
    for name, value in zip(KEY_NAMES, keys, strict=True):
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "one-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")

    class ServiceUnavailable(Exception):
        status_code = 503

    class FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.models = self

        def generate_content(self, **kwargs):
            calls.append(self.api_key)
            if self.api_key != keys[-1]:
                raise ServiceUnavailable("provider unavailable")
            return SimpleNamespace(text="carousel-ok", usage_metadata=None)

    monkeypatch.setattr(gemini_client, "load_settings", lambda: _runtime())
    monkeypatch.setattr("google.genai.Client", FakeClient)
    recorded = []
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: recorded.append(1))
    monkeypatch.setattr(gemini_client, "record_tokens", lambda count: None)
    gemini_client.reset_pulse_budget()

    assert gemini_client.generate("hello") == "carousel-ok"
    assert calls == keys
    assert len(recorded) == 7


def test_full_two_model_cascade_reaches_seventh_key_within_pulse_budget(monkeypatch):
    keys = [f"credential-{index}" for index in range(7)]
    models = ["model-a", "model-b"]
    calls = []
    for name, value in zip(KEY_NAMES, keys, strict=True):
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", ",".join(models))
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")

    class ServiceUnavailable(Exception):
        status_code = 503

    class FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.models = self

        def generate_content(self, model, **kwargs):
            calls.append((self.api_key, model))
            if self.api_key != keys[-1]:
                raise ServiceUnavailable("provider unavailable")
            return SimpleNamespace(text="last-key-ok", usage_metadata=None)

    monkeypatch.setattr(gemini_client, "load_settings", lambda: _runtime())
    monkeypatch.setattr("google.genai.Client", FakeClient)
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: None)
    monkeypatch.setattr(gemini_client, "record_tokens", lambda count: None)
    gemini_client.reset_pulse_budget()

    assert gemini_client.generate("hello") == "last-key-ok"
    assert calls == [
        (key, model) for key in keys[:-1] for model in models
    ] + [(keys[-1], models[0])]
    assert gemini_client._CALLS_THIS_PULSE == 13


def test_generate_fails_clearly_when_no_key_configured(monkeypatch):
    _clear_keys(monkeypatch)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        gemini_client.generate("hello")


def test_model_cascade_uses_variables_and_deduplicates(monkeypatch):
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "gemini-a, gemini-b,gemini-a")
    monkeypatch.setenv("MODEL_CASCADE_STRONG", "gemini-c, gemini-d")
    assert gemini_client._model_cascade(False) == ["gemini-a", "gemini-b"]
    assert gemini_client._model_cascade(True) == ["gemini-c", "gemini-d"]


def test_generate_falls_back_across_models_before_second_key(monkeypatch):
    calls = []

    class FakeClient:
        def __init__(self, api_key):
            self.api_key = api_key
            self.models = self

        def generate_content(self, model, **kwargs):
            calls.append((self.api_key, model))
            if model == "bad-model":
                raise RuntimeError("model unavailable")
            return SimpleNamespace(text="cascade-ok", usage_metadata=None)

    monkeypatch.setenv("GEMINI_API_KEY", "first")
    for name in KEY_NAMES[1:]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "bad-model,good-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")
    monkeypatch.setattr(gemini_client, "load_settings", lambda: _runtime())
    monkeypatch.setattr("google.genai.Client", FakeClient)
    recorded = []
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: recorded.append(1))
    monkeypatch.setattr(gemini_client, "record_tokens", lambda count: None)
    gemini_client.reset_pulse_budget()

    assert gemini_client.generate("hello") == "cascade-ok"
    assert calls == [("first", "bad-model"), ("first", "good-model")]
    assert len(recorded) == 2


def test_gemini_failure_is_sanitized(monkeypatch):
    class BrokenClient:
        def __init__(self, api_key):
            self.models = self

        def generate_content(self, **kwargs):
            raise RuntimeError("secret=must-never-appear")

    monkeypatch.setenv("GEMINI_API_KEY", "private-key")
    for name in KEY_NAMES[1:]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "bad-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")
    monkeypatch.setattr(gemini_client, "load_settings", lambda: _runtime())
    monkeypatch.setattr("google.genai.Client", BrokenClient)
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: None)
    gemini_client.reset_pulse_budget()

    with pytest.raises(gemini_client.GeminiRequestError) as error:
        gemini_client.generate("hello")
    assert "secret=" not in str(error.value)
    assert "private-key" not in str(error.value)
    assert "key1/bad-model:SDK_ERROR" in str(error.value)


def test_model_fallback_attempts_consume_each_api_call_budget(monkeypatch):
    calls = []

    class FakeClient:
        def __init__(self, api_key):
            self.models = self

        def generate_content(self, model, **kwargs):
            calls.append(model)
            raise RuntimeError("unavailable")

    monkeypatch.setenv("GEMINI_API_KEY", "key")
    for name in KEY_NAMES[1:]:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT", "first-model,second-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE", "true")
    monkeypatch.setattr(
        gemini_client, "load_settings", lambda: _runtime(max_calls=1)
    )
    monkeypatch.setattr("google.genai.Client", FakeClient)
    monkeypatch.setattr(gemini_client, "record_api_call", lambda: None)
    gemini_client.reset_pulse_budget()

    with pytest.raises(gemini_client.GeminiRequestError, match="budget:EXHAUSTED"):
        gemini_client.generate("hello")
    assert calls == ["first-model"]
    assert gemini_client._CALLS_THIS_PULSE == 1
