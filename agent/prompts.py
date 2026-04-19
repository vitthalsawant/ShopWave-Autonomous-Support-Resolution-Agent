"""Prompt templates for classifier and ReAct loop."""

from __future__ import annotations

import json
from typing import Any


def build_classification_prompt(ticket: dict[str, Any], customer_tier: str) -> str:
    return f"""
You are a support ticket classifier for ShopWave.
Return ONLY strict JSON with keys:
category, urgency, resolvability, rationale.
Allowed category values:
refund_request, order_status, product_defect, shipping_issue, account_issue, general_inquiry.
Allowed urgency values: critical, high, medium, low.
Allowed resolvability values: auto_resolvable, needs_escalation, ambiguous.

Customer tier: {customer_tier}
Ticket:
{json.dumps(ticket, indent=2)}
"""


def build_react_prompt(
    ticket: dict[str, Any],
    classification: dict[str, Any],
    step: int,
    max_steps: int,
    history: list[dict[str, Any]],
) -> str:
    return f"""
You are ShopWave's autonomous support resolution agent.
You MUST follow ReAct: reason -> action -> observe -> repeat.
You can call exactly one action per response.
You must call at least 3 tools before setting final=true unless there is legal/safety risk.
Max steps: {max_steps}. Current step: {step}.

Available tools:
- get_customer(email)
- get_order(order_id)
- get_product(product_id)
- search_knowledge_base(query)
- check_refund_eligibility(order_id)
- issue_refund(order_id, amount)
- send_reply(ticket_id, message)
- escalate(ticket_id, summary, priority)

Rules:
- Never call issue_refund before check_refund_eligibility.
- Escalate if confidence < 0.6, legal/fraud concerns, value > 500, or human requested.
- Return ONLY strict JSON:
{{
  "reasoning": "string",
  "action": "tool_name",
  "action_input": {{}},
  "confidence": 0.85,
  "final": false
}}
If final=true include:
{{
  "resolution": "resolved|escalated|replied",
  "summary": "what was done",
  "confidence": 0.90
}}

Ticket context:
{json.dumps(ticket, indent=2)}

Classification:
{json.dumps(classification, indent=2)}

Tool history:
{json.dumps(history, indent=2)}
"""
