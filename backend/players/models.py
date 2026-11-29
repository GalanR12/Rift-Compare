from django.db import models


class Player(models.Model):
    puuid = models.CharField(max_length=128, unique=True)
    game_name = models.CharField(max_length=64, blank=True)
    tag_line = models.CharField(max_length=16, blank=True)
    platform = models.CharField(max_length=8)
    continental_region = models.CharField(max_length=16)
    last_synced_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        if self.game_name and self.tag_line:
            return f"{self.game_name}#{self.tag_line}"
        return self.puuid
