# Generated manually for the initial Rift Compare schema.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [("players", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Match",
            fields=[
                (
                    "match_id",
                    models.CharField(max_length=32, primary_key=True, serialize=False),
                ),
                ("platform", models.CharField(max_length=8)),
                ("queue_id", models.PositiveIntegerField()),
                ("game_version", models.CharField(max_length=32)),
                ("started_at", models.DateTimeField()),
                ("duration_seconds", models.PositiveIntegerField()),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["queue_id", "started_at"],
                        name="matches_mat_queue_i_cf4cfa_idx",
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="PlayerMatch",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("puuid", models.CharField(max_length=128)),
                ("champion_id", models.PositiveIntegerField()),
                ("champion_name", models.CharField(max_length=64)),
                ("team_id", models.PositiveSmallIntegerField()),
                ("team_position", models.CharField(blank=True, max_length=16)),
                ("individual_position", models.CharField(blank=True, max_length=16)),
                ("role", models.CharField(max_length=16)),
                ("role_source", models.CharField(max_length=16)),
                ("win", models.BooleanField()),
                ("kills", models.PositiveIntegerField()),
                ("deaths", models.PositiveIntegerField()),
                ("assists", models.PositiveIntegerField()),
                ("team_kills", models.PositiveIntegerField()),
                ("gold_earned", models.PositiveIntegerField()),
                ("damage_to_champions", models.PositiveIntegerField()),
                ("total_minions_killed", models.PositiveIntegerField()),
                ("neutral_minions_killed", models.PositiveIntegerField()),
                ("vision_score", models.PositiveIntegerField()),
                ("wards_placed", models.PositiveIntegerField()),
                ("wards_killed", models.PositiveIntegerField()),
                ("control_wards_purchased", models.PositiveIntegerField()),
                ("healing", models.PositiveIntegerField()),
                ("healing_to_teammates", models.PositiveIntegerField()),
                ("epic_objectives_killed", models.PositiveIntegerField()),
                ("time_played_seconds", models.PositiveIntegerField()),
                (
                    "match",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="participants",
                        to="matches.match",
                    ),
                ),
                (
                    "player",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="matches",
                        to="players.player",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(fields=["player", "role"], name="matches_pla_player__72c752_idx"),
                    models.Index(fields=["puuid"], name="matches_pla_puuid_7a7b54_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("player", "match"),
                        name="unique_player_match",
                    )
                ],
            },
        ),
    ]
