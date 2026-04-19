"""High-level ticket resolution orchestrator."""

from __future__ import annotations

from typing import Any

from agent.context_builder import build_ticket_context
from agent.classifier import classify_ticket
from agent.react_loop import process_ticket
from config.settings import settings
from llm.gemini_client import GeminiClient
from tools.registry import TOOL_REGISTRY


async def resolve_ticket(ticket: dict[str, Any], llm: GeminiClient) -> dict[str, Any]:
    normalized_ticket = await build_ticket_context(ticket)
    classification = await classify_ticket(normalized_ticket, llm)
    result = await process_ticket(ticket=normalized_ticket, classification=classification, llm=llm)
    called_tools = {step["tool_called"] for step in result["steps"]}

    if result["final_action"] == "send_reply" and "send_reply" not in called_tools:
        reply = await TOOL_REGISTRY["send_reply"](
            ticket_id=normalized_ticket["ticket_id"],
            message="We reviewed your request and completed the required action.",
        )
        result["steps"].append(
            {
                "step": len(result["steps"]) + 1,
                "tool_called": "send_reply",
                "tool_input": {"ticket_id": normalized_ticket["ticket_id"]},
                "tool_result": reply,
                "reasoning": "Finalize user communication",
                "success": True,
            }
        )

    if result["final_action"] == "issue_refund" and "issue_refund" not in called_tools:
        amount = min(float(normalized_ticket.get("amount", 0.0)), settings.refund_auto_approve_limit)
        try:
            refund = await TOOL_REGISTRY["issue_refund"](order_id=normalized_ticket["order_id"], amount=amount)
            result["steps"].append(
                {
                    "step": len(result["steps"]) + 1,
                    "tool_called": "issue_refund",
                    "tool_input": {"order_id": normalized_ticket["order_id"], "amount": amount},
                    "tool_result": refund,
                    "reasoning": "Finalize approved refund",
                    "success": True,
                }
            )
        except Exception as err:
            escalation = await TOOL_REGISTRY["escalate"](
                ticket_id=normalized_ticket["ticket_id"],
                summary=f"Auto-refund blocked by guardrail: {err}",
                priority="high",
            )
            result["final_action"] = "escalate"
            result["confidence"] = min(float(result.get("confidence", 0.5)), 0.59)
            result["steps"].append(
                {
                    "step": len(result["steps"]) + 1,
                    "tool_called": "escalate",
                    "tool_input": {"ticket_id": normalized_ticket["ticket_id"]},
                    "tool_result": escalation,
                    "reasoning": "Guardrail violation required human review",
                    "success": True,
                }
            )
    return result
