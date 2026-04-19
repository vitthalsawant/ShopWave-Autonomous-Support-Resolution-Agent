"""Refund issuance tool with safety guard."""

from __future__ import annotations

from datetime import datetime, timezone

from db.repository import find_one, update_one
from tools.base import ToolError


async def issue_refund(order_id: str, amount: float) -> dict:
    order = await find_one("orders", {"order_id": order_id})
    if not order:
        raise ToolError(f"Order not found: {order_id}")
    if not order.get("refund_checked", False):
        raise ToolError("Refund guard violation: check_refund_eligibility must run first")
    if order.get("refunded", False):
        raise ToolError(f"Refund already issued for {order_id}")
    if amount <= 0 or amount > float(order["amount"]):
        raise ToolError("Invalid refund amount")

    await update_one(
        "orders",
        {"order_id": order_id},
        {
            "refunded": True,
            "refund_amount": float(amount),
            "refund_timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )
    return {"order_id": order_id, "refund_issued": True, "amount": float(amount)}
