from analytics.serializers import PlayerRequest
from analytics.services import build_comparison
from conftest import make_match_payload
from matches.models import Match


class FakeRiotClient:
    def __init__(self, ids_by_name, payloads):
        self.ids_by_name = ids_by_name
        self.payloads = payloads
        self.detail_calls = []

    def resolve_account(self, *, game_name, tag_line, platform):
        return {
            "puuid": f"puuid-{game_name.lower()}",
            "gameName": game_name,
            "tagLine": tag_line,
        }

    def get_match_ids(self, *, puuid, platform, queue_id, count):
        name = puuid.removeprefix("puuid-").capitalize()
        return self.ids_by_name[name]

    def get_match(self, *, match_id, platform):
        self.detail_calls.append(match_id)
        return self.payloads[match_id]


def request(name):
    return PlayerRequest(game_name=name, tag_line="EUW", platform="euw1")


def payload(match_id, first_name="Alice", second_name="Bob", same_team=False):
    return make_match_payload(
        match_id=match_id,
        first_puuid=f"puuid-{first_name.lower()}",
        first_name=first_name,
        second_puuid=f"puuid-{second_name.lower()}",
        second_name=second_name,
        same_team=same_team,
    )


def test_service_deduplicates_and_caches_match_details(db):
    payloads = {
        "SHARED": payload("SHARED"),
        "ALICE_ONLY": payload("ALICE_ONLY"),
        "BOB_ONLY": payload("BOB_ONLY"),
    }
    client = FakeRiotClient(
        ids_by_name={
            "Alice": ["SHARED", "ALICE_ONLY"],
            "Bob": ["SHARED", "BOB_ONLY"],
        },
        payloads=payloads,
    )

    result = build_comparison(
        players=[request("Alice"), request("Bob")],
        queue_id=420,
        match_count=20,
        riot_client=client,
    )

    assert client.detail_calls == ["SHARED", "ALICE_ONLY", "BOB_ONLY"]
    assert Match.objects.count() == 3
    assert result["players"][0]["summary"]["sampleSize"] == 2
    assert result["directMatches"][0]["matchId"] == "SHARED"

    client.detail_calls.clear()
    build_comparison(
        players=[request("Alice"), request("Bob")],
        queue_id=420,
        match_count=20,
        riot_client=client,
    )

    assert client.detail_calls == []


def test_service_excludes_remakes_from_metric_samples(db):
    remake = payload("REMAKE")
    for participant in remake["info"]["participants"][:5]:
        participant["timePlayed"] = 0
    client = FakeRiotClient(
        ids_by_name={"Alice": ["REMAKE"], "Bob": ["REMAKE"]},
        payloads={"REMAKE": remake},
    )

    result = build_comparison(
        players=[request("Alice"), request("Bob")],
        queue_id=420,
        match_count=10,
        riot_client=client,
    )

    assert result["players"][0]["summary"]["sampleSize"] == 0
    assert result["players"][1]["summary"]["sampleSize"] == 1
