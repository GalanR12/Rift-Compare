from datetime import UTC, datetime

import pytest
from rest_framework.test import APIClient

from analytics.metrics import Performance
from analytics.serializers import PlayerRequest
from analytics.services import build_team_impact
from analytics.team_impact import (
    TEAM_IMPACT_WEIGHTS,
    TeamParticipant,
    build_team_game,
    build_teammate_summary,
)
from analytics.team_impact import from_model as team_participant_from_model
from conftest import make_match_payload
from integrations.riot.cache import cache_match_payload
from integrations.riot.exceptions import (
    RiotForbidden,
    RiotMalformedPayload,
    RiotTimelineNotFound,
)
from integrations.riot.timeline import parse_timeline
from matches.models import Match, PlayerMatch


class SinglePlayerClient:
    def __init__(self, payload, *, timeline=None, timeline_error=None, error=None):
        self.payload = payload
        self.timeline = timeline or make_timeline_payload(payload)
        self.timeline_error = timeline_error
        self.error = error
        self.timeline_calls = 0

    def resolve_account(self, *, game_name, tag_line, platform):
        if self.error:
            raise self.error
        return {
            "puuid": "puuid-alice",
            "gameName": game_name,
            "tagLine": tag_line,
        }

    def get_match_ids(self, *, puuid, platform, queue_id, count):
        return ["TEAM_IMPACT"]

    def get_match(self, *, match_id, platform):
        return self.payload

    def get_match_timeline(self, *, match_id, platform):
        self.timeline_calls += 1
        if self.timeline_error:
            raise self.timeline_error
        return self.timeline


def make_team_payload():
    payload = make_match_payload(
        match_id="TEAM_IMPACT",
        first_puuid="puuid-alice",
        first_name="Alice",
    )
    positions = ("MIDDLE", "TOP", "JUNGLE", "BOTTOM", "UTILITY")
    for participant, position in zip(
        payload["info"]["participants"][:5],
        positions,
        strict=True,
    ):
        participant["teamPosition"] = position
        participant["individualPosition"] = position

    support = payload["info"]["participants"][4]
    support.update(
        {
            "visionScore": 85,
            "assists": 20,
            "deaths": 2,
            "totalHealsOnTeammates": 0,
            "totalDamageShieldedOnTeammates": 6000,
            "totalTimeCCDealt": 600,
        }
    )
    carry = payload["info"]["participants"][3]
    carry.update(
        {
            "kills": 18,
            "damageToChampions": 48000,
            "totalMinionsKilled": 280,
        }
    )
    return payload


def make_timeline_payload(match_payload=None):
    participant_uuids = (
        [participant["puuid"] for participant in match_payload["info"]["participants"]]
        if match_payload
        else [f"puuid-{index}" for index in range(1, 11)]
    )
    return {
        "metadata": {
            "matchId": "TEAM_IMPACT",
            "participants": participant_uuids,
        },
        "info": {
            "frames": [
                {
                    "events": [
                        {
                            "type": "ELITE_MONSTER_KILL",
                            "monsterType": "BARON_NASHOR",
                            "killerId": 3,
                            "assistingParticipantIds": [1, 2, 4, 5],
                        },
                        {
                            "type": "ELITE_MONSTER_KILL",
                            "monsterType": "HORDE",
                            "killerTeamId": 100,
                            "killerId": 3,
                            "assistingParticipantIds": [1, 5],
                        },
                        {
                            "type": "ELITE_MONSTER_KILL",
                            "monsterType": "DRAGON",
                            "monsterSubType": "INFERNAL_DRAGON",
                            "killerId": 3,
                            "assistingParticipantIds": [1, 4, 5],
                        },
                        {
                            "type": "ELITE_MONSTER_KILL",
                            "monsterType": "DRAGON",
                            "monsterSubType": "ELDER_DRAGON",
                            "killerId": 3,
                            "assistingParticipantIds": [1, 2, 4, 5],
                        },
                        {
                            "type": "ELITE_MONSTER_KILL",
                            "monsterType": "RIFTHERALD",
                            "killerId": 3,
                            "assistingParticipantIds": [1, 2],
                        },
                        {
                            "type": "ELITE_MONSTER_KILL",
                            "monsterType": "ATAKHAN",
                            "killerId": 3,
                            "assistingParticipantIds": [1, 2, 4, 5],
                        },
                        {
                            "type": "BUILDING_KILL",
                            "buildingType": "TOWER_BUILDING",
                            "killerId": 4,
                            "assistingParticipantIds": [1, 2],
                        },
                        {
                            "type": "BUILDING_KILL",
                            "buildingType": "INHIBITOR_BUILDING",
                            "killerId": 4,
                            "assistingParticipantIds": [1, 2, 5],
                        },
                    ]
                }
            ]
        },
    }


def test_team_impact_weights_sum_to_one():
    for role, weights in TEAM_IMPACT_WEIGHTS.items():
        assert round(sum(weights.values()), 8) == 1, role


def test_final_team_impact_weights_match_approved_balance():
    assert TEAM_IMPACT_WEIGHTS["TOP"]["goldShare"] == 0.10
    assert TEAM_IMPACT_WEIGHTS["JUNGLE"]["teamObjectivesSecured"] == 0.05
    assert TEAM_IMPACT_WEIGHTS["SUPPORT"]["killParticipation"] == 0.30
    assert TEAM_IMPACT_WEIGHTS["SUPPORT"]["healingShield"] == 0.05
    assert TEAM_IMPACT_WEIGHTS["SUPPORT"]["ccUtility"] == 0.05


def test_timeline_credits_killer_and_assists_without_last_hit_bias():
    payload = make_match_payload(match_id="OBJECTIVES")
    parsed = parse_timeline(make_timeline_payload(payload))
    baron_puuids = (
        payload["info"]["participants"][0]["puuid"],
        payload["info"]["participants"][1]["puuid"],
        payload["info"]["participants"][2]["puuid"],
        payload["info"]["participants"][3]["puuid"],
        payload["info"]["participants"][4]["puuid"],
    )

    assert all(parsed.objective_points_by_puuid[puuid] > 0 for puuid in baron_puuids)
    jungle_puuid = payload["info"]["participants"][2]["puuid"]
    assert parsed.elite_finishes_by_puuid[jungle_puuid] == 6


def test_team_impact_service_caches_and_ranks_all_teammates(db):
    result = build_team_impact(
        requested=PlayerRequest(
            game_name="Alice",
            tag_line="EUW",
            platform="euw1",
        ),
        queue_id=420,
        match_count=10,
        riot_client=SinglePlayerClient(make_team_payload()),
    )

    assert Match.objects.count() == 1
    assert len(result["games"]) == 1
    players = result["games"][0]["players"]
    assert len(players) == 5
    assert [player["rankLabel"] for player in players] == [
        "MVP",
        "2nd",
        "3rd",
        "4th",
        "TROLL XD",
    ]
    assert all(0 <= player["impactScore"] <= 100 for player in players)
    assert all(player["riotGrade"] is None for player in players)
    jungle = next(player for player in players if player["role"] == "JUNGLE")
    assert jungle["teamObjectivesSecured"] == 6
    assert "eliteMonsterFinishes" not in jungle
    assert (
        result["games"][0]["players"][0]["impactScore"]
        >= (result["games"][0]["players"][-1]["impactScore"])
    )


def test_team_impact_service_propagates_non_404_riot_errors(db):
    with pytest.raises(RiotForbidden):
        build_team_impact(
            requested=PlayerRequest(
                game_name="Alice",
                tag_line="EUW",
                platform="euw1",
            ),
            queue_id=420,
            match_count=10,
            riot_client=SinglePlayerClient({}, error=RiotForbidden()),
        )


def test_team_impact_reuses_cached_timeline(db):
    client = SinglePlayerClient(make_team_payload())
    request = PlayerRequest(
        game_name="Alice",
        tag_line="EUW",
        platform="euw1",
    )

    build_team_impact(
        requested=request,
        queue_id=420,
        match_count=10,
        riot_client=client,
    )
    build_team_impact(
        requested=request,
        queue_id=420,
        match_count=10,
        riot_client=client,
    )

    assert client.timeline_calls == 1


def test_team_impact_falls_back_when_timeline_is_malformed(db):
    result = build_team_impact(
        requested=PlayerRequest(
            game_name="Alice",
            tag_line="EUW",
            platform="euw1",
        ),
        queue_id=420,
        match_count=10,
        riot_client=SinglePlayerClient(
            make_team_payload(),
            timeline_error=RiotMalformedPayload(),
        ),
    )

    assert result["games"][0]["timelineAvailable"] is False


def test_team_impact_falls_back_when_timeline_is_not_found(db):
    result = build_team_impact(
        requested=PlayerRequest(
            game_name="Alice",
            tag_line="EUW",
            platform="euw1",
        ),
        queue_id=420,
        match_count=10,
        riot_client=SinglePlayerClient(
            make_team_payload(),
            timeline_error=RiotTimelineNotFound(),
        ),
    )

    assert result["games"][0]["timelineAvailable"] is False


@pytest.mark.django_db
def test_zero_objectives_remain_active_when_timeline_is_available(db):
    payload = make_team_payload()
    cache_match_payload(payload)
    rows = (
        PlayerMatch.objects.filter(match_id="TEAM_IMPACT", team_id=100)
        .select_related("player", "match")
        .order_by("team_position")
    )
    participants = [team_participant_from_model(row) for row in rows]
    common = {
        "match_id": "TEAM_IMPACT",
        "started_at": datetime.now(UTC),
        "game_version": "15.23.1.1",
        "duration_seconds": 1800,
        "participants": participants,
        "win": False,
    }

    with_timeline = build_team_game(**common, timeline_available=True)
    without_timeline = build_team_game(**common, timeline_available=False)
    jungle_with = next(player for player in with_timeline["players"] if player["role"] == "JUNGLE")
    jungle_without = next(
        player for player in without_timeline["players"] if player["role"] == "JUNGLE"
    )

    assert jungle_with["teamObjectivesSecured"] == 0
    assert jungle_with["impactScore"] < jungle_without["impactScore"]


def test_support_can_rank_above_carry_with_utility_and_vision():
    payload = make_team_payload()
    participants = []
    for participant in payload["info"]["participants"][:5]:
        role = (
            "SUPPORT"
            if participant["teamPosition"] == "UTILITY"
            else "ADC"
            if participant["teamPosition"] == "BOTTOM"
            else "MID"
            if participant["teamPosition"] == "MIDDLE"
            else participant["teamPosition"]
        )
        participants.append(
            TeamParticipant(
                performance=Performance(
                    match_id="TEAM_IMPACT",
                    started_at=datetime.now(UTC),
                    game_version="15.23.1.1",
                    duration_seconds=1800,
                    puuid=participant["puuid"],
                    champion_id=participant["championId"],
                    champion_name=participant["championName"],
                    team_id=participant["teamId"],
                    team_position=participant["teamPosition"],
                    individual_position=participant["individualPosition"],
                    role=role,
                    role_source="teamPosition",
                    win=participant["win"],
                    kills=participant["kills"],
                    deaths=participant["deaths"],
                    assists=participant["assists"],
                    team_kills=28,
                    gold_earned=participant["goldEarned"],
                    damage_to_champions=participant["totalDamageDealtToChampions"],
                    total_minions_killed=participant["totalMinionsKilled"],
                    neutral_minions_killed=participant["neutralMinionsKilled"],
                    vision_score=participant["visionScore"],
                    wards_placed=participant["wardsPlaced"],
                    wards_killed=participant["wardsKilled"],
                    control_wards_purchased=participant["visionWardsBoughtInGame"],
                    healing=participant["totalHeal"],
                    healing_to_teammates=participant["totalHealsOnTeammates"],
                    shielding_to_teammates=participant["totalDamageShieldedOnTeammates"],
                    cc_time_seconds=participant["totalTimeCCDealt"],
                    epic_objectives_killed=(participant["baronKills"] + participant["dragonKills"]),
                    time_played_seconds=participant["timePlayed"],
                ),
                puuid=participant["puuid"],
                riot_id=f"{participant['riotIdGameName']}#TEST",
            )
        )

    game = build_team_game(
        match_id="TEAM_IMPACT",
        started_at=datetime.now(UTC),
        game_version="15.23.1.1",
        duration_seconds=1800,
        participants=participants,
        win=True,
    )

    support = next(player for player in game["players"] if player["role"] == "SUPPORT")
    assert support["teamRank"] <= 3
    assert support["impactScore"] > 0
    summary = build_teammate_summary([game], "puuid-alice")
    assert len(summary) == 4
    assert all(item["gamesTogether"] == 1 for item in summary)


@pytest.mark.django_db
def test_team_impact_api_requires_riot_configuration(settings):
    settings.RIOT_API_KEY = ""
    response = APIClient().post(
        "/api/team-impact/",
        {
            "player": {
                "gameName": "Alice",
                "tagLine": "EUW",
                "platform": "euw1",
            },
            "queueId": 420,
            "matchCount": 10,
        },
        format="json",
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "riot_not_configured"


@pytest.mark.django_db
def test_team_impact_api_rejects_invalid_queue():
    response = APIClient().post(
        "/api/team-impact/",
        {
            "player": {
                "gameName": "Alice",
                "tagLine": "EUW",
                "platform": "euw1",
            },
            "queueId": 430,
            "matchCount": 10,
        },
        format="json",
    )

    assert response.status_code == 400
    assert "Ranked Flex" in response.json()["error"]["message"]
