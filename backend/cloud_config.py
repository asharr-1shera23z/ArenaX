"""Validate hosted connection settings without rendering secret values."""

import os
import re
from urllib.parse import parse_qs, unquote, urlsplit

import oracledb

VERSION_PATTERN = re.compile(r"v1-[0-9a-f]{64}")


def hosted():
    return os.getenv("ARENAX_ENV") == "production"


def signup_open():
    return not hosted()


def atlas_identity(uri):
    parsed = urlsplit(uri)
    if (
        parsed.scheme != "mongodb+srv"
        or not parsed.hostname
        or not parsed.hostname.endswith(".mongodb.net")
        or not parsed.username
        or not parsed.password
        or parsed.fragment
        or parsed.path not in ("", "/", "/arenax_dev")
    ):
        raise ValueError("Use a credentialed Atlas SRV URI for arenax_dev")
    options = {name.lower(): values for name, values in parse_qs(parsed.query).items()}
    if options.keys() - {"retrywrites", "w", "appname", "authsource", "tls", "ssl"}:
        raise ValueError("Atlas URI contains unsupported options")
    if any(
        values != ["true"] for name, values in options.items() if name in {"tls", "ssl"}
    ):
        raise ValueError("Atlas TLS must remain enabled")
    return parsed.hostname, unquote(parsed.username)


def snapshot_pin():
    value = os.getenv("ARENAX_SNAPSHOT_VERSION", "")
    if not VERSION_PATTERN.fullmatch(value):
        raise ValueError("Set ARENAX_SNAPSHOT_VERSION to the verified v1 digest")
    return value


def validate_atlas_runtime(db):
    auth = db.command("connectionStatus")["authInfo"]
    roles = {(row["role"], row["db"]) for row in auth["authenticatedUserRoles"]}
    users = {row["user"] for row in auth["authenticatedUsers"]}
    if roles != {("readWrite", "arenax_dev")} or users != {"arenax_app"}:
        raise ValueError(
            "Atlas runtime needs only arenax_app with readWrite on arenax_dev"
        )


def validate_hosted():
    for key in (
        "MONGODB_URI",
        "MONGODB_DATABASE",
        "ORACLE_USER",
        "ORACLE_PASSWORD",
        "ORACLE_DSN",
    ):
        if not os.getenv(key):
            raise ValueError(f"Missing required deployment setting {key}")
    if (
        os.environ["MONGODB_DATABASE"] != "arenax_dev"
        or atlas_identity(os.environ["MONGODB_URI"])[1] != "arenax_app"
    ):
        raise ValueError(
            "Hosted MongoDB requires the restricted arenax_app identity on arenax_dev"
        )
    params = oracledb.ConnectParams()
    try:
        params.parse_connect_string(os.environ["ORACLE_DSN"])
    except oracledb.Error:
        raise ValueError("Invalid Oracle TCPS connection descriptor") from None
    protocols = (
        params.protocol if isinstance(params.protocol, list) else [params.protocol]
    )
    if not protocols or set(protocols) != {"tcps"} or not params.ssl_server_dn_match:
        raise ValueError("Hosted Oracle requires TCPS and server identity verification")
    snapshot_pin()
