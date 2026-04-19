"""Ticket response tool."""

from __future__ import annotations

from datetime import datetime, timezone

from db.repository import update_one


async def send_reply(ticket_id: str, message: str) -> dict:
    await update_one(
        "tickets",
        {"ticket_id": ticket_id},
        {
            "status": "replied",
            "reply_message": message,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    return {"ticket_id": ticket_id, "message_sent": True, "message": message}
