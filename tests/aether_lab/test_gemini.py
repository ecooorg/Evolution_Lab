"""Tests for the isolated lab's Gemini credential carousel."""

import io
import json
import os
import unittest
import urllib.error
from unittest.mock import patch

from aether_lab import gemini


KEY_NAMES = gemini.KEY_ENV_NAMES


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

    def test_proposal_falls_back_through_all_seven_projects(self):
        keys = [f"project-key-{index}" for index in range(7)]
        for name, value in zip(KEY_NAMES, keys, strict=True):
            os.environ[name] = value
        requests = []

        def fake_urlopen(request, timeout):
            requests.append(request)
            if len(requests) < 7:
                raise urllib.error.URLError("simulated project quota failure")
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

    def test_failure_report_never_contains_key_material(self):
        os.environ["GEMINI_API_KEY"] = "secret-primary"

        def fake_urlopen(request, timeout):
            raise urllib.error.URLError("secret-primary must not leak")

        with patch.object(gemini.urllib.request, "urlopen", fake_urlopen):
            with self.assertRaises(RuntimeError) as raised:
                gemini.propose_source("source", "task")

        self.assertNotIn("secret-primary", str(raised.exception))
        self.assertIn("key1:URLError", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
