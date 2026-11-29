import time
from typing import Any
from urllib.parse import quote

import requests
from django.conf import settings

from integrations.riot.exceptions import (
    RiotAccountNotFound,
    RiotAPIError,
    RiotForbidden,
    RiotMalformedPayload,
    RiotRateLimited,
    RiotTimelineNotFound,
    RiotUnavailable,
)
from integrations.riot.regions import continental_region_for_platform


class RiotClient:
    """Small, synchronous Riot API client with a hard concurrency of one."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        session: requests.Session | None = None,
        timeout: int | None = None,
        max_retries: int | None = None,
    ):
        self.api_key = (api_key if api_key is not None else settings.RIOT_API_KEY).strip()
        self.session = session or requests.Session()
        self.timeout = timeout or settings.RIOT_REQUEST_TIMEOUT_SECONDS
        self.max_retries = max_retries if max_retries is not None else settings.RIOT_MAX_RETRIES
        self.session.headers.update({"X-Riot-Token": self.api_key})

    def resolve_account(
        self,
        *,
        game_name: str,
        tag_line: str,
        platform: str,
    ) -> dict[str, str]:
        region = continental_region_for_platform(platform)
        path = (
            f"/riot/account/v1/accounts/by-riot-id/"
            f"{quote(game_name, safe='')}/{quote(tag_line, safe='')}"
        )
        payload = self._get(region, path)
        if not isinstance(payload, dict):
            raise RiotMalformedPayload()
        puuid = payload.get("puuid")
        resolved_game_name = payload.get("gameName")
        resolved_tag_line = payload.get("tagLine")
        if not all(
            isinstance(value, str) and value
            for value in (puuid, resolved_game_name, resolved_tag_line)
        ):
            raise RiotMalformedPayload()
        return {
            "puuid": puuid,
            "gameName": resolved_game_name,
            "tagLine": resolved_tag_line,
        }

    def get_match_ids(
        self,
        *,
        puuid: str,
        platform: str,
        queue_id: int,
        count: int,
    ) -> list[str]:
        if not 1 <= count <= 100:
            raise ValueError("Riot match ID requests must be between 1 and 100.")
        region = continental_region_for_platform(platform)
        path = f"/lol/match/v5/matches/by-puuid/{quote(puuid, safe='')}/ids"
        payload = self._get(
            region,
            path,
            params={"queue": queue_id, "type": "ranked", "start": 0, "count": count},
        )
        if not isinstance(payload, list) or not all(
            isinstance(match_id, str) and match_id for match_id in payload
        ):
            raise RiotMalformedPayload()
        return list(dict.fromkeys(payload))

    def get_match(self, *, match_id: str, platform: str) -> dict[str, Any]:
        region = continental_region_for_platform(platform)
        path = f"/lol/match/v5/matches/{quote(match_id, safe='')}"
        payload = self._get(region, path)
        if not isinstance(payload, dict):
            raise RiotMalformedPayload()
        return payload

    def get_match_timeline(self, *, match_id: str, platform: str) -> dict[str, Any]:
        region = continental_region_for_platform(platform)
        path = f"/lol/match/v5/matches/{quote(match_id, safe='')}/timeline"
        payload = self._get(region, path, not_found_exception=RiotTimelineNotFound)
        if not isinstance(payload, dict):
            raise RiotMalformedPayload()
        return payload

    def _get(
        self,
        region: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        not_found_exception: type[RiotAPIError] = RiotAccountNotFound,
    ) -> Any:
        url = f"https://{region}.api.riotgames.com{path}"
        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout,
                    allow_redirects=False,
                )
            except requests.Timeout as exc:
                if attempt < self.max_retries:
                    time.sleep(0.25 * (2**attempt))
                    continue
                raise RiotUnavailable() from exc
            except requests.RequestException as exc:
                if attempt < self.max_retries:
                    time.sleep(0.25 * (2**attempt))
                    continue
                raise RiotUnavailable() from exc

            if response.status_code == 429:
                raise RiotRateLimited(retry_after=self._retry_after(response))
            if response.status_code == 404:
                raise not_found_exception()
            if response.status_code == 403:
                raise RiotForbidden()
            if response.status_code >= 500:
                if attempt < self.max_retries:
                    time.sleep(0.25 * (2**attempt))
                    continue
                raise RiotUnavailable()
            if response.status_code >= 400:
                raise RiotAPIError()
            try:
                return response.json()
            except ValueError as exc:
                raise RiotMalformedPayload() from exc
        raise RiotUnavailable()

    @staticmethod
    def _retry_after(response: requests.Response) -> int:
        raw_value = response.headers.get("Retry-After", "1")
        try:
            return max(1, int(raw_value))
        except (TypeError, ValueError):
            return 1
