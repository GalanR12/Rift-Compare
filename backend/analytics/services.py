from typing import Protocol

from django.db.models import Sum
from django.utils import timezone

from analytics.metrics import (
    TeamTotals,
    build_comparison_payload,
    performance_from_model,
)
from analytics.serializers import PlayerRequest
from integrations.riot.cache import cache_match_payload
from integrations.riot.exceptions import RiotAccountNotFound, RiotMalformedPayload
from integrations.riot.regions import continental_region_for_platform
from matches.models import Match, PlayerMatch
from players.models import Player


class RiotClientProtocol(Protocol):
    def resolve_account(
        self, *, game_name: str, tag_line: str, platform: str
    ) -> dict[str, str]: ...

    def get_match_ids(
        self,
        *,
        puuid: str,
        platform: str,
        queue_id: int,
        count: int,
    ) -> list[str]: ...

    def get_match(self, *, match_id: str, platform: str) -> dict: ...


def build_comparison(
    *,
    players: list[PlayerRequest],
    queue_id: int,
    match_count: int,
    riot_client: RiotClientProtocol,
) -> dict:
    now = timezone.now()
    resolved: list[tuple[PlayerRequest, Player]] = []
    missing_players: list[dict[str, object]] = []
    requested_ids_by_player: dict[str, list[str]] = {}

    for index, requested in enumerate(players):
        try:
            account = riot_client.resolve_account(
                game_name=requested.game_name,
                tag_line=requested.tag_line,
                platform=requested.platform,
            )
        except RiotAccountNotFound:
            missing_players.append(
                {
                    "index": index,
                    "riotId": f"{requested.game_name}#{requested.tag_line}",
                    "platform": requested.platform.upper(),
                }
            )
            continue
        player, _ = Player.objects.update_or_create(
            puuid=account["puuid"],
            defaults={
                "game_name": account["gameName"],
                "tag_line": account["tagLine"],
                "platform": requested.platform,
                "continental_region": continental_region_for_platform(requested.platform),
                "last_synced_at": now,
            },
        )
        resolved.append((requested, player))

    if missing_players:
        raise RiotAccountNotFound(missing_players=missing_players)

    for requested, player in resolved:
        ids = riot_client.get_match_ids(
            puuid=player.puuid,
            platform=requested.platform,
            queue_id=queue_id,
            count=match_count,
        )
        requested_ids_by_player[player.puuid] = ids

    unique_ids = list(
        dict.fromkeys(match_id for ids in requested_ids_by_player.values() for match_id in ids)
    )
    cached_ids = set(
        Match.objects.filter(match_id__in=unique_ids).values_list("match_id", flat=True)
    )
    platform_by_puuid = {player.puuid: player.platform for _, player in resolved}
    match_platforms: dict[str, str] = {}
    for requested, player in resolved:
        for match_id in requested_ids_by_player[player.puuid]:
            match_platforms.setdefault(match_id, requested.platform)

    # Requests are intentionally sequential, which keeps Riot concurrency bounded to one.
    for match_id in unique_ids:
        if match_id in cached_ids:
            continue
        payload = riot_client.get_match(
            match_id=match_id,
            platform=match_platforms[match_id],
        )
        parsed = cache_match_payload(payload)
        if parsed.match_id != match_id:
            raise RiotMalformedPayload()

    performances_by_puuid: dict[str, list] = {}
    shared_performances_by_puuid: dict[str, list] = {}
    for _, player in resolved:
        selected_ids = requested_ids_by_player[player.puuid]
        queryset = (
            PlayerMatch.objects.filter(player=player, match_id__in=selected_ids)
            .select_related("match")
            .order_by("-match__started_at")
        )
        performances_by_puuid[player.puuid] = [
            performance_from_model(row)
            for row in queryset
            if row.match.queue_id == queue_id and row.time_played_seconds > 0
        ]
        shared_queryset = (
            PlayerMatch.objects.filter(player=player, match_id__in=unique_ids)
            .select_related("match")
            .order_by("-match__started_at")
        )
        shared_performances_by_puuid[player.puuid] = [
            performance_from_model(row)
            for row in shared_queryset
            if row.match.queue_id == queue_id and row.time_played_seconds > 0
        ]

    players_by_puuid = {player.puuid: player for _, player in resolved}
    team_totals_by_match_team = {
        (row["match_id"], row["team_id"]): TeamTotals(
            damage_to_champions=row["damage_to_champions"] or 0,
            gold_earned=row["gold_earned"] or 0,
            vision_score=row["vision_score"] or 0,
            deaths=row["deaths"] or 0,
        )
        for row in (
            PlayerMatch.objects.filter(match_id__in=unique_ids)
            .values("match_id", "team_id")
            .annotate(
                damage_to_champions=Sum("damage_to_champions"),
                gold_earned=Sum("gold_earned"),
                vision_score=Sum("vision_score"),
                deaths=Sum("deaths"),
            )
        )
    }
    return build_comparison_payload(
        players=players_by_puuid,
        performances_by_puuid=performances_by_puuid,
        shared_match_performances_by_puuid=shared_performances_by_puuid,
        queue_id=queue_id,
        requested_match_count=match_count,
        generated_at=now,
        platform_by_puuid=platform_by_puuid,
        team_totals_by_match_team=team_totals_by_match_team,
    )
