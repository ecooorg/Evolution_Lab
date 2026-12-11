"""Small standard-library-only Gemini adapter. No credentials are stored in the repository."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


def propose_source(current_source: str, task: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    model = os.environ.get("AETHER_LAB_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = (
        "You are Aether, a cautious software-evolution agent. Return only a complete Python source file. "
        "Preserve the public function unique_sorted(values: list[int]) -> list[int]. "
        "Do not use subprocesses, filesystem access, network access, eval, or exec. "
        f"Research objective: {task}\nCurrent source:\n{current_source}"
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"Gemini proposal failed: {type(exc).__name__}") from exc
    text = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text + "\n"
