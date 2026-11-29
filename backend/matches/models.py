from django.db import models

from players.models import Player


class Match(models.Model):
    match_id = models.CharField(max_length=32, primary_key=True)
    platform = models.CharField(max_length=8)
    queue_id = models.PositiveIntegerField()
    game_version = models.CharField(max_length=32)
    started_at = models.DateTimeField()
    duration_seconds = models.PositiveIntegerField()
    timeline_cached_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["queue_id", "started_at"])]

    def __str__(self) -> str:
        return self.match_id


class PlayerMatch(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="matches")
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name="participants")
    puuid = models.CharField(max_length=128)
    participant_id = models.PositiveSmallIntegerField(default=0)
    champion_id = models.PositiveIntegerField()
    champion_name = models.CharField(max_length=64)
    team_id = models.PositiveSmallIntegerField()
    team_position = models.CharField(max_length=16, blank=True)
    individual_position = models.CharField(max_length=16, blank=True)
    role = models.CharField(max_length=16)
    role_source = models.CharField(max_length=16)
    win = models.BooleanField()
    kills = models.PositiveIntegerField()
    deaths = models.PositiveIntegerField()
    assists = models.PositiveIntegerField()
    team_kills = models.PositiveIntegerField()
    gold_earned = models.PositiveIntegerField()
    damage_to_champions = models.PositiveIntegerField()
    total_minions_killed = models.PositiveIntegerField()
    neutral_minions_killed = models.PositiveIntegerField()
    vision_score = models.PositiveIntegerField()
    wards_placed = models.PositiveIntegerField()
    wards_killed = models.PositiveIntegerField()
    control_wards_purchased = models.PositiveIntegerField()
    healing = models.PositiveIntegerField()
    healing_to_teammates = models.PositiveIntegerField()
    shielding_to_teammates = models.PositiveIntegerField(default=0)
    cc_time_seconds = models.PositiveIntegerField(default=0)
    turret_takedowns = models.PositiveIntegerField(default=0)
    inhibitor_takedowns = models.PositiveIntegerField(default=0)
    epic_objectives_killed = models.PositiveIntegerField()
    objective_participation_points = models.FloatField(default=0)
    elite_monster_finishes = models.PositiveSmallIntegerField(default=0)
    objectives_stolen = models.PositiveSmallIntegerField(default=0)
    time_played_seconds = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["player", "match"],
                name="unique_player_match",
            )
        ]
        indexes = [
            models.Index(fields=["player", "role"]),
            models.Index(fields=["puuid"]),
        ]

    def __str__(self) -> str:
        return f"{self.player_id}:{self.match_id}"
