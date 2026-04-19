"""Write audit trails to MongoDB and JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from audit.schemas import AuditEntry
from db.repository import insert_one


class AuditLogger:
    def __init__(self, output_file: str = "audit_log.json") -> None:
        self.output_path = Path(output_file)
        self._entries: list[dict[str, Any]] = []

    async def log_entry(self, entry: AuditEntry) -> None:
        payload = entry.to_dict()
        self._entries.append(payload)
        await insert_one("audit_logs", payload)

    async def write_dead_letter(self, ticket_id: str, error: str) -> None:
        payload = {"ticket_id": ticket_id, "error": error}
        await insert_one("dead_letters", payload)
        dead_path = Path("dead_letter.json")
        records: list[dict[str, str]] = []
        if dead_path.exists():
            records = json.loads(dead_path.read_text(encoding="utf-8"))
        records.append(payload)
        dead_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    def flush_file(self) -> None:
        self.output_path.write_text(json.dumps(self._entries, indent=2, default=str), encoding="utf-8")
