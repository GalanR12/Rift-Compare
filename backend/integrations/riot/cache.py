from django.db import transaction
from django.utils import timezone

from integrations.riot.parser import ParsedMatch, parse_match
from integrations.riot.timeline import ParsedTimeline, parse_timeline
from matches.models import Match, PlayerMatch
from players.models import Player


@transaction.atomic
def cache_match_payload(payload: dict) -> ParsedMatch:
    parsed = parse_match(payload)
    cached_at = timezone.now()
    match, _ = Match.objects.update_or_create(
        match_id=parsed.match_id,
        defaults={
            "platform": parsed.platform,
            "queue_id": parsed.queue_id,
            "game_version": parsed.game_version,
            "started_at": parsed.started_at,
            "duration_seconds": parsed.duration_seconds,
        },
    )
    for participant in parsed.participants:
        player, _ = Player.objects.update_or_create(
            puuid=participant.puuid,
            defaults={
                "game_name": participant.riot_game_name,
                "tag_line": participant.riot_tag_line,
                "platform": parsed.platform,
                "continental_region": player_continent(parsed.platform),
                "last_synced_at": cached_at,
            },
        )
        PlayerMatch.objects.update_or_create(
            player=player,
            match=match,
            defaults={
                "puuid": participant.puuid,
                "participant_id": participant.participant_id,
                "champion_id": participant.champion_id,
                "champion_name": participant.champion_name,
                "team_id": participant.team_id,
                "team_position": participant.team_position,
                "individual_position": participant.individual_position,
                "role": participant.role,
                "role_source": participant.role_source,
                "win": participant.win,
                "kills": participant.kills,
                "deaths": participant.deaths,
                "assists": participant.assists,
                "team_kills": participant.team_kills,
                "gold_earned": participant.gold_earned,
                "damage_to_champions": participant.damage_to_champions,
                "total_minions_killed": participant.total_minions_killed,
                "neutral_minions_killed": participant.neutral_minions_killed,
                "vision_score": participant.vision_score,
                "wards_placed": participant.wards_placed,
                "wards_killed": participant.wards_killed,
                "control_wards_purchased": participant.control_wards_purchased,
                "healing": participant.healing,
                "healing_to_teammates": participant.healing_to_teammates,
                "shielding_to_teammates": participant.shielding_to_teammates,
                "cc_time_seconds": participant.cc_time_seconds,
                "turret_takedowns": participant.turret_takedowns,
                "inhibitor_takedowns": participant.inhibitor_takedowns,
                "epic_objectives_killed": participant.epic_objectives_killed,
                "objectives_stolen": participant.objectives_stolen,
                "time_played_seconds": participant.time_played_seconds,
            },
        )
    return parsed


@transaction.atomic
def cache_timeline_payload(match_id: str, payload: dict) -> ParsedTimeline:
    parsed = parse_timeline(payload)
    match = Match.objects.get(match_id=match_id)
    for puuid, points in parsed.objective_points_by_puuid.items():
        PlayerMatch.objects.filter(match=match, puuid=puuid).update(
            objective_participation_points=points,
            elite_monster_finishes=parsed.elite_finishes_by_puuid.get(puuid, 0),
        )
    for puuid, finishes in parsed.elite_finishes_by_puuid.items():
        PlayerMatch.objects.filter(match=match, puuid=puuid).update(
            elite_monster_finishes=finishes,
        )
    match.timeline_cached_at = timezone.now()
    match.save(update_fields=["timeline_cached_at"])
    return parsed


def player_continent(platform: str) -> str:
    from integrations.riot.regions import continental_region_for_platform

    return continental_region_for_platform(platform)
