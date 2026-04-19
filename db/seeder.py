"""Seed MongoDB collections from local JSON files."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from db.mongo_client import get_db, ping_db

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _load_json(path: Path, default: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    if not path.exists():
        return default or []
    with path.open("r", encoding="utf-8") as file:
        raw = json.load(file)
    if not isinstance(raw, list):
        raise ValueError(f"Expected list in {path.name}")
    return raw


async def _seed_collection(name: str, docs: list[dict[str, Any]]) -> None:
    db = get_db()
    await db[name].delete_many({})
    if docs:
        await db[name].insert_many(docs)


async def seed_all(max_retries: int = 3) -> bool:
    """Seed customers/orders/products/tickets with retry on DB connection loss."""
    for attempt in range(1, max_retries + 1):
        if await ping_db():
            customers = _load_json(DATA_DIR / "customers.json")
            orders = _load_json(DATA_DIR / "orders.json")
            products = _load_json(DATA_DIR / "products.json")
            tickets = _load_json(DATA_DIR / "tickets.json")
            kb = _load_json(
                DATA_DIR / "knowledge_base.json",
                default=[
                    {
                        "kb_id": "KB-DEFAULT-1",
                        "title": "General Returns",
                        "content": "Most products can be returned within product-specific return windows.",
                    },
                    {
                        "kb_id": "KB-DEFAULT-2",
                        "title": "Shipping Status",
                        "content": "Share latest status, ETA, and tracking details when available.",
                    },
                ],
            )
            await _seed_collection("customers", customers)
            await _seed_collection("orders", orders)
            await _seed_collection("products", products)
            await _seed_collection("tickets", tickets)
            await _seed_collection("knowledge_base", kb)
            return True
        await asyncio.sleep(2**attempt)
    return False
