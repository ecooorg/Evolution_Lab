"""Tests for the isolated lab's Gemini credential carousel."""

import io
import json
import urllib.error

import pytest

from aether_lab import gemini


KEY_NAMES = gemini.KEY_ENV_NAMES


def _clear_keys(monkeypatch):
    for name in KEY_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_configured_keys_are_ordered_and_deduplicated(monkeypatch):
    _clear_keys(monkeypatch)
    for index, name in enumerate(KEY_NAMES):
        monkeypatch.setenv(name, "duplicate" if index == 1 else f"key-{index}")
    assert gemini._configured_api_keys() == [
        "key-0", "duplicate", "key-2", "key-3", "key-4", "key-5", "key-6"
    ]


def test_no_configured_key_fails_without_network(monkeypatch):
    _clear_keys(monkeypatch)
    with pytest.raises(RuntimeError, match="No Gemini key is configured"):
        gemini.propose_source("def unique_sorted(values): pass", "test")


def test_proposal_falls_back_through_all_seven_projects(monkeypatch):
    _clear_keys(monkeypatch)
    keys = [f"project-key-{index}" for index in range(7)]
    for name, value in zip(KEY_NAMES, keys, strict=True):
        monkeypatch.setenv(name, value)
    requests = []

    def fake_urlopen(request, timeout):
        requests.append(request)
        if len(requests) < 7:
            raise urllib.error.URLError("simulated project quota failure")
        payload = {
            "candidates": [{
                "content": {"parts": [{"text": "```python\ndef unique_sorted(values):\n    return sorted(set(values))\n```"}]}
            }]
        }
        return io.BytesIO(json.dumps(payload).encode("utf-8"))

    monkeypatch.setattr(gemini.urllib.request, "urlopen", fake_urlopen)
    result = gemini.propose_source("def unique_sorted(values): pass", "sort uniquely")

    assert result == "def unique_sorted(values):\n    return sorted(set(values))\n"
    assert [request.headers["x-goog-api-key"] for request in requests] == keys
    assert all("key=" not in request.full_url for request in requests)


def test_failure_report_never_contains_key_material(monkeypatch):
    _clear_keys(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "secret-primary")

    def fake_urlopen(request, timeout):
        raise urllib.error.URLError("secret-primary must not leak")

    monkeypatch.setattr(gemini.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError) as error:
        gemini.propose_source("source", "task")
    assert "secret-primary" not in str(error.value)
    assert "key1:URLError" in str(error.value)
