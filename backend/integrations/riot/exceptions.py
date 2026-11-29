class RiotAPIError(Exception):
    code = "riot_api_error"
    public_message = "Riot services could not complete the request."
    http_status = 502

    def __init__(self, *, retry_after: int | None = None):
        super().__init__(self.public_message)
        self.retry_after = retry_after

    @property
    def response_headers(self) -> dict[str, str]:
        if self.retry_after is None:
            return {}
        return {"Retry-After": str(self.retry_after)}

    def to_response(self) -> dict:
        return {
            "error": {
                "code": self.code,
                "message": self.public_message,
                "retryAfterSeconds": self.retry_after,
            }
        }


class RiotAccountNotFound(RiotAPIError):
    code = "riot_account_not_found"
    public_message = "One or both Riot IDs could not be found on the selected platform."
    http_status = 404

    def __init__(self, *, missing_players: list[dict[str, object]] | None = None):
        super().__init__()
        self.missing_players = missing_players or []
        if self.missing_players:
            details = "; ".join(
                (f"Player {int(item['index']) + 1} — {item['riotId']} ({item['platform']})")
                for item in self.missing_players
            )
            self.public_message = f"Riot IDs not found: {details}."

    def to_response(self) -> dict:
        response = super().to_response()
        if self.missing_players:
            response["error"]["missingPlayers"] = self.missing_players
        return response


class RiotTimelineNotFound(RiotAPIError):
    code = "riot_timeline_not_found"
    public_message = "Match timeline data is not available for this match."
    http_status = 404


class RiotForbidden(RiotAPIError):
    code = "riot_access_forbidden"
    public_message = "Riot rejected the server's API credentials."
    http_status = 503


class RiotRateLimited(RiotAPIError):
    code = "riot_rate_limited"
    public_message = "Riot's rate limit was reached. Wait before trying again."
    http_status = 429


class RiotUnavailable(RiotAPIError):
    code = "riot_unavailable"
    public_message = "Riot services are temporarily unavailable. Try again shortly."
    http_status = 503


class RiotMalformedPayload(RiotAPIError):
    code = "riot_malformed_payload"
    public_message = "Riot returned data that could not be safely interpreted."
    http_status = 502
