"""UI-agnostic orchestration: URL -> NeoDB metadata -> NFO file"""

from typing import Any

from jellyfull import maker, retriever

# Jellyfin media types this tool can produce, with their Chinese labels.
MODE_LABELS: dict[str, str] = {
    "movie": "电影",
    "tvshow": "连续剧",
    "season": "电视单季",
}


def resolve_mode(choice: str) -> str:
    """Map a menu choice ("1"/"2"/"3") or a mode name to a canonical mode.

    Accepts the raw digit a user types as well as the mode name itself, so the
    CLI and GUI can share one entry point.
    """
    digits = {"1": "movie", "2": "tvshow", "3": "season"}
    if choice in digits:
        return digits[choice]
    if choice in MODE_LABELS:
        return choice
    raise ValueError(f"Mode {choice} is not supported.")


def localize_genres(genres: list[str]) -> list[str]:
    """Map raw NeoDB genres to their Chinese labels (drops the unmapped)."""
    return maker.NfoMaker.localize_genres(genres)


def fetch_metadata(url: str, token: str | None = None) -> dict[str, Any]:
    """Resolve a public URL to NeoDB metadata via fetch-then-detail."""
    r = retriever.NeoDBRetriever(token=token)
    stub = r.retrieve_from_url(url)
    return r.retrieve_from_uuid(mode=stub["category"], uuid=stub["uuid"])


def make_nfo(data: dict[str, Any], mode: str, path: str) -> dict[str, Any]:
    """Build and save the NFO for `data` at `path`; return the metadata used."""
    m = maker.NfoMaker(path)
    metadata = m.parse_from_neodb(data=data, mode=mode)
    m.make()
    m.save()
    return metadata
