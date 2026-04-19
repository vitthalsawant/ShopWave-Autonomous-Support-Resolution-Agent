"""Customer lookup tool."""

from __future__ import annotations

from tools.base import ToolError
from db.repository import find_one


async def get_customer(email: str) -> dict:
    customer = await find_one("customers", {"email": email})
    if not customer:
        raise ToolError(f"Customer not found: {email}")
    return customer
