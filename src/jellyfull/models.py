"""Typed view of a NeoDB catalog item"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class NeoDBItem:
    uuid: str = ""
    category: str = ""
    title: str = ""
    orig_title: str = ""
    localized_title: list[str] = field(default_factory=list)
    description: str = ""
    year: int | None = None
    rating: float | None = None
    genre: list[str] = field(default_factory=list)
    language: list[str] = field(default_factory=list)
    area: list[str] = field(default_factory=list)
    director: list[str] = field(default_factory=list)
    playwright: list[str] = field(default_factory=list)
    actor: list[str] = field(default_factory=list)
    imdb: str | None = None
    season_number: int | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> NeoDBItem:
        """Build an item from a raw NeoDB response, tolerating missing/null fields."""
        localized = [
            t["text"]
            for t in (data.get("localized_title") or [])
            if isinstance(t, dict) and t.get("text")
        ]
        return cls(
            uuid=data.get("uuid") or "",
            category=data.get("category") or "",
            title=data.get("title") or "",
            orig_title=data.get("orig_title") or "",
            localized_title=localized,
            description=data.get("description") or "",
            year=data.get("year"),
            rating=data.get("rating"),
            genre=data.get("genre") or [],
            language=data.get("language") or [],
            area=data.get("area") or [],
            director=data.get("director") or [],
            playwright=data.get("playwright") or [],
            actor=data.get("actor") or [],
            imdb=data.get("imdb"),
            season_number=data.get("season_number"),
        )
