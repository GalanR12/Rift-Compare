from dataclasses import dataclass

from rest_framework import serializers

from analytics.queues import SUPPORTED_QUEUES
from integrations.riot.regions import SUPPORTED_PLATFORMS, normalize_riot_id


@dataclass(frozen=True)
class PlayerRequest:
    game_name: str
    tag_line: str
    platform: str


class PlayerRequestSerializer(serializers.Serializer):
    gameName = serializers.CharField(max_length=32, trim_whitespace=True)
    tagLine = serializers.CharField(max_length=8, trim_whitespace=True)
    platform = serializers.CharField(max_length=8)

    def validate(self, attrs):
        try:
            game_name, tag_line = normalize_riot_id(attrs["gameName"], attrs["tagLine"])
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        platform = attrs["platform"].strip().lower()
        if platform not in SUPPORTED_PLATFORMS:
            raise serializers.ValidationError("Choose a supported platform.")
        return {
            "gameName": game_name,
            "tagLine": tag_line,
            "platform": platform,
        }


class ComparisonRequestSerializer(serializers.Serializer):
    players = PlayerRequestSerializer(many=True)
    queueId = serializers.IntegerField(default=420)
    matchCount = serializers.ChoiceField(choices=(10, 20, 50), default=20)

    def validate_players(self, value):
        if len(value) != 2:
            raise serializers.ValidationError("Provide exactly two players.")
        identities = {
            (
                item["gameName"].casefold(),
                item["tagLine"].casefold(),
                item["platform"],
            )
            for item in value
        }
        if len(identities) == 1:
            raise serializers.ValidationError("Choose two different Riot IDs.")
        return value

    def validate_queueId(self, value):
        if value not in SUPPORTED_QUEUES:
            raise serializers.ValidationError("Choose Ranked Solo/Duo (420) or Ranked Flex (440).")
        return value

    @property
    def validated_players(self) -> list[PlayerRequest]:
        return [
            PlayerRequest(
                game_name=item["gameName"],
                tag_line=item["tagLine"],
                platform=item["platform"],
            )
            for item in self.validated_data["players"]
        ]


class TeamImpactRequestSerializer(serializers.Serializer):
    player = PlayerRequestSerializer()
    queueId = serializers.IntegerField(default=420)
    matchCount = serializers.ChoiceField(choices=(10, 20, 50), default=20)

    def validate_queueId(self, value):
        if value not in SUPPORTED_QUEUES:
            raise serializers.ValidationError("Choose Ranked Solo/Duo (420) or Ranked Flex (440).")
        return value

    @property
    def validated_player(self) -> PlayerRequest:
        item = self.validated_data["player"]
        return PlayerRequest(
            game_name=item["gameName"],
            tag_line=item["tagLine"],
            platform=item["platform"],
        )
