from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from analytics.serializers import (
    ComparisonRequestSerializer,
    TeamImpactRequestSerializer,
)
from analytics.services import build_comparison, build_team_impact
from integrations.riot.client import RiotClient
from integrations.riot.exceptions import RiotAPIError


class HealthView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"status": "ok"})


class ComparisonView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = ComparisonRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not settings.RIOT_API_KEY:
            return Response(
                {
                    "error": {
                        "code": "riot_not_configured",
                        "message": "Riot API access is not configured on the server.",
                    }
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            payload = build_comparison(
                players=serializer.validated_players,
                queue_id=serializer.validated_data["queueId"],
                match_count=serializer.validated_data["matchCount"],
                riot_client=RiotClient(),
            )
        except RiotAPIError as exc:
            return Response(
                exc.to_response(),
                status=exc.http_status,
                headers=exc.response_headers,
            )
        return Response(payload, status=status.HTTP_200_OK)


class TeamImpactView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = TeamImpactRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not settings.RIOT_API_KEY:
            return Response(
                {
                    "error": {
                        "code": "riot_not_configured",
                        "message": "Riot API access is not configured on the server.",
                    }
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            payload = build_team_impact(
                requested=serializer.validated_player,
                queue_id=serializer.validated_data["queueId"],
                match_count=serializer.validated_data["matchCount"],
                riot_client=RiotClient(),
            )
        except RiotAPIError as exc:
            return Response(
                exc.to_response(),
                status=exc.http_status,
                headers=exc.response_headers,
            )
        return Response(payload, status=status.HTTP_200_OK)
