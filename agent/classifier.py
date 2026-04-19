"""Ticket classification logic."""

from __future__ import annotations

from typing import Any

from agent.prompts import build_classification_prompt
from llm.gemini_client import GeminiClient
from tools.get_customer import get_customer


def _heuristic_classification(text: str, tier: str, amount: float) -> dict[str, Any]:
    body = text.lower()
    if "refund" in body or "return" in body:
        category = "refund_request"
    elif "where" in body or "status" in body or "tracking" in body:
        category = "order_status"
    elif "broken" in body or "defect" in body or "damaged" in body:
        category = "product_defect"
    elif "ship" in body or "delivery" in body:
        category = "shipping_issue"
    elif "login" in body or "account" in body or "password" in body:
        category = "account_issue"
    else:
        category = "general_inquiry"

    if amount > 200 or tier.upper() == "VIP":
        urgency = "critical"
    elif "urgent" in body:
        urgency = "high"
    elif "soon" in body:
        urgency = "medium"
    else:
        urgency = "low"

    if "human" in body or "lawyer" in body or "fraud" in body:
        resolvability = "needs_escalation"
    elif category in {"refund_request", "product_defect", "order_status", "shipping_issue"}:
        resolvability = "auto_resolvable"
    else:
        resolvability = "ambiguous"

    return {
        "category": category,
        "urgency": urgency,
        "resolvability": resolvability,
        "rationale": "Heuristic fallback classification",
    }


async def classify_ticket(ticket: dict[str, Any], llm: GeminiClient) -> dict[str, Any]:
    try:
        customer = await get_customer(ticket["email"])
    except Exception:
        customer = {"tier": "STANDARD"}
    ticket_text = str(ticket.get("text", ""))
    tier = str(customer.get("tier", "STANDARD"))
    amount = float(ticket.get("amount", 0))

    fallback = _heuristic_classification(ticket_text, tier, amount)
    prompt = build_classification_prompt(ticket, tier)
    payload = await llm.generate_json(prompt, fallback=fallback)

    for key in ("category", "urgency", "resolvability"):
        if key not in payload:
            payload[key] = fallback[key]
    payload.setdefault("rationale", fallback["rationale"])
    return payload
