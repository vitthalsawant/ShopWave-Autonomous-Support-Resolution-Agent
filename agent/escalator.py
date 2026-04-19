"""Escalation policy and payload builder."""

from __future__ import annotations

from typing import Any


LEGAL_FRAUD_KEYWORDS = {"fraud", "chargeback", "legal", "lawsuit", "attorney"}


def needs_forced_escalation(ticket: dict[str, Any], confidence: float, threshold: float) -> tuple[bool, str]:
    text = f"{ticket.get('subject', '')} {ticket.get('body', ticket.get('text', ''))}".lower()
    if confidence < threshold:
        return True, "Confidence below threshold"
    if float(ticket.get("amount", 0)) > 500:
        return True, "High-risk order value > $500"
    if any(token in text for token in LEGAL_FRAUD_KEYWORDS):
        return True, "Legal/fraud signal detected"
    if "human" in text or "agent" in text:
        return True, "Customer explicitly requested human support"
    return False, ""


def build_escalation_payload(
    ticket: dict[str, Any],
    customer_tier: str,
    steps: list[dict[str, Any]],
    reason: str,
) -> dict[str, Any]:
    priority = "critical" if customer_tier.upper() == "VIP" else "high"
    return {
        "ticket_id": ticket["ticket_id"],
        "summary": f"{ticket.get('subject', 'Support escalation')} :: {reason}",
        "priority": priority,
        "reason_for_escalation": reason,
        "customer_tier": customer_tier,
        "steps_taken": steps,
    }
