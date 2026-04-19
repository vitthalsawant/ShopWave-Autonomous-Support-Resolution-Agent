"""Base tool types and validation helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ToolError(Exception):
    """Base exception for tool failures."""


class ValidationError(ToolError):
    """Raised when a tool output does not match expected schema."""


@dataclass
class ToolResult:
    success: bool
    data: dict[str, Any]
    warning: str | None = None


def require_keys(payload: dict[str, Any], required: list[str]) -> None:
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValidationError(f"Missing required keys: {missing}")
