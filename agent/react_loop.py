"""Core ReAct processing loop."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from agent.escalator import build_escalation_payload, needs_forced_escalation
from agent.prompts import build_react_prompt
from config.settings import settings
from db.repository import update_one
from llm.gemini_client import GeminiClient
from mocks.failure_simulator import MalformedResponseError, PartialDataError, ToolTimeoutError
from tools.base import ToolError, ValidationError, require_keys
from tools.registry import TOOL_REGISTRY


def _required_keys_for(tool_name: str) -> list[str]:
    return {
        "get_customer": ["email", "tier"],
        "get_order": ["order_id", "amount", "status"],
        "get_product": ["product_id", "category"],
        "check_refund_eligibility": ["eligible"],
        "issue_refund": ["refund_issued", "order_id", "amount"],
        "send_reply": ["message_sent", "ticket_id"],
        "escalate": ["escalated", "ticket_id"],
    }.get(tool_name, [])


def _fallback_action(ticket: dict[str, Any], step: int) -> dict[str, Any]:
    email = ticket.get("email", "")
    order_id = ticket.get("order_id", "")
    query_text = ticket.get("text", ticket.get("body", ""))
    sequence = [
        {"action": "get_customer", "action_input": {"email": email}},
        {"action": "get_order", "action_input": {"order_id": order_id}},
        {"action": "search_knowledge_base", "action_input": {"query": query_text}},
    ]
    if not email:
        sequence[0] = {"action": "search_knowledge_base", "action_input": {"query": query_text}}
    if not order_id:
        sequence[1] = {"action": "search_knowledge_base", "action_input": {"query": query_text}}
    chosen = sequence[min(step - 1, len(sequence) - 1)]
    return {
        "reasoning": "Fallback action because LLM output was unavailable",
        "action": chosen["action"],
        "action_input": chosen["action_input"],
        "confidence": 0.55,
        "final": False,
    }


async def _run_tool(action: str, action_input: dict[str, Any], ticket: dict[str, Any]) -> dict[str, Any] | list[dict[str, Any]]:
    if action not in TOOL_REGISTRY:
        raise ToolError(f"Unknown tool requested: {action}")
    result = await TOOL_REGISTRY[action](**action_input)
    if isinstance(result, dict):
        required = _required_keys_for(action)
        if required:
            require_keys(result, required)
    return result


async def process_ticket(ticket: dict[str, Any], classification: dict[str, Any], llm: GeminiClient) -> dict[str, Any]:
    started = time.perf_counter()
    history: list[dict[str, Any]] = []
    confidence = 0.0
    summary = ""
    final_action = "escalate"
    customer_tier = "STANDARD"

    for step in range(1, settings.max_react_steps + 1):
        prompt = build_react_prompt(ticket, classification, step, settings.max_react_steps, history)
        llm_fallback = _fallback_action(ticket, step)
        plan = await llm.generate_json(prompt, fallback=llm_fallback)

        action = str(plan.get("action", llm_fallback["action"]))
        action_input = plan.get("action_input", llm_fallback["action_input"])
        if not isinstance(action_input, dict):
            action_input = llm_fallback["action_input"]
        reasoning = str(plan.get("reasoning", "No reasoning provided"))
        confidence = float(plan.get("confidence", 0.5))

        # Force minimum reasoning depth (3 calls) for standard tickets.
        if step < 3 and bool(plan.get("final", False)):
            plan["final"] = False

        try:
            result: dict[str, Any] | list[dict[str, Any]]
            if action == "check_refund_eligibility":
                retries = 0
                while True:
                    try:
                        result = await _run_tool(action, action_input, ticket)
                        await update_one("orders", {"order_id": action_input["order_id"]}, {"refund_checked": True})
                        break
                    except ToolTimeoutError as err:
                        retries += 1
                        if retries > 3:
                            raise ToolError(f"Eligibility check failed after retries: {err}") from err
                        await asyncio.sleep(2**retries)
                    except MalformedResponseError:
                        result = {"eligible": False, "reason": "Conservative fallback on malformed tool response"}
                        confidence = min(confidence, 0.55)
                        break
                    except PartialDataError:
                        result = {"eligible": False, "reason": "Partial eligibility data, defaulting conservative"}
                        confidence = min(confidence, 0.5)
                        break
            else:
                result = await _run_tool(action, action_input, ticket)

            if action == "get_customer" and isinstance(result, dict):
                customer_tier = str(result.get("tier", customer_tier))

            history.append(
                {
                    "step": step,
                    "tool_called": action,
                    "tool_input": action_input,
                    "tool_result": result,
                    "reasoning": reasoning,
                    "success": True,
                }
            )
        except (ToolError, ValidationError) as err:
            history.append(
                {
                    "step": step,
                    "tool_called": action,
                    "tool_input": action_input,
                    "tool_result": {"error": str(err)},
                    "reasoning": reasoning,
                    "success": False,
                }
            )

        forced, forced_reason = needs_forced_escalation(
            ticket=ticket,
            confidence=confidence,
            threshold=settings.escalation_confidence_threshold,
        )
        if forced:
            payload = build_escalation_payload(ticket, customer_tier, history, forced_reason)
            await TOOL_REGISTRY["escalate"](
                ticket_id=payload["ticket_id"],
                summary=payload["summary"],
                priority=payload["priority"],
            )
            final_action = "escalate"
            summary = payload["reason_for_escalation"]
            break

        if bool(plan.get("final", False)) and step >= 3:
            resolution = str(plan.get("resolution", "replied"))
            summary = str(plan.get("summary", "Ticket processed"))
            if resolution == "resolved":
                final_action = "issue_refund"
            elif resolution == "escalated":
                final_action = "escalate"
            else:
                final_action = "send_reply"
            break

    if not summary:
        summary = "Reached max reasoning steps; escalated for manual review."
        await TOOL_REGISTRY["escalate"](
            ticket_id=ticket["ticket_id"],
            summary=summary,
            priority="high",
        )
        final_action = "escalate"
        confidence = min(confidence or 0.5, 0.59)

    processing_ms = int((time.perf_counter() - started) * 1000)
    return {
        "ticket_id": ticket["ticket_id"],
        "steps": history,
        "final_action": final_action,
        "confidence": round(confidence, 2),
        "resolution_summary": summary,
        "processing_time_ms": processing_ms,
        "classification": classification,
    }
