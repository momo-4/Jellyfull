import os
import time
from typing import Any

import requests

from jellyfull.models import NeoDBItem

DEFAULT_METADATA_LANGUAGE = "zh-CN"


class NeoDBRetriever:
    def __init__(
        self,
        token: str | None = None,
        language: str = DEFAULT_METADATA_LANGUAGE,
    ):
        self._api = {
            "from_url": r"https://neodb.social/api/catalog/fetch",
            "tv": r"https://neodb.social/api/tv/",
            "movie": r"https://neodb.social/api/movie/",
        }
        self._support_mode = ["movie", "tv"]
        self._headers = {
            "User-Agent": "jellyfull/0.1 (+https://github.com/jellyfull)",
            "Accept-Language": language,
        }
        token = token or os.environ.get("NEODB_TOKEN")
        if token:
            self._headers["Authorization"] = f"Bearer {token}"

    def retrieve_from_url(self, url: str) -> NeoDBItem:
        """Resolve a public URL to a NeoDB item.

        Args:
            url: URL of the media

        Returns:
            NeoDBItem parsed from NeoDB's response
        """
        params = {"url": url}
        for _ in range(5):
            data = requests.get(
                self._api["from_url"], params=params, headers=self._headers
            )
            if data.status_code == 429:  # rate limited, back off and retry
                time.sleep(5)
                continue
            if not data.ok:
                raise ValueError(f"Failed to retrieve data from {url}")
            result: dict[str, Any] = data.json()
            if "uuid" in result:
                return NeoDBItem.from_api(result)
            # NeoDB is fetching an uncataloged item; wait and retry
            time.sleep(3)
        raise ValueError(
            f"NeoDB did not return data for {url} in time, try again later"
        )

    def retrieve_from_uuid(self, uuid: str, mode: str) -> NeoDBItem:
        """Retrieve a NeoDB item by UUID.

        Args:
            uuid: NeoDB UUID
            mode: 'movie' or 'tv'

        Returns:
            NeoDBItem parsed from NeoDB's response
        """
        if mode not in self._support_mode:
            raise ValueError(f"Mode {mode} is not supported.")
        url = self._api[mode] + uuid
        data = requests.get(url, headers=self._headers)
        if data.ok:
            result: dict[str, Any] = data.json()
            return NeoDBItem.from_api(result)
        raise ValueError(f"Failed to retrieve data from {url}")
