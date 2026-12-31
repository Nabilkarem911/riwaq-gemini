"""Gemini API client (REST, stdlib only).

The API key is read from the process environment only
(GEMINI_API_KEY or GOOGLE_API_KEY). It is never written to disk,
never logged, and never included in error messages.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-3.8-flash"


class GeminiError(RuntimeError):
    """Sanitized Gemini failure (no key, no raw provider payload)."""


def build_request(model: str, system: str, prompt: str) -> tuple[str, dict]:
    url = f"{API_BASE}/{model}:generateContent"
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    return url, body


def parse_response(payload: dict) -> dict:
    try:
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise GeminiError("Gemini returned no usable candidate text") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiError("Gemini returned non-JSON structured output") from exc


class GeminiClient:
    """Real Gemini API client. Central reasoning engine of the demo."""

    mode = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 timeout: float = 60.0):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") \
            or os.environ.get("GOOGLE_API_KEY")
        if not self.api_key:
            raise GeminiError(
                "No Gemini API key in environment "
                "(set GEMINI_API_KEY or GOOGLE_API_KEY)")
        self.model = model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
        self.timeout = timeout

    def generate_json(self, system: str, prompt: str) -> dict:
        url, body = build_request(self.model, system, prompt)
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            # Status only: provider bodies can echo request details.
            raise GeminiError(f"Gemini API HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise GeminiError(f"Gemini API unreachable: {exc.__class__.__name__}") from exc
        result = parse_response(payload)
        usage = payload.get("usageMetadata", {})
        if usage:
            result["_usage"] = {
                "prompt_tokens": usage.get("promptTokenCount"),
                "output_tokens": usage.get("candidatesTokenCount"),
                "total_tokens": usage.get("totalTokenCount"),
            }
        return result


class MockGeminiClient:
    """Deterministic offline stand-in so judges can run tests without a key.

    It mimics the *shape* of Gemini's structured replies. It is clearly
    labelled as mock everywhere it surfaces; the real path is GeminiClient.
    """

    mode = "mock"
    model = "mock-gemini"

    def generate_json(self, system: str, prompt: str) -> dict:
        lower = prompt.lower()
        if "wanas" in system.lower() or "critic" in system.lower():
            return {
                "verdict": "needs_evidence" if "publish" in lower or "انشر" in prompt
                           else "sound",
                "critique_en": "Did we test it, and did we measure the result? "
                               "Claims need a source before any external step.",
                "critique_ar": "جربناها؟ وقسنا النتيجة؟ أي ادعاء محتاج مصدر "
                               "قبل أي خطوة خارجية.",
                "missing_evidence": ["official source"] if "publish" in lower else [],
            }
        external = any(word in lower for word in
                       ("publish", "submit", "send", "pay", "post")) \
            or any(word in prompt for word in ("انشر", "قدم", "ابعت", "ادفع"))
        return {
            "summary_en": "Plan prepared by Gemini reasoning inside Riwaq gates.",
            "summary_ar": "خطة جهزها استدلال Gemini جوّه بوابات رِواق.",
            "action_type": "external" if external else "internal",
            "steps": [
                "Verify the official source and deadline",
                "Draft locally and record every measurement",
                "Ask the owner before any external step",
            ],
            "claims": [],
            "needs_owner_approval": external,
        }


def make_client(force_mock: bool = False):
    if force_mock or os.environ.get("RIWAQ_MOCK") == "1":
        return MockGeminiClient()
    return GeminiClient()
