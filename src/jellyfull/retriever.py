import os
import time
from typing import Any

import requests


class NeoDBRetriever:
    def __init__(self, token: str | None = None):
        self._api = {
            "from_url": r"https://neodb.social/api/catalog/fetch",
            "tv": r"https://neodb.social/api/tv/",
            "movie": r"https://neodb.social/api/movie/",
        }
        self._support_mode = ["movie", "tv"]
        self._headers = {
            "User-Agent": "jellyfull/0.1 (+https://github.com/jellyfull)",
        }
        token = token or os.environ.get("NEODB_TOKEN")
        if token:
            self._headers["Authorization"] = f"Bearer {token}"

    def retrieve_from_url(self, url: str) -> dict[str, Any]:
        """Retrieve data with URL

        Args:
            url: str, URL of the media

        Returns:
            dict, data of NeoDB's retrieval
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
                return result
            # NeoDB is fetching an uncataloged item; wait and retry
            time.sleep(3)
        raise ValueError(
            f"NeoDB did not return data for {url} in time, try again later"
        )

    def retrieve_from_uuid(self, uuid: str, mode: str) -> dict[str, Any]:
        """Retrieve data with NeoDB UUID

        Args:
            uuid: str, NeoDB UUID
            mode: str, 'movie' or 'tv'

        Returns:
            dict, data from NeoDB
        """
        if mode not in self._support_mode:
            raise ValueError(f"Mode {mode} is not supported.")
        url = self._api[mode] + uuid
        data = requests.get(url, headers=self._headers)
        if data.ok:
            result: dict[str, Any] = data.json()
            return result
        raise ValueError(f"Failed to retrieve data from {url}")
