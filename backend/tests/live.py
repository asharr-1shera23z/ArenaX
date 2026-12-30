"""HTTP integration tests with a private Oracle session. Never commit fixture writes."""

import secrets
from contextlib import contextmanager

from fastapi.testclient import TestClient

from backend.auth import hasher
from backend.db import transaction
from backend.main import app


@contextmanager
def isolated_mongo():
    """Clone collection options into a new local MongoDB test database."""
    original = app.state.mongo
    if original.client.address[0] not in ("localhost", "127.0.0.1", "::1"):
        raise RuntimeError("An isolated local MongoDB test server is required")
    name = "arenax_api_test_" + secrets.token_hex(12)
    if name in original.client.list_database_names():
        raise RuntimeError("Test database name already exists")
    target = original.client[name]
    try:
        for collection in original.list_collections():
            key = collection["name"]
            target.create_collection(key, **collection["options"])
            for index, options in original[key].index_information().items():
                if index != "_id_":
                    target[key].create_index(
                        options["key"], name=index, unique=options.get("unique", False)
                    )
        app.state.mongo = target
        yield original, target
    finally:
        app.state.mongo = original
        original.client.drop_database(name)


@contextmanager
def harness():
    with (
        TestClient(app, raise_server_exceptions=False) as client,
        app.state.pool.acquire() as conn,
    ):
        cur = conn.cursor()
        cur.execute("alter session set time_zone='+00:00'")

        def isolated():
            with conn.cursor() as scoped:
                scoped.execute("savepoint http_request")
                try:
                    yield scoped
                except BaseException:
                    scoped.execute("rollback to http_request")
                    raise

        app.dependency_overrides[transaction] = isolated
        password = secrets.token_urlsafe(24)
        encoded = hasher.hash(password)

        def call(method, path, status=200, token=None, data=None):
            res = client.request(
                method,
                "/api/v1" + path,
                headers={"Authorization": "Bearer " + token} if token else {},
                json=data,
            )
            if res.status_code != status:
                raise AssertionError(
                    (method, path, status, res.status_code, res.json().get("error", {}))
                )
            return res.json()

        def login(uid):
            (email,) = cur.execute(
                "select email from users where user_id=:u", u=uid
            ).fetchone()
            cur.execute(
                "update users set password_hash=:p where user_id=:u", p=encoded, u=uid
            )
            return call(
                "POST", "/auth/login", data={"email": email, "password": password}
            )["access_token"]

        try:
            yield cur, call, login
        finally:
            app.dependency_overrides.clear()
            conn.rollback()


def verify():
    with harness() as (cur, call, login):
        assert call("GET", "/health") == {"oracle": "up", "mongodb": "up"}
        assert call("GET", "/platform")["players"] >= 105
        assert call("GET", "/featured")["items"]
        assert call("GET", "/tournaments/1/bracket")["slots"]
        call("GET", "/queries", 401)
        admin = login(
            cur.execute("""select user_id from user_roles join roles using(role_id)
                                  where role_name='ADMIN' fetch first 1 row only""").fetchone()[
                0
            ]
        )
        player = login(1)
        call("GET", "/queries", 403, player)
        signup = {
            "email": "http-test@example.org",
            "password": secrets.token_urlsafe(20),
            "display_name": "HTTP test",
            "gamer_tag": "http_" + secrets.token_hex(6),
        }
        call("POST", "/auth/signup", 422, data=dict(signup, roles=["ADMIN"]))
        call("POST", "/auth/signup", 201, data=signup)
        token = call(
            "POST", "/auth/login", data={k: signup[k] for k in ("email", "password")}
        )["access_token"]
        assert call("GET", "/me", token=token)["roles"] == ["PLAYER"]
        call("POST", "/auth/logout", token=token)
        call("GET", "/me", 401, token)
        print(
            "Health, public discovery, bracket, signup, login, logout and role checks passed.",
            flush=True,
        )
        assert len(call("GET", "/queries", token=admin)["items"]) == 60
        for n in range(1, 61):
            qid = f"Q{n:02d}"
            report = call("POST", f"/queries/{qid}/run", token=admin, data={"limit": 2})
            assert (
                report["total"] > 0
                and report["returned_count"] == len(report["items"]) <= 2
                and report["columns"]
            )
            print(qid, report["total"], flush=True)
        call("POST", "/queries/Q01/run", 422, admin, {"filters": {"sql": "unused"}})
        print("All 60 fixed queries passed.", flush=True)


if __name__ == "__main__":
    verify()
