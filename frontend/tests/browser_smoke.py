"""Run Playwright against Vite. Protected writes use the actual API with Oracle rollback."""
import argparse
import secrets
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import expect, sync_playwright

from backend.auth import hasher
from backend.db import transaction
from backend.main import app

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / "evidence/frontend"
WEB = "http://127.0.0.1:5173"


def shot(page, label):
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{label}.png"), animations="disabled", full_page=True)


def public(page):
    page.goto(WEB)
    expect(page.get_by_role("heading", name="ENTER THE ARENA.")).to_be_visible()
    expect(page.get_by_text("Finalized matches", exact=True)).to_be_visible()
    expect(page.locator(".stat strong").first).not_to_have_text("—")
    expect(page.locator("#competitions .loading")).to_have_count(0, timeout=20000)
    shot(page, "landing-dark")
    page.get_by_role("button", name="Switch to light theme").click()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    expect(page.get_by_role("heading", name="Featured tournaments")).to_be_visible()
    expect(page.locator(".stat strong").first).not_to_have_text("—")
    expect(page.locator("#competitions .loading")).to_have_count(0, timeout=20000)
    shot(page, "landing-light")
    page.get_by_role("link", name="Explore tournaments").click()
    page.get_by_role("combobox", name="Filter format").select_option("LEAGUE")
    expect(page.locator(".event-card")).to_have_count(1, timeout=20000)
    expect(page.locator(".event-card")).to_contain_text("League")
    shot(page, "tournament-explorer")
    page.goto(WEB + "/tournaments/1")
    expect(page.locator(".bracket-match").first).to_be_visible(timeout=20000)
    page.get_by_role("button", name="Zoom in").click()
    expect(page.locator(".bracket-canvas")).to_have_css("transform", "matrix(1.1, 0, 0, 1.1, 0, 0)")
    shot(page, "tournament-bracket")
    page.get_by_role("button", name="Prizes").click()
    expect(page.get_by_role("table")).to_contain_text("1,800", timeout=20000)
    for width in (1920, 1440, 1366, 1024, 768, 390):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(WEB)
        expect(page.locator(".stat strong").first).not_to_have_text("—", timeout=15000)
        assert page.evaluate("document.documentElement.scrollWidth") <= width, width
    page.get_by_role("button", name="Open navigation").click()
    expect(page.get_by_role("navigation", name="Mobile navigation")).to_be_visible()
    shot(page, "landing-mobile-light")
    page.get_by_role("button", name="Switch to dark theme").click()
    shot(page, "landing-mobile-dark")
    page.goto(WEB+"/signup")
    expect(page.get_by_role("heading", name="Join the arena")).to_be_visible()
    page.get_by_role("button", name="Show password").click()
    expect(page.locator("input[autocomplete=new-password]")).to_have_attribute("type", "text")
    shot(page, "signup-mobile")
    page.goto(WEB+"/app/query")
    expect(page.get_by_role("heading", name="Welcome back")).to_be_visible()
    shot(page, "login-mobile")
    print("Live public API, format filter, stages, prize projection, theme persistence, mobile navigation and six widths passed.", flush=True)


@contextmanager
def isolated_http(roles=("ADMIN","PLAYER","ORGANISER","REFEREE"), *, newest=False, identities=None):
    with TestClient(app, raise_server_exceptions=False) as client, app.state.pool.acquire() as conn:
        cur = conn.cursor()
        cur.execute("alter session set time_zone='+00:00'")

        def transaction_for_test():
            with conn.cursor() as scoped:
                scoped.execute("savepoint browser_request")
                try:
                    yield scoped
                except BaseException:
                    scoped.execute("rollback to browser_request")
                    raise

        try:
            app.dependency_overrides[transaction] = transaction_for_test
            password = secrets.token_urlsafe(20)
            hashed = hasher.hash(password)
            accounts = {}
            for role in roles:
                direction = "desc" if newest else "asc"
                uid,email = cur.execute(f"""select u.user_id,u.email from users u join user_roles ur
                    on ur.user_id=u.user_id join roles r on r.role_id=ur.role_id where r.role_name=:r
                    order by u.user_id {direction} fetch first 1 row only""", r=role).fetchone()
                accounts[role] = (uid, email)
            for label, uid in (identities or {}).items():
                email, = cur.execute("select email from users where user_id=:u",u=uid).fetchone()
                accounts[label] = (uid,email)
            for uid in {value[0] for value in accounts.values()}:
                cur.execute("update users set password_hash=:h where user_id=:u",h=hashed,u=uid)
            yield client, {label:(email,password) for label,(_,email) in accounts.items()}, cur
        finally:
            app.dependency_overrides.pop(transaction,None)
            conn.rollback()


def forward_api(page, client):
    def forward(route):
        request = route.request
        url = urlsplit(request.url)
        target = url.path+("?" + url.query if url.query else "")
        headers = {k:v for k,v in request.headers.items() if k in ("authorization","content-type")}
        result = client.request(request.method,target,headers=headers,content=request.post_data)
        route.fulfill(status=result.status_code,body=result.content,content_type="application/json")
    page.route("**/api/v1/**", forward)


def login(page, account):
    page.goto(WEB+"/login")
    email,password=account
    page.get_by_label("Email address").fill(email)
    page.locator("input[autocomplete=current-password]").fill(password)
    page.get_by_role("button",name="Sign in",exact=True).click()
    expect(page.get_by_role("heading",name="Welcome,",exact=False)).to_be_visible(timeout=30000)


def secure(page):
    with isolated_http() as (client, accounts, _):
        def click_link(label):
            page.get_by_role("navigation").get_by_role("link", name=label, exact=True).click()

        def crud(nav,name,details=None):
            click_link(nav)
            page.get_by_role("button",name="New "+name).click()
            dialog=page.get_by_role("dialog")
            title="Browser "+secrets.token_hex(4)
            dialog.get_by_label("Name",exact=True).fill(title)
            if details:
                details(dialog)
            dialog.get_by_role("button",name="Create record").click()
            expect(page.get_by_text("Record saved.",exact=True)).to_be_visible(timeout=35000)
            row=page.get_by_role("row").filter(has_text=title)
            expect(row).to_be_visible(timeout=30000)
            row.get_by_role("button",name="View",exact=True).click()
            expect(page.get_by_role("dialog").get_by_role("table")).to_contain_text(title,timeout=20000)
            page.get_by_role("button",name="Close dialog").click()
            row.get_by_role("button",name="Edit",exact=True).click()
            page.get_by_role("dialog").get_by_label("Name",exact=True).fill(title+" edit")
            page.get_by_role("button",name="Save changes").click()
            expect(row).to_contain_text(title+" edit",timeout=30000)
            row.get_by_role("button",name="Delete",exact=True).click()
            page.get_by_role("button",name="Confirm deletion").click()
            expect(page.get_by_text("Record deleted.",exact=True)).to_be_visible(timeout=25000)
            expect(row).to_have_count(0,timeout=25000)

        forward_api(page,client)
        login(page,accounts["ADMIN"])
        shot(page,"dashboard-admin-dark")
        crud("Game titles","game title")
        def venue(dialog):
            dialog.get_by_label("City",exact=True).fill("Lahore")
            dialog.get_by_label("Venue capacity",exact=True).fill("70")
        crud("Venues","venue",venue)
        click_link("Query Center")
        catalog=page.get_by_label("Filter query catalog")
        expect(catalog).to_be_visible(timeout=25000)
        shot(page,"query-center-dark")
        for n in range(1,61):
            qid=f"Q{n:02}"
            catalog.fill(qid)
            page.get_by_role("button",name=qid,exact=False).filter(has_text=qid).click()
            with page.expect_response(lambda r: r.url.endswith(f"/queries/{qid}/run"), timeout=30000) as response:
                page.get_by_role("button", name="Execute query").click()
            assert response.value.ok and response.value.json()["query_id"]==qid, qid
            expect(page.get_by_role("heading",name="Results",exact=True)).to_be_visible(timeout=15000)
        page.get_by_role("button",name="Switch to light theme").click()
        shot(page,"query-center-light")
        click_link("Integration")
        expect(page.get_by_text("Gross PKR Paisa",exact=False).first).to_be_visible(timeout=45000)
        shot(page,"integration-light")
        click_link("Performance")
        expect(page.get_by_role("heading",name="Games by map")).to_be_visible(timeout=25000)
        shot(page,"analytics-light")
        page.get_by_role("button",name="Sign out").click()
        login(page,accounts["PLAYER"])
        expect(page.get_by_role("link", name="Query Center")).to_have_count(0)
        crud("My teams","team")
        click_link("My teams")
        shot(page,"teams-light")
        page.get_by_role("button",name="Sign out").click()
        login(page,accounts["ORGANISER"])
        def event(dialog):
            dialog.get_by_label("Game",exact=True).select_option("1")
            dialog.get_by_label("Platform",exact=True).fill("PC")
            dialog.get_by_label("Registration deadline").fill("2032-05-01T12:00")
            dialog.get_by_label("Start time").fill("2032-05-02T12:00")
        crud("Event studio","tournament",event)
        click_link("Event studio")
        shot(page,"event-studio-light")
        click_link("Finance")
        page.get_by_role("link",name="Open finance").first.click()
        expect(page.get_by_role("heading",name="Ledger totals (PKR)")).to_be_visible(timeout=25000)
        shot(page,"finance-light")
        print("Browser login/logout, role-aware navigation, four CRUD families, all 60 Query Center executions, finance, analytics and integration passed.",flush=True)


def entry_and_receipt(page):
    with isolated_http(("ORGANISER",), newest=True) as (client,accounts,_):
        forward_api(page,client)
        login(page,accounts["ORGANISER"])
        page.get_by_role("link",name="Event studio",exact=True).click()
        page.get_by_role("button",name="New tournament").click()
        form=page.get_by_role("dialog")
        tag=secrets.token_hex(4)
        title="Browser receipt "+tag
        form.get_by_label("Name",exact=True).fill(title)
        form.get_by_label("Game",exact=True).select_option("1")
        form.get_by_label("Platform",exact=True).fill("PC")
        form.get_by_label("Entry fee (PKR)",exact=True).fill("1000")
        form.get_by_label("Registration deadline").fill("2032-05-01T12:00")
        form.get_by_label("Start time").fill("2032-05-02T12:00")
        form.get_by_role("button",name="Create record").click()
        row=page.get_by_role("row").filter(has_text=title)
        row.get_by_role("link",name="Manage").click(timeout=35000)
        desk=page.url
        event_id=desk.rsplit("/",1)[1]
        page.get_by_role("button",name="Publish tournament").click()
        page.get_by_role("dialog").get_by_role("button",name="Publish tournament").click()
        expect(page.get_by_role("link",name="Published event")).to_be_visible(timeout=30000)
        page.get_by_role("button",name="Sign out").click()
        page.goto(WEB+"/signup")
        page.get_by_label("Display name").fill("Browser test player")
        page.get_by_label("Gamer tag").fill("browser_"+tag)
        page.get_by_label("Email address").fill("browser"+tag+"@example.org")
        page.locator("input[autocomplete=new-password]").fill(secrets.token_urlsafe(20))
        page.get_by_role("button",name="Create account",exact=True).click()
        expect(page.get_by_role("heading",name="Welcome, Browser test player")).to_be_visible(timeout=30000)
        page.get_by_role("link",name="Public tournaments").click()
        page.get_by_role("textbox",name="Search tournaments").fill(title)
        page.get_by_role("button",name="Search",exact=True).click()
        page.get_by_role("link",name=title,exact=False).click(timeout=30000)
        page.get_by_role("combobox",name="Competitor").select_option(label="My solo entry")
        page.get_by_role("button",name="Submit registration").click()
        expect(page.get_by_role("status")).to_contain_text("Registration submitted",timeout=30000)
        page.get_by_role("banner").get_by_role("link",name="Workspace").click()
        page.get_by_role("button",name="Sign out").click()
        login(page,accounts["ORGANISER"])
        page.get_by_role("link",name="Event studio",exact=True).click()
        page.get_by_role("row").filter(has_text=title).get_by_role("link",name="Manage").click(timeout=30000)
        page.get_by_role("button",name="Confirm receipt").click()
        page.get_by_role("dialog").get_by_label("Receipt reference").fill("WEB-"+tag)
        page.get_by_role("dialog").get_by_role("button",name="Confirm receipt").click()
        expect(page.get_by_role("table")).to_contain_text("CONFIRMED",timeout=30000)
        page.get_by_role("link",name="Finance",exact=True).last.click()
        expect(page.locator(".metric").first).to_contain_text("1,000",timeout=30000)
        page.goto(WEB+"/tournaments/"+event_id)
        expect(page.locator(".event-summary")).to_contain_text("1 / 4",timeout=30000)
        print("Browser signup, event creation and publication, solo registration, receipt confirmation, PKR 1,000 gross and 1/4 capacity passed.",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("suite",choices=("public","secure","receipt"))
    mode=parser.parse_args().suite
    errors=[]
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(channel="msedge",headless=True)
        page=browser.new_page(viewport={"width":1440,"height":900},reduced_motion="reduce")
        page.on("pageerror",lambda error: errors.append(str(error)))
        {"public":public,"secure":secure,"receipt":entry_and_receipt}[mode](page)
        assert not errors,errors
        browser.close()


if __name__=="__main__":
    main()
