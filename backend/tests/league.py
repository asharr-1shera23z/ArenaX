"""Deterministic scheduler and live Oracle league lifecycle. Every write is rolled back."""

from datetime import UTC, datetime, timedelta
from itertools import combinations
from uuid import uuid4

from backend.league import rounds_for, table_for

from .live import harness


def test_pairs_and_standings():
    for size in (2, 3, 4, 5, 256):
        entries = list(range(1, size + 1))
        rounds = list(rounds_for(entries))
        assert len(rounds) == size - 1 + size % 2
        pairs = [tuple(sorted(pair)) for rnd in rounds for pair in rnd]
        assert sorted(pairs) == list(combinations(entries, 2))
        for rnd in rounds:
            roster = [entry for pair in rnd for entry in pair]
            assert len(roster) == len(set(roster))

    entries = [
        {"registration_id": rid, "competitor_id": rid, "placement": None}
        for rid in (1, 2, 3)
    ]
    cyclic = [
        {
            "entry_a": 1,
            "entry_b": 2,
            "status": "FINALIZED",
            "best_of": 3,
            "winner": 1,
            "games_a": 2,
            "games_b": 0,
        },
        {
            "entry_a": 2,
            "entry_b": 3,
            "status": "FINALIZED",
            "best_of": 3,
            "winner": 2,
            "games_a": 2,
            "games_b": 1,
        },
        {
            "entry_a": 3,
            "entry_b": 1,
            "status": "FINALIZED",
            "best_of": 3,
            "winner": 3,
            "games_a": 2,
            "games_b": 0,
        },
    ]
    ranking, done = table_for(entries, cyclic)
    assert done and [r["registration_id"] for r in ranking] == [3, 1, 2]
    assert all(r["points"] == 3 for r in ranking)
    duplicate_ranking, duplicate_done = table_for(entries, cyclic + cyclic[:1])
    assert not duplicate_done and duplicate_ranking == ranking
    assert not table_for(entries, cyclic[:-1])[1]
    print(
        "Round-robin pair coverage, odd fields, 256 entrants, ties and incomplete schedules passed.",
        flush=True,
    )


def live():
    test_pairs_and_standings()
    with harness() as (cur, call, login):
        owner, wrong_owner = login(116), login(106)
        refs = {key: login(key) for key in (121, 122, 123)}
        players = {key: login(key) for key in (1, 2, 3)}
        tag = uuid4().hex[:8]
        start = datetime.now(UTC) + timedelta(days=9)
        draft = {
            "name": f"Rollback League {tag}",
            "title_id": 1,
            "format": "LEAGUE",
            "entry_type": "SOLO",
            "modality": "ONLINE",
            "platform": "PC",
            "capacity": 4,
            "roster_size": 1,
            "fee_paisa": 100000,
            "deadline": (start - timedelta(days=1)).isoformat(),
            "start_at": start.isoformat(),
        }
        event = call("POST", "/tournaments", 201, owner, draft)["tournament_id"]
        path = f"/tournaments/{event}"
        call(
            "POST",
            path + "/allocations",
            201,
            owner,
            {"placement": 1, "amount_paisa": 220000},
        )
        call("POST", path + "/publish", token=owner)
        call("POST", path + "/seed", 403, wrong_owner)
        call("POST", path + "/seed", 409, owner)
        entries = {}
        for pid, token in players.items():
            (cid,) = cur.execute(
                "select competitor_id from competitors where player_id=:u", u=pid
            ).fetchone()
            entry = call(
                "POST", path + "/registrations", 201, token, {"competitor_id": cid}
            )
            rid = entry["registration_id"]
            call(
                "POST",
                path + f"/registrations/{rid}/confirm",
                token=owner,
                data={"amount_paisa": 100000, "reference": f"LEAG-{tag}-{pid}"},
            )
            entries[rid] = token
        cur.execute(
            "update tournaments set deadline=systimestamp-interval '1' minute where tournament_id=:e",
            e=event,
        )
        for _ in range(2):
            assert call("POST", path + "/seed", token=owner)["status"] == "IN_PROGRESS"
        bracket = call("GET", path + "/bracket")
        assert (
            len(bracket["matches"]) == 3
            and len(bracket["slots"]) == 6
            and not bracket["links"]
        )
        assert (
            len(bracket["stages"]) == 1 and bracket["stages"][0]["format"] == "LEAGUE"
        )
        assert not call("GET", path + "/leaderboard")["official"]
        # An archived event can have recorded placements without a complete fixture history.
        cur.execute("savepoint archived_league")
        recorded = next(iter(entries))
        cur.execute(
            "update registrations set placement=1 where registration_id=:r", r=recorded
        )
        cur.execute(
            "update tournaments set status='COMPLETED' where tournament_id=:e", e=event
        )
        archive = call("GET", path + "/leaderboard")
        assert set(archive) == {"items"}
        assert [
            (row["registration_id"], row["placement"]) for row in archive["items"]
        ] == [(recorded, 1)]
        cur.execute("rollback to archived_league")
        call("POST", path + "/settle", 409, owner)
        clash = bracket["matches"][0]["scheduled_at"]
        second = bracket["matches"][1]["match_id"]
        call(
            "PUT",
            f"/matches/{second}/schedule",
            409,
            owner,
            {"scheduled_at": clash, "best_of": 3},
        )
        print(
            "Owner-only seed, deadline gate, fixture retry, slots, archived placements and schedule conflict passed.",
            flush=True,
        )

        for i, fixture in enumerate(bracket["matches"]):
            mid = fixture["match_id"]
            match_path = f"/matches/{mid}"
            for key in (121, 122):
                call("PUT", match_path + f"/referees/{key}", token=owner)
            slots = [s for s in bracket["slots"] if s["match_id"] == mid]
            for slot in slots:
                call(
                    "PUT",
                    match_path + f"/slots/{slot['slot_no']}/check-in",
                    token=entries[slot["registration_id"]],
                )
            for game in (1, 2):
                call(
                    "PUT",
                    match_path + f"/games/{game}",
                    token=refs[121],
                    data={"score_a": 13, "score_b": 7},
                )
            call("POST", match_path + "/submit", token=refs[121])
            call(
                "POST",
                match_path + "/verify",
                403,
                refs[121],
                {"reason": "Same official"},
            )
            call(
                "POST",
                match_path + "/verify",
                token=refs[122],
                data={"reason": "Independent review"},
            )
            if i == 0:
                case = call(
                    "POST",
                    match_path + "/disputes",
                    201,
                    entries[slots[0]["registration_id"]],
                    {"reason": "Recheck score"},
                )["dispute_id"]
                call("POST", path + "/settle", 409, owner)
                call("PUT", f"/disputes/{case}/reviewer/123", token=owner)
                call(
                    "POST",
                    f"/disputes/{case}/decision",
                    token=refs[123],
                    data={"outcome": "UPHOLD", "reason": "Matches score record"},
                )
            call("POST", match_path + "/finalize", 409, owner)
            cur.execute(
                """update matches set verified_at=systimestamp-interval '31' minute,
                           dispute_deadline=systimestamp-interval '1' minute where match_id=:m""",
                m=mid,
            )
            final = call("POST", match_path + "/finalize", token=owner)
            assert final["tournament_status"] == (
                "COMPLETED" if i == 2 else "IN_PROGRESS"
            )

        ranking = call("GET", path + "/leaderboard")
        assert ranking["official"] and ranking["complete"]
        assert [r["placement"] for r in ranking["items"]] == [1, 2, 3]
        assert sum(r["wins"] for r in ranking["items"]) == 3
        winner = ranking["items"][0]["registration_id"]
        assert call("POST", path + "/settle", token=owner)["status"] == "COMPLETED"
        payout = {
            "placement": 1,
            "registration_id": winner,
            "reference": "LG-PRIZE-" + tag,
        }
        for _ in range(2):
            call("POST", path + "/payouts", 201, owner, payout)
        call(
            "POST",
            path + "/payouts",
            409,
            owner,
            dict(payout, reference="CONFLICT-" + tag),
        )
        assert call("POST", path + "/settle", token=owner)["status"] == "SETTLED"
        report = call("GET", path + "/finance", token=owner)
        assert report["summary"]["gross_paisa"] == 300000
        assert (
            report["summary"]["paid_out_paisa"] == 220000
            and len(report["payouts"]) == 1
        )
        (count,) = cur.execute(
            """select count(*) from audit_events
                                 where entity_type='EVENT' and entity_id=:e and action_name='LEAGUE_SETTLE'""",
            e=event,
        ).fetchone()
        assert count == 1
        print(
            "Verified results, dispute gate, automatic placements, settlement retry and single ledger payout passed.",
            flush=True,
        )


if __name__ == "__main__":
    live()
