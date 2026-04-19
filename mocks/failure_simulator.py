"""Failure injection for flaky tool behavior."""

from __future__ import annotations

import asyncio
import random
from typing import Any


class ToolTimeoutError(Exception):
    """Tool call exceeded expected timeout."""


class MalformedResponseError(Exception):
    """Tool returned malformed response."""


class PartialDataError(Exception):
    """Tool returned partial data."""


async def simulate_refund_check_failure() -> dict[str, Any]:
    """
    Outcome distribution:
    - timeout: 30%
    - malformed response: 20%
    - partial response: 10%
    - success: 40%
    """
    roll = random.random()
    if roll < 0.30:
        await asyncio.sleep(3)
        raise ToolTimeoutError("Refund eligibility service timed out")
    if roll < 0.50:
        raise MalformedResponseError('{"eligible": true, "reason": ')
    if roll < 0.60:
        raise PartialDataError("Missing `reason` field in eligibility response")
    return {"eligible": True, "reason": "Within 30-day policy window"}
