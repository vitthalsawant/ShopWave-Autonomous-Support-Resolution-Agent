"""Simple text search over knowledge base collection."""

from __future__ import annotations

from db.repository import find_many


async def search_knowledge_base(query: str) -> list[dict]:
    query_lower = query.lower().strip()
    records = await find_many("knowledge_base", limit=200)
    scored: list[tuple[int, dict]] = []
    for row in records:
        blob = f"{row.get('title', '')} {row.get('content', '')}".lower()
        score = sum(1 for token in query_lower.split() if token in blob)
        if score > 0:
            scored.append((score, row))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in scored[:3]]
