import asyncio

from agent.react_loop import process_ticket


class DummyLLM:
    def __init__(self):
        self.calls = 0

    async def generate_json(self, prompt, fallback):
        self.calls += 1
        if self.calls == 1:
            return {
                "reasoning": "Need customer context",
                "action": "get_customer",
                "action_input": {"email": "aisha@example.com"},
                "confidence": 0.8,
                "final": False,
            }
        if self.calls == 2:
            return {
                "reasoning": "Need order context",
                "action": "get_order",
                "action_input": {"order_id": "O001"},
                "confidence": 0.8,
                "final": False,
            }
        return {
            "reasoning": "Reply now",
            "action": "send_reply",
            "action_input": {"ticket_id": "T001", "message": "Resolved"},
            "confidence": 0.9,
            "final": True,
            "resolution": "replied",
            "summary": "Provided update",
        }


def test_react_loop_runs_minimum_three_steps(monkeypatch):
    async def fake_get_customer(email: str):
        return {"email": email, "tier": "VIP"}

    async def fake_get_order(order_id: str):
        return {"order_id": order_id, "amount": 40.0, "status": "delivered"}

    async def fake_search_knowledge_base(query: str):
        return [{"title": "KB"}]

    async def fake_send_reply(ticket_id: str, message: str):
        return {"ticket_id": ticket_id, "message_sent": True}

    async def fake_escalate(ticket_id: str, summary: str, priority: str):
        return {"ticket_id": ticket_id, "escalated": True}

    monkeypatch.setattr("agent.react_loop.TOOL_REGISTRY", {
        "get_customer": fake_get_customer,
        "get_order": fake_get_order,
        "search_knowledge_base": fake_search_knowledge_base,
        "send_reply": fake_send_reply,
        "escalate": fake_escalate,
    })

    ticket = {"ticket_id": "T001", "email": "aisha@example.com", "order_id": "O001", "text": "refund", "amount": 40.0}
    classification = {"category": "refund_request", "urgency": "high", "resolvability": "auto_resolvable"}
    result = asyncio.run(process_ticket(ticket, classification, DummyLLM()))
    assert len(result["steps"]) >= 3
