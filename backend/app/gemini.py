"""Optional Gemini refinement. Deterministic analysis remains the safe fallback."""
from __future__ import annotations

import json
import re

import httpx

from .config import settings

SUMMARY_PROMPT = """You are a legal-document assistant. Write an executive summary in plain English using ONLY the supplied contract text and detected findings. Do not invent parties, dates, obligations, or legal advice. Mention purpose, responsibilities, payment, termination/renewal, and material risks only when evidence exists. Return valid JSON with exactly one field: executive_summary. Keep it under 150 words.\n\nCONTRACT TEXT:\n{document}\n\nDETECTED FINDINGS:\n{findings}"""


def _json_from_response(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    return json.loads(cleaned)


async def enhance_summary(document_text: str, findings: str, fallback: str) -> str:
    """Return provider-enhanced text when configured; never block the local analysis path."""
    if not settings.gemini_api_key:
        return fallback
    body = {"contents": [{"parts": [{"text": SUMMARY_PROMPT.format(document=document_text[:28_000], findings=findings[:5_000])}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1, "maxOutputTokens": 400}}
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(url, params={"key": settings.gemini_api_key}, json=body)
            response.raise_for_status()
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        summary = _json_from_response(text).get("executive_summary")
        return summary.strip() if isinstance(summary, str) and len(summary.strip()) > 20 else fallback
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
        return fallback
