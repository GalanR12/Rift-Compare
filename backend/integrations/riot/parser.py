from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from integrations.riot.exceptions import RiotMalformedPayload

VALID_TEAM_POSITIONS = {"TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"}
PUBLIC_ROLE_NAMES = {
    "TOP": "TOP",
    "JUNGLE": "JUNGLE",
    "MIDDLE": "MID",
    "BOTTOM": "ADC",
    "UTILITY": "SUPPORT",
}


@dataclass(frozen=True)
class ParsedParticipant:
    puuid: str
    participant_id: int
    riot_game_name: str
    riot_tag_line: str
    champion_id: int
    champion_name: str
    team_id: int
    team_position: str
    individual_position: str
    role: str
    role_source: str
    win: bool
    kills: int
    deaths: int
    assists: int
    team_kills: int
    gold_earned: int
    damage_to_champions: int
    total_minions_killed: int
    neutral_minions_killed: int
    vision_score: int
    wards_placed: int
    wards_killed: int
    control_wards_purchased: int
    healing: int
    healing_to_teammates: int
    shielding_to_teammates: int
    cc_time_seconds: int
    turret_takedowns: int
    inhibitor_takedowns: int
    epic_objectives_killed: int
    objectives_stolen: int
    time_played_seconds: int


@dataclass(frozen=True)
class ParsedMatch:
    match_id: str
    platform: str
    queue_id: int
    game_version: str
    started_at: datetime
    duration_seconds: int
    participants: tuple[ParsedParticipant, ...]


def normalize_role(
    team_position: str | None,
    individual_position: str | None,
) -> tuple[str, str]:
    team_value = (team_position or "").strip().upper()
    individual_value = (individual_position or "").strip().upper()
    if team_value in VALID_TEAM_POSITIONS:
        return PUBLIC_ROLE_NAMES[team_value], "teamPosition"
    if individual_value in VALID_TEAM_POSITIONS:
        return PUBLIC_ROLE_NAMES[individual_value], "individualPosition"
    return "UNKNOWN", "unavailable"


def _required_dict(container: dict[str, Any], key: str) -> dict[str, Any]:
    value = container.get(key)
    if not isinstance(value, dict):
        raise RiotMalformedPayload()
    return value


def _required_string(container: dict[str, Any], key: str) -> str:
    value = container.get(key)
    if not isinstance(value, str) or not value:
        raise RiotMalformedPayload()
    return value


def _integer(container: dict[str, Any], key: str, default: int = 0) -> int:
    value = container.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise RiotMalformedPayload()
    return value


def parse_match(payload: dict[str, Any]) -> ParsedMatch:
    metadata = _required_dict(payload, "metadata")
    info = _required_dict(payload, "info")
    match_id = _required_string(metadata, "matchId")
    raw_participants = info.get("participants")
    if not isinstance(raw_participants, list) or not raw_participants:
        raise RiotMalformedPayload()

    team_kills = {100: 0, 200: 0}
    for participant in raw_participants:
        if not isinstance(participant, dict):
            raise RiotMalformedPayload()
        team_id = _integer(participant, "teamId")
        if team_id not in team_kills:
            raise RiotMalformedPayload()
        team_kills[team_id] += _integer(participant, "kills")

    parsed_participants: list[ParsedParticipant] = []
    for participant in raw_participants:
        team_id = _integer(participant, "teamId")
        team_position_raw = participant.get("teamPosition")
        individual_position_raw = participant.get("individualPosition")
        role, role_source = normalize_role(
            team_position_raw if isinstance(team_position_raw, str) else None,
            individual_position_raw if isinstance(individual_position_raw, str) else None,
        )
        time_played_seconds = _integer(participant, "timePlayed")
        win_value = participant.get("win")
        if not isinstance(win_value, bool):
            raise RiotMalformedPayload()

        parsed_participants.append(
            ParsedParticipant(
                puuid=_required_string(participant, "puuid"),
                participant_id=_integer(participant, "participantId"),
                riot_game_name=str(participant.get("riotIdGameName") or ""),
                riot_tag_line=str(participant.get("riotIdTagline") or ""),
                champion_id=_integer(participant, "championId"),
                champion_name=_required_string(participant, "championName"),
                team_id=team_id,
                team_position=str(team_position_raw or ""),
                individual_position=str(individual_position_raw or ""),
                role=role,
                role_source=role_source,
                win=win_value,
                kills=_integer(participant, "kills"),
                deaths=_integer(participant, "deaths"),
                assists=_integer(participant, "assists"),
                team_kills=team_kills[team_id],
                gold_earned=_integer(participant, "goldEarned", default=-1),
                damage_to_champions=_integer(participant, "totalDamageDealtToChampions"),
                total_minions_killed=_integer(participant, "totalMinionsKilled"),
                neutral_minions_killed=_integer(participant, "neutralMinionsKilled"),
                vision_score=_integer(participant, "visionScore"),
                wards_placed=_integer(participant, "wardsPlaced"),
                wards_killed=_integer(participant, "wardsKilled"),
                control_wards_purchased=_integer(participant, "visionWardsBoughtInGame"),
                healing=_integer(participant, "totalHeal"),
                healing_to_teammates=_integer(participant, "totalHealsOnTeammates"),
                shielding_to_teammates=_integer(
                    participant,
                    "totalDamageShieldedOnTeammates",
                    default=0,
                ),
                cc_time_seconds=_integer(
                    participant,
                    "totalTimeCCDealt",
                    default=0,
                ),
                turret_takedowns=_integer(participant, "turretTakedowns", default=0),
                inhibitor_takedowns=_integer(
                    participant,
                    "inhibitorTakedowns",
                    default=0,
                ),
                epic_objectives_killed=(
                    _integer(participant, "baronKills") + _integer(participant, "dragonKills")
                ),
                objectives_stolen=_integer(
                    participant,
                    "objectivesStolen",
                    default=0,
                ),
                time_played_seconds=time_played_seconds,
            )
        )

    started_at_ms = _integer(info, "gameStartTimestamp")
    duration_seconds = _integer(info, "gameDuration")
    if started_at_ms == 0 or duration_seconds == 0:
        raise RiotMalformedPayload()
    return ParsedMatch(
        match_id=match_id,
        platform=_required_string(info, "platformId").lower(),
        queue_id=_integer(info, "queueId"),
        game_version=_required_string(info, "gameVersion"),
        started_at=datetime.fromtimestamp(started_at_ms / 1000, tz=UTC),
        duration_seconds=duration_seconds,
        participants=tuple(parsed_participants),
    )
