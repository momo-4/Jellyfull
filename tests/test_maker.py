import xml.etree.ElementTree as ET

import pytest

from jellyfull.maker import MovieNfoConflictError, NfoMaker
from jellyfull.models import NeoDBItem


def _sample_data() -> dict:
    """A raw NeoDB-style API response for a TV item."""
    return {
        "year": 2019,
        "description": "一部剧情片",
        "title": "我们由奇迹构成",
        "orig_title": "僕らは奇跡でできている",
        "localized_title": [
            {"text": "我们由奇迹构成"},
            {"text": "We Are Made of Miracles"},
        ],
        "director": ["名岛启二"],
        "playwright": ["桥部敦子"],
        "rating": 8.5,
        "genre": ["Drama", "Comedy"],
        "language": ["ja"],
        "actor": ["高桥一生", "荣仓奈奈"],
        "imdb": "tt9314772",
    }


def _sample_item(**overrides) -> NeoDBItem:
    """Build a NeoDBItem from the sample response, applying dict overrides."""
    data = _sample_data()
    data.update(overrides)
    return NeoDBItem.from_api(data)


def test_parse_from_neodb_rejects_unknown_mode() -> None:
    """parse_from_neodb should reject modes outside the valid set."""
    # Given: a maker and an invalid mode
    maker = NfoMaker("/some/path")

    # When / Then: parsing with a bogus mode raises
    with pytest.raises(ValueError, match="not supported"):
        maker.parse_from_neodb(data=_sample_item(), mode="album")


def test_parse_from_neodb_rejects_missing_title() -> None:
    """A NeoDB item with no title should fail with a clear message, not KeyError."""
    # Given: an item whose title is absent
    maker = NfoMaker("/media/show")
    item = _sample_item(title="")

    # When / Then: parsing raises a human-readable error
    with pytest.raises(ValueError, match="缺少标题"):
        maker.parse_from_neodb(data=item, mode="tvshow")


def test_parse_from_neodb_maps_genre_to_chinese() -> None:
    """Genres should be converted to their Chinese labels."""
    # Given: data with English genres
    maker = NfoMaker("/media/show")

    # When: parsing as a tvshow
    meta = maker.parse_from_neodb(data=_sample_item(), mode="tvshow")

    # Then: genres are the mapped Chinese values
    assert meta["genre"] == ["剧情", "喜剧"]


def test_parse_from_neodb_drops_unmapped_genre() -> None:
    """Genres with no mapping should be dropped, not passed through raw."""
    # Given: data containing a genre absent from _GENRE_MAP
    maker = NfoMaker("/media/show")
    item = _sample_item(genre=["Drama", "Nonexistent"])

    # When: parsing
    meta = maker.parse_from_neodb(data=item, mode="tvshow")

    # Then: only the mapped genre survives
    assert meta["genre"] == ["剧情"]


def test_parse_from_neodb_maps_language_tag() -> None:
    """Language codes should be resolved to their exact Chinese name."""
    # Given: data with a known ISO 639-1 code ("ja")
    maker = NfoMaker("/media/show")

    # When: parsing
    meta = maker.parse_from_neodb(data=_sample_item(), mode="tvshow")

    # Then: "ja" is resolved to its exact mapped value
    assert meta["tag"] == ["日语"]


def test_parse_from_neodb_passes_through_unknown_language() -> None:
    """An unrecognized language code should be kept as-is, not dropped."""
    # Given: data with a code absent from the language map
    maker = NfoMaker("/media/show")
    item = _sample_item(language=["xx"])

    # When: parsing
    meta = maker.parse_from_neodb(data=item, mode="tvshow")

    # Then: the raw code survives
    assert meta["tag"] == ["xx"]


@pytest.mark.parametrize(
    ("codes", "expected"),
    [
        (["cmn", "yue"], ["汉语普通话", "粤语"]),
        (["nan", "wuu", "hak"], ["闽南语", "吴语", "客家语"]),
        (["zh", "zh-cn", "zh-TW"], ["汉语（中文）"] * 3),
        (["x", " ja "], ["日语"]),
        (["xx"], ["xx"]),
    ],
)
def test_parse_from_neodb_language_tag_variants(
    codes: list[str], expected: list[str]
) -> None:
    """NeoDB dialect codes, regional subtags and the unknown marker."""
    # Given: data carrying NeoDB-style language codes
    maker = NfoMaker("/media/show")
    item = _sample_item(language=codes)

    # When: parsing
    meta = maker.parse_from_neodb(data=item, mode="tvshow")

    # Then: tags are localized, "x" is dropped, unknown codes pass through
    assert meta["tag"] == expected


def test_convert_multiword_genre() -> None:
    """Multi-word genres must map correctly (regression for capitalize() bug)."""
    # Given: NeoDB genres whose map keys contain multiple words / mixed case
    maker = NfoMaker("/media/show")
    item = _sample_item(genre=["Science Fiction", "TV Movie"])

    # When: parsing
    meta = maker.parse_from_neodb(data=item, mode="tvshow")

    # Then: both resolve rather than being silently dropped
    assert meta["genre"] == ["科幻", "电视电影"]


def test_area_written_as_country(tmp_path) -> None:
    """NeoDB `area` should be written as Jellyfin <country> elements."""
    # Given: data carrying an area list
    maker = NfoMaker(str(tmp_path))
    item = _sample_item(area=["日本", "美国"])
    maker.parse_from_neodb(data=item, mode="tvshow")

    # When: building and saving
    maker.make()
    maker.save()

    # Then: each area becomes a <country> element
    content = (tmp_path / "tvshow.nfo").read_text(encoding="utf-8")
    assert "<country>日本</country>" in content
    assert "<country>美国</country>" in content


def test_missing_optional_fields_are_safe(tmp_path) -> None:
    """Missing director/playwright/area/rating/year must not crash generation."""
    # Given: a sparse item with only a title
    maker = NfoMaker(str(tmp_path))
    item = NeoDBItem(title="孤条目")

    # When: parsing and building
    maker.parse_from_neodb(data=item, mode="tvshow")
    maker.make()
    maker.save()

    # Then: the nfo is produced with the title and no crash
    content = (tmp_path / "tvshow.nfo").read_text(encoding="utf-8")
    assert "<title>孤条目</title>" in content
    assert "<country>" not in content
    assert "<rating>" not in content


def test_movie_mode_uses_filename_as_target() -> None:
    """In movie mode the nfo file name derives from the media file name."""
    # Given: a maker pointing at a concrete movie file
    maker = NfoMaker("/media/movies/Miracle.mkv")

    # When: parsing as a movie
    meta = maker.parse_from_neodb(data=_sample_item(), mode="movie")

    # Then: file_name is the stem, folder is its directory
    assert meta["file_name"] == "Miracle"
    assert meta["folder"].endswith("movies")


def test_make_then_save_writes_nfo(tmp_path) -> None:
    """make + save should produce a valid nfo file on disk."""
    # Given: a parsed tvshow whose folder is a temp dir
    maker = NfoMaker(str(tmp_path))
    maker.parse_from_neodb(data=_sample_item(), mode="tvshow")

    # When: building and saving the nfo
    maker.make()
    maker.save()

    # Then: tvshow.nfo exists and contains the mapped genre and title
    nfo = tmp_path / "tvshow.nfo"
    assert nfo.exists()
    content = nfo.read_text(encoding="utf-8")
    assert "<genre>剧情</genre>" in content
    assert "我们由奇迹构成" in content


def test_new_movie_writes_file_named_nfo(tmp_path) -> None:
    """A new movie should use the selected video's basename in every layout."""
    movie = tmp_path / "Miracle.mkv"
    maker = NfoMaker(str(movie))
    maker.parse_from_neodb(data=_sample_item(), mode="movie")
    maker.make()

    maker.save()

    assert (tmp_path / "Miracle.nfo").exists()
    assert not (tmp_path / "movie.nfo").exists()


def test_existing_movie_nfo_raises_conflict_without_writing(tmp_path) -> None:
    """An existing movie.nfo must not be silently shadowed or overwritten."""
    movie_nfo = tmp_path / "movie.nfo"
    movie_nfo.write_text("existing", encoding="utf-8")
    maker = NfoMaker(str(tmp_path / "Miracle.mkv"))
    maker.parse_from_neodb(data=_sample_item(), mode="movie")
    maker.make()

    with pytest.raises(MovieNfoConflictError) as error:
        maker.save()

    assert error.value.movie_nfo_path == str(movie_nfo)
    assert error.value.file_nfo_path == str(tmp_path / "Miracle.nfo")
    assert movie_nfo.read_text(encoding="utf-8") == "existing"
    assert not (tmp_path / "Miracle.nfo").exists()


def test_movie_nfo_conflict_can_update_existing_file(tmp_path) -> None:
    movie_nfo = tmp_path / "movie.nfo"
    movie_nfo.write_text("existing", encoding="utf-8")
    maker = NfoMaker(str(tmp_path / "Miracle.mkv"))
    maker.parse_from_neodb(data=_sample_item(), mode="movie")
    maker.make()

    maker.save(movie_nfo_conflict="use_movie_nfo")

    assert "我们由奇迹构成" in movie_nfo.read_text(encoding="utf-8")
    assert not (tmp_path / "Miracle.nfo").exists()


def test_movie_nfo_conflict_can_create_file_named_nfo(tmp_path) -> None:
    movie_nfo = tmp_path / "movie.nfo"
    movie_nfo.write_text("existing", encoding="utf-8")
    maker = NfoMaker(str(tmp_path / "Miracle.mkv"))
    maker.parse_from_neodb(data=_sample_item(), mode="movie")
    maker.make()

    maker.save(movie_nfo_conflict="use_file_nfo")

    assert movie_nfo.read_text(encoding="utf-8") == "existing"
    assert "我们由奇迹构成" in (tmp_path / "Miracle.nfo").read_text(
        encoding="utf-8"
    )


def test_make_without_metadata_raises() -> None:
    """Calling make before parsing should fail loudly."""
    # Given: a fresh maker with no metadata
    maker = NfoMaker("/media/show")

    # When / Then: make raises
    with pytest.raises(ValueError, match="No metadata"):
        maker.make()


def test_save_without_make_raises() -> None:
    """Calling save before make should fail loudly."""
    # Given: a maker that parsed but never built the nfo
    maker = NfoMaker("/media/show")
    maker.parse_from_neodb(data=_sample_item(), mode="tvshow")

    # When / Then: save raises rather than writing an empty file
    with pytest.raises(ValueError, match="No nfo"):
        maker.save()


def test_season_mode_writes_seasonnumber(tmp_path) -> None:
    """Season mode should emit a season.nfo carrying the season number."""
    # Given: season data with an explicit season_number
    maker = NfoMaker(str(tmp_path))
    item = _sample_item(season_number=2)
    meta = maker.parse_from_neodb(data=item, mode="season")

    # When: building and saving
    maker.make()
    maker.save()

    # Then: season.nfo exists and carries <seasonnumber>2</seasonnumber>
    assert meta["seasonnumber"] == "2"
    content = (tmp_path / "season.nfo").read_text(encoding="utf-8")
    assert "<seasonnumber>2</seasonnumber>" in content


@pytest.mark.parametrize(
    ("mode", "nfo_name"),
    [
        ("movie", "Miracle.nfo"),
        ("tvshow", "tvshow.nfo"),
        ("season", "season.nfo"),
    ],
)
def test_save_writes_lf_only_utf8_without_bom(
    tmp_path, mode: str, nfo_name: str
) -> None:
    """Saved NFOs must keep LF endings instead of the platform's CRLF translation."""
    # Given: a maker pointed at a temp dir (or a movie file inside it)
    target = str(tmp_path / "Miracle.mkv") if mode == "movie" else str(tmp_path)
    maker = NfoMaker(target)
    maker.parse_from_neodb(data=_sample_item(), mode=mode)

    # When: building and saving
    maker.make()
    maker.save()

    # Then: the bytes carry no CR, start with the exact declaration, end with
    # exactly one newline and are UTF-8 without a BOM
    data = (tmp_path / nfo_name).read_bytes()
    assert b"\r" not in data
    assert data.startswith(
        b'<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n'
    )
    assert data.endswith(b">\n")
    assert not data.endswith(b"\n\n")
    assert not data.startswith(b"\xef\xbb\xbf")
    assert data.decode("utf-8")


def test_season_mode_without_season_number(tmp_path) -> None:
    """Season mode must not emit a seasonnumber element when the source lacks it."""
    # Given: season data with no season_number
    maker = NfoMaker(str(tmp_path))
    meta = maker.parse_from_neodb(data=_sample_item(), mode="season")

    # When: building and saving
    maker.make()
    maker.save()

    # Then: seasonnumber is None and the element is absent from the file
    assert meta["seasonnumber"] is None
    content = (tmp_path / "season.nfo").read_text(encoding="utf-8")
    assert "seasonnumber" not in content


@pytest.mark.parametrize("mode", ["movie", "tvshow", "season"])
def test_actors_written_with_zero_based_sortorder(tmp_path, mode: str) -> None:
    """Every actor must carry its zero-based billing position as <sortorder>."""
    # Given: a cast list whose order is not alphabetical
    maker = NfoMaker(
        str(tmp_path / "Miracle.mkv") if mode == "movie" else str(tmp_path)
    )
    maker.parse_from_neodb(data=_sample_item(actor=["Zed", "Ann", "Moe"]), mode=mode)

    # When: building the nfo
    nfo = maker.make()

    # Then: the actors keep list order and each carries index 0..n-1 after <type>
    root = ET.fromstring(nfo)
    actors = [
        (el.findtext("name"), el.findtext("sortorder")) for el in root.findall("actor")
    ]
    assert actors == [("Zed", "0"), ("Ann", "1"), ("Moe", "2")]
    for actor_el in root.findall("actor"):
        assert [child.tag for child in actor_el] == ["name", "type", "sortorder"]
