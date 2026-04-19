"""Flaky refund eligibility tool used for resilience testing."""

from __future__ import annotations

from db.repository import find_one
from mocks.failure_simulator import (
    MalformedResponseError,
    PartialDataError,
    ToolTimeoutError,
    simulate_refund_check_failure,
)
from tools.base import ToolError


async def check_refund_eligibility(order_id: str) -> dict:
    order = await find_one("orders", {"order_id": order_id})
    if not order:
        raise ToolError(f"Order not found: {order_id}")

    outcome = await simulate_refund_check_failure()
    if not isinstance(outcome, dict):
        raise MalformedResponseError("Eligibility service returned non-dict payload")

    eligible = bool(outcome.get("eligible", False))
    reason = outcome.get("reason")
    if reason is None:
        raise PartialDataError("Eligibility response missing reason")

    return {"eligible": eligible, "reason": str(reason), "order_value": float(order["amount"])}


__all__ = [
    "check_refund_eligibility",
    "ToolTimeoutError",
    "MalformedResponseError",
]
