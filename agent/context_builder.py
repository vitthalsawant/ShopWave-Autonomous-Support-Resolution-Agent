"""Normalize ticket schema and enrich context from DB."""

from __future__ import annotations

import re
from typing import Any

from db.repository import find_many_by_query, find_one

ORDER_ID_PATTERN = re.compile(r"\bORD-\d{4}\b", re.IGNORECASE)


def extract_order_id(text: str) -> str | None:
    match = ORDER_ID_PATTERN.search(text)
    if not match:
        return None
    return match.group(0).upper()


async def build_ticket_context(ticket: dict[str, Any]) -> dict[str, Any]:
    """
    Create a normalized ticket shape expected by the agent:
    - email
    - text
    - order_id
    - amount
    """
    normalized = dict(ticket)
    email = str(ticket.get("email") or ticket.get("customer_email") or "").strip().lower()
    subject = str(ticket.get("subject") or "")
    body = str(ticket.get("body") or ticket.get("text") or "")
    full_text = f"{subject}\n{body}".strip()

    normalized["email"] = email
    normalized["text"] = full_text

    parsed_order_id = str(ticket.get("order_id") or "").strip().upper() or extract_order_id(full_text) or ""
    customer = await find_one("customers", {"email": email}) if email else None

    chosen_order: dict[str, Any] | None = None
    if parsed_order_id:
        chosen_order = await find_one("orders", {"order_id": parsed_order_id})

    if not chosen_order and customer:
        customer_orders = await find_many_by_query("orders", {"customer_id": customer["customer_id"]}, limit=100)
        if customer_orders:
            customer_orders.sort(key=lambda item: str(item.get("order_date", "")), reverse=True)
            chosen_order = customer_orders[0]

    if chosen_order:
        normalized["order_id"] = chosen_order.get("order_id")
        normalized["amount"] = float(chosen_order.get("amount", 0.0))
        normalized["customer_id"] = chosen_order.get("customer_id")
        normalized["product_id"] = chosen_order.get("product_id")
    else:
        normalized.setdefault("order_id", "")
        normalized.setdefault("amount", 0.0)
        if customer:
            normalized["customer_id"] = customer["customer_id"]

    return normalized
