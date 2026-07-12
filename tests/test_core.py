import pytest

import jellyfull.retriever as retriever_module
from jellyfull import core


def test_resolve_mode_from_menu_digit() -> None:
    """Menu digits should map to canonical mode names."""
    # Given / When / Then: each digit resolves to its mode
    assert core.resolve_mode("1") == "movie"
    assert core.resolve_mode("2") == "tvshow"
    assert core.resolve_mode("3") == "season"


def test_resolve_mode_accepts_mode_name() -> None:
    """A canonical mode name should pass through unchanged."""
    # Given / When / Then: the GUI passes mode names directly
    assert core.resolve_mode("season") == "season"


def test_resolve_mode_rejects_garbage() -> None:
    """An unknown choice should raise rather than silently default."""
    # Given / When / Then
    with pytest.raises(ValueError, match="not supported"):
        core.resolve_mode("9")


def test_localize_genres_matches_nfo_output() -> None:
    """Preview localization must match what parse_from_neodb writes to the NFO."""
    # Given: raw NeoDB genres, some mapped, one unmapped
    raw = ["drama", "Science Fiction", "Nonexistent"]

    # When: localizing for preview vs. parsing for the NFO
    from jellyfull.maker import NfoMaker

    preview = core.localize_genres(raw)
    maker = NfoMaker("/media/show")
    nfo_meta = maker.parse_from_neodb(
        data={
            "year": 2019,
            "description": "",
            "title": "t",
            "orig_title": "t",
            "localized_title": [],
            "director": [],
            "playwright": [],
            "rating": 0,
            "genre": raw,
            "language": [],
            "actor": [],
            "imdb": None,
        },
        mode="tvshow",
    )

    # Then: both localize identically (lowercase/multiword handled, unmapped dropped)
    assert preview == ["剧情", "科幻"]
    assert preview == nfo_meta["genre"]


def test_fetch_metadata_chains_url_then_uuid(monkeypatch) -> None:
    """fetch_metadata should resolve the URL stub, then fetch by uuid."""
    # Given: a retriever whose two calls are recorded
    calls: list = []

    class FakeRetriever:
        def __init__(self, token=None):
            calls.append(("init", token))

        def retrieve_from_url(self, url):
            calls.append(("url", url))
            return {"category": "tv", "uuid": "u1"}

        def retrieve_from_uuid(self, mode, uuid):
            calls.append(("uuid", mode, uuid))
            return {"title": "x"}

    monkeypatch.setattr(retriever_module, "NeoDBRetriever", FakeRetriever)

    # When: fetching metadata
    result = core.fetch_metadata("https://example.com/x")

    # Then: the uuid detail payload comes back, driven by the url stub's category
    assert result == {"title": "x"}
    assert ("uuid", "tv", "u1") in calls
