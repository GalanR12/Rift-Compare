from dataclasses import dataclass
from datetime import datetime

from analytics.metrics import (
    ROLE_LABELS,
    Performance,
    TeamTotals,
    performance_from_model,
)
from matches.models import PlayerMatch
from players.models import Player

RANK_LABELS = ("MVP", "2nd", "3rd", "4th", "TROLL XD")
MIN_ELIGIBLE_DURATION_SECONDS = 300
TEAM_OBJECTIVE_COUNT_TARGET = 5.0

TEAM_IMPACT_WEIGHTS = {
    "TOP": {
        "killParticipation": 0.25,
        "damageShare": 0.25,
        "goldShare": 0.10,
        "visionShare": 0.10,
        "csPerMinute": 0.10,
        "objectiveShare": 0.15,
        "survival": 0.05,
    },
    "JUNGLE": {
        "killParticipation": 0.25,
        "damageShare": 0.20,
        "goldShare": 0.10,
        "visionShare": 0.15,
        "csPerMinute": 0.05,
        "objectiveShare": 0.15,
        "teamObjectivesSecured": 0.05,
        "survival": 0.05,
    },
    "MID": {
        "killParticipation": 0.25,
        "damageShare": 0.25,
        "goldShare": 0.10,
        "visionShare": 0.10,
        "csPerMinute": 0.10,
        "objectiveShare": 0.15,
        "survival": 0.05,
    },
    "ADC": {
        "killParticipation": 0.25,
        "damageShare": 0.30,
        "goldShare": 0.10,
        "visionShare": 0.05,
        "csPerMinute": 0.10,
        "objectiveShare": 0.15,
        "survival": 0.05,
    },
    "SUPPORT": {
        "killParticipation": 0.30,
        "damageShare": 0.05,
        "goldShare": 0.05,
        "visionShare": 0.30,
        "objectiveShare": 0.15,
        "healingShield": 0.05,
        "ccUtility": 0.05,
        "survival": 0.05,
    },
    "UNKNOWN": {
        "killParticipation": 0.20,
        "damageShare": 0.20,
        "goldShare": 0.15,
        "visionShare": 0.15,
        "survival": 0.05,
        "csPerMinute": 0.10,
        "objectiveShare": 0.15,
    },
}

ROLE_TARGETS = {
    "TOP": {
        "damageShare": 0.22,
        "goldShare": 0.22,
        "visionShare": 0.12,
        "csPerMinute": 7.0,
        "objectiveShare": 0.15,
    },
    "JUNGLE": {
        "damageShare": 0.17,
        "goldShare": 0.19,
        "visionShare": 0.22,
        "csPerMinute": 5.0,
        "objectiveShare": 0.30,
    },
    "MID": {
        "damageShare": 0.26,
        "goldShare": 0.21,
        "visionShare": 0.12,
        "csPerMinute": 7.0,
        "objectiveShare": 0.15,
    },
    "ADC": {
        "damageShare": 0.30,
        "goldShare": 0.24,
        "visionShare": 0.08,
        "csPerMinute": 7.5,
        "objectiveShare": 0.15,
    },
    "SUPPORT": {
        "damageShare": 0.08,
        "goldShare": 0.13,
        "visionShare": 0.32,
        "csPerMinute": 0.0,
        "objectiveShare": 0.20,
        "healingShield": 0.65,
        "ccUtility": 0.30,
    },
    "UNKNOWN": {
        "damageShare": 0.20,
        "goldShare": 0.20,
        "visionShare": 0.20,
        "csPerMinute": 5.0,
        "objectiveShare": 0.20,
    },
}

COMPONENT_LABELS = {
    "killParticipation": "Kill participation",
    "damageShare": "Damage share",
    "goldShare": "Gold share",
    "visionShare": "Vision share",
    "survival": "Survival",
    "csPerMinute": "CS efficiency",
    "objectiveShare": "Objective participation",
    "teamObjectivesSecured": "Team objectives secured",
    "healingShield": "Healing + shielding",
    "ccUtility": "Crowd control utility",
}


@dataclass(frozen=True)
class TeamParticipant:
    performance: Performance
    puuid: str
    riot_id: str


def from_model(row: PlayerMatch) -> TeamParticipant:
    return TeamParticipant(
        performance=performance_from_model(row),
        puuid=row.puuid,
        riot_id=f"{row.player.game_name}#{row.player.tag_line}",
    )


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


def _normalized_share(value: int, total: int, target: float) -> float:
    if total <= 0 or target <= 0:
        return 0.0
    return _clamp((value / total) / target * 100)


def _score_participant(
    participant: TeamParticipant,
    totals: TeamTotals,
    team_deaths: int,
    timeline_available: bool,
) -> tuple[float, list[dict], list[dict]]:
    performance = participant.performance
    role = performance.role if performance.role in ROLE_TARGETS else "UNKNOWN"
    targets = ROLE_TARGETS[role]
    weights = TEAM_IMPACT_WEIGHTS[role]
    minutes = max(performance.time_played_seconds / 60, 1.0)

    kill_participation = (
        _clamp(((performance.kills + performance.assists) / performance.team_kills) / 0.65 * 100)
        if performance.team_kills > 0
        else 0.0
    )
    survival = (
        _clamp(100 - performance.deaths / max(team_deaths, 1) * 100) if team_deaths > 0 else 100.0
    )
    healing_shield_available = totals.healing_shield > 0
    cc_available = totals.cc_time_seconds > 0
    objective_available = timeline_available
    team_objectives_available = timeline_available and weights.get("teamObjectivesSecured", 0) > 0
    components = {
        "killParticipation": round(kill_participation, 1),
        "damageShare": round(
            _normalized_share(
                performance.damage_to_champions,
                totals.damage_to_champions,
                targets["damageShare"],
            ),
            1,
        ),
        "goldShare": round(
            _normalized_share(
                performance.gold_earned,
                totals.gold_earned,
                targets["goldShare"],
            ),
            1,
        ),
        "visionShare": round(
            _normalized_share(
                performance.vision_score,
                totals.vision_score,
                targets["visionShare"],
            ),
            1,
        ),
        "survival": round(survival, 1),
        "csPerMinute": round(
            _clamp(
                (performance.total_minions_killed + performance.neutral_minions_killed)
                / minutes
                / targets["csPerMinute"]
                * 100
                if targets["csPerMinute"] > 0
                else 0.0
            ),
            1,
        ),
        "healingShield": round(
            _normalized_share(
                performance.healing_to_teammates + performance.shielding_to_teammates,
                totals.healing_shield,
                targets.get("healingShield", 0.0),
            ),
            1,
        ),
        "objectiveShare": round(
            _normalized_share(
                performance.objective_participation_points,
                totals.objective_participation_points,
                targets["objectiveShare"],
            ),
            1,
        ),
        "teamObjectivesSecured": round(
            _clamp(totals.elite_monster_finishes / TEAM_OBJECTIVE_COUNT_TARGET * 100),
            1,
        ),
        "ccUtility": round(
            _normalized_share(
                performance.cc_time_seconds,
                totals.cc_time_seconds,
                targets.get("ccUtility", 0.0),
            ),
            1,
        ),
    }
    availability = {
        "killParticipation": performance.team_kills > 0,
        "damageShare": totals.damage_to_champions > 0,
        "goldShare": totals.gold_earned > 0,
        "visionShare": totals.vision_score > 0,
        "survival": team_deaths > 0,
        "csPerMinute": targets["csPerMinute"] > 0,
        "healingShield": healing_shield_available,
        "ccUtility": cc_available,
        "objectiveShare": objective_available,
        "teamObjectivesSecured": team_objectives_available,
    }
    active_components = [
        (key, components[key], weights[key])
        for key in COMPONENT_LABELS
        if (weights.get(key, 0) > 0 and availability.get(key, False))
    ]
    active_weight = sum(weight for _, _, weight in active_components)
    contributions = [
        {
            "key": key,
            "label": COMPONENT_LABELS[key],
            "value": value,
            "weight": round(weight / active_weight, 4),
            "contribution": round(value * weight / active_weight, 1),
        }
        for key, value, weight in active_components
    ]
    score = round(
        sum(value * weight for _, value, weight in active_components) / max(active_weight, 1e-9),
        1,
    )
    ordered = sorted(
        contributions,
        key=lambda item: (-item["contribution"], item["label"]),
    )
    return score, ordered[:2], list(reversed(ordered[-2:]))


def _participant_payload(
    participant: TeamParticipant,
    score: float,
    rank: int,
    strengths: list[dict],
    weaknesses: list[dict],
    team_objectives_secured: int,
) -> dict:
    performance = participant.performance
    minutes = max(performance.time_played_seconds / 60, 1.0)
    return {
        "puuid": participant.puuid,
        "riotId": participant.riot_id,
        "championId": performance.champion_id,
        "championName": performance.champion_name,
        "role": performance.role,
        "roleLabel": ROLE_LABELS[performance.role],
        "teamId": performance.team_id,
        "kills": performance.kills,
        "deaths": performance.deaths,
        "assists": performance.assists,
        "kda": round(
            (performance.kills + performance.assists) / max(performance.deaths, 1),
            2,
        ),
        "killParticipation": (
            round(
                (performance.kills + performance.assists) / performance.team_kills * 100,
                1,
            )
            if performance.team_kills > 0
            else None
        ),
        "goldEarned": performance.gold_earned,
        "goldPerMinute": round(performance.gold_earned / minutes, 1),
        "damageToChampions": performance.damage_to_champions,
        "cs": performance.total_minions_killed + performance.neutral_minions_killed,
        "visionScore": performance.vision_score,
        "controlWardsPurchased": performance.control_wards_purchased,
        "healingToTeammates": performance.healing_to_teammates,
        "shieldingToTeammates": performance.shielding_to_teammates,
        "ccTimeSeconds": performance.cc_time_seconds,
        "epicObjectives": performance.epic_objectives_killed,
        "objectiveParticipationPoints": performance.objective_participation_points,
        "turretTakedowns": performance.turret_takedowns,
        "inhibitorTakedowns": performance.inhibitor_takedowns,
        "teamObjectivesSecured": team_objectives_secured,
        "objectivesStolen": performance.objectives_stolen,
        "impactScore": score,
        "teamRank": rank,
        "rankLabel": RANK_LABELS[rank - 1],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "riotGrade": None,
    }


def build_team_game(
    *,
    match_id: str,
    started_at: datetime,
    game_version: str,
    duration_seconds: int,
    participants: list[TeamParticipant],
    win: bool,
    timeline_available: bool = True,
) -> dict:
    totals = TeamTotals(
        damage_to_champions=sum(item.performance.damage_to_champions for item in participants),
        gold_earned=sum(item.performance.gold_earned for item in participants),
        vision_score=sum(item.performance.vision_score for item in participants),
        deaths=sum(item.performance.deaths for item in participants),
        healing_shield=sum(
            item.performance.healing_to_teammates + item.performance.shielding_to_teammates
            for item in participants
        ),
        cc_time_seconds=sum(item.performance.cc_time_seconds for item in participants),
        objective_participation_points=sum(
            item.performance.objective_participation_points for item in participants
        ),
        elite_monster_finishes=sum(
            item.performance.elite_monster_finishes for item in participants
        ),
    )
    scored = []
    for participant in participants:
        score, strengths, weaknesses = _score_participant(
            participant,
            totals,
            totals.deaths,
            timeline_available,
        )
        scored.append((score, participant, strengths, weaknesses))
    scored.sort(
        key=lambda item: (
            -item[0],
            item[1].performance.deaths,
            item[1].riot_id.casefold(),
        )
    )
    players = [
        _participant_payload(
            participant,
            score,
            index,
            strengths,
            weaknesses,
            totals.elite_monster_finishes,
        )
        for index, (score, participant, strengths, weaknesses) in enumerate(
            scored,
            start=1,
        )
    ]
    return {
        "matchId": match_id,
        "startedAt": started_at.isoformat(),
        "gameVersion": game_version,
        "durationSeconds": duration_seconds,
        "win": win,
        "timelineAvailable": timeline_available,
        "players": players,
    }


def build_teammate_summary(games: list[dict], selected_puuid: str) -> list[dict]:
    summary: dict[str, dict] = {}
    for game in games:
        for player in game["players"]:
            if player["puuid"] == selected_puuid:
                continue
            item = summary.setdefault(
                player["puuid"],
                {
                    "puuid": player["puuid"],
                    "riotId": player["riotId"],
                    "gamesTogether": 0,
                    "wins": 0,
                    "rankTotal": 0,
                    "impactTotal": 0.0,
                    "mvpCount": 0,
                    "trollCount": 0,
                },
            )
            item["gamesTogether"] += 1
            item["wins"] += int(game["win"])
            item["rankTotal"] += player["teamRank"]
            item["impactTotal"] += player["impactScore"]
            item["mvpCount"] += int(player["rankLabel"] == "MVP")
            item["trollCount"] += int(player["rankLabel"] == "TROLL XD")
    result = []
    for item in summary.values():
        games_together = item["gamesTogether"]
        result.append(
            {
                "puuid": item["puuid"],
                "riotId": item["riotId"],
                "gamesTogether": games_together,
                "wins": item["wins"],
                "winRate": round(item["wins"] / games_together * 100, 1),
                "averageTeamRank": round(item["rankTotal"] / games_together, 1),
                "averageImpactScore": round(item["impactTotal"] / games_together, 1),
                "mvpCount": item["mvpCount"],
                "trollCount": item["trollCount"],
            }
        )
    result.sort(
        key=lambda item: (
            item["averageTeamRank"],
            -item["gamesTogether"],
            item["riotId"].casefold(),
        )
    )
    return result


def build_team_impact_payload(
    *,
    player: Player,
    platform: str,
    queue_id: int,
    requested_match_count: int,
    games: list[dict],
    generated_at: datetime,
) -> dict:
    return {
        "generatedAt": generated_at.isoformat(),
        "request": {
            "queueId": queue_id,
            "queueName": "Ranked Solo/Duo" if queue_id == 420 else "Ranked Flex",
            "matchCountRequested": requested_match_count,
        },
        "player": {
            "puuid": player.puuid,
            "riotId": f"{player.game_name}#{player.tag_line}",
            "platform": platform,
        },
        "games": games,
        "teammateSummary": build_teammate_summary(games, player.puuid),
        "methodology": {
            "ranking": "MVP, 2nd, 3rd, 4th, TROLL XD",
            "impactScore": (
                "A 0-100 per-match score using role-weighted kill participation, "
                "damage, gold, vision, survival, CS, ally healing/shielding, "
                "crowd-control utility, Match Timeline objective participation, "
                "and elite objectives secured by the team for the "
                "Jungle objective-control component. "
                "Missing metrics are removed and remaining weights are "
                "renormalized."
            ),
            "riotGrade": (
                "Riot Match-V5 does not expose post-game letter grades such as "
                "S+ or A-; the field is therefore unavailable."
            ),
            "minimumDurationSeconds": MIN_ELIGIBLE_DURATION_SECONDS,
        },
    }
