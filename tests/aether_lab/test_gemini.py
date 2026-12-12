"""Tests for the isolated lab's Gemini credential carousel."""

import io
import json
import os
import unittest
import urllib.error
from unittest.mock import patch

from aether_lab import gemini


KEY_NAMES = gemini.KEY_ENV_NAMES
OK = {"candidates": [{"content": {"parts": [{"text": "def unique_sorted(values):\n    return sorted(set(values))"}]}}],
      "usageMetadata": {"totalTokenCount": 321}}


def http_error(code):
    return urllib.error.HTTPError("https://example.invalid", code, "x", {}, io.BytesIO(b"{}"))


def scripted(*outcomes):
    """urlopen replacement: each outcome is an exception to raise or a payload to return; records calls."""
    calls = []
    queue = list(outcomes)

    def fake(request, timeout):
        calls.append({k.lower(): v for k, v in request.header_items()}["x-goog-api-key"])
        outcome = queue.pop(0) if queue else queue_default
        if isinstance(outcome, BaseException):
            raise outcome
        return io.BytesIO(json.dumps(outcome).encode("utf-8"))
    queue_default = http_error(500)
    return fake, calls


class GeminiCarouselTests(unittest.TestCase):
    def setUp(self):
        for name in KEY_NAMES:
            os.environ.pop(name, None)

    def tearDown(self):
        for name in KEY_NAMES:
            os.environ.pop(name, None)

    def test_configured_keys_are_ordered_and_deduplicated(self):
        for index, name in enumerate(KEY_NAMES):
            os.environ[name] = "duplicate" if index == 1 else f"key-{index}"
        self.assertEqual(
            gemini._configured_api_keys(),
            ["key-0", "duplicate", "key-2", "key-3", "key-4", "key-5", "key-6"],
        )

    def test_no_configured_key_fails_without_network(self):
        with self.assertRaisesRegex(RuntimeError, "No Gemini key is configured"):
            gemini.propose_source("def unique_sorted(values): pass", "test")

    def test_quota_errors_fall_back_through_all_seven_projects(self):
        keys = [f"project-key-{index}" for index in range(7)]
        for name, value in zip(KEY_NAMES, keys, strict=True):
            os.environ[name] = value
        requests = []

        def fake_urlopen(request, timeout):
            requests.append(request)
            if len(requests) < 7:
                raise http_error(429)
            payload = {
                "candidates": [{
                    "content": {
                        "parts": [{
                            "text": "def unique_sorted(values):\n    return sorted(set(values))"
                        }]
                    }
                }]
            }
            return io.BytesIO(json.dumps(payload).encode("utf-8"))

        with patch.object(gemini.urllib.request, "urlopen", fake_urlopen):
            result = gemini.propose_source(
                "def unique_sorted(values): pass", "sort uniquely"
            )

        self.assertEqual(
            result, "def unique_sorted(values):\n    return sorted(set(values))\n"
        )
        self.assertEqual(
            [
                {name.lower(): value for name, value in request.header_items()}["x-goog-api-key"]
                for request in requests
            ],
            keys,
        )
        self.assertTrue(all("key=" not in request.full_url for request in requests))
        self.assertTrue(all("models/gemini-3.5-flash-lite:generateContent" in request.full_url for request in requests))
        prompt_payload = json.loads(requests[0].data.decode("utf-8"))
        prompt_text = prompt_payload["contents"][0]["parts"][0]["text"]
        self.assertIn("strict AST allowlist", prompt_text)
        self.assertIn("Allowed identifiers are exactly", prompt_text)

    def run_with(self, keys, *outcomes):
        for name, value in zip(KEY_NAMES, keys):
            os.environ[name] = value
        fake, calls = scripted(*outcomes)
        sleeps = []
        with patch.object(gemini.urllib.request, "urlopen", fake), patch.object(gemini, "_sleep", sleeps.append):
            try:
                result = gemini.propose_source("source", "task")
                error = None
            except gemini.GeminiError as exc:
                result, error = None, exc
        return result, error, calls, sleeps

    def test_400_and_404_stop_at_once_without_trying_other_keys(self):
        for code in (400, 404):
            _, error, calls, sleeps = self.run_with(["a", "b", "c"], http_error(code), OK)
            self.assertEqual((error.kind, len(calls), sleeps), ("stop", 1, []))
            self.assertIn(f"HTTP_{code}", str(error))

    def test_401_and_403_stop_at_once_and_name_the_status_for_the_owner(self):
        for code in (401, 403):
            _, error, calls, _ = self.run_with(["a", "b"], http_error(code), OK)
            self.assertEqual((error.kind, len(calls)), ("stop", 1))
            self.assertIn(f"HTTP_{code}", str(error))

    def test_429_moves_to_the_next_key_without_waiting(self):
        result, error, calls, sleeps = self.run_with(["a", "b"], http_error(429), OK)
        self.assertIsNone(error)
        self.assertEqual((calls, sleeps), (["a", "b"], []))
        self.assertIn("sorted(set(values))", result)

    def test_429_on_every_key_waits_a_bounded_delay_then_gives_up(self):
        with patch.dict(os.environ, {"AETHER_LAB_MODEL": gemini.FALLBACK_MODEL}):  # one model only: the policy within a model
            _, error, calls, sleeps = self.run_with(["a", "b"], *[http_error(429)] * 20)
        self.assertEqual(error.kind, "quota")
        self.assertEqual(sleeps, [5.0, 15.0])
        self.assertEqual(len(calls), 6)  # three rounds over two keys

    def test_429_everywhere_then_success_after_the_delay(self):
        with patch.dict(os.environ, {"AETHER_LAB_MODEL": gemini.FALLBACK_MODEL}):  # one model only: the policy within a model
            result, error, calls, sleeps = self.run_with(["a", "b"], http_error(429), http_error(429), OK)
        self.assertIsNone(error)
        self.assertEqual(sleeps, [5.0])

    def test_when_every_key_is_limited_on_the_first_model_the_second_model_is_tried_without_waiting(self):
        urls = []
        fake, calls = scripted(http_error(429), http_error(429), OK)
        original = fake

        def spy(request, timeout):
            urls.append(request.full_url)
            return original(request, timeout)

        for name, value in zip(KEY_NAMES, ["a", "b"]):
            os.environ[name] = value
        with patch.dict(os.environ, {"AETHER_LAB_MODEL": "gemini-3.5-flash-lite"}), patch("urllib.request.urlopen", spy), \
                patch.object(gemini, "_wait") as wait:
            text = gemini.complete("prompt")
        self.assertIn("unique_sorted", text)
        self.assertEqual(calls, ["a", "b", "a"])  # both keys on the first model, then the first key on the second model
        self.assertIn("gemini-3.5-flash-lite", urls[0])
        self.assertIn("gemini-3.1-flash-lite", urls[2])
        wait.assert_not_called()
        self.assertEqual(gemini.usage()["status_counts"].get("fallback_model"), 1)

    def test_the_fallback_model_failing_too_gives_up_after_the_bounded_waits(self):
        fake, calls = scripted(*[http_error(429)] * 30)
        for name, value in zip(KEY_NAMES, ["a", "b"]):
            os.environ[name] = value
        with patch.dict(os.environ, {"AETHER_LAB_MODEL": "gemini-3.5-flash-lite"}), patch("urllib.request.urlopen", fake), \
                patch.object(gemini, "_wait") as wait:
            with self.assertRaises(gemini.GeminiError) as caught:
                gemini.complete("prompt")
        self.assertEqual(caught.exception.kind, "quota")
        self.assertEqual([c.args[0] for c in wait.call_args_list], [5.0, 15.0])
        self.assertEqual(len(calls), 8)  # 2 keys on the first model, then 3 rounds over 2 keys on the fallback

    def test_the_fallback_is_not_used_for_other_errors(self):
        fake, calls = scripted(http_error(401))
        os.environ[KEY_NAMES[0]] = "a"
        with patch.dict(os.environ, {"AETHER_LAB_MODEL": "gemini-3.5-flash-lite"}), patch("urllib.request.urlopen", fake), \
                patch.object(gemini, "_wait"):
            with self.assertRaises(gemini.GeminiError):
                gemini.complete("prompt")
        self.assertEqual(calls, ["a"])

    def test_5xx_retries_the_same_key_with_exponential_backoff_then_stops(self):
        _, error, calls, sleeps = self.run_with(["a", "b", "c"], *[http_error(503)] * 10)
        self.assertEqual(error.kind, "server")
        self.assertEqual(calls, ["a", "a", "a"])  # no key iteration for a non-key error
        self.assertEqual(sleeps, [1.0, 3.0])

    def test_5xx_recovers_on_retry(self):
        result, error, calls, sleeps = self.run_with(["a", "b"], http_error(500), OK)
        self.assertIsNone(error)
        self.assertEqual((calls, sleeps), (["a", "a"], [1.0]))

    def test_network_errors_have_bounded_retries_on_the_same_key(self):
        _, error, calls, sleeps = self.run_with(["a", "b"], *[urllib.error.URLError("down")] * 10)
        self.assertEqual((error.kind, calls, sleeps), ("network", ["a", "a", "a"], [1.0, 3.0]))

    def test_unusable_response_is_not_retried(self):
        _, error, calls, _ = self.run_with(["a", "b"], {"candidates": []}, OK)
        self.assertEqual((error.kind, len(calls)), ("response", 1))

    def test_request_cap_is_enforced(self):
        keys = [f"k{i}" for i in range(7)]
        with patch.object(gemini, "MAX_REQUESTS", 4):
            _, error, calls, _ = self.run_with(keys, *[http_error(429)] * 30)
        self.assertEqual(len(calls), 4)
        self.assertIn("request cap", str(error))

    def test_usage_counts_requests_statuses_and_tokens_without_secrets(self):
        self.run_with(["secret-a", "secret-b"], http_error(429), OK)
        usage = gemini.usage()
        self.assertEqual((usage["requests"], usage["status_counts"]), (2, {"http_429": 1, "ok": 1}))
        self.assertEqual(usage["reported_total_tokens"], 321)
        self.assertGreater(usage["estimated_tokens"], 0)
        self.assertNotIn("secret", json.dumps(usage))

    def test_failure_messages_are_classified_by_the_session_control(self):
        from aether_lab.control import classify_failure
        for code, expected in ((429, "temporary"), (503, "temporary"), (400, "critical"), (403, "critical")):
            _, error, _, _ = self.run_with(["a"], *[http_error(code)] * 20)
            self.assertEqual(classify_failure("GeminiError", str(error))[0], expected, code)

    def test_failure_report_never_contains_key_material(self):
        os.environ["GEMINI_API_KEY"] = "secret-primary"

        def fake_urlopen(request, timeout):
            raise urllib.error.URLError("secret-primary must not leak")

        with patch.object(gemini.urllib.request, "urlopen", fake_urlopen), patch.object(gemini, "_sleep", lambda _s: None):
            with self.assertRaises(RuntimeError) as raised:
                gemini.propose_source("source", "task")

        self.assertNotIn("secret-primary", str(raised.exception))
        self.assertIn("key1:URLError", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
