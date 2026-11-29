from datetime import UTC, datetime

from analytics.metrics import (
    LOW_SAMPLE_THRESHOLD,
    Performance,
    TeamTotals,
    _impact_rating,
    build_champion_pool,
    build_comparison_payload,
    summarize_performances,
)
from players.models import Player


def performance(
    *,
    puuid: str,
    match_id: str,
    role: str = "ADC",
    champion_id: int = 145,
    champion_name: str = "Kai'Sa",
    win: bool = True,
    team_id: int = 100,
) -> Performance:
    return Performance(
        match_id=match_id,
        started_at=datetime(2026, 1, 1, tzinfo=UTC),
        game_version="15.22.1.1",
        duration_seconds=1800,
        puuid=puuid,
        champion_id=champion_id,
        champion_name=champion_name,
        team_id=team_id,
        team_position="BOTTOM",
        individual_position="BOTTOM",
        role=role,
        role_source="teamPosition",
        win=win,
        kills=8,
        deaths=2,
        assists=6,
        team_kills=24,
        gold_earned=15000,
        damage_to_champions=25000,
        total_minions_killed=200,
        neutral_minions_killed=10,
        vision_score=20,
        wards_placed=10,
        wards_killed=3,
        control_wards_purchased=2,
        healing=1000,
        healing_to_teammates=500,
        epic_objectives_killed=1,
        time_played_seconds=1800,
    )


def player(puuid: str, name: str) -> Player:
    return Player(
        puuid=puuid,
        game_name=name,
        tag_line="TEST",
        platform="euw1",
        continental_region="europe",
        last_synced_at=datetime(2026, 1, 2, tzinfo=UTC),
    )


def test_summary_uses_player_time_played_and_includes_sample_size():
    result = summarize_performances(
        [
            performance(puuid="one", match_id="A"),
            performance(puuid="one", match_id="B", win=False),
        ]
    )

    assert result["sampleSize"] == 2
    assert result["winRate"] == 50.0
    assert result["averages"]["goldPerMinute"] == 500.0
    assert result["averages"]["damagePerMinute"] == 833.3
    assert result["averages"]["csPerMinute"] == 7.0


def test_champion_pick_share_uses_all_eligible_matches():
    pool = build_champion_pool(
        [
            performance(puuid="one", match_id="A"),
            performance(puuid="one", match_id="B"),
            performance(
                puuid="one",
                match_id="C",
                champion_id=22,
                champion_name="Ashe",
            ),
            performance(
                puuid="one",
                match_id="D",
                champion_id=51,
                champion_name="Caitlyn",
            ),
        ]
    )

    assert pool["eligibleMatches"] == 4
    assert pool["uniqueChampions"] == 3
    assert pool["champions"][0]["pickShare"] == 50.0
    assert pool["topThreePickShare"] == 100.0


def test_same_role_comparison_requires_three_matches_for_both_players():
    first = player("one", "One")
    second = player("two", "Two")
    payload = build_comparison_payload(
        players={"one": first, "two": second},
        performances_by_puuid={
            "one": [performance(puuid="one", match_id="A")] * LOW_SAMPLE_THRESHOLD,
            "two": [performance(puuid="two", match_id="B")] * (LOW_SAMPLE_THRESHOLD - 1),
        },
        queue_id=420,
        requested_match_count=20,
        generated_at=datetime(2026, 1, 2, tzinfo=UTC),
        platform_by_puuid={"one": "euw1", "two": "euw1"},
    )

    assert payload["sameRoleComparisons"] == []
    assert payload["unavailableSameRoleComparisons"][0]["role"] == "ADC"
    assert payload["unavailableSameRoleComparisons"][-1]["role"] is None


def test_three_to_nine_role_matches_are_flagged_as_low_sample():
    first = player("one", "One")
    second = player("two", "Two")
    payload = build_comparison_payload(
        players={"one": first, "two": second},
        performances_by_puuid={
            "one": [performance(puuid="one", match_id="A")] * 3,
            "two": [performance(puuid="two", match_id="B")] * 3,
        },
        queue_id=420,
        requested_match_count=20,
        generated_at=datetime(2026, 1, 2, tzinfo=UTC),
        platform_by_puuid={"one": "euw1", "two": "euw1"},
    )

    assert len(payload["sameRoleComparisons"]) == 1
    assert payload["sameRoleComparisons"][0]["lowSample"] is True
    assert any(warning["code"] == "low_sample_adc" for warning in payload["warnings"])


def test_shared_matches_require_same_team_and_include_impact_rating():
    first = player("one", "One")
    second = player("two", "Two")
    payload = build_comparison_payload(
        players={"one": first, "two": second},
        performances_by_puuid={
            "one": [
                performance(puuid="one", match_id="OPPONENTS", team_id=100),
                performance(puuid="one", match_id="SAME_TEAM", team_id=100),
            ],
            "two": [
                performance(puuid="two", match_id="OPPONENTS", team_id=200),
                performance(puuid="two", match_id="SAME_TEAM", team_id=100),
            ],
        },
        queue_id=420,
        requested_match_count=20,
        generated_at=datetime(2026, 1, 2, tzinfo=UTC),
        platform_by_puuid={"one": "euw1", "two": "euw1"},
        team_totals_by_match_team={
            ("SAME_TEAM", 100): TeamTotals(100_000, 70_000, 100, 10),
        },
    )

    assert [match["matchId"] for match in payload["sharedMatches"]] == ["SAME_TEAM"]
    shared = payload["sharedMatches"][0]
    assert shared["win"] is True
    assert shared["teamId"] == 100
    assert all(0 <= player["impactRating"] <= 100 for player in shared["players"])
    assert set(shared["players"][0]["impactBreakdown"]) == {
        "killParticipation",
        "damageShare",
        "goldShare",
        "visionShare",
        "survival",
    }
    assert "same team" in payload["methodology"]["sharedMatchDefinition"]


def test_impact_rating_is_role_aware():
    totals = TeamTotals(100_000, 70_000, 100, 10)

    adc_rating, _ = _impact_rating(
        performance(puuid="one", match_id="ROLE", role="ADC"),
        totals,
    )
    support_rating, _ = _impact_rating(
        performance(puuid="one", match_id="ROLE", role="SUPPORT"),
        totals,
    )

    assert adc_rating != support_rating
