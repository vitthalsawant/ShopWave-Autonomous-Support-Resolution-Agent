"""Audit dataclasses."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ToolCallLog:
    step: int
    tool_called: str
    tool_input: dict[str, Any]
    tool_result: dict[str, Any]
    reasoning: str
    success: bool


@dataclass
class AuditEntry:
    ticket_id: str
    timestamp: str = field(default_factory=utc_now_iso)
    steps: list[ToolCallLog] = field(default_factory=list)
    final_action: str = "unknown"
    confidence: float = 0.0
    resolution_summary: str = ""
    processing_time_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["steps"] = [asdict(step) for step in self.steps]
        return data
