import pytest
from rest_framework.test import APIClient


def valid_request(first_platform="euw1", second_platform="euw1"):
    return {
        "players": [
            {"gameName": "ExampleOne", "tagLine": "EUW", "platform": first_platform},
            {"gameName": "ExampleTwo", "tagLine": "EUW", "platform": second_platform},
        ],
        "queueId": 420,
        "matchCount": 20,
    }


@pytest.mark.django_db
def test_comparison_api_fails_safely_when_riot_is_not_configured(settings):
    settings.RIOT_API_KEY = ""
    response = APIClient().post("/api/comparisons/", valid_request(), format="json")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "riot_not_configured"
    assert "RIOT_API_KEY" not in response.content.decode()


@pytest.mark.django_db
def test_comparison_api_requires_two_players():
    payload = valid_request()
    payload["players"] = payload["players"][:1]

    response = APIClient().post("/api/comparisons/", payload, format="json")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid"


@pytest.mark.django_db
def test_comparison_api_rejects_unsupported_queue():
    payload = valid_request()
    payload["queueId"] = 430

    response = APIClient().post("/api/comparisons/", payload, format="json")

    assert response.status_code == 400
    assert "Ranked Flex" in response.json()["error"]["message"]


@pytest.mark.django_db
def test_comparison_api_accepts_ranked_flex(settings):
    settings.RIOT_API_KEY = ""
    payload = valid_request()
    payload["queueId"] = 440

    response = APIClient().post("/api/comparisons/", payload, format="json")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "riot_not_configured"


@pytest.mark.django_db
def test_comparison_api_rejects_duplicate_identity_on_same_platform():
    payload = valid_request()
    payload["players"][1] = {**payload["players"][0]}

    response = APIClient().post("/api/comparisons/", payload, format="json")

    assert response.status_code == 400
    assert "two different" in response.json()["error"]["message"]


@pytest.mark.django_db
def test_comparison_api_allows_same_name_on_different_platforms(settings):
    settings.RIOT_API_KEY = ""
    payload = valid_request(second_platform="na1")
    payload["players"][1] = {**payload["players"][0], "platform": "na1"}

    response = APIClient().post("/api/comparisons/", payload, format="json")

    # Validation passes; the unconfigured integration is the next safe failure.
    assert response.status_code == 503
