"""Central tool registry."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from tools.check_refund_eligibility import check_refund_eligibility
from tools.escalate_ticket import escalate
from tools.get_customer import get_customer
from tools.get_order import get_order
from tools.get_product import get_product
from tools.issue_refund import issue_refund
from tools.search_knowledge_base import search_knowledge_base
from tools.send_reply import send_reply

ToolFn = Callable[..., Awaitable[dict[str, Any] | list[dict[str, Any]]]]

TOOL_REGISTRY: dict[str, ToolFn] = {
    "get_order": get_order,
    "get_customer": get_customer,
    "get_product": get_product,
    "search_knowledge_base": search_knowledge_base,
    "check_refund_eligibility": check_refund_eligibility,
    "issue_refund": issue_refund,
    "send_reply": send_reply,
    "escalate": escalate,
}
