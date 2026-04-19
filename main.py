"""Entry point for ShopWave autonomous support agent."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from agent.resolver import resolve_ticket
from audit.logger import AuditLogger
from audit.schemas import AuditEntry, ToolCallLog
from config.settings import settings
from db.repository import find_many
from db.seeder import seed_all
from llm.gemini_client import GeminiClient


async def load_tickets_from_mongo() -> list[dict[str, Any]]:
    return await find_many("tickets", limit=1000)


def load_tickets_from_file() -> list[dict[str, Any]]:
    path = Path("data/tickets.json")
    return json.loads(path.read_text(encoding="utf-8"))


async def process_one(
    ticket: dict[str, Any],
    llm: GeminiClient,
    logger: AuditLogger,
    worker_gate: asyncio.Semaphore,
) -> dict[str, Any]:
    async with worker_gate:
        result = await resolve_ticket(ticket, llm)
        entry = AuditEntry(
            ticket_id=result["ticket_id"],
            steps=[ToolCallLog(**step) for step in result["steps"]],
            final_action=result["final_action"],
            confidence=float(result["confidence"]),
            resolution_summary=result["resolution_summary"],
            processing_time_ms=int(result["processing_time_ms"]),
        )
        await logger.log_entry(entry)
        return result


async def main() -> None:
    logger = AuditLogger("audit_log.json")
    llm = GeminiClient(semaphore=asyncio.Semaphore(settings.max_concurrent_tickets))

    seeded = await seed_all(max_retries=3)
    tickets: list[dict[str, Any]]
    if seeded:
        tickets = await load_tickets_from_mongo()
    else:
        tickets = load_tickets_from_file()

    worker_gate = asyncio.Semaphore(settings.max_concurrent_tickets)
    tasks = [process_one(ticket, llm, logger, worker_gate) for ticket in tickets]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    for item, ticket in zip(results, tickets, strict=False):
        if isinstance(item, Exception):
            await logger.write_dead_letter(ticket.get("ticket_id", "unknown"), str(item))

    logger.flush_file()
    print(f"Processed {len(tickets)} tickets. Audit written to audit_log.json")


if __name__ == "__main__":
    asyncio.run(main())
