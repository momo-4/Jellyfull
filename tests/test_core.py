import jellyfull.retriever as retriever_module
from jellyfull import core
from jellyfull.models import NeoDBItem


def test_localize_genres_matches_nfo_output() -> None:
    """Preview localization must match what parse_from_neodb writes to the NFO."""
    # Given: raw NeoDB genres, some mapped, one unmapped
    raw = ["drama", "Science Fiction", "Nonexistent"]

    # When: localizing for preview vs. parsing for the NFO
    from jellyfull.maker import NfoMaker

    preview = core.localize_genres(raw)
    maker = NfoMaker("/media/show")
    nfo_meta = maker.parse_from_neodb(
        data=NeoDBItem(title="t", genre=raw),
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
        def __init__(self, token=None, language=None):
            calls.append(("init", token, language))

        def retrieve_from_url(self, url):
            calls.append(("url", url))
            return NeoDBItem(category="tv", uuid="u1")

        def retrieve_from_uuid(self, mode, uuid):
            calls.append(("uuid", mode, uuid))
            return NeoDBItem(title="x")

    monkeypatch.setattr(retriever_module, "NeoDBRetriever", FakeRetriever)

    # When: fetching metadata
    result = core.fetch_metadata("https://example.com/x")

    # Then: the uuid detail item comes back, driven by the url stub's category
    assert result.title == "x"
    assert ("init", None, "zh-CN") in calls
    assert ("uuid", "tv", "u1") in calls


def test_fetch_metadata_passes_selected_language(monkeypatch) -> None:
    """The public orchestration API must pass language to the retriever."""
    calls: list = []

    class FakeRetriever:
        def __init__(self, token=None, language=None):
            calls.append(("init", token, language))

        def retrieve_from_url(self, url):
            return NeoDBItem(category="movie", uuid="u1")

        def retrieve_from_uuid(self, mode, uuid):
            return NeoDBItem(title="x")

    monkeypatch.setattr(retriever_module, "NeoDBRetriever", FakeRetriever)

    core.fetch_metadata("https://example.com/x", language="en-US")

    assert calls == [("init", None, "en-US")]
