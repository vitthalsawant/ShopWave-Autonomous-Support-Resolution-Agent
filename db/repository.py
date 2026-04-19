"""Database access helpers with in-memory fallback."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from db.mongo_client import get_db

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
_cache: dict[str, list[dict[str, Any]]] = {}


def _strip_ids(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_ids(v) for k, v in obj.items() if k != "_id"}
    if isinstance(obj, list):
        return [_strip_ids(item) for item in obj]
    return obj


def _load_cache() -> None:
    global _cache
    if _cache:
        return
    for name in ["customers", "orders", "products", "tickets", "knowledge_base"]:
        path = DATA_DIR / f"{name}.json"
        _cache[name] = json.loads(path.read_text(encoding="utf-8"))
    _cache["escalations"] = []
    _cache["audit_logs"] = []
    _cache["dead_letters"] = []


def _find_one_cache(name: str, query: dict[str, Any]) -> dict[str, Any] | None:
    rows = _cache.get(name, [])
    for row in rows:
        if all(row.get(k) == v for k, v in query.items()):
            return row
    return None


async def find_one(name: str, query: dict[str, Any]) -> dict[str, Any] | None:
    try:
        result = await get_db()[name].find_one(query, {"_id": 0})
        if result is not None:
            return _strip_ids(result)
    except Exception:
        _load_cache()
    return _find_one_cache(name, query)


async def find_many(name: str, limit: int = 1000) -> list[dict[str, Any]]:
    try:
        rows = await get_db()[name].find({}, {"_id": 0}).to_list(length=limit)
        return _strip_ids(rows)
    except Exception:
        _load_cache()
        return list(_cache.get(name, []))[:limit]


async def find_many_by_query(name: str, query: dict[str, Any], limit: int = 1000) -> list[dict[str, Any]]:
    try:
        rows = await get_db()[name].find(query, {"_id": 0}).to_list(length=limit)
        return _strip_ids(rows)
    except Exception:
        _load_cache()
    rows = _cache.get(name, [])
    filtered = [row for row in rows if all(row.get(k) == v for k, v in query.items())]
    return filtered[:limit]


async def update_one(name: str, query: dict[str, Any], set_values: dict[str, Any]) -> None:
    try:
        await get_db()[name].update_one(query, {"$set": set_values})
        return
    except Exception:
        _load_cache()
    row = _find_one_cache(name, query)
    if row is not None:
        row.update(set_values)


async def insert_one(name: str, payload: dict[str, Any]) -> None:
    try:
        await get_db()[name].insert_one(payload)
        return
    except Exception:
        _load_cache()
    _cache.setdefault(name, []).append(payload)
