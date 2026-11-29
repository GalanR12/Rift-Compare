from typing import Any

import pytest


def make_match_payload(
    *,
    match_id: str,
    started_at_ms: int = 1_735_689_600_000,
    queue_id: int = 420,
    first_puuid: str = "puuid-one",
    first_name: str = "ExampleOne",
    second_puuid: str = "puuid-two",
    second_name: str = "ExampleTwo",
    same_team: bool = False,
    first_team_position: str = "BOTTOM",
    first_individual_position: str = "BOTTOM",
) -> dict[str, Any]:
    participants: list[dict[str, Any]] = []
    for index in range(10):
        team_id = 100 if index < 5 else 200
        participant = {
            "puuid": f"filler-{index}-{match_id}",
            "participantId": index + 1,
            "riotIdGameName": f"Filler{index}",
            "riotIdTagline": "TEST",
            "championId": 100 + index,
            "championName": f"Champion{index}",
            "teamId": team_id,
            "teamPosition": "MIDDLE" if index != 4 else "UTILITY",
            "individualPosition": "MIDDLE" if index != 4 else "UTILITY",
            "timePlayed": 1800,
            "win": team_id == 100,
            "kills": 4,
            "deaths": 2,
            "assists": 3,
            "goldEarned": 12000,
            "totalDamageDealtToChampions": 19000,
            "totalMinionsKilled": 170,
            "neutralMinionsKilled": 10,
            "visionScore": 22,
            "wardsPlaced": 10,
            "wardsKilled": 2,
            "visionWardsBoughtInGame": 3,
            "totalHeal": 2000,
            "totalHealsOnTeammates": 500,
            "totalDamageShieldedOnTeammates": 600,
            "totalTimeCCDealt": 25,
            "turretTakedowns": 2,
            "inhibitorTakedowns": 0,
            "objectivesStolen": 0,
            "baronKills": 0,
            "dragonKills": 1,
        }
        participants.append(participant)

    participants[0].update(
        {
            "puuid": first_puuid,
            "riotIdGameName": first_name,
            "riotIdTagline": "TEST",
            "championId": 145,
            "championName": "Kai'Sa",
            "teamId": 100,
            "teamPosition": first_team_position,
            "individualPosition": first_individual_position,
            "win": True,
            "kills": 12,
            "deaths": 3,
            "assists": 8,
            "goldEarned": 16000,
            "totalDamageDealtToChampions": 32000,
            "totalMinionsKilled": 230,
            "visionScore": 19,
        }
    )
    participants[5].update(
        {
            "puuid": second_puuid,
            "riotIdGameName": second_name,
            "riotIdTagline": "TEST",
            "championId": 22,
            "championName": "Ashe",
            "teamId": 100 if same_team else 200,
            "teamPosition": "BOTTOM",
            "individualPosition": "BOTTOM",
            "win": same_team,
            "kills": 7,
            "deaths": 5,
            "assists": 6,
            "goldEarned": 13500,
            "totalDamageDealtToChampions": 26000,
            "totalMinionsKilled": 205,
            "visionScore": 26,
        }
    )
    return {
        "metadata": {"matchId": match_id, "participants": []},
        "info": {
            "platformId": "EUW1",
            "queueId": queue_id,
            "gameVersion": "15.22.1.1",
            "gameStartTimestamp": started_at_ms,
            "gameDuration": 1810,
            "participants": participants,
        },
    }


@pytest.fixture
def match_payload() -> dict[str, Any]:
    return make_match_payload(match_id="EUW1_123456789")
