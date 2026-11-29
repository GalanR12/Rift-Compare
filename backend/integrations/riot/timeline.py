from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from integrations.riot.exceptions import RiotMalformedPayload

ELITE_OBJECTIVE_VALUES = {
    "BARON_NASHOR": 3.0,
    "RIFTHERALD": 1.5,
    "HORDE": 0.6,
    "ATAKHAN": 2.0,
    "DRAGON": 1.0,
}
ELDER_DRAGON_VALUE = 2.5
DRAGON_SOUL_VALUE = 1.5
VOID_GRUB_TEAM_CAP = 1.8


@dataclass(frozen=True)
class ParsedTimeline:
    objective_points_by_puuid: dict[str, float]
    elite_finishes_by_puuid: dict[str, int]


def _participant_ids(value: Any) -> list[int]:
    if isinstance(value, int) and value > 0:
        return [value]
    if not isinstance(value, list):
        return []
    return [
        item for item in value if isinstance(item, int) and not isinstance(item, bool) and item > 0
    ]


def _elite_objective_value(
    monster_type: str,
    monster_subtype: str,
) -> float:
    if monster_subtype == "ELDER_DRAGON":
        return ELDER_DRAGON_VALUE
    if monster_subtype in {"DRAGON_SOUL", "ELDER_DRAGON_SOUL"}:
        return DRAGON_SOUL_VALUE
    return ELITE_OBJECTIVE_VALUES.get(monster_type, 0.0)


def parse_timeline(payload: dict[str, Any]) -> ParsedTimeline:
    metadata = payload.get("metadata")
    info = payload.get("info")
    if not isinstance(metadata, dict) or not isinstance(info, dict):
        raise RiotMalformedPayload()

    participant_puuids = metadata.get("participants")
    if (
        not isinstance(participant_puuids, list)
        or len(participant_puuids) != 10
        or not all(isinstance(value, str) and value for value in participant_puuids)
    ):
        raise RiotMalformedPayload()

    frames = info.get("frames")
    if not isinstance(frames, list):
        raise RiotMalformedPayload()

    objective_points: dict[str, float] = defaultdict(float)
    elite_finishes: dict[str, int] = defaultdict(int)
    grub_points_by_team: dict[int, float] = defaultdict(float)

    for frame in frames:
        if not isinstance(frame, dict):
            raise RiotMalformedPayload()
        events = frame.get("events", [])
        if not isinstance(events, list):
            raise RiotMalformedPayload()
        for event in events:
            if not isinstance(event, dict):
                continue
            event_type = str(event.get("type") or "").upper()
            killer_ids = _participant_ids(event.get("killerId"))
            assisting_ids = _participant_ids(event.get("assistingParticipantIds"))
            credited_ids = sorted(set(killer_ids + assisting_ids))
            if not credited_ids or any(index > 10 for index in credited_ids):
                continue

            points = 0.0
            if event_type == "ELITE_MONSTER_KILL":
                monster_type = str(event.get("monsterType") or "").upper()
                monster_subtype = str(event.get("monsterSubType") or "").upper()
                points = _elite_objective_value(monster_type, monster_subtype)
                if monster_type == "HORDE":
                    team_id = event.get("killerTeamId")
                    if not isinstance(team_id, int):
                        team_id = 0
                    remaining = max(
                        0.0,
                        VOID_GRUB_TEAM_CAP - grub_points_by_team[team_id],
                    )
                    points = min(points, remaining)
                    grub_points_by_team[team_id] += points
                for killer_id in killer_ids:
                    puuid = participant_puuids[killer_id - 1]
                    elite_finishes[puuid] += 1
            elif event_type == "BUILDING_KILL":
                building_type = str(event.get("buildingType") or "").upper()
                if building_type == "INHIBITOR_BUILDING":
                    points = 1.0
                elif building_type == "TOWER_BUILDING":
                    points = 0.5
            if points <= 0:
                continue
            for participant_id in credited_ids:
                objective_points[participant_puuids[participant_id - 1]] += points

    return ParsedTimeline(
        objective_points_by_puuid={
            puuid: round(points, 3) for puuid, points in objective_points.items()
        },
        elite_finishes_by_puuid=dict(elite_finishes),
    )
