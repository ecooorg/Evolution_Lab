import os

from aether.config_loader import load_settings
from aether.storage.db import record_api_call, record_tokens

_CALLS_THIS_PULSE = 0
_TOKENS_THIS_PULSE = 0

GEMINI_KEY_ENV_NAMES = (
    "GEMINI_API_KEY",
    "GEMINI_API_KEY_4",
    "GEMINI_API_KEY_5",
    "GEMINI_API_KEY_6",
    "GEMINI_API_KEY_7",
    "GEMINI_API_KEY_8",
    "GEMINI_API_KEY_9",
)


class GeminiRequestError(RuntimeError):
    """Sanitized Gemini failure; never includes key material or raw SDK text."""


def reset_pulse_budget():
    global _CALLS_THIS_PULSE, _TOKENS_THIS_PULSE
    _CALLS_THIS_PULSE = 0
    _TOKENS_THIS_PULSE = 0


def has_api_key():
    """Return whether any supported Gemini API key is configured."""
    return bool(_configured_api_keys())


def _configured_api_keys():
    """Return configured Gemini keys in deterministic primary-then-carousel order."""
    keys = []
    for name in GEMINI_KEY_ENV_NAMES:
        value = os.getenv(name, "").strip()
        if value and value not in keys:
            keys.append(value)
    return keys


def _model_cascade(deep=False):
    """Read the configured model cascade, preserving the repository fallback."""
    settings = load_settings()["runtime"]
    variable = "MODEL_CASCADE_STRONG" if deep else "MODEL_CASCADE_LIGHT"
    configured = os.getenv(variable, "")
    if configured.strip():
        candidates = [item.strip() for item in configured.split(",") if item.strip()]
    else:
        legacy = os.getenv("AETHER_DEEP_MODEL" if deep else "AETHER_FAST_MODEL", "").strip()
        candidates = [legacy or settings["deep_model" if deep else "fast_model"]]
    return list(dict.fromkeys(candidates))


def _safe_error_code(exc):
    """Extract only a numeric HTTP status or a generic SDK error category."""
    response = getattr(exc, "response", None)
    for value in (
        getattr(exc, "status_code", None),
        getattr(response, "status_code", None),
        getattr(exc, "code", None),
    ):
        if isinstance(value, int):
            return str(value)
    name = type(exc).__name__.casefold()
    if "auth" in name or "permission" in name:
        return "AUTH"
    if "timeout" in name:
        return "TIMEOUT"
    if "connection" in name or "transport" in name:
        return "NETWORK"
    return "SDK_ERROR"


def generate(prompt, deep=False, response_schema=None):
    global _CALLS_THIS_PULSE, _TOKENS_THIS_PULSE
    settings = load_settings()
    runtime = settings["runtime"]
    keys = _configured_api_keys()
    if not keys:
        raise GeminiRequestError(
            "Gemini is not configured: add GEMINI_API_KEY or one of "
            "GEMINI_API_KEY_4 through GEMINI_API_KEY_9 to Actions secrets"
        )
    if _CALLS_THIS_PULSE >= runtime["max_api_calls_per_pulse"]:
        raise GeminiRequestError("Aether per-pulse API call budget exhausted")
    if _TOKENS_THIS_PULSE >= runtime["max_tokens_per_pulse"]:
        raise GeminiRequestError("Aether per-pulse token budget exhausted")

    # Direct mode deliberately uses Google's official SDK endpoint. The Jina Reader
    # integration is for web retrieval only and never proxies Gemini requests.
    direct_mode = os.getenv("AETHER_GEMINI_DIRECT_MODE", "true").strip().casefold() in {
        "1", "true", "yes", "on"
    }
    if not direct_mode:
        raise GeminiRequestError(
            "AETHER_GEMINI_DIRECT_MODE must be true; proxied Gemini transport is not configured"
        )

    from google import genai

    models = _model_cascade(deep)
    config = (
        {"response_mime_type": "application/json", "response_schema": response_schema}
        if response_schema else None
    )
    failures = []
    response = None
    budget_exhausted = False

    # Each key is tried in priority order, with the complete model cascade before
    # moving to the next project. Seven keys × two models need at most 14 calls and fit the
    # configured per-pulse cap (settings.yaml: runtime.max_api_calls_per_pulse).
    for key_index, key in enumerate(keys, 1):
        try:
            client = genai.Client(api_key=key)
        except Exception as exc:
            failures.append(f"key{key_index}:{_safe_error_code(exc)}")
            continue

        for model in models:
            if _CALLS_THIS_PULSE >= runtime["max_api_calls_per_pulse"]:
                budget_exhausted = True
                failures.append("budget:EXHAUSTED")
                break
            _CALLS_THIS_PULSE += 1
            record_api_call()
            try:
                response = client.models.generate_content(
                    model=model, contents=prompt, config=config
                )
                break
            except Exception as exc:
                code = _safe_error_code(exc)
                failures.append(f"key{key_index}/{model}:{code}")
                # A credential-specific auth failure will not improve by changing
                # models; move directly to the next independently configured key.
                if code in {"AUTH", "401", "403"}:
                    break

        if response is not None or budget_exhausted:
            break

    if response is None:
        attempts = ", ".join(failures[:14]) or "no successful request"
        raise GeminiRequestError(
            f"Gemini request failed after {len(keys)} key(s) and {len(models)} model(s); "
            f"sanitized attempts: {attempts}. Check key validity, API enablement, "
            "model access and quota."
        )

    usage = getattr(response, "usage_metadata", None)
    tokens = max(0, int(getattr(usage, "total_token_count", 0) or 0)) if usage else 0
    _TOKENS_THIS_PULSE += tokens
    record_tokens(tokens)
    return response.text or ""
