import os
import time
import xml.etree.ElementTree as ET
from typing import Any, Literal

from jellyfull.models import NeoDBItem

MovieNfoConflictStrategy = Literal["error", "use_movie_nfo", "use_file_nfo"]


class MovieNfoConflictError(FileExistsError):
    """Raised when a folder-level movie.nfo can shadow a new file-level NFO."""

    def __init__(self, movie_nfo_path: str, file_nfo_path: str):
        self.movie_nfo_path = movie_nfo_path
        self.file_nfo_path = file_nfo_path
        super().__init__(
            f"Existing {movie_nfo_path} may take precedence over {file_nfo_path}"
        )


def _load_language_map() -> dict[str, str]:
    # ISO 639-1 plus the few ISO 639-3 codes NeoDB emits (e.g. cmn, yue).
    rows = [
        line
        for name in ("iso639-1.tsv", "iso639-3.tsv")
        for line in open(
            os.path.join(os.path.dirname(__file__), name), encoding="utf-8"
        )
        .read()
        .splitlines()[1:]
    ]
    return {
        r[0].lower(): r[1]
        for line in rows
        if len(r := line.split("\t", 2)) >= 2 and r[1] not in ("", "-")
    }


class NfoMaker:
    _language_map: dict[str, str] = _load_language_map()
    _GENRE_MAP: dict[str, str] = {
        "Drama": "剧情",
        "Romance": "爱情",
        "Comedy": "喜剧",
        "Action": "动作",
        "Thriller": "惊悚",
        "Horror": "恐怖",
        "Crime": "犯罪",
        "Adventure": "冒险",
        "Science Fiction": "科幻",
        "Sci-fi": "科幻",
        "Fantasy": "奇幻",
        "Mystery": "悬疑",
        "Family": "家庭",
        "Animation": "动画",
        "Music": "音乐",
        "History": "历史",
        "War": "战争",
        "Documentary": "纪录",
        "Western": "西部",
        "TV Movie": "电视电影",
        "Biography": "传记",
        "Sport": "体育",
        "Musical": "音乐剧",
    }

    def __init__(self, file: str):
        self._file = file
        self.metadata: dict[str, Any] | None = None
        self.nfo: str | None = None

    def parse_from_neodb(self, data: NeoDBItem, mode: str) -> dict[str, Any]:
        _VALID_MODES = {"movie", "tvshow", "season"}
        if mode not in _VALID_MODES:
            raise ValueError(f"Mode {mode} is not supported.")
        if not data.title:
            raise ValueError("NeoDB 返回的数据缺少标题，可能是不支持的条目类型")

        file = self._file
        if mode == "movie":
            folder = os.path.abspath(os.path.dirname(file))
            file_name = os.path.splitext(os.path.basename(os.path.abspath(file)))[0]
        else:
            folder = os.path.abspath(file)
            file_name = mode

        year = str(data.year) if data.year is not None else ""
        premiered = f"{year}-01-01" if year else ""
        meta_data = {
            "mode": mode,
            "folder": folder,
            "file_name": file_name,
            "plot": data.description,
            "lockdata": "true",
            "dateadded": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
            "title": data.title,
            "originaltitle": data.orig_title,
            "sorttitle": " / ".join(data.localized_title),
            "director": data.director,
            "writer": data.playwright,
            "rating": data.rating,
            "year": year,
            "premiered": premiered,
            "releasedate": premiered,
            "genre": self.localize_genres(data.genre),
            "country": data.area,
            "tag": [t for lang in data.language if (t := self._language_tag(lang))],
            "actors": data.actor,
            "imdbid": data.imdb,
        }

        if mode == "tvshow":
            meta_data["season"] = "-1"
            meta_data["episode"] = "-1"
        elif mode == "season":
            meta_data["seasonnumber"] = (
                str(data.season_number) if data.season_number is not None else None
            )
            meta_data["episode"] = "-1"

        self.metadata = meta_data
        return self.metadata

    def make(self) -> str:
        if self.metadata is None:
            raise ValueError("No metadata found.")
        data = self.metadata
        root = ET.Element(data["mode"])

        ET.SubElement(root, "plot").text = data["plot"]
        ET.SubElement(root, "lockdata").text = data["lockdata"]
        ET.SubElement(root, "dateadded").text = data["dateadded"]
        ET.SubElement(root, "title").text = data["title"]
        ET.SubElement(root, "originaltitle").text = data["originaltitle"]
        if data["year"]:
            ET.SubElement(root, "year").text = data["year"]
        ET.SubElement(root, "sorttitle").text = data["sorttitle"]
        if data["imdbid"] is not None:
            ET.SubElement(root, "imdbid").text = data["imdbid"]
        if data["premiered"]:
            ET.SubElement(root, "premiered").text = data["premiered"]
            ET.SubElement(root, "releasedate").text = data["releasedate"]
        for genre in data["genre"]:
            ET.SubElement(root, "genre").text = genre
        for country in data["country"]:
            ET.SubElement(root, "country").text = country
        for tag in data["tag"]:
            ET.SubElement(root, "tag").text = tag
        for director in data["director"]:
            ET.SubElement(root, "director").text = director
        for writer in data["writer"]:
            ET.SubElement(root, "writer").text = writer
            ET.SubElement(root, "credits").text = writer
        if data["rating"] is not None:
            ET.SubElement(root, "rating").text = str(data["rating"])
        for index, actor in enumerate(data["actors"]):
            actor_el = ET.SubElement(root, "actor")
            ET.SubElement(actor_el, "name").text = actor
            ET.SubElement(actor_el, "type").text = "Actor"
            ET.SubElement(actor_el, "sortorder").text = str(index)

        if data["mode"] == "season" and data["seasonnumber"] is not None:
            ET.SubElement(root, "seasonnumber").text = data["seasonnumber"]

        ET.indent(root, space="  ")
        self.nfo = (
            '<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n'
            + ET.tostring(root, encoding="unicode")
            + "\n"
        )
        return self.nfo

    def save(
        self, *, movie_nfo_conflict: MovieNfoConflictStrategy = "error"
    ) -> None:
        if self.nfo is None:
            raise ValueError("No nfo found.")
        assert self.metadata is not None  # guaranteed once nfo is built
        if movie_nfo_conflict not in {"error", "use_movie_nfo", "use_file_nfo"}:
            raise ValueError(
                f"Unknown movie NFO conflict strategy: {movie_nfo_conflict}"
            )

        file_nfo_path = os.path.join(
            self.metadata["folder"], self.metadata["file_name"] + ".nfo"
        )
        save_path = file_nfo_path

        if self.metadata["mode"] == "movie":
            movie_nfo_path = os.path.join(self.metadata["folder"], "movie.nfo")
            paths_differ = os.path.normcase(os.path.abspath(movie_nfo_path)) != (
                os.path.normcase(os.path.abspath(file_nfo_path))
            )
            if paths_differ and os.path.isfile(movie_nfo_path):
                if movie_nfo_conflict == "error":
                    raise MovieNfoConflictError(movie_nfo_path, file_nfo_path)
                if movie_nfo_conflict == "use_movie_nfo":
                    save_path = movie_nfo_path

        with open(
            save_path,
            mode="w",
            encoding="utf-8",
            newline="\n",
        ) as f:
            f.write(self.nfo)

    @classmethod
    def _language_tag(cls, lang: str) -> str | None:
        code = lang.strip().lower()
        if code == "x":  # NeoDB's "unknown language" marker
            return None
        return cls._language_map.get(code.split("-")[0], lang.strip())

    _GENRE_LOOKUP: dict[str, str] = {k.lower(): v for k, v in _GENRE_MAP.items()}

    @classmethod
    def _convert_genre(cls, genre: str) -> str | None:
        return cls._GENRE_LOOKUP.get(genre.strip().lower())

    @classmethod
    def localize_genres(cls, genres: list[str]) -> list[str]:
        """Map raw NeoDB genres to Chinese, dropping any without a mapping.

        Shared by NFO generation and the GUI preview so both show the same
        result.
        """
        return [cn for g in genres if (cn := cls._convert_genre(g)) is not None]
