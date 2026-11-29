from typing import Protocol

from django.db.models import Sum
from django.utils import timezone

from analytics.metrics import (
    TeamTotals,
    build_comparison_payload,
    performance_from_model,
)
from analytics.serializers import PlayerRequest
from analytics.team_impact import (
    MIN_ELIGIBLE_DURATION_SECONDS,
    TeamParticipant,
    build_team_game,
    build_team_impact_payload,
)
from analytics.team_impact import (
    from_model as team_participant_from_model,
)
from integrations.riot.cache import cache_match_payload, cache_timeline_payload
from integrations.riot.exceptions import (
    RiotAccountNotFound,
    RiotMalformedPayload,
    RiotTimelineNotFound,
)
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

    def get_match_timeline(self, *, match_id: str, platform: str) -> dict: ...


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


def build_team_impact(
    *,
    requested: PlayerRequest,
    queue_id: int,
    match_count: int,
    riot_client: RiotClientProtocol,
) -> dict:
    now = timezone.now()
    try:
        account = riot_client.resolve_account(
            game_name=requested.game_name,
            tag_line=requested.tag_line,
            platform=requested.platform,
        )
    except RiotAccountNotFound:
        raise RiotAccountNotFound(
            missing_players=[
                {
                    "index": 0,
                    "riotId": f"{requested.game_name}#{requested.tag_line}",
                    "platform": requested.platform.upper(),
                }
            ]
        ) from None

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
    match_ids = riot_client.get_match_ids(
        puuid=player.puuid,
        platform=requested.platform,
        queue_id=queue_id,
        count=match_count,
    )
    unique_match_ids = list(dict.fromkeys(match_ids))
    cached_ids = set(
        Match.objects.filter(match_id__in=unique_match_ids).values_list(
            "match_id",
            flat=True,
        )
    )
    stale_detail_ids = set(
        PlayerMatch.objects.filter(
            match_id__in=unique_match_ids,
            participant_id=0,
        ).values_list("match_id", flat=True)
    )
    for match_id in unique_match_ids:
        if match_id in cached_ids and match_id not in stale_detail_ids:
            continue
        payload = riot_client.get_match(
            match_id=match_id,
            platform=requested.platform,
        )
        parsed = cache_match_payload(payload)
        if parsed.match_id != match_id:
            raise RiotMalformedPayload()

    selected_rows = list(
        PlayerMatch.objects.filter(
            player=player,
            match_id__in=unique_match_ids,
            match__queue_id=queue_id,
        )
        .select_related("match")
        .order_by("-match__started_at")
    )
    selected_match_ids = [
        row.match_id
        for row in selected_rows
        if row.time_played_seconds > 0
        and row.match.duration_seconds >= MIN_ELIGIBLE_DURATION_SECONDS
    ]
    for match_id in selected_match_ids:
        match = next(
            (row.match for row in selected_rows if row.match_id == match_id),
            None,
        )
        if match is None or match.timeline_cached_at is not None:
            continue
        try:
            timeline = riot_client.get_match_timeline(
                match_id=match_id,
                platform=requested.platform,
            )
        except (RiotMalformedPayload, RiotTimelineNotFound):
            continue
        cache_timeline_payload(match_id, timeline)
    timeline_cached_match_ids = set(
        Match.objects.filter(
            match_id__in=selected_match_ids,
            timeline_cached_at__isnull=False,
        ).values_list("match_id", flat=True)
    )
    all_rows = (
        PlayerMatch.objects.filter(
            match_id__in=selected_match_ids,
            match__queue_id=queue_id,
        )
        .select_related("player", "match")
        .order_by("match_id", "team_id", "team_position")
    )
    participants_by_match_team: dict[tuple[str, int], list[TeamParticipant]] = {}
    for row in all_rows:
        participants_by_match_team.setdefault(
            (row.match_id, row.team_id),
            [],
        ).append(team_participant_from_model(row))

    games: list[dict] = []
    for row in selected_rows:
        if row.match_id not in selected_match_ids:
            continue
        team = participants_by_match_team.get((row.match_id, row.team_id), [])
        if not team:
            continue
        games.append(
            build_team_game(
                match_id=row.match_id,
                started_at=row.match.started_at,
                game_version=row.match.game_version,
                duration_seconds=row.match.duration_seconds,
                participants=team,
                win=row.win,
                timeline_available=row.match_id in timeline_cached_match_ids,
            )
        )

    return build_team_impact_payload(
        player=player,
        platform=requested.platform,
        queue_id=queue_id,
        requested_match_count=match_count,
        games=games,
        generated_at=now,
    )
