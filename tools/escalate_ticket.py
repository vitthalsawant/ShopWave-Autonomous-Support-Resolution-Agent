"""Escalation routing tool."""

from __future__ import annotations

from datetime import datetime, timezone

from db.repository import insert_one, update_one


async def escalate(ticket_id: str, summary: str, priority: str) -> dict:
    payload = {
        "ticket_id": ticket_id,
        "summary": summary,
        "priority": priority,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await insert_one("escalations", payload)
    await update_one("tickets", {"ticket_id": ticket_id}, {"status": "escalated"})
    return {"ticket_id": ticket_id, "escalated": True, "priority": priority}
