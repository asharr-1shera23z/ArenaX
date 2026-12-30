"""Operational desk tests with rollback-only Oracle and an isolated MongoDB target."""

import secrets
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from backend import reports
from backend.main import app
from backend.tests.live import harness


def desks():
    with harness() as (cur, call, login):
        uid = lambda name: cur.execute(
            "select min(user_id) from user_roles join roles using(role_id) where role_name=:n",
            n=name,
        ).fetchone()[0]
        admin, owner, player, second = [login(k) for k in (uid("ADMIN"), 116, 1, 2)]
        name = "Desk " + secrets.token_hex(4)
        get = lambda path, who: call("GET", path, token=who)
        post = lambda path, data, who, status=200: call("POST", path, status, who, data)

        def put(path, data, who):
            return call("PUT", path, token=who, data=data)

        team = post("/teams", {"name": name}, player, 201)["team_id"]
        call("PATCH", f"/teams/{team}", token=player, data={"name": name + " B"})
        post(f"/teams/{team}/activate", {}, player)
        post(f"/teams/{team}/invites/2", {}, player)
        post(f"/teams/{team}/join", {}, second)
        assert len(get(f"/teams/{team}/roster", player)["items"]) == 2
        call("DELETE", f"/teams/{team}/roster/2", token=second)
        post("/players/2/bans", {"reason": "Test"}, admin, 201)
        assert not get("/me/eligibility", second)["eligible"]
        call("PATCH", "/me", token=player, data={"display_name": "Temporary name"})
        assert get("/me/competitors", player)["items"]
        assert get("/referees", owner)["items"]
        assert get("/me/disputes", admin)["items"]
        assert post("/demonstrations/retire-unused-teams", {}, admin)["rolled_back"]
        assert get("/admin/users", admin)["items"]
        post(
            "/admin/users/2/roles",
            {"role_name": "REFEREE", "qualification": "Test"},
            admin,
        )
        assert "REFEREE" in get("/me", second)["roles"]
        put("/admin/users/2/status/DISABLED", {}, admin)
        call("GET", "/me", 401, second)
        get("/audit", admin)
        get("/me/activity", player)
        print(
            "Team invitations, profile, bans, admin grant, disable, audit and rollback-only demonstration passed.",
            flush=True,
        )
        venue = post(
            "/venues", {"name": name, "city": "Lahore", "capacity": 1}, admin, 201
        )["venue_id"]
        start = datetime.now(UTC) + timedelta(days=3)
        event = post(
            "/tournaments",
            dict(
                name=name,
                title_id=1,
                venue_id=venue,
                format="SINGLE_ELIM",
                entry_type="SOLO",
                modality="LAN",
                ticket_capacity=1,
                capacity=2,
                roster_size=1,
                fee_paisa=0,
                deadline=start.isoformat(),
                start_at=(start + timedelta(days=1)).isoformat(),
            ),
            owner,
            201,
        )["tournament_id"]
        post(f"/tournaments/{event}/publish", {}, owner)
        ticket = {
            "amount_paisa": 100,
            "reference": "T-" + secrets.token_hex(8),
            "buyer_id": 1,
        }
        post(f"/tournaments/{event}/tickets", ticket, owner, 201)
        post(
            f"/tournaments/{event}/tickets", dict(ticket, reference="FULL"), owner, 409
        )
        cid = cur.execute(
            "select competitor_id from competitors where player_id=1"
        ).fetchone()[0]
        rid = post(
            f"/tournaments/{event}/registrations", {"competitor_id": cid}, player, 201
        )["registration_id"]
        sid, suser = cur.execute(
            "select sponsor_id,user_id from sponsor_users fetch first 1 row only"
        ).fetchone()
        funding = post(
            "/sponsorships",
            {"sponsor_id": sid, "registration_id": rid, "amount_paisa": 5000},
            login(suser),
            201,
        )
        post(
            f"/tournaments/{event}/sponsorships/{funding['sponsorship_id']}/approve",
            {},
            owner,
        )
        post(f"/tournaments/{event}/registrations/{rid}/withdraw", {}, player)
        print(
            "LAN ticket capacity, sponsorship ownership, approval and withdrawal passed.",
            flush=True,
        )
        # Isolate Mongo writes with a uniquely named local database and copy its real validator definitions.
        original = app.state.mongo
        assert original.client.address[0] in ("localhost", "127.0.0.1", "::1")
        isolated_name = "arenax_api_test_" + secrets.token_hex(12)
        assert isolated_name not in original.client.list_database_names()
        tmp = original.client[isolated_name]
        import tempfile
        from pathlib import Path

        try:
            for c in original.list_collections():
                tmp.create_collection(c["name"], **c["options"])
                for index, props in original[c["name"]].index_information().items():
                    if index != "_id_":
                        tmp[c["name"]].create_index(
                            props["key"], name=index, unique=props.get("unique", False)
                        )
            app.state.mongo = tmp
            with (
                tempfile.TemporaryDirectory() as folder,
                patch.object(reports, "ROOT", Path(folder)),
            ):
                (Path(folder) / "evidence").mkdir()
                assert (
                    get("/reports/integration-status", admin)["state"] == "UNVERIFIED"
                )
                post("/reports/synchronize", {}, admin)
                assert get("/reports/integration-status", admin)["state"] == "VERIFIED"
                tmp.tournament_snapshots.update_one(
                    {}, {"$set": {"name": "Test drift"}}
                )
                assert (
                    get("/reports/integration-status", admin)["state"]
                    == "STALE_OR_DRIFTED"
                )
            report = original.match_telemetry.find_one({"title": "Valorant"})
            body = {
                "game_no": report["game_no"],
                "revision_no": report["result_revision"],
                "map": report["map"],
                "players": report["players"],
            }
            post(f"/matches/{report['match_id']}/telemetry", body, admin, 201)
            post(f"/matches/{report['match_id']}/telemetry", body, admin, 409)
            # Only the private transaction changes the case status to exercise an open evidence window.
            case, actor = cur.execute(
                "select dispute_id,raised_by from disputes fetch first 1 row only"
            ).fetchone()
            cur.execute("update disputes set status='OPEN' where dispute_id=:c", c=case)
            token = login(actor)
            post(
                f"/disputes/{case}/evidence",
                {
                    "evidence_type": "LOG",
                    "checksum": "a" * 64,
                    "file_key": "test-only-key",
                },
                token,
                201,
            )
            assert (
                "file_ref" not in get(f"/disputes/{case}/evidence", token)["items"][0]
            )
        finally:
            app.state.mongo = original
            original.client.drop_database(isolated_name)
        print(
            "Isolated MongoDB sync, drift, telemetry and case evidence passed.",
            flush=True,
        )


if __name__ == "__main__":
    desks()
