"""UI-agnostic orchestration: URL -> NeoDB metadata -> NFO file"""

from typing import Any

from jellyfull import maker, retriever
from jellyfull.models import NeoDBItem

# Jellyfin media types this tool can produce, with their Chinese labels.
MODE_LABELS: dict[str, str] = {
    "movie": "电影",
    "tvshow": "连续剧",
    "season": "电视单季",
}


def localize_genres(genres: list[str]) -> list[str]:
    """Map raw NeoDB genres to their Chinese labels (drops the unmapped)."""
    return maker.NfoMaker.localize_genres(genres)


def fetch_metadata(
    url: str,
    token: str | None = None,
    language: str = retriever.DEFAULT_METADATA_LANGUAGE,
) -> NeoDBItem:
    """Resolve a public URL to a NeoDB item via fetch-then-detail."""
    r = retriever.NeoDBRetriever(token=token, language=language)
    stub = r.retrieve_from_url(url)
    return r.retrieve_from_uuid(mode=stub.category, uuid=stub.uuid)


def make_nfo(
    data: NeoDBItem,
    mode: str,
    path: str,
    *,
    movie_nfo_conflict: maker.MovieNfoConflictStrategy = "error",
) -> dict[str, Any]:
    """Build and save the NFO for `data` at `path`; return the metadata used."""
    m = maker.NfoMaker(path)
    metadata = m.parse_from_neodb(data=data, mode=mode)
    m.make()
    m.save(movie_nfo_conflict=movie_nfo_conflict)
    return metadata
