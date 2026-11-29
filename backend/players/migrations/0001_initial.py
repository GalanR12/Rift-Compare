# Generated manually for the initial Rift Compare schema.

from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Player",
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
                ("puuid", models.CharField(max_length=128, unique=True)),
                ("game_name", models.CharField(blank=True, max_length=64)),
                ("tag_line", models.CharField(blank=True, max_length=16)),
                ("platform", models.CharField(max_length=8)),
                ("continental_region", models.CharField(max_length=16)),
                ("last_synced_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
    ]
