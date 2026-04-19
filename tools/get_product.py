"""Product lookup tool."""

from __future__ import annotations

from tools.base import ToolError
from db.repository import find_one


async def get_product(product_id: str) -> dict:
    product = await find_one("products", {"product_id": product_id})
    if not product:
        raise ToolError(f"Product not found: {product_id}")
    return product
