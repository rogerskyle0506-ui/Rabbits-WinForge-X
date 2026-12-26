"""Offline Plain-English Windows 10 / 11 / 12 Error & BSOD Translator (Section 8)."""

from __future__ import annotations

from functools import lru_cache
import json
from typing import Any

from src.core.paths import data_path


@lru_cache(maxsize=1)
def load_error_database() -> list[dict[str, Any]]:
    return json.loads(data_path("error_database.json").read_text(encoding="utf-8"))


def search_errors(query: str) -> list[dict[str, Any]]:
    db = load_error_database()
    q = (query or "").strip().lower()
    if not q:
        return db
    matches: list[dict[str, Any]] = []
    for item in db:
        hay = " ".join(str(item.get(k, "")) for k in ("code", "name", "category", "plain", "fix", "tech")).lower()
        if q in hay:
            matches.append(item)
    return matches
