"""Exercise real routes under a session-level rollback. Mongo reads use the live database."""

import secrets
from datetime import UTC, datetime, timedelta

from .live import harness


def workflows():
    with harness() as (cur, call, login):
        user_id = lambda name: cur.execute(
            "select min(user_id) from user_roles join roles using(role_id) where role_name=:n",
            n=name,
        ).fetchone()[0]
        admin, owner, player, other = (
            login(i) for i in (user_id("ADMIN"), 116, 1, 106)
        )
        ref1, ref2, independent = (login(i) for i in (121, 122, 123))
        post = lambda path, data, who, status=200: call("POST", path, status, who, data)
        get = lambda path, who=None: call("GET", path, token=who)
        put = lambda path, data, who: call("PUT", path, token=who, data=data)
        suffix = secrets.token_hex(4)
        start = datetime.now(UTC) + timedelta(days=4)
        tour = dict(
            name="HTTP Cup " + suffix,
            title_id=1,
            format="SINGLE_ELIM",
            entry_type="SOLO",
            modality="ONLINE",
            platform="PC",
            capacity=4,
            roster_size=1,
            fee_paisa=100000,
            deadline=start.isoformat(),
            start_at=(start + timedelta(days=1)).isoformat(),
        )
        for name, key, body, who, draft in [
            (
                "venues",
                "venue_id",
                dict(name="HTTP venue", city="Lahore", capacity=90),
                admin,
                False,
            ),
            (
                "game-titles",
                "title_id",
                dict(name="HTTP game " + suffix, publisher="Studio"),
                admin,
                False,
            ),
            ("teams", "team_id", dict(name="HTTP team " + suffix), player, True),
            ("tournaments", "tournament_id", tour, owner, True),
        ]:
            record = post("/" + name, body, who, 201)
            path = f"/{name}/{record[key]}"
            if draft:
                assert record[key] in [
                    r[key] for r in get("/me/" + name + "?sort=desc", who)["items"]
                ]
                call("GET", path, 404)
            else:
                assert get(path)[key] == record[key]
            put(path, dict(body, name=body["name"] + " B"), who)
            assert call("DELETE", path, token=who)["deleted"] == record[key]
            call("GET", path, 404)
        call("DELETE", "/game-titles/1", 409, admin)
        print(
            "Four CRUD flows, draft visibility and FK-protected deletion passed.",
            flush=True,
        )
        event = post("/tournaments", tour, owner, 201)["tournament_id"]
        root = f"/tournaments/{event}"
        post(root + "/publish", {}, other, 403)
        post(
            root + "/allocations", {"placement": 1, "amount_paisa": 200000}, owner, 201
        )
        post(root + "/publish", {}, owner)
        cancellation = post(
            "/tournaments", dict(tour, name=tour["name"] + " cancel"), owner, 201
        )["tournament_id"]
        assert (
            post(f"/tournaments/{cancellation}/cancel", {}, owner)["status"]
            == "CANCELLED"
        )
        p2 = login(2)
        entries = []
        for uid, token in [(1, player), (2, p2)]:
            cid = cur.execute(
                "select competitor_id from competitors where player_id=:u", u=uid
            ).fetchone()[0]
            rid = post(root + "/registrations", {"competitor_id": cid}, token, 201)[
                "registration_id"
            ]
            entries.append(rid)
            confirm = root + f"/registrations/{rid}/confirm"
            payment = {"amount_paisa": 100000, "reference": f"API-{suffix}-{uid}"}
            post(confirm, dict(payment, amount_paisa=1), owner, 409)
            post(confirm, payment, owner)
            post(confirm, payment, owner)
            if uid == 1:
                snapshot = get(root + "/finance", owner)["summary"]
                assert (
                    snapshot["confirmed_count"] == 1
                    and snapshot["gross_paisa"] == 100000
                )
                post(root + "/cancel", {}, owner, 409)
        ledger = get(root + "/finance", owner)
        assert (
            ledger["summary"]["confirmed_count"] == 2
            and ledger["summary"]["gross_paisa"] == 200000
        )
        pid = ledger["payments"][0]["payment_id"]
        refund = {"reference": "REF-" + suffix, "amount_paisa": 25000, "reason": "Test"}
        post(root + f"/payments/{pid}/refunds", refund, owner, 201)
        post(
            root + f"/payments/{pid}/refunds",
            dict(refund, amount_paisa=100000),
            owner,
            409,
        )
        # Advance only the synthetic event's clock inside the uncommitted test transaction.
        cur.execute(
            "update tournaments set deadline=systimestamp-interval '1' minute where tournament_id=:e",
            e=event,
        )
        post(root + "/seed", {}, owner)
        bracket = get(root + "/bracket")
        mid = bracket["matches"][0]["match_id"]
        m = f"/matches/{mid}"
        for ref in (121, 122):
            put(m + f"/referees/{ref}", {}, owner)
        for s in bracket["slots"]:
            put(
                m + f"/slots/{s['slot_no']}/check-in",
                {},
                player if s["registration_id"] == entries[0] else p2,
            )
        for game in (1, 2):
            put(m + f"/games/{game}", {"score_a": 13, "score_b": 6}, ref1)
        post(m + "/submit", {}, ref1)
        post(m + "/verify", {"reason": "Review"}, ref1, 403)
        post(m + "/verify", {"reason": "Independent review"}, ref2)
        case = post(m + "/disputes", {"reason": "Review score"}, player, 201)[
            "dispute_id"
        ]
        decision = {"outcome": "UPHOLD", "reason": "Scores confirmed"}
        post(f"/disputes/{case}/decision", decision, ref1, 403)
        put(f"/disputes/{case}/reviewer/123", {}, owner)
        post(f"/disputes/{case}/decision", decision, independent)
        post(m + "/finalize", {}, owner, 409)
        cur.execute(
            """update matches set verified_at=systimestamp-interval '31' minute,
                       dispute_deadline=systimestamp-interval '1' minute where match_id=:m""",
            m=mid,
        )
        post(m + "/finalize", {}, owner)
        winner = get(root + "/leaderboard")["items"][0]["registration_id"]
        post(
            root + "/payouts",
            {"placement": 1, "registration_id": winner, "reference": "PAY-" + suffix},
            owner,
            201,
        )
        assert get(root + "/finance", owner)["summary"]["paid_out_paisa"] == 200000
        assert get(root)["status"] == "SETTLED"
        print(
            "Entry, receipt retry, refunds, seeding, two check-ins, two referees, dispute, finalization and payout passed.",
            flush=True,
        )
        assert get("/dashboard", owner)["statuses"]
        assert get("/analytics/performance", player)["maps"]
        assert get("/reports/integration-status", admin)["state"] == "VERIFIED"
        print(
            "Live dashboards, analytics and current snapshot verification passed.",
            flush=True,
        )


if __name__ == "__main__":
    workflows()
