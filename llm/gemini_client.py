"""Gemini wrapper with JSON-safe responses and semaphore throttling."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Any

import google.generativeai as genai

from config.settings import settings


def _extract_json_block(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    cleaned = cleaned.strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in model response")
    return cleaned[start : end + 1]


@dataclass
class GeminiClient:
    semaphore: asyncio.Semaphore

    def __post_init__(self) -> None:
        self._enabled = bool(settings.gemini_api_key)
        if self._enabled:
            genai.configure(api_key=settings.gemini_api_key)
            self._model = genai.GenerativeModel(settings.gemini_model)
        else:
            self._model = None

    async def generate_json(self, prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
        if not self._enabled or self._model is None:
            return fallback
        async with self.semaphore:
            try:
                response = await asyncio.to_thread(
                    self._model.generate_content,
                    prompt,
                    generation_config={"temperature": settings.gemini_temperature},
                )
                raw = response.text if response and response.text else "{}"
                payload = json.loads(_extract_json_block(raw))
                if not isinstance(payload, dict):
                    raise ValueError("Model output is not a JSON object")
                return payload
            except Exception:
                return fallback
