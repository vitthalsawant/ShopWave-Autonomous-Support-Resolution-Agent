"""Centralized runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None = os.environ.get("GEMINI_API_KEY")
    mongo_uri: str = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
    db_name: str = "shopwave_agent"
    max_react_steps: int = 8
    max_concurrent_tickets: int = 5
    refund_auto_approve_limit: float = 50.0
    escalation_confidence_threshold: float = 0.6
    gemini_model: str = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    gemini_temperature: float = 0.1


settings = Settings()
