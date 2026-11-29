import pytest

from conftest import make_match_payload
from integrations.riot.exceptions import RiotMalformedPayload
from integrations.riot.parser import normalize_role, parse_match


@pytest.mark.parametrize(
    ("team_position", "individual_position", "expected"),
    [
        ("BOTTOM", "MIDDLE", ("ADC", "teamPosition")),
        ("UTILITY", "BOTTOM", ("SUPPORT", "teamPosition")),
        ("", "MIDDLE", ("MID", "individualPosition")),
        ("Invalid", "TOP", ("TOP", "individualPosition")),
        ("", "", ("UNKNOWN", "unavailable")),
    ],
)
def test_normalize_role_uses_team_position_first(team_position, individual_position, expected):
    assert normalize_role(team_position, individual_position) == expected


def test_parse_match_normalizes_participant_and_team_stats(match_payload):
    parsed = parse_match(match_payload)

    assert parsed.match_id == "EUW1_123456789"
    assert parsed.queue_id == 420
    assert parsed.duration_seconds == 1810
    assert len(parsed.participants) == 10
    assert parsed.participants[0].role == "ADC"
    assert parsed.participants[1].team_kills == 28
    assert parsed.participants[5].epic_objectives_killed == 1
    assert parsed.participants[0].participant_id == 1
    assert parsed.participants[0].shielding_to_teammates == 600
    assert parsed.participants[0].cc_time_seconds == 25
    assert parsed.participants[0].turret_takedowns == 2


def test_parse_match_rejects_missing_required_stats():
    payload = make_match_payload(match_id="EUW1_BAD")
    del payload["info"]["participants"][0]["goldEarned"]

    with pytest.raises(RiotMalformedPayload):
        parse_match(payload)


def test_parse_match_tolerates_zero_time_played_for_later_filtering():
    payload = make_match_payload(match_id="EUW1_REMAKE")
    payload["info"]["participants"][0]["timePlayed"] = 0

    parsed = parse_match(payload)

    assert parsed.participants[0].time_played_seconds == 0
