from unittest.mock import patch

import pytest
import requests

from integrations.riot import client as client_module
from integrations.riot.client import RiotClient
from integrations.riot.exceptions import (
    RiotAccountNotFound,
    RiotForbidden,
    RiotRateLimited,
    RiotTimelineNotFound,
    RiotUnavailable,
)


class FakeResponse:
    def __init__(self, status_code, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload
        self.headers = headers or {}

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.headers = {}
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_account_resolution_uses_continental_routing():
    session = FakeSession(
        [
            FakeResponse(
                200,
                {"puuid": "abc", "gameName": "Name", "tagLine": "TAG"},
            )
        ]
    )
    client = RiotClient(api_key="secret", session=session, timeout=3)

    result = client.resolve_account(game_name="Name", tag_line="TAG", platform="euw1")

    assert result["puuid"] == "abc"
    assert session.calls[0][0].startswith("https://europe.api.riotgames.com/")
    assert session.calls[0][1]["timeout"] == 3
    assert session.headers["X-Riot-Token"] == "secret"


def test_match_ids_deduplicate_and_apply_queue_and_count():
    session = FakeSession([FakeResponse(200, ["A", "B", "A"])])
    client = RiotClient(api_key="secret", session=session)

    result = client.get_match_ids(puuid="abc", platform="na1", queue_id=420, count=20)

    assert result == ["A", "B"]
    assert session.calls[0][1]["params"] == {
        "queue": 420,
        "type": "ranked",
        "start": 0,
        "count": 20,
    }


def test_timeline_uses_continental_routing():
    session = FakeSession([FakeResponse(200, {"metadata": {}, "info": {}})])
    client = RiotClient(api_key="secret", session=session)

    result = client.get_match_timeline(match_id="EUW1_123", platform="euw1")

    assert result == {"metadata": {}, "info": {}}
    assert session.calls[0][0].endswith("/lol/match/v5/matches/EUW1_123/timeline")


def test_timeline_404_is_not_reported_as_missing_account():
    session = FakeSession([FakeResponse(404)])
    client = RiotClient(api_key="secret", session=session)

    with pytest.raises(RiotTimelineNotFound):
        client.get_match_timeline(match_id="EUW1_123", platform="euw1")


def test_rate_limit_is_not_retried_immediately():
    session = FakeSession([FakeResponse(429, headers={"Retry-After": "17"})])
    client = RiotClient(api_key="secret", session=session, max_retries=2)

    with pytest.raises(RiotRateLimited) as exc_info:
        client.get_match(match_id="A", platform="kr")

    assert len(session.calls) == 1
    assert exc_info.value.retry_after == 17
    assert exc_info.value.http_status == 429


@pytest.mark.parametrize(
    ("response", "error_type"),
    [
        (FakeResponse(403), RiotForbidden),
        (FakeResponse(404), RiotAccountNotFound),
    ],
)
def test_non_retryable_http_errors(response, error_type):
    session = FakeSession([response])
    client = RiotClient(api_key="secret", session=session)

    with pytest.raises(error_type):
        client.get_match(match_id="A", platform="euw1")

    assert len(session.calls) == 1


def test_timeout_is_retried_with_a_bound():
    session = FakeSession([requests.Timeout(), requests.Timeout(), requests.Timeout()])
    client = RiotClient(api_key="secret", session=session, max_retries=2)

    with (
        patch.object(client_module.time, "sleep"),
        pytest.raises(RiotUnavailable),
    ):
        client.get_match(match_id="A", platform="euw1")

    assert len(session.calls) == 3
