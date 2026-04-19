"""Order lookup tool."""

from __future__ import annotations

from tools.base import ToolError
from db.repository import find_one


async def get_order(order_id: str) -> dict:
    order = await find_one("orders", {"order_id": order_id})
    if not order:
        raise ToolError(f"Order not found: {order_id}")
    return order
