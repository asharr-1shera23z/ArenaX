"""Targeted cloud safety checks on local databases with rollback-only app identities."""

import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.cloud_config import validate_hosted
from backend.db import ROOT
from backend.main import app
from backend.spa import install_spa
from backend.tests.live import harness


def check_configuration():
    config = {
        "MONGODB_URI": "mongodb+srv://arenax_app:placeholder@test.mongodb.net/",
        "MONGODB_DATABASE": "arenax_dev",
        "ORACLE_USER": "placeholder",
        "ORACLE_PASSWORD": "placeholder",
        "ORACLE_DSN": "tcps://example.invalid:1522/placeholder",
        "ARENAX_SNAPSHOT_VERSION": "v1-" + "0" * 64,
    }
    with patch.dict(os.environ, config):
        validate_hosted()
        for key, value in (
            ("MONGODB_URI", "mongodb+srv://admin:placeholder@test.mongodb.net/"),
            ("MONGODB_URI", config["MONGODB_URI"] + "?tls=false"),
            ("ORACLE_DSN", "tcp://example.invalid:1521/placeholder"),
            ("ARENAX_SNAPSHOT_VERSION", "unknown"),
        ):
            with patch.dict(os.environ, {key: value}):
                try:
                    validate_hosted()
                except ValueError:
                    pass
                else:
                    raise AssertionError(f"Unsafe setting accepted: {key}")
    print(
        "Hosted setup rejects privileged Mongo credentials, insecure TLS and unpinned snapshots."
    )


def check_spa():
    install_spa(app, ROOT / "frontend/dist")
    client = TestClient(app, raise_server_exceptions=False)
    with patch.dict(os.environ, {"ARENAX_ENV": "production"}):
        res = client.get("/tournaments/56", headers={"Accept": "text/html"})
        assert res.status_code == 200 and "ArenaX" in res.text
        assert "script-src 'self';" in res.headers["content-security-policy"]
        assert "theme.js" in res.text and client.get("/theme.js").is_success
        assert client.get("/brand/emblem.png").is_success
        assert client.get("/api/v1/config").json() == {"signup_open": False}
        for path in ("/api/v1/not-a-route", "/assets/missing.js", "/not-a-page"):
            res = client.get(path, headers={"Accept": "text/html"})
            assert res.status_code == 404 and res.json()["error"]["requestId"]
    print("SPA refresh, CSP, asset serving and non-HTML API errors passed.")


def check_auth():
    with harness() as (cur, call, login):
        with patch.dict(os.environ, {"ARENAX_ENV": "production"}):
            call("GET", "/queries", 401)
            call(
                "POST",
                "/auth/signup",
                403,
                data={
                    "email": "disabled-cloud-signup@example.org",
                    "password": "temporary-test-only",
                    "display_name": "Disabled signup test",
                    "gamer_tag": "disabled_cloud_signup",
                },
            )
            player = login(1)
            call("GET", "/queries", 403, player)
            call("GET", "/tournaments/1/finance", 403, player)
            non_owner = login(116)
            call("POST", "/tournaments/1/publish", 403, non_owner, {})
            (admin_id,) = (
                cur.execute("""select user_id from user_roles join roles using(role_id)
                                      where role_name='ADMIN' fetch first 1 row only""").fetchone()
            )
            admin = login(admin_id)
            sample = call("POST", "/queries/Q55/run", token=admin, data={"limit": 2})
            assert sample["source"] == "MongoDB" and sample["returned_count"] == 2
            call("POST", "/auth/logout", token=admin)
            call("GET", "/queries", 401, admin)
    print(
        "Closed signup, Oracle login, ownership denial, admin query and token revocation passed."
    )


if __name__ == "__main__":
    check_configuration()
    check_spa()
    check_auth()
