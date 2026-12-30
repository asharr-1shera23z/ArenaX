"""Exercise a full team league in Edge. Oracle rolls back and Mongo synchronization is isolated."""

import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from backend import reports
from backend.tests.live import isolated_mongo

from .browser_smoke import WEB, forward_api, isolated_http, login, shot


def button(page, label):
    return page.get_by_role("button", name=label, exact=True)


def action(page, label, path, fields=None, *, row=None):
    button(page if row is None else row, label).click(timeout=40000)
    dialog = page.get_by_role("dialog")
    for name, value in (fields or {}).items():
        control = dialog.get_by_label(name, exact=True)
        if isinstance(value, tuple):
            control.select_option(value[0])
        else:
            control.fill(str(value))
    with page.expect_response(
        lambda res: (
            res.url.endswith(path) and res.request.method in ("POST", "PUT", "DELETE")
        ),
        timeout=40000,
    ) as response:
        dialog.get_by_role("button", name=label, exact=True).click()
    if not response.value.ok:
        raise AssertionError((label, response.value.status))
    return response.value.json()


def visit_as(page, path, account):
    page.goto(f"{WEB}/login?next={quote(path)}")
    email, password = account
    page.get_by_label("Email address").fill(email)
    page.locator("input[autocomplete=current-password]").fill(password)
    button(page, "Sign in").click()
    expect(page).to_have_url(WEB + path, timeout=40000)


def league_workflow(page):
    identities = {
        "captain_a": 1,
        "captain_b": 6,
        "referee_a": 121,
        "referee_b": 122,
        "reviewer": 123,
    }
    with isolated_http(("ORGANISER", "ADMIN"), identities=identities) as (
        client,
        accounts,
        cur,
    ):
        forward_api(page, client)
        login(page, accounts["ORGANISER"])
        page.get_by_role("link", name="Event studio", exact=True).click()
        button(page, "New tournament").click()
        form = page.get_by_role("dialog")
        tag = uuid4().hex[:8]
        title = "Browser league " + tag
        start = datetime.now(UTC) + timedelta(days=12)
        form.get_by_label("Name", exact=True).fill(title)
        form.get_by_label("Game", exact=True).select_option("1")
        form.get_by_label("Format", exact=True).select_option("LEAGUE")
        form.get_by_label("Competitor type", exact=True).select_option("TEAM")
        form.get_by_label("Platform", exact=True).fill("PC")
        form.get_by_label("Team roster size", exact=True).fill("5")
        form.get_by_label("Entry fee (PKR)", exact=True).fill("1000")
        form.get_by_label("Registration deadline", exact=True).fill(
            (start - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        )
        form.get_by_label("Start time", exact=True).fill(
            start.strftime("%Y-%m-%dT%H:%M")
        )
        with page.expect_response(
            lambda res: (
                res.url.endswith("/api/v1/tournaments") and res.request.method == "POST"
            )
        ) as created:
            button(page, "Create record").click()
        assert created.value.status == 201
        event = created.value.json()["tournament_id"]
        path = f"/tournaments/{event}"
        owner_path = f"/app/events/{event}"
        page.get_by_role("row").filter(has_text=title).get_by_role(
            "link", name="Manage"
        ).click(timeout=40000)
        page.get_by_role("main").get_by_role("link", name="Finance", exact=True).click()
        action(
            page,
            "Add prize allocation",
            path + "/allocations",
            {"Placement": 1, "Amount (PKR)": 2000},
        )

        visit_as(page, owner_path, accounts["ORGANISER"])
        action(page, "Publish tournament", path + "/publish")
        entries = {}
        for team, label in ((1, "captain_a"), (2, "captain_b")):
            visit_as(page, path, accounts[label])
            page.get_by_role("combobox", name="Competitor").select_option(
                label=f"Team #{team}", timeout=35000
            )
            with page.expect_response(
                lambda res: (
                    res.url.endswith(path + "/registrations")
                    and res.request.method == "POST"
                )
            ) as applied:
                button(page, "Submit registration").click()
            assert applied.value.status == 201
            entries[applied.value.json()["registration_id"]] = label
        print(
            "Browser league creation, prize allocation, role sign-in and two team applications passed.",
            flush=True,
        )

        visit_as(page, owner_path, accounts["ORGANISER"])
        for i, rid in enumerate(entries, 1):
            row = page.get_by_role("row").filter(
                has=page.get_by_role("cell", name=str(rid), exact=True)
            )
            action(
                page,
                "Confirm receipt",
                path + f"/registrations/{rid}/confirm",
                {"Amount (PKR)": 1000, "Receipt reference": f"BWL-{tag}-{i}"},
                row=row,
            )
        table = page.get_by_role("table")
        expect(
            table.get_by_role("button", name="Roster Count", exact=False)
        ).to_be_visible(timeout=35000)
        roster_column = (
            table.get_by_role("columnheader").all_text_contents().index("Roster Count")
        )
        expect(
            table.locator("tbody tr").first.get_by_role("cell").nth(roster_column)
        ).to_have_text("5")
        assert (
            cur.execute(
                "select count(*) from registered_roster where tournament_id=:e", e=event
            ).fetchone()[0]
            == 10
        )

        # Move only the synthetic event's deadline inside this rollback-only test session.
        cur.execute(
            "update tournaments set deadline=systimestamp-interval '1' minute where tournament_id=:e",
            e=event,
        )
        action(page, "Generate league fixtures", path + "/seed")
        page.get_by_role("link", name="Manage match").click(timeout=35000)
        mid = int(page.url.rsplit("/", 1)[1])
        match_api = f"/matches/{mid}"
        match_view = f"/app/matches/{mid}"
        for referee in (121, 122):
            action(
                page,
                "Assign referee",
                match_api + f"/referees/{referee}",
                {"Referee": (str(referee),)},
            )
        slots = cur.execute(
            """select slot_no,registration_id from match_participants
                               where match_id=:m order by slot_no""",
            m=mid,
        ).fetchall()

        def open_public_match(account):
            visit_as(page, path, account)
            button(page, "Schedule").click()
            page.get_by_role("link", name=f"Match {mid}", exact=False).click(
                timeout=35000
            )

        for slot, rid in slots:
            open_public_match(accounts[entries[rid]])
            action(page, f"Check in slot {slot}", match_api + f"/slots/{slot}/check-in")
        print(
            "Browser confirmation, frozen rosters, fixture generation, assignment and check-in passed.",
            flush=True,
        )
        visit_as(page, match_view, accounts["referee_a"])
        for game in (1, 2):
            action(
                page,
                "Record game score",
                match_api + f"/games/{game}",
                {"Game number": game, "Slot 1 score": 13, "Slot 2 score": 8},
            )
        action(page, "Submit result", match_api + "/submit")
        visit_as(page, match_view, accounts["referee_b"])
        action(
            page,
            "Verify result",
            match_api + "/verify",
            {"Reason": "Independent score review"},
        )
        open_public_match(accounts[entries[slots[0][1]]])
        dispute = action(
            page,
            "File dispute",
            match_api + "/disputes",
            {"Reason": "Please review the score"},
        )
        case = dispute["dispute_id"]
        case_page = f"/app/cases/{case}"
        visit_as(page, case_page, accounts["ORGANISER"])
        action(
            page,
            "Assign independent reviewer",
            f"/disputes/{case}/reviewer/123",
            {"Referee user ID": 123},
        )
        visit_as(page, case_page, accounts["reviewer"])
        action(
            page,
            "Submit decision",
            f"/disputes/{case}/decision",
            {"Outcome": ("UPHOLD",), "Reason": "Evidence supports the score"},
        )
        # Skip the 30-minute wall-clock delay solely for this new uncommitted fixture.
        cur.execute(
            """update matches set verified_at=systimestamp-interval '31' minute,
                       dispute_deadline=systimestamp-interval '1' minute where match_id=:m""",
            m=mid,
        )
        visit_as(page, match_view, accounts["ORGANISER"])
        finalized = action(page, "Finalize match", match_api + "/finalize")
        assert finalized["tournament_status"] == "COMPLETED"
        page.goto(WEB + path)
        button(page, "Standings").click()
        expect(
            page.get_by_role("heading", name="Official league standings")
        ).to_be_visible(timeout=35000)
        expect(page.get_by_role("table").locator("tbody tr")).to_have_count(2)
        shot(page, "technical-league-standings")
        print(
            "Browser scoring, independent verification, dispute, finalization and official standings passed.",
            flush=True,
        )

        visit_as(page, f"/app/finance/{event}", accounts["ORGANISER"])
        action(
            page,
            "Record prize payout",
            path + "/payouts",
            {
                "Placement": 1,
                "Winning registration ID": slots[0][1],
                "Receipt reference": "BWL-PRIZE-" + tag,
            },
        )
        expect(
            page.locator(".metric")
            .filter(has_text="Gross")
            .get_by_text("Rs 2,000", exact=True)
        ).to_be_visible(timeout=35000)
        expect(
            page.locator(".metric")
            .filter(has_text="Paid Out")
            .get_by_text("Rs 2,000", exact=True)
        ).to_be_visible(timeout=35000)
        shot(page, "technical-league-finance")
        visit_as(page, "/app/analytics", accounts["ADMIN"])
        expect(page.get_by_role("heading", name="Games by map")).to_be_visible(
            timeout=35000
        )
        with isolated_mongo() as (_, target), tempfile.TemporaryDirectory() as folder:
            # Synchronization reads committed baseline via its own Oracle connection.
            with patch.object(reports, "ROOT", Path(folder)):
                (Path(folder) / "evidence").mkdir()
                visit_as(page, "/app/integration", accounts["ADMIN"])
                expect(page.get_by_text("Unverified", exact=True)).to_be_visible(
                    timeout=35000
                )
                assert (
                    action(page, "Synchronize snapshots", "/reports/synchronize")[
                        "state"
                    ]
                    == "VERIFIED"
                )
                expect(page.get_by_text("Verified", exact=True)).to_be_visible(
                    timeout=45000
                )
                assert target.tournament_snapshots.count_documents({}) == 56
                assert target.registration_snapshots.count_documents({}) == 229
        print(
            "Browser payout, updated finance, Mongo analytics and isolated snapshot synchronization passed.",
            flush=True,
        )


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(
            viewport={"width": 1440, "height": 900}, reduced_motion="reduce"
        )
        league_workflow(page)
        browser.close()
