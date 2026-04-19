"""FastAPI server for interactive ShopWave agent operations."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from agent.resolver import resolve_ticket
from audit.logger import AuditLogger
from audit.schemas import AuditEntry, ToolCallLog
from config.settings import settings
from db.repository import find_many, find_one
from db.seeder import seed_all
from llm.gemini_client import GeminiClient

app = FastAPI(title="ShopWave Agent API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logger = AuditLogger("audit_log.json")
llm = GeminiClient(semaphore=asyncio.Semaphore(settings.max_concurrent_tickets))
worker_gate = asyncio.Semaphore(settings.max_concurrent_tickets)
BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"

if WEB_DIR.exists():
    app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")


async def _process_ticket(ticket: dict[str, Any]) -> dict[str, Any]:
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
        logger.flush_file()
        return result


@app.on_event("startup")
async def startup_seed() -> None:
    await seed_all(max_retries=3)


@app.get("/")
async def serve_ui() -> FileResponse:
    index_path = WEB_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="UI not found")
    return FileResponse(str(index_path))


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/seed")
async def seed() -> dict[str, bool]:
    return {"seeded": await seed_all(max_retries=3)}


@app.get("/api/tickets")
async def list_tickets() -> list[dict[str, Any]]:
    tickets = await find_many("tickets", limit=500)
    tickets.sort(key=lambda item: str(item.get("created_at", "")), reverse=True)
    return tickets


@app.get("/api/tickets/{ticket_id}")
async def get_ticket(ticket_id: str) -> dict[str, Any]:
    ticket = await find_one("tickets", {"ticket_id": ticket_id})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.post("/api/tickets/{ticket_id}/process")
async def process_ticket(ticket_id: str) -> dict[str, Any]:
    ticket = await find_one("tickets", {"ticket_id": ticket_id})
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return await _process_ticket(ticket)


@app.post("/api/process-all")
async def process_all() -> dict[str, Any]:
    tickets = await find_many("tickets", limit=500)
    tasks = [_process_ticket(ticket) for ticket in tickets]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    failed = sum(1 for item in results if isinstance(item, Exception))
    return {"total": len(results), "failed": failed, "success": len(results) - failed}


@app.get("/api/audit-logs")
async def list_audit_logs() -> list[dict[str, Any]]:
    logs = await find_many("audit_logs", limit=500)
    logs.sort(key=lambda item: str(item.get("timestamp", "")), reverse=True)
    return logs


@app.get("/api/summary")
async def summary() -> dict[str, Any]:
    tickets = await find_many("tickets", limit=500)
    audit_logs = await find_many("audit_logs", limit=500)
    by_status: dict[str, int] = {}
    for ticket in tickets:
        status = str(ticket.get("status", "new"))
        by_status[status] = by_status.get(status, 0) + 1
    return {
        "tickets": len(tickets),
        "audits": len(audit_logs),
        "status_breakdown": by_status,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)
