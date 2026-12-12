"""Standard-library Gemini adapter: key carousel for quota errors only, bounded retries, request accounting.

Policy per HTTP status: 429 tries the next key (a different project quota) and, when every key is limited, waits
a short bounded delay and goes round again; 5xx and network errors retry the same key with bounded exponential
backoff; 400 and 404 stop at once (the request or model is wrong, other keys cannot help); 401 and 403 stop at once
and are reported for the owner. The total number of requests per experiment is capped.
"""

from __future__ import annotations

import json
import os
import time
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


MAX_REQUESTS = 12
MAX_QUOTA_ROUNDS = 2
QUOTA_DELAY_SECONDS = (5.0, 15.0)
MAX_SERVER_RETRIES = 2
BACKOFF_SECONDS = (1.0, 3.0)
STOP_STATUSES = {400, 401, 403, 404}
_sleep = time.sleep


class GeminiError(RuntimeError):
    """Sanitized failure; ``kind`` is one of stop, quota, server, network, response."""

    def __init__(self, message: str, kind: str):
        super().__init__(message)
        self.kind = kind


_usage: dict = {}


def reset_usage() -> None:
    _usage.clear()
    _usage.update({"requests": 0, "status_counts": {}, "retries": 0, "waited_seconds": 0.0,
                   "prompt_chars": 0, "response_chars": 0, "estimated_tokens": 0, "reported_total_tokens": 0})


def usage() -> dict:
    """Request and cost accounting of the current experiment (no key material, no prompt text)."""
    return json.loads(json.dumps(_usage))


def _count(status: str) -> None:
    counts = _usage["status_counts"]
    counts[status] = counts.get(status, 0) + 1


def _extract(payload: dict) -> str:
    text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text + "\n"


def _wait(seconds: float) -> None:
    _usage["waited_seconds"] += seconds
    _usage["retries"] += 1
    _sleep(seconds)


def propose_source(current_source: str, task: str, contract: str | None = None) -> str:
    legacy = (
        "Preserve the public function unique_sorted(values: list[int]) -> list[int]. "
        "Do not use subprocesses, filesystem access, network access, eval, or exec. "
        "The candidate is evaluated by a strict AST allowlist. Use only one function "
        "named unique_sorted with the single parameter values. Allowed identifiers are exactly "
        "unique_sorted, values, result, value, sorted, set, list, and int. Do not add helper "
        "functions, imports, aliases, extra local variable names, or attribute access. The only "
        "permitted attributes are result.append and result.sort. Use ordinary return/call/list/set/"
        "sorted syntax only. A valid minimal implementation is return sorted(set(values)). "
    )
    prompt = (
        "You are Aether, a cautious software-evolution agent. Return only a complete Python source file. "
        + (legacy if contract is None else "Do not use subprocesses, filesystem access, network access, eval, or exec. "
           "The candidate is evaluated by a strict AST allowlist. " + contract)
        + f"Research objective: {task}\nCurrent source:\n{current_source}"
    )
    return complete(prompt)


FALLBACK_MODEL = "gemini-3.1-flash-lite"  # the second allowed model: a separate quota pool when every key is limited on the first


def complete(prompt: str) -> str:
    """One bounded model call. All keys are tried on the configured model; when every key is rate limited there, the same keys are
    tried once on the fallback model (separate quota). The request cap and the usage counters cover both."""
    reset_usage()
    keys = _configured_api_keys()
    if not keys:
        raise GeminiError(
            "No Gemini key is configured; set GEMINI_API_KEY or GEMINI_API_KEY_4 through GEMINI_API_KEY_9", "stop"
        )
    primary = os.environ.get("AETHER_LAB_MODEL", DEFAULT_MODEL)
    models = [primary] + ([FALLBACK_MODEL] if primary != FALLBACK_MODEL else [])
    for index, model in enumerate(models):
        try:
            return _complete_on(prompt, model, keys, quota_rounds=MAX_QUOTA_ROUNDS if index == len(models) - 1 else 0)
        except GeminiError as error:
            if error.kind != "quota" or index == len(models) - 1:
                raise
            _count("fallback_model")
    raise GeminiError("no model available", "stop")  # pragma: no cover


def _complete_on(prompt: str, model: str, keys: list[str], quota_rounds: int) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    failures: list[str] = []

    def fail(kind: str, label: str = "") -> GeminiError:
        summary = ", ".join(failures)
        return GeminiError(f"Gemini proposal failed ({label or kind}) after {_usage['requests']} request(s); "
                           f"sanitized attempts: {summary}", kind)

    def send(api_key: str):
        """One request. Returns ('ok', text) or (kind, label) for a retryable/skippable failure; raises on stop."""
        if _usage["requests"] >= MAX_REQUESTS:
            raise fail("stop", "request cap reached")
        _usage["requests"] += 1
        _usage["prompt_chars"] += len(prompt)
        request = urllib.request.Request(
            url, data=body, method="POST",
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
            text = _extract(payload)
        except urllib.error.HTTPError as exc:
            _count(f"http_{exc.code}")
            failures.append(f"key{keys.index(api_key) + 1}:HTTP_{exc.code}")
            if exc.code in STOP_STATUSES:
                raise fail("stop", f"HTTP_{exc.code}, not retried") from None
            return ("quota", "429") if exc.code == 429 else ("server", str(exc.code))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            _count("network")
            failures.append(f"key{keys.index(api_key) + 1}:{type(exc).__name__}")
            return ("network", type(exc).__name__)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            _count("bad_response")
            failures.append(f"key{keys.index(api_key) + 1}:{type(exc).__name__}")
            raise fail("response", "unusable response") from None
        _count("ok")
        _usage["response_chars"] += len(text)
        metadata = payload.get("usageMetadata") or {}
        _usage["reported_total_tokens"] += int(metadata.get("totalTokenCount", 0) or 0)
        _usage["estimated_tokens"] = (_usage["prompt_chars"] + _usage["response_chars"]) // 4
        return ("ok", text)

    for round_index in range(quota_rounds + 1):
        quota_hits = 0
        for api_key in keys:
            attempt = 0
            while True:
                kind, value = send(api_key)
                if kind == "ok":
                    return value
                if kind == "quota":  # another key has its own quota; do not retry this key
                    quota_hits += 1
                    break
                if attempt >= MAX_SERVER_RETRIES:  # server or network error: bounded, then give up on this key
                    raise fail(kind)
                _wait(BACKOFF_SECONDS[attempt])
                attempt += 1
        if quota_hits == len(keys) and round_index < quota_rounds:
            _wait(QUOTA_DELAY_SECONDS[round_index])
            continue
        raise fail("quota", "all keys rate limited")
    raise fail("quota", "all keys rate limited")  # pragma: no cover
