"""Verify an actual hosted ArenaX URL. Optional login credentials are read without echo."""
import argparse
import json
from getpass import getpass
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def smoke(base, verify_auth=False):
    url = urlsplit(base)
    if url.scheme != "https" or not url.hostname or url.username or url.path or url.query or url.fragment:
        raise ValueError("Use the exact HTTPS origin of the Render service")
    http = build_opener(NoRedirect())

    def call(path, status=200, *, body=None, token=None, html=False, post=False):
        headers = {"Accept":"text/html" if html else "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(base+path, headers=headers, method="POST" if post or body is not None else "GET",
                          data=json.dumps(body).encode() if body is not None else None)
        try:
            response = http.open(request, timeout=90)
        except HTTPError as exc:
            response = exc
        with response:
            if response.status != status:
                raise RuntimeError(f"{path}: wanted {status}, received {response.status}")
            if "application/json" in response.headers.get("Content-Type",""):
                return json.load(response), response.headers
            return response.read(), response.headers

    assert call("/healthz")[0] == {"status":"up"}
    assert call("/api/v1/health")[0] == {"oracle":"up","mongodb":"up"}
    assert call("/api/v1/config")[0] == {"signup_open":False}
    for path in ("/","/tournaments","/tournaments/56","/app/query"):
        page, headers = call(path,html=True)
        assert b'ArenaX' in page and b'/theme.js' in page
        assert headers.get("Content-Security-Policy")
    call("/theme.js")
    call("/brand/emblem.png")
    assert call("/api/v1/tournaments?limit=1")[0]["items"]
    assert call("/api/v1/no-such-route",404)[0]["error"]["requestId"]
    call("/docs",404)
    call("/api/v1/queries",401)
    print("HTTPS, same-origin HTML and assets, SPA refresh, closed signup, Oracle TCPS, Atlas health and public tournaments passed.")
    if not verify_auth:
        return

    def login(description):
        email = input(f"{description} ArenaX email: ")
        password = getpass(f"{description} ArenaX password: ")
        return call("/api/v1/auth/login",body={"email":email,"password":password})[0]["access_token"]

    player = login("Player")
    try:
        call("/api/v1/queries",403,token=player)
        call("/api/v1/tournaments/1/finance",403,token=player)
    finally:
        call("/api/v1/auth/logout",token=player,post=True)
    admin = login("Admin")
    try:
        for qid, source in (("Q01","Oracle"),("Q55","MongoDB")):
            result,_ = call(f"/api/v1/queries/{qid}/run",body={"limit":2},token=admin)
            assert result["source"] == source and result["returned_count"] > 0
        status,_ = call("/api/v1/reports/integration-status",token=admin)
        assert status["state"]=="VERIFIED" and all(c["matched"] for c in status["comparisons"])
    finally:
        call("/api/v1/auth/logout",token=admin,post=True)
    call("/api/v1/me",401,token=admin)
    print("Real player/admin authentication, denied scopes, Oracle and MongoDB query results, live parity and logout passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--auth", action="store_true")
    args = parser.parse_args()
    smoke(args.url.rstrip("/"), args.auth)
