"""
DECTRA AI — Multi-Provider LLM Adapter Service
Uses the official Google GenAI Python SDK (`google-genai`) for Google Gemini
and direct HTTPS calls via `requests` for OpenAI Chat Completions API.

SECURITY:
  - API keys are read EXCLUSIVELY from environment variables (including .env loaded by config.py).
  - Keys are NEVER hardcoded, logged, stored in SQLite, or sent to the frontend.
  - Strict timeouts and bounded retry with exponential backoff on transient failures.
  - Never fabricates an AI response when credentials are missing or the API fails.
"""
import logging
import os
import re
import time
from typing import Dict, List, Optional, Tuple

import requests

try:
    from google import genai
    from google.genai import errors as genai_errors
    from google.genai import types as genai_types
except ImportError:
    genai = None
    genai_errors = None
    genai_types = None

try:
    import httpx2 as _httpx
except ImportError:
    try:
        import httpx as _httpx
    except ImportError:
        _httpx = None


logger = logging.getLogger(__name__)

SUPPORTED_PROVIDERS = {
    "gemini": {
        "label": "Google Gemini API",
        "env_vars": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
        "default_model": "gemini-3.5-flash-lite",
        "suggested_models": ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"],
    },
    "openai": {
        "label": "OpenAI API",
        "env_vars": ["OPENAI_API_KEY"],
        "default_model": "gpt-4o-mini",
        "suggested_models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"],
    },
}

DEFAULT_TIMEOUT_SECONDS = 20
MAX_RETRIES = 2
TRANSIENT_HTTP_CODES = {429, 500, 502, 503, 504}
_SAFE_MODEL_RE = re.compile(r'^[A-Za-z0-9._-]+$')
_PLACEHOLDER_PATTERNS = (
    "your_gemini_api_key",
    "your_google_api_key",
    "your_openai_api_key",
    "your_api_key",
    "replace_with",
    "paste_your",
    "enter_your",
    "api_key_here",
)


class AIProviderError(Exception):
    """Structured provider error that is safe to display to users."""
    def __init__(self, code: str, message: str, status_code: int = 502):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _clean_env_key(raw: str) -> str:
    val = (raw or "").strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        val = val[1:-1].strip()
    return val


def _is_placeholder_key(val: str) -> bool:
    low = val.lower()
    if low.startswith("<") and low.endswith(">"):
        return True
    return any(p in low for p in _PLACEHOLDER_PATTERNS)


def _redact_secret(text: str, secret: Optional[str]) -> str:
    if not text:
        return ""
    cleaned = str(text)
    if secret and len(secret) >= 6:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    cleaned = re.sub(r'AIza[0-9A-Za-z_\-]{10,}', '[REDACTED]', cleaned)
    cleaned = re.sub(r'sk-[0-9A-Za-z_\-]{10,}', '[REDACTED]', cleaned)
    return cleaned[:260]


def _extract_error_info(resp: requests.Response) -> Tuple[str, str, List[str]]:
    """Safely extract (message, status, reasons[]) from a JSON API error response."""
    try:
        body = resp.json()
    except Exception:
        return "", "", []
    err = body.get("error") if isinstance(body, dict) else None
    if not isinstance(err, dict):
        return "", "", []
    msg = str(err.get("message") or "")
    status = str(err.get("status") or "")
    reasons: List[str] = []
    details = err.get("details")
    if isinstance(details, list):
        for item in details:
            if isinstance(item, dict) and item.get("reason"):
                reasons.append(str(item["reason"]))
    return msg, status, reasons


def _extract_genai_error_info(exc: Exception) -> Tuple[int, str, str, List[str]]:
    """Safely extract (code, message, status, reasons[]) from a google.genai.errors.APIError."""
    http_code = int(getattr(exc, "code", 0) or 0)
    msg = str(getattr(exc, "message", "") or "")
    status = str(getattr(exc, "status", "") or "")
    reasons: List[str] = []
    details_obj = getattr(exc, "details", None)
    if isinstance(details_obj, dict):
        err = details_obj.get("error", details_obj)
        if isinstance(err, dict):
            msg = msg or str(err.get("message") or "")
            status = status or str(err.get("status") or "")
            items = err.get("details")
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and item.get("reason"):
                        reasons.append(str(item["reason"]))
    elif isinstance(details_obj, list):
        for item in details_obj:
            if isinstance(item, dict) and item.get("reason"):
                reasons.append(str(item["reason"]))
    return http_code, msg, status, reasons


def _is_hard_quota_text(http_code: int, msg: str, status: str, reasons: List[str]) -> bool:
    if http_code != 429:
        return False
    combined = f"{msg} {status} {' '.join(reasons)}".lower()
    return any(tok in combined for tok in ("quota", "billing", "limit: 0", "resource_exhausted", "daily"))


def _is_hard_quota_error(resp: requests.Response) -> bool:
    if resp.status_code != 429:
        return False
    msg, status, reasons = _extract_error_info(resp)
    return _is_hard_quota_text(resp.status_code, msg, status, reasons)


def _get_api_key(provider: str) -> Optional[str]:
    spec = SUPPORTED_PROVIDERS.get(provider)
    if not spec:
        return None
    for env_name in spec["env_vars"]:
        val = _clean_env_key(os.environ.get(env_name) or "")
        if val and not _is_placeholder_key(val):
            return val
    return None


def get_provider_availability(provider: str) -> Dict:
    """Return non-sensitive readiness status for a given provider."""
    spec = SUPPORTED_PROVIDERS.get(provider, SUPPORTED_PROVIDERS["gemini"])
    configured = _get_api_key(provider) is not None
    return {
        "provider": provider,
        "label": spec["label"],
        "configured": configured,
        "env_var_hint": " or ".join(spec["env_vars"]),
        "default_model": spec["default_model"],
        "suggested_models": spec["suggested_models"],
    }


def _request_with_retry(method: str, url: str, headers: dict, payload: dict, timeout: int) -> requests.Response:
    last_exc = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            resp = requests.request(method, url, headers=headers, json=payload, timeout=timeout)
            if resp.status_code in TRANSIENT_HTTP_CODES and attempt < MAX_RETRIES:
                if _is_hard_quota_error(resp):
                    return resp
                time.sleep(0.8 * (2 ** attempt))
                continue
            return resp
        except requests.exceptions.Timeout as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                time.sleep(0.6 * (2 ** attempt))
                continue
            raise AIProviderError(
                "timeout",
                f"The AI service timed out after {timeout}s. Please retry.",
                status_code=504,
            ) from exc
        except requests.exceptions.RequestException as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                time.sleep(0.6 * (2 ** attempt))
                continue
            raise AIProviderError(
                "network_error",
                "Could not reach the configured AI provider. Check your server internet connection and retry.",
                status_code=503,
            ) from exc
    raise AIProviderError("network_error", f"Network request failed: {type(last_exc).__name__}", status_code=503)


def _normalize_gemini_contents(messages: List[Dict[str, str]]) -> List[Dict]:
    """Convert chat messages into Gemini contents with valid alternating roles."""
    contents: List[Dict] = []
    for m in messages:
        role = "model" if m.get("role") == "assistant" else "user"
        text = str(m.get("content") or "").strip()
        if not text:
            continue
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"][0]["text"] += f"\n\n{text}"
        else:
            contents.append({"role": role, "parts": [{"text": text}]})
    return contents


def _classify_gemini_error(
    http_code: int,
    msg: str,
    status: str,
    reasons: List[str],
    model: str,
    api_key: str,
) -> AIProviderError:
    safe_msg = _redact_secret(msg, api_key)
    combined = f"{msg} {status} {' '.join(reasons)}".lower()

    logger.warning(
        "DECTRA AI Gemini error: status=%s model=%s reason=%s",
        http_code,
        model,
        ",".join(reasons) or status or "unknown",
    )

    if http_code in (401, 403) or "api_key_invalid" in combined or "api key not valid" in combined or "invalid api key" in combined:
        return AIProviderError(
            "invalid_api_key",
            "Invalid Google Gemini API key or permission denied. Verify GEMINI_API_KEY or GOOGLE_API_KEY in .env or the server environment, ensure the Generative Language API is enabled, and restart Flask.",
            status_code=502,
        )

    if http_code == 429 or "resource_exhausted" in combined or "quota" in combined:
        return AIProviderError(
            "quota_exceeded",
            "Google Gemini API quota exceeded or rate limit reached. Check your Google AI Studio quota/billing plan or wait briefly and click Retry.",
            status_code=429,
        )

    if http_code == 404 or "not_found" in status.lower() or (
        "model" in combined and any(w in combined for w in ("not found", "not supported", "deprecated", "retired", "no longer available"))
    ):
        suggested = ", ".join(SUPPORTED_PROVIDERS["gemini"]["suggested_models"])
        return AIProviderError(
            "model_unavailable",
            f"Gemini model '{model}' is unavailable or retired. Update the model in Admin Console or DECTRA_AI_MODEL (recommended: {suggested}).",
            status_code=502,
        )

    if http_code == 504:
        return AIProviderError(
            "timeout",
            "Google Gemini API timed out while generating a response. Please retry.",
            status_code=504,
        )

    detail = f" Details: {safe_msg}" if safe_msg else ""
    return AIProviderError(
        "provider_error",
        f"Google Gemini API returned HTTP {http_code or 'error'} for model '{model}'.{detail}",
        status_code=502,
    )


def _extract_response_text(response) -> str:
    """Extract non-thought text from a google-genai GenerateContentResponse."""
    candidates = getattr(response, "candidates", None) or []
    if candidates:
        content = getattr(candidates[0], "content", None)
        parts = getattr(content, "parts", None) or []
        chunks = [
            str(getattr(p, "text", "") or "")
            for p in parts
            if not getattr(p, "thought", False)
        ]
        joined = "".join(chunks).strip()
        if joined:
            return joined
        # Fallback if a mock/response has candidates without non-thought filter
        if parts:
            return ""
    fallback = getattr(response, "text", None)
    return str(fallback).strip() if isinstance(fallback, str) else ""


class OpenAIProviderAdapter:
    API_URL = "https://api.openai.com/v1/chat/completions"

    @classmethod
    def generate(
        cls,
        system_prompt: str,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 700,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> Tuple[str, str]:
        api_key = _get_api_key("openai")
        if not api_key:
            raise AIProviderError(
                "api_key_missing",
                "API key missing for OpenAI API. Set OPENAI_API_KEY in .env or the server environment and restart Flask (or switch provider to Gemini in Admin Console).",
                status_code=503,
            )

        openai_messages = [{"role": "system", "content": system_prompt}]
        for m in messages:
            role = "assistant" if m["role"] == "assistant" else "user"
            openai_messages.append({"role": role, "content": m["content"]})

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": openai_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        resp = _request_with_retry("POST", cls.API_URL, headers, payload, timeout)
        if resp.status_code in (401, 403):
            raise AIProviderError("invalid_api_key", "OpenAI API authentication failed. Verify OPENAI_API_KEY in .env or the server environment.", status_code=502)
        if resp.status_code == 429:
            raise AIProviderError("quota_exceeded", "OpenAI API rate limit or quota reached. Please wait and retry.", status_code=429)
        if resp.status_code == 404:
            raise AIProviderError("model_unavailable", f"OpenAI model '{model}' is unavailable. Check the configured model name in Admin Console.", status_code=502)
        if resp.status_code >= 400:
            raise AIProviderError("provider_error", f"OpenAI API returned HTTP {resp.status_code}. Check the configured model name ('{model}').", status_code=502)

        try:
            data = resp.json()
            text = data["choices"][0]["message"]["content"].strip()
            used_model = data.get("model", model)
            if not text:
                raise AIProviderError("empty_response", "OpenAI returned an empty response. Please retry.", status_code=502)
            return text, used_model
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError("provider_error", "Received an unexpected response format from OpenAI API.", status_code=502) from exc


class GeminiProviderAdapter:
    """Google Gemini adapter powered by the official `google-genai` Python SDK."""

    @classmethod
    def _build_client(cls, api_key: str, timeout: int):
        if genai is None or genai_types is None:
            raise AIProviderError(
                "sdk_missing",
                "The official google-genai SDK is not installed. Run: pip install google-genai python-dotenv",
                status_code=500,
            )
        http_opts = genai_types.HttpOptions(timeout=timeout * 1000)
        return genai.Client(api_key=api_key, http_options=http_opts)

    @classmethod
    def generate(
        cls,
        system_prompt: str,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.3,
        max_tokens: int = 700,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> Tuple[str, str]:
        api_key = _get_api_key("gemini")
        if not api_key:
            raise AIProviderError(
                "api_key_missing",
                "API key missing for Google Gemini API. Set GEMINI_API_KEY or GOOGLE_API_KEY in .env or the server environment and restart Flask.",
                status_code=503,
            )

        clean_model = (model or "").strip()
        if not clean_model or not _SAFE_MODEL_RE.match(clean_model):
            raise AIProviderError(
                "model_unavailable",
                "Configured Gemini model name is invalid. Use a valid model ID such as gemini-3.5-flash-lite or gemini-3.8-flash.",
                status_code=400,
            )

        normalized = _normalize_gemini_contents(messages)
        if not normalized:
            raise AIProviderError("invalid_input", "Please enter a non-empty message.", status_code=400)

        client = cls._build_client(api_key, timeout)
        sdk_contents = [
            genai_types.Content(
                role=item["role"],
                parts=[genai_types.Part.from_text(text=item["parts"][0]["text"])],
            )
            for item in normalized
        ]
        gen_config = genai_types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

        timeout_types = (TimeoutError,) + ((_httpx.TimeoutException,) if _httpx and hasattr(_httpx, "TimeoutException") else ())
        network_types = (OSError, requests.exceptions.RequestException) + ((_httpx.HTTPError,) if _httpx and hasattr(_httpx, "HTTPError") else ())

        response = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                response = client.models.generate_content(
                    model=clean_model,
                    contents=sdk_contents,
                    config=gen_config,
                )
                break
            except Exception as exc:
                if genai_errors is not None and isinstance(exc, genai_errors.APIError):
                    http_code, msg, status, reasons = _extract_genai_error_info(exc)
                    if (
                        http_code in TRANSIENT_HTTP_CODES
                        and attempt < MAX_RETRIES
                        and not _is_hard_quota_text(http_code, msg, status, reasons)
                    ):
                        time.sleep(0.8 * (2 ** attempt))
                        continue
                    raise _classify_gemini_error(http_code, msg, status, reasons, clean_model, api_key) from exc
                if isinstance(exc, timeout_types):
                    if attempt < MAX_RETRIES:
                        time.sleep(0.6 * (2 ** attempt))
                        continue
                    raise AIProviderError(
                        "timeout",
                        f"The AI service timed out after {timeout}s. Please retry.",
                        status_code=504,
                    ) from exc
                if isinstance(exc, network_types):
                    if attempt < MAX_RETRIES:
                        time.sleep(0.6 * (2 ** attempt))
                        continue
                    raise AIProviderError(
                        "network_error",
                        "Could not reach Google Gemini API. Check your server internet connection and retry.",
                        status_code=503,
                    ) from exc
                logger.warning("DECTRA AI unexpected Gemini SDK error: %s", type(exc).__name__)
                raise AIProviderError(
                    "provider_error",
                    f"Google Gemini SDK error: {_redact_secret(str(exc), api_key) or type(exc).__name__}",
                    status_code=502,
                ) from exc

        try:
            candidates = getattr(response, "candidates", None) or []
            if not candidates:
                raise AIProviderError(
                    "empty_response",
                    "Gemini returned no response candidates (it may have been safety-filtered).",
                    status_code=502,
                )
            text = _extract_response_text(response)
            if not text:
                raise AIProviderError("empty_response", "Gemini returned an empty response. Please retry.", status_code=502)
            used_model = getattr(response, "model_version", None) or clean_model
            return text, used_model
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError("provider_error", "Received an unexpected response format from Gemini API.", status_code=502) from exc


def generate_ai_reply(
    provider: str,
    model: str,
    system_prompt: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 700,
) -> Tuple[str, str]:
    """Dispatch request to the configured provider adapter."""
    p = (provider or "gemini").lower()
    if p == "openai":
        return OpenAIProviderAdapter.generate(system_prompt, messages, model, temperature, max_tokens)
    if p == "gemini":
        return GeminiProviderAdapter.generate(system_prompt, messages, model, temperature, max_tokens)
    raise AIProviderError("invalid_provider", f"Unsupported AI provider: {provider}", status_code=400)
