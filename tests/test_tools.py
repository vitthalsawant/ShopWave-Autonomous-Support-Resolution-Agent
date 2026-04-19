from tools.base import ValidationError, require_keys
from tools.registry import TOOL_REGISTRY


def test_registry_contains_required_tools():
    required = {
        "get_order",
        "get_customer",
        "get_product",
        "search_knowledge_base",
        "check_refund_eligibility",
        "issue_refund",
        "send_reply",
        "escalate",
    }
    assert required.issubset(set(TOOL_REGISTRY.keys()))


def test_require_keys_validation():
    payload = {"eligible": True}
    require_keys(payload, ["eligible"])
    try:
        require_keys(payload, ["eligible", "reason"])
    except ValidationError:
        return
    raise AssertionError("Expected ValidationError")
