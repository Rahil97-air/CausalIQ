"""Private Groq session. No key file, cookies or credential API."""

import os, re, time
from settings import MODEL
import httpx

DEFAULT = MODEL
ROOT = "https://api.groq.com/openai/v1"
_session_key = None


def model():
    return os.getenv("GROQ_MODEL") or DEFAULT


def key():
    return _session_key or os.getenv("GROQ_API_KEY", "").strip()


def headers():
    return {"Authorization": "Bearer " + key()}


def original_diagnose(exc):
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return {
            401: "Key rejected. Restart and enter a valid Groq key.",
            403: "Access denied. Check model permissions.",
            404: "Model unavailable. Check GROQ_MODEL.",
            429: "Rate limit reached. Wait and retry.",
            400: "Request rejected. Check model and tool support.",
        }.get(code, f"Provider returned HTTP {code}.")
    if isinstance(exc, httpx.HTTPError):
        return "Groq connection failed. Check your network."
    return "Invalid tool response. Switched to local analysis."


def connect(token):
    global _session_key
    if not token.isascii() or any(c.isspace() for c in token):
        return "Invalid key format."
    _session_key = token
    try:
        r = httpx.get(ROOT + "/models", headers=headers(), timeout=10)
        r.raise_for_status()
        active = {m["id"] for m in r.json()["data"]}
        if model() in active:
            return None
        error = "Selected model unavailable. Check GROQ_MODEL."
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        error = diagnose(exc)
    _session_key = None
    return error


def diagnose(exc):
    if not isinstance(exc, httpx.HTTPStatusError):
        return original_diagnose(exc)
    status = exc.response.status_code
    info = {}
    try:
        info = exc.response.json()["error"]
        if not isinstance(info, dict):
            info = {}
    except (ValueError, KeyError, TypeError):
        pass
    # Only show machine codes and recognized field names. Never store raw responses.
    code = str(info.get("code") or info.get("type") or "unknown")
    if (
        not re.fullmatch("[a-zA-Z0-9_.-]{1,60}", code)
        or "gsk_" in code
        or (key() and key() in code)
    ):
        code = "unclassified"
    msg = str(info.get("param", "")) + " " + str(info.get("message", ""))
    fields = [
        f
        for f in (
            "response_format",
            "json_schema",
            "additionalProperties",
            "strict",
            "messages",
            "model",
            "temperature",
            "tool_choice",
            "parallel_tool_calls",
            "tools",
        )
        if f in msg
    ]
    reason = "Check provider settings." if status == 400 else original_diagnose(exc)
    return (
        "Groq HTTP "
        + str(status)
        + " / "
        + code
        + (" / " + ", ".join(fields) if fields else "")
        + ". "
        + reason
    )


# Minimum evidence requirements for explicit requests about this experiment.
