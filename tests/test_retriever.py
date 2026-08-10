import pytest

import jellyfull.retriever as retriever_module
from jellyfull.retriever import NeoDBRetriever


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._payload = payload

    def json(self) -> dict:
        return self._payload


def _patch_get(monkeypatch, responses: list) -> list:
    """Queue up responses and record each call's kwargs."""
    calls: list = []

    def fake_get(url, params=None, headers=None):
        calls.append({"url": url, "params": params, "headers": headers})
        return responses.pop(0)

    monkeypatch.setattr(retriever_module.requests, "get", fake_get)
    return calls


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    """Never actually sleep during retry tests."""
    monkeypatch.setattr(retriever_module.time, "sleep", lambda _s: None)


def test_token_from_env_sets_auth_header(monkeypatch) -> None:
    """A NEODB_TOKEN in the environment should produce a Bearer header."""
    # Given: NEODB_TOKEN is set
    monkeypatch.setenv("NEODB_TOKEN", "secret123")

    # When: constructing a retriever without an explicit token
    r = NeoDBRetriever()

    # Then: the auth header carries the token
    assert r._headers["Authorization"] == "Bearer secret123"


def test_no_token_omits_auth_header(monkeypatch) -> None:
    """Without a token there should be no Authorization header."""
    # Given: no NEODB_TOKEN in the environment
    monkeypatch.delenv("NEODB_TOKEN", raising=False)

    # When: constructing a retriever
    r = NeoDBRetriever()

    # Then: no auth header, and the UA is not a fake browser
    assert "Authorization" not in r._headers
    assert "jellyfull" in r._headers["User-Agent"]
    assert r._headers["Accept-Language"] == "zh-CN"


def test_configured_language_is_sent_to_both_endpoints(monkeypatch) -> None:
    """The fetch and detail calls must share the chosen language preference."""
    calls = _patch_get(
        monkeypatch,
        [
            _FakeResponse(200, {"uuid": "abc", "category": "movie"}),
            _FakeResponse(200, {"title": "x"}),
        ],
    )
    r = NeoDBRetriever(language="ja-JP")

    stub = r.retrieve_from_url("https://example.com/x")
    r.retrieve_from_uuid(uuid=stub.uuid, mode=stub.category)

    assert [call["headers"]["Accept-Language"] for call in calls] == [
        "ja-JP",
        "ja-JP",
    ]


def test_retrieve_from_url_returns_payload_with_uuid(monkeypatch) -> None:
    """A ready response containing a uuid should be returned directly."""
    # Given: a single OK response carrying a uuid
    _patch_get(monkeypatch, [_FakeResponse(200, {"uuid": "abc", "category": "tv"})])
    r = NeoDBRetriever()

    # When: retrieving from a url
    result = r.retrieve_from_url("https://example.com/x")

    # Then: the parsed item comes back
    assert result.uuid == "abc"


def test_retrieve_from_url_retries_while_pending(monkeypatch) -> None:
    """A payload without uuid means NeoDB is still fetching; retry until it lands."""
    # Given: two pending responses then a ready one
    responses = [
        _FakeResponse(200, {"message": "fetch in progress"}),
        _FakeResponse(200, {"message": "fetch in progress"}),
        _FakeResponse(200, {"uuid": "done"}),
    ]
    _patch_get(monkeypatch, responses)
    r = NeoDBRetriever()

    # When: retrieving
    result = r.retrieve_from_url("https://example.com/x")

    # Then: it waited out the pending responses and returned the ready one
    assert result.uuid == "done"


def test_retrieve_from_url_retries_on_429(monkeypatch) -> None:
    """A 429 should back off and retry rather than raise."""
    # Given: a rate-limit response followed by success
    responses = [
        _FakeResponse(429, {}),
        _FakeResponse(200, {"uuid": "ok"}),
    ]
    _patch_get(monkeypatch, responses)
    r = NeoDBRetriever()

    # When: retrieving
    result = r.retrieve_from_url("https://example.com/x")

    # Then: the retry succeeds
    assert result.uuid == "ok"


def test_retrieve_from_url_raises_after_pending_exhausted(monkeypatch) -> None:
    """If NeoDB never returns a uuid, raise rather than return junk."""
    # Given: five straight pending responses (the retry ceiling)
    _patch_get(
        monkeypatch, [_FakeResponse(200, {"message": "pending"}) for _ in range(5)]
    )
    r = NeoDBRetriever()

    # When / Then: it gives up with a clear error
    with pytest.raises(ValueError, match="did not return data"):
        r.retrieve_from_url("https://example.com/x")


def test_retrieve_from_url_raises_on_error_status(monkeypatch) -> None:
    """A non-429 error status should raise immediately."""
    # Given: a 500 response
    _patch_get(monkeypatch, [_FakeResponse(500, {})])
    r = NeoDBRetriever()

    # When / Then: retrieval raises
    with pytest.raises(ValueError, match="Failed to retrieve"):
        r.retrieve_from_url("https://example.com/x")


def test_retrieve_from_uuid_rejects_unknown_mode() -> None:
    """retrieve_from_uuid should reject modes it can't map to an endpoint."""
    # Given: a retriever
    r = NeoDBRetriever()

    # When / Then: an unsupported mode raises before any request
    with pytest.raises(ValueError, match="not supported"):
        r.retrieve_from_uuid(uuid="abc", mode="album")


def test_retrieve_from_uuid_raises_on_error_status(monkeypatch) -> None:
    """A failed uuid lookup should raise rather than return junk."""
    # Given: a 404 response for the uuid endpoint
    _patch_get(monkeypatch, [_FakeResponse(404, {})])
    r = NeoDBRetriever()

    # When / Then: retrieval raises
    with pytest.raises(ValueError, match="Failed to retrieve"):
        r.retrieve_from_uuid(uuid="missing", mode="movie")


def test_retrieve_from_uuid_builds_correct_url(monkeypatch) -> None:
    """The uuid should be appended to the mode's endpoint."""
    # Given: an OK response and a recording of the call
    calls = _patch_get(monkeypatch, [_FakeResponse(200, {"title": "x"})])
    r = NeoDBRetriever()

    # When: retrieving a tv item
    r.retrieve_from_uuid(uuid="abc123", mode="tv")

    # Then: the request URL is endpoint + uuid
    assert calls[0]["url"] == "https://neodb.social/api/tv/abc123"
