from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from analytics.queues import queue_name
from matches.models import PlayerMatch
from players.models import Player

ROLE_ORDER = ("TOP", "JUNGLE", "MID", "ADC", "SUPPORT", "UNKNOWN")
ROLE_LABELS = {
    "TOP": "Top",
    "JUNGLE": "Jungle",
    "MID": "Mid",
    "ADC": "ADC",
    "SUPPORT": "Support",
    "UNKNOWN": "Unclassified",
}
ROLE_PRIMARY_METRICS = {
    "TOP": ("csPerMinute", "goldPerMinute", "damagePerMinute", "deaths", "kda"),
    "JUNGLE": (
        "killParticipation",
        "epicObjectivesPerGame",
        "goldPerMinute",
        "visionPerMinute",
    ),
    "MID": ("csPerMinute", "goldPerMinute", "damagePerMinute", "deaths", "kda"),
    "ADC": ("csPerMinute", "goldPerMinute", "damagePerMinute", "deaths", "kda"),
    "SUPPORT": (
        "assists",
        "killParticipation",
        "visionPerMinute",
        "controlWardsPerGame",
        "healingToTeammatesPerMinute",
    ),
}
METRIC_LABELS = {
    "kills": "Kills",
    "deaths": "Deaths",
    "assists": "Assists",
    "kda": "KDA",
    "killParticipation": "Kill participation",
    "goldPerMinute": "Gold / min",
    "damagePerMinute": "Damage / min",
    "visionPerMinute": "Vision / min",
    "csPerMinute": "CS / min",
    "controlWardsPerGame": "Control wards / game",
    "healingToTeammatesPerMinute": "Ally healing / min",
    "epicObjectivesPerGame": "Epic objectives / game",
    "gameDurationSeconds": "Average duration",
}
LOW_SAMPLE_THRESHOLD = 3
NORMAL_SAMPLE_THRESHOLD = 10
SHARED_MATCH_LIMIT = 10
ROLE_IMPACT_WEIGHTS = {
    "TOP": {
        "killParticipation": 0.20,
        "damageShare": 0.35,
        "goldShare": 0.20,
        "visionShare": 0.10,
        "survival": 0.15,
    },
    "JUNGLE": {
        "killParticipation": 0.30,
        "damageShare": 0.20,
        "goldShare": 0.10,
        "visionShare": 0.25,
        "survival": 0.15,
    },
    "MID": {
        "killParticipation": 0.20,
        "damageShare": 0.35,
        "goldShare": 0.20,
        "visionShare": 0.10,
        "survival": 0.15,
    },
    "ADC": {
        "killParticipation": 0.20,
        "damageShare": 0.35,
        "goldShare": 0.20,
        "visionShare": 0.10,
        "survival": 0.15,
    },
    "SUPPORT": {
        "killParticipation": 0.30,
        "damageShare": 0.10,
        "goldShare": 0.10,
        "visionShare": 0.35,
        "survival": 0.15,
    },
    "UNKNOWN": {
        "killParticipation": 0.20,
        "damageShare": 0.20,
        "goldShare": 0.20,
        "visionShare": 0.20,
        "survival": 0.20,
    },
}


@dataclass(frozen=True)
class Performance:
    match_id: str
    started_at: datetime
    game_version: str
    duration_seconds: int
    puuid: str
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
    epic_objectives_killed: int
    time_played_seconds: int
    participant_id: int = 0
    shielding_to_teammates: int = 0
    cc_time_seconds: int = 0
    turret_takedowns: int = 0
    inhibitor_takedowns: int = 0
    objective_participation_points: float = 0
    elite_monster_finishes: int = 0
    objectives_stolen: int = 0


@dataclass(frozen=True)
class TeamTotals:
    damage_to_champions: int
    gold_earned: int
    vision_score: int
    deaths: int
    healing_shield: int = 0
    cc_time_seconds: int = 0
    objective_participation_points: float = 0
    elite_monster_finishes: int = 0


def performance_from_model(row: PlayerMatch) -> Performance:
    return Performance(
        match_id=row.match_id,
        started_at=row.match.started_at,
        game_version=row.match.game_version,
        duration_seconds=row.match.duration_seconds,
        puuid=row.puuid,
        participant_id=row.participant_id,
        champion_id=row.champion_id,
        champion_name=row.champion_name,
        team_id=row.team_id,
        team_position=row.team_position,
        individual_position=row.individual_position,
        role=row.role,
        role_source=row.role_source,
        win=row.win,
        kills=row.kills,
        deaths=row.deaths,
        assists=row.assists,
        team_kills=row.team_kills,
        gold_earned=row.gold_earned,
        damage_to_champions=row.damage_to_champions,
        total_minions_killed=row.total_minions_killed,
        neutral_minions_killed=row.neutral_minions_killed,
        vision_score=row.vision_score,
        wards_placed=row.wards_placed,
        wards_killed=row.wards_killed,
        control_wards_purchased=row.control_wards_purchased,
        healing=row.healing,
        healing_to_teammates=row.healing_to_teammates,
        shielding_to_teammates=row.shielding_to_teammates,
        cc_time_seconds=row.cc_time_seconds,
        turret_takedowns=row.turret_takedowns,
        inhibitor_takedowns=row.inhibitor_takedowns,
        epic_objectives_killed=row.epic_objectives_killed,
        objective_participation_points=row.objective_participation_points,
        elite_monster_finishes=row.elite_monster_finishes,
        objectives_stolen=row.objectives_stolen,
        time_played_seconds=row.time_played_seconds,
    )


def _average(values: Iterable[float]) -> float | None:
    materialized = list(values)
    if not materialized:
        return None
    return sum(materialized) / len(materialized)


def _rounded(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _per_minute(total: int, seconds: int) -> float:
    return total / (seconds / 60)


def summarize_performances(performances: list[Performance]) -> dict:
    sample_size = len(performances)
    if sample_size == 0:
        return {
            "sampleSize": 0,
            "winRate": None,
            "kda": None,
            "averages": {key: None for key in METRIC_LABELS},
            "roleDistribution": [],
            "championPool": {
                "eligibleMatches": 0,
                "uniqueChampions": 0,
                "topThreePickShare": None,
                "champions": [],
            },
        }

    total_kills = sum(item.kills for item in performances)
    total_deaths = sum(item.deaths for item in performances)
    total_assists = sum(item.assists for item in performances)
    averages = {
        "kills": _rounded(_average(item.kills for item in performances)),
        "deaths": _rounded(_average(item.deaths for item in performances)),
        "assists": _rounded(_average(item.assists for item in performances)),
        "kda": _rounded((total_kills + total_assists) / max(total_deaths, 1), 2),
        "killParticipation": _rounded(
            _average(
                ((item.kills + item.assists) / item.team_kills) * 100
                for item in performances
                if item.team_kills > 0
            )
        ),
        "goldPerMinute": _rounded(
            _average(
                _per_minute(item.gold_earned, item.time_played_seconds) for item in performances
            )
        ),
        "damagePerMinute": _rounded(
            _average(
                _per_minute(item.damage_to_champions, item.time_played_seconds)
                for item in performances
            )
        ),
        "visionPerMinute": _rounded(
            _average(
                _per_minute(item.vision_score, item.time_played_seconds) for item in performances
            )
        ),
        "csPerMinute": _rounded(
            _average(
                _per_minute(
                    item.total_minions_killed + item.neutral_minions_killed,
                    item.time_played_seconds,
                )
                for item in performances
            )
        ),
        "controlWardsPerGame": _rounded(
            _average(item.control_wards_purchased for item in performances)
        ),
        "healingToTeammatesPerMinute": _rounded(
            _average(
                _per_minute(item.healing_to_teammates, item.time_played_seconds)
                for item in performances
            )
        ),
        "epicObjectivesPerGame": _rounded(
            _average(item.epic_objectives_killed for item in performances)
        ),
        "gameDurationSeconds": _rounded(_average(item.duration_seconds for item in performances)),
    }

    champion_pool = build_champion_pool(performances)
    return {
        "sampleSize": sample_size,
        "winRate": round(
            sum(1 for item in performances if item.win) / sample_size * 100,
            1,
        ),
        "kda": averages["kda"],
        "averages": averages,
        "roleDistribution": build_role_distribution(performances),
        "championPool": champion_pool,
    }


def build_role_distribution(performances: list[Performance]) -> list[dict]:
    counts: dict[str, int] = defaultdict(int)
    for item in performances:
        counts[item.role] += 1
    sample_size = len(performances)
    return [
        {
            "role": role,
            "label": ROLE_LABELS[role],
            "games": counts[role],
            "pickShare": round(counts[role] / sample_size * 100, 1),
        }
        for role in ROLE_ORDER
        if counts[role]
    ]


def build_champion_pool(performances: list[Performance]) -> dict:
    champion_counts: dict[tuple[int, str], dict] = {}
    for item in performances:
        key = (item.champion_id, item.champion_name)
        entry = champion_counts.setdefault(
            key,
            {
                "championId": item.champion_id,
                "championName": item.champion_name,
                "games": 0,
                "wins": 0,
            },
        )
        entry["games"] += 1
        entry["wins"] += int(item.win)

    sample_size = len(performances)
    champions = [
        {
            "championId": champion_id,
            "championName": values["championName"],
            "games": values["games"],
            "pickShare": round(values["games"] / sample_size * 100, 1) if sample_size else None,
            "winRate": round(values["wins"] / values["games"] * 100, 1),
        }
        for (champion_id, _), values in champion_counts.items()
    ]
    champions.sort(key=lambda item: (-item["games"], item["championName"]))
    top_three = champions[:3]
    return {
        "eligibleMatches": sample_size,
        "uniqueChampions": len(champions),
        "topThreePickShare": round(
            sum(item["pickShare"] for item in top_three if item["pickShare"] is not None),
            1,
        )
        if top_three
        else None,
        "champions": champions,
    }


def _player_profile(
    player: Player,
    performances: list[Performance],
    platform: str,
) -> dict:
    return {
        "puuid": player.puuid,
        "riotId": f"{player.game_name}#{player.tag_line}",
        "platform": platform,
        "continent": player.continental_region,
        "lastSyncedAt": player.last_synced_at.isoformat(),
        "summary": summarize_performances(performances),
    }


def _comparison_player(performances: list[Performance], role: str) -> dict:
    role_performances = [item for item in performances if item.role == role]
    summary = summarize_performances(role_performances)
    return {
        "sampleSize": len(role_performances),
        "summary": summary,
        "primaryMetrics": {key: summary["averages"].get(key) for key in ROLE_PRIMARY_METRICS[role]},
        "primaryMetricLabels": {key: METRIC_LABELS[key] for key in ROLE_PRIMARY_METRICS[role]},
    }


def _build_role_comparisons(
    players: list[Player],
    performances_by_puuid: dict[str, list[Performance]],
) -> tuple[list[dict], list[dict], list[dict]]:
    comparisons: list[dict] = []
    unavailable: list[dict] = []
    warnings: list[dict] = []
    roles_by_player = {
        player.puuid: {
            item.role for item in performances_by_puuid[player.puuid] if item.role != "UNKNOWN"
        }
        for player in players
    }
    shared_roles = set.intersection(*(roles for roles in roles_by_player.values()))
    ordered_shared_roles = [role for role in ROLE_ORDER if role in shared_roles]

    for role in ordered_shared_roles:
        player_sides = [
            _comparison_player(performances_by_puuid[player.puuid], role) for player in players
        ]
        sample_sizes = [side["sampleSize"] for side in player_sides]
        if min(sample_sizes) < LOW_SAMPLE_THRESHOLD:
            unavailable.append(
                {
                    "role": role,
                    "label": f"{ROLE_LABELS[role]} vs {ROLE_LABELS[role]}",
                    "sampleSizes": sample_sizes,
                    "reason": "Each player needs at least three matches in this role.",
                }
            )
            continue
        is_low_sample = min(sample_sizes) < NORMAL_SAMPLE_THRESHOLD
        comparisons.append(
            {
                "role": role,
                "label": f"{ROLE_LABELS[role]} vs {ROLE_LABELS[role]}",
                "lowSample": is_low_sample,
                "players": player_sides,
            }
        )
        if is_low_sample:
            warnings.append(
                {
                    "code": f"low_sample_{role.lower()}",
                    "severity": "warning",
                    "message": (
                        f"{ROLE_LABELS[role]} comparison includes fewer than 10 matches "
                        "for at least one player."
                    ),
                }
            )

    if not comparisons:
        unavailable.append(
            {
                "role": None,
                "label": "No valid same-role comparison",
                "sampleSizes": [],
                "reason": ("No shared role has at least three eligible matches for both players."),
            }
        )
    return comparisons, unavailable, warnings


def _share_component(value: int, total: int, target_share: float = 0.4) -> float:
    if total <= 0:
        return 0.0
    return min((value / total) / target_share * 100, 100.0)


def _impact_rating(
    performance: Performance,
    team_totals: TeamTotals | None,
) -> tuple[float, dict[str, float]]:
    weights = ROLE_IMPACT_WEIGHTS[performance.role]
    totals = team_totals or TeamTotals(0, 0, 0, 0)
    kill_participation = (
        min(
            ((performance.kills + performance.assists) / performance.team_kills) / 0.60 * 100,
            100.0,
        )
        if performance.team_kills > 0
        else 0.0
    )
    survival = (
        min((1 - performance.deaths / totals.deaths) * 125, 100.0) if totals.deaths > 0 else 100.0
    )
    components = {
        "killParticipation": round(kill_participation, 1),
        "damageShare": round(
            _share_component(
                performance.damage_to_champions,
                totals.damage_to_champions,
            ),
            1,
        ),
        "goldShare": round(
            _share_component(performance.gold_earned, totals.gold_earned),
            1,
        ),
        "visionShare": round(
            _share_component(performance.vision_score, totals.vision_score),
            1,
        ),
        "survival": round(max(0.0, survival), 1),
    }
    rating = sum(components[key] * weights[key] for key in components)
    return round(rating, 1), components


def _build_shared_matches(
    players: list[Player],
    performances_by_puuid: dict[str, list[Performance]],
    team_totals_by_match_team: dict[tuple[str, int], TeamTotals],
) -> list[dict]:
    first, second = players
    second_by_match = {item.match_id: item for item in performances_by_puuid[second.puuid]}
    shared_matches: list[dict] = []
    for first_side in performances_by_puuid[first.puuid]:
        second_side = second_by_match.get(first_side.match_id)
        if second_side is None or first_side.team_id != second_side.team_id:
            continue
        team_totals = team_totals_by_match_team.get((first_side.match_id, first_side.team_id))
        shared_matches.append(
            {
                "matchId": first_side.match_id,
                "startedAt": first_side.started_at.isoformat(),
                "gameVersion": first_side.game_version,
                "durationSeconds": first_side.duration_seconds,
                "win": first_side.win,
                "teamId": first_side.team_id,
                "players": [
                    _shared_player(first_side, team_totals),
                    _shared_player(second_side, team_totals),
                ],
            }
        )
    shared_matches.sort(key=lambda item: item["startedAt"], reverse=True)
    return shared_matches[:SHARED_MATCH_LIMIT]


def _shared_player(
    performance: Performance,
    team_totals: TeamTotals | None,
) -> dict:
    rating, rating_breakdown = _impact_rating(performance, team_totals)
    return {
        "puuid": performance.puuid,
        "championId": performance.champion_id,
        "championName": performance.champion_name,
        "role": performance.role,
        "roleLabel": ROLE_LABELS[performance.role],
        "win": performance.win,
        "kills": performance.kills,
        "deaths": performance.deaths,
        "assists": performance.assists,
        "goldEarned": performance.gold_earned,
        "damageToChampions": performance.damage_to_champions,
        "visionScore": performance.vision_score,
        "cs": performance.total_minions_killed + performance.neutral_minions_killed,
        "killParticipation": (
            round(
                (performance.kills + performance.assists) / performance.team_kills * 100,
                1,
            )
            if performance.team_kills > 0
            else None
        ),
        "impactRating": rating,
        "impactBreakdown": rating_breakdown,
    }


def build_comparison_payload(
    *,
    players: dict[str, Player],
    performances_by_puuid: dict[str, list[Performance]],
    shared_match_performances_by_puuid: dict[str, list[Performance]] | None = None,
    queue_id: int,
    requested_match_count: int,
    generated_at: datetime,
    platform_by_puuid: dict[str, str],
    team_totals_by_match_team: dict[tuple[str, int], TeamTotals] | None = None,
) -> dict:
    selected_queue_name = queue_name(queue_id)
    ordered_players = list(players.values())
    profiles = [
        _player_profile(
            player,
            performances_by_puuid[player.puuid],
            platform_by_puuid[player.puuid],
        )
        for player in ordered_players
    ]
    comparisons, unavailable, warnings = _build_role_comparisons(
        ordered_players,
        performances_by_puuid,
    )
    for profile in profiles:
        if profile["summary"]["sampleSize"] == 0:
            warnings.append(
                {
                    "code": "empty_history",
                    "severity": "warning",
                    "message": (
                        f"No recent {selected_queue_name} matches were returned "
                        f"for {profile['riotId']}."
                    ),
                }
            )
        elif profile["summary"]["sampleSize"] < NORMAL_SAMPLE_THRESHOLD:
            warnings.append(
                {
                    "code": "low_overall_sample",
                    "severity": "info",
                    "message": f"{profile['riotId']} has fewer than 10 eligible matches.",
                }
            )
    return {
        "generatedAt": generated_at.isoformat(),
        "request": {
            "queueId": queue_id,
            "queueName": selected_queue_name,
            "matchCountRequested": requested_match_count,
        },
        "players": profiles,
        "sameRoleComparisons": comparisons,
        "unavailableSameRoleComparisons": unavailable,
        "sharedMatches": _build_shared_matches(
            ordered_players,
            shared_match_performances_by_puuid or performances_by_puuid,
            team_totals_by_match_team or {},
        ),
        "warnings": warnings,
        "methodology": {
            "roleSource": "teamPosition, then individualPosition only as a fallback",
            "lowSampleThreshold": LOW_SAMPLE_THRESHOLD,
            "normalSampleThreshold": NORMAL_SAMPLE_THRESHOLD,
            "pickShareDenominator": "eligible matches for the selected queue and sample",
            "sharedMatchDefinition": (
                "Matches where both selected players participated on the same team."
            ),
            "impactRatingMethodology": (
                "Role-weighted 0-100 co-op score using kill participation, "
                "damage share, gold share, vision share, and survival share "
                "against role-specific benchmarks. This is not an official Riot rating."
            ),
        },
    }
