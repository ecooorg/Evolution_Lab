"""Standard-library Gemini adapter with a seven-project key carousel."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


DEFAULT_MODEL = "gemini-3.5-flash-lite"
KEY_ENV_NAMES = (
    "GEMINI_API_KEY",
    "GEMINI_API_KEY_4",
    "GEMINI_API_KEY_5",
    "GEMINI_API_KEY_6",
    "GEMINI_API_KEY_7",
    "GEMINI_API_KEY_8",
    "GEMINI_API_KEY_9",
)


def _configured_api_keys() -> list[str]:
    """Return configured keys in priority order, dropping duplicate values."""
    keys: list[str] = []
    for name in KEY_ENV_NAMES:
        value = os.environ.get(name, "").strip()
        if value and value not in keys:
            keys.append(value)
    return keys


def propose_source(current_source: str, task: str) -> str:
    keys = _configured_api_keys()
    if not keys:
        raise RuntimeError(
            "No Gemini key is configured; set GEMINI_API_KEY or GEMINI_API_KEY_4 through GEMINI_API_KEY_9"
        )

    model = os.environ.get("AETHER_LAB_MODEL", DEFAULT_MODEL)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    prompt = (
        "You are Aether, a cautious software-evolution agent. Return only a complete Python source file. "
        "Preserve the public function unique_sorted(values: list[int]) -> list[int]. "
        "Do not use subprocesses, filesystem access, network access, eval, or exec. "
        "The candidate is evaluated by a deliberately strict AST allowlist. Use only one function "
        "named unique_sorted with the single parameter values. Allowed identifiers are exactly "
        "unique_sorted, values, result, value, sorted, set, list, and int. Do not add helper "
        "functions, imports, aliases, extra local variable names, or attribute access. The only "
        "permitted attributes are result.append and result.sort. Use ordinary return/call/list/set/"
        "sorted syntax only. A valid minimal implementation is return sorted(set(values)). "
        f"Research objective: {task}\nCurrent source:\n{current_source}"
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    failures: list[str] = []

    for index, api_key in enumerate(keys, start=1):
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
            text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
            if text.startswith("```"):
                lines = text.splitlines()
                if lines and lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                text = "\n".join(lines).strip()
            return text + "\n"
        except urllib.error.HTTPError as exc:
            failures.append(f"key{index}:HTTP_{exc.code}")
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError) as exc:
            failures.append(f"key{index}:{type(exc).__name__}")

    summary = ", ".join(failures)
    raise RuntimeError(
        f"Gemini proposal failed after {len(keys)} configured key(s); "
        f"sanitized attempts: {summary}"
    )
