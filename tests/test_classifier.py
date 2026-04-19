import asyncio

from agent.classifier import classify_ticket


class DummyLLM:
    async def generate_json(self, prompt, fallback):
        return fallback


def test_classifier_returns_required_fields(monkeypatch):
    async def fake_get_customer(email: str):
        return {"email": email, "tier": "VIP"}

    monkeypatch.setattr("agent.classifier.get_customer", fake_get_customer)
    ticket = {"ticket_id": "T1", "email": "x@y.com", "text": "Need refund", "amount": 20}
    result = asyncio.run(classify_ticket(ticket, DummyLLM()))
    assert result["category"] == "refund_request"
    assert result["urgency"] in {"critical", "high", "medium", "low"}
    assert result["resolvability"] in {"auto_resolvable", "needs_escalation", "ambiguous"}
