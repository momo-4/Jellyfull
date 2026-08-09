from typing import Any, cast

import pytest

from jellyfull import core, gui, maker
from jellyfull.models import NeoDBItem


class _Value:
    def __init__(self, value: str):
        self._value = value

    def get(self) -> str:
        return self._value


@pytest.mark.parametrize(
    ("choice", "expected_strategy", "expected_saved"),
    [
        (True, "use_movie_nfo", True),
        (False, "use_file_nfo", True),
        (None, None, False),
    ],
)
def test_movie_nfo_dialog_resolves_or_cancels(
    monkeypatch, choice, expected_strategy, expected_saved
) -> None:
    app = gui.App.__new__(gui.App)
    app._data = NeoDBItem(title="Miracle")
    app.mode = cast(Any, _Value("movie"))
    calls: list[dict] = []

    def fake_make_nfo(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise maker.MovieNfoConflictError(
                "/movies/movie.nfo", "/movies/Miracle.nfo"
            )
        return {}

    monkeypatch.setattr(core, "make_nfo", fake_make_nfo)
    gui_module = cast(Any, gui)
    monkeypatch.setattr(gui_module.messagebox, "askyesnocancel", lambda *args: choice)

    saved = app._make_with_movie_nfo_resolution("/movies/Miracle.mkv")

    assert saved is expected_saved
    if expected_strategy is None:
        assert len(calls) == 1
    else:
        assert len(calls) == 2
        assert calls[1]["movie_nfo_conflict"] == expected_strategy
