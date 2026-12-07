from types import SimpleNamespace
import pytest
from aether.llm import gemini_client


def test_configured_keys_are_ordered_and_deduplicated(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY_8","key-eight")
    monkeypatch.setenv("GEMINI_API_KEY_9","key-nine")
    monkeypatch.setenv("GEMINI_API_KEY","key-eight")
    assert gemini_client._configured_api_keys()==["key-eight","key-nine"]


def test_has_api_key_recognizes_numbered_secrets(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    monkeypatch.setenv("GEMINI_API_KEY_8","key-eight")
    monkeypatch.delenv("GEMINI_API_KEY_9",raising=False)
    assert gemini_client.has_api_key() is True


def test_has_api_key_false_when_no_key_exists(monkeypatch):
    for name in ("GEMINI_API_KEY_8","GEMINI_API_KEY_9","GEMINI_API_KEY"):
        monkeypatch.delenv(name,raising=False)
    assert gemini_client.has_api_key() is False


def test_legacy_key_remains_supported(monkeypatch):
    for name in ("GEMINI_API_KEY_8","GEMINI_API_KEY_9"):
        monkeypatch.delenv(name,raising=False)
    monkeypatch.setenv("GEMINI_API_KEY","legacy")
    assert gemini_client._configured_api_keys()==["legacy"]


def test_generate_falls_back_to_second_key(monkeypatch):
    calls=[]
    class FakeClient:
        def __init__(self,api_key):
            self.api_key=api_key
            self.models=self
        def generate_content(self,**kwargs):
            calls.append(self.api_key)
            if self.api_key=="bad-key":
                raise RuntimeError("invalid key")
            return SimpleNamespace(text="ok",usage_metadata=SimpleNamespace(total_token_count=3))
    monkeypatch.setenv("GEMINI_API_KEY_8","bad-key")
    monkeypatch.setenv("GEMINI_API_KEY_9","good-key")
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    monkeypatch.setattr(gemini_client,"load_settings",lambda:{"runtime":{
        "max_api_calls_per_pulse":8,"max_tokens_per_pulse":100,
        "fast_model":"fast","deep_model":"deep"}})
    monkeypatch.setattr("google.genai.Client",FakeClient)
    recorded=[]
    monkeypatch.setattr(gemini_client,"record_api_call",lambda:recorded.append(1))
    monkeypatch.setattr(gemini_client,"record_tokens",lambda count:None)
    gemini_client.reset_pulse_budget()
    assert gemini_client.generate("hello")=="ok"
    assert calls==["bad-key","good-key"]
    assert len(recorded)==2



def test_generate_retries_transient_503_once(monkeypatch):
    calls=[]
    class BusyError(Exception):
        status_code=503
    class FakeClient:
        def __init__(self,api_key):
            self.models=self
        def generate_content(self,**kwargs):
            calls.append(kwargs["model"])
            if len(calls)==1:
                raise BusyError("temporarily unavailable")
            return SimpleNamespace(text="recovered",usage_metadata=None)
    monkeypatch.setenv("GEMINI_API_KEY_7","project-seven")
    monkeypatch.delenv("GEMINI_API_KEY_8",raising=False)
    monkeypatch.delenv("GEMINI_API_KEY_9",raising=False)
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE","true")
    monkeypatch.setenv("MODEL_CASCADE_LIGHT","gemini-test")
    monkeypatch.setattr(gemini_client,"load_settings",lambda:{"runtime":{
        "max_api_calls_per_pulse":8,"max_tokens_per_pulse":100,
        "fast_model":"fast","deep_model":"deep"}})
    monkeypatch.setattr("google.genai.Client",FakeClient)
    monkeypatch.setattr(gemini_client.time,"sleep",lambda seconds:None)
    monkeypatch.setattr(gemini_client,"record_api_call",lambda:None)
    monkeypatch.setattr(gemini_client,"record_tokens",lambda count:None)
    gemini_client.reset_pulse_budget()
    assert gemini_client.generate("hello")=="recovered"
    assert calls==["gemini-test","gemini-test"]
    assert gemini_client._CALLS_THIS_PULSE==2

def test_generate_fails_clearly_when_no_key_configured(monkeypatch):
    for name in ("GEMINI_API_KEY_8","GEMINI_API_KEY_9","GEMINI_API_KEY"):
        monkeypatch.delenv(name,raising=False)
    with pytest.raises(RuntimeError,match="GEMINI_API_KEY_8"):
        gemini_client.generate("hello")

def test_model_cascade_uses_variables_and_deduplicates(monkeypatch):
    monkeypatch.setenv("MODEL_CASCADE_LIGHT","gemini-a, gemini-b,gemini-a")
    monkeypatch.setenv("MODEL_CASCADE_STRONG","gemini-c, gemini-d")
    assert gemini_client._model_cascade(False)==["gemini-a","gemini-b"]
    assert gemini_client._model_cascade(True)==["gemini-c","gemini-d"]


def test_generate_falls_back_across_models_before_second_key(monkeypatch):
    calls=[]
    class FakeClient:
        def __init__(self,api_key):
            self.api_key=api_key
            self.models=self
        def generate_content(self,model,**kwargs):
            calls.append((self.api_key,model))
            if model=="bad-model":
                raise RuntimeError("model unavailable")
            return SimpleNamespace(text="cascade-ok",usage_metadata=None)
    monkeypatch.setenv("GEMINI_API_KEY_8","first")
    monkeypatch.delenv("GEMINI_API_KEY_9",raising=False)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT","bad-model,good-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE","true")
    monkeypatch.setattr(gemini_client,"load_settings",lambda:{"runtime":{
        "max_api_calls_per_pulse":8,"max_tokens_per_pulse":100,
        "fast_model":"legacy-fast","deep_model":"legacy-deep"}})
    monkeypatch.setattr("google.genai.Client",FakeClient)
    recorded=[]
    monkeypatch.setattr(gemini_client,"record_api_call",lambda:recorded.append(1))
    monkeypatch.setattr(gemini_client,"record_tokens",lambda count:None)
    gemini_client.reset_pulse_budget()
    assert gemini_client.generate("hello")=="cascade-ok"
    assert calls==[("first","bad-model"),("first","good-model")]
    assert len(recorded)==2


def test_gemini_failure_is_sanitized(monkeypatch):
    class BrokenClient:
        def __init__(self,api_key):
            self.models=self
        def generate_content(self,**kwargs):
            raise RuntimeError("secret=must-never-appear")
    monkeypatch.setenv("GEMINI_API_KEY_8","private-key")
    monkeypatch.delenv("GEMINI_API_KEY_9",raising=False)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT","bad-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE","true")
    monkeypatch.setattr(gemini_client,"load_settings",lambda:{"runtime":{
        "max_api_calls_per_pulse":8,"max_tokens_per_pulse":100,
        "fast_model":"legacy-fast","deep_model":"legacy-deep"}})
    monkeypatch.setattr("google.genai.Client",BrokenClient)
    monkeypatch.setattr(gemini_client,"record_api_call",lambda:None)
    gemini_client.reset_pulse_budget()
    with pytest.raises(gemini_client.GeminiRequestError) as error:
        gemini_client.generate("hello")
    assert "secret=" not in str(error.value)
    assert "private-key" not in str(error.value)
    assert "bad-model:SDK_ERROR" in str(error.value)


def test_model_fallback_attempts_consume_each_api_call_budget(monkeypatch):
    calls=[]
    class FakeClient:
        def __init__(self,api_key): self.models=self
        def generate_content(self,model,**kwargs):
            calls.append(model)
            raise RuntimeError("unavailable")
    monkeypatch.setenv("GEMINI_API_KEY_8","key")
    monkeypatch.delenv("GEMINI_API_KEY_9",raising=False)
    monkeypatch.setenv("MODEL_CASCADE_LIGHT","first-model,second-model")
    monkeypatch.setenv("AETHER_GEMINI_DIRECT_MODE","true")
    monkeypatch.setattr(gemini_client,"load_settings",lambda:{"runtime":{
        "max_api_calls_per_pulse":1,"max_tokens_per_pulse":100,
        "fast_model":"legacy-fast","deep_model":"legacy-deep"}})
    monkeypatch.setattr("google.genai.Client",FakeClient)
    monkeypatch.setattr(gemini_client,"record_api_call",lambda:None)
    gemini_client.reset_pulse_budget()
    with pytest.raises(gemini_client.GeminiRequestError,match="budget:EXHAUSTED"):
        gemini_client.generate("hello")
    assert calls==["first-model"]
    assert gemini_client._CALLS_THIS_PULSE==1
