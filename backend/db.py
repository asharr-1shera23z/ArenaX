"""Request-scoped Oracle unit of work and application-scoped clients."""

import os
from contextlib import asynccontextmanager
from datetime import UTC
from pathlib import Path
from typing import Annotated

import oracledb
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request
from pymongo import MongoClient

from .cloud_config import hosted, validate_hosted

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", interpolate=False)


@asynccontextmanager
async def lifespan(app):
    if hosted():
        validate_hosted()
    mongo_options = {"tls": True, "connect": False} if hosted() else {}
    try:
        client = MongoClient(
            os.environ["MONGODB_URI"],
            tz_aware=True,
            serverSelectionTimeoutMS=5000,
            **mongo_options,
        )
    except Exception:
        if hosted():
            raise RuntimeError("MongoDB client initialization failed") from None
        raise
    try:
        try:
            pool = oracledb.create_pool(
                user=os.environ["ORACLE_USER"],
                password=os.environ["ORACLE_PASSWORD"],
                dsn=os.environ["ORACLE_DSN"],
                min=0,
                max=5,
                increment=1,
                getmode=oracledb.POOL_GETMODE_TIMEDWAIT,
                wait_timeout=8000,
                tcp_connect_timeout=10,
            )
        except oracledb.Error:
            if hosted():
                raise RuntimeError("Oracle pool initialization failed") from None
            raise
        app.state.mongo = client[os.environ["MONGODB_DATABASE"]]
        app.state.pool = pool
        try:
            yield
        finally:
            pool.close(force=True)
    finally:
        client.close()


def transaction(request: Request):
    with request.app.state.pool.acquire() as conn:
        conn.call_timeout = 15000
        with conn.cursor() as cur:
            cur.execute("ALTER SESSION SET TIME_ZONE='+00:00'")
            try:
                yield cur
                if request.method not in ("GET", "HEAD"):
                    conn.commit()
            finally:
                conn.rollback()


DB = Annotated[oracledb.Cursor, Depends(transaction, scope="function")]


def rows(cur, sql, **binds):
    cur.execute(sql, binds)
    return fetched_rows(cur)


def fetched_rows(cur):
    names = [c.name.lower() for c in cur.description]
    time_columns = {
        i
        for i, c in enumerate(cur.description)
        if c.type_code == oracledb.DB_TYPE_TIMESTAMP_TZ
    }
    return [
        {
            name: value.replace(tzinfo=UTC)
            if i in time_columns and value is not None and value.tzinfo is None
            else value
            for i, (name, value) in enumerate(zip(names, row))
        }
        for row in cur
    ]


def one(cur, sql, **binds):
    values = rows(cur, sql, **binds)
    if not values:
        raise HTTPException(404, "Record unavailable")
    return values[0]


def require(condition, message="Permission denied", status=403):
    if not condition:
        raise HTTPException(status, message)


def next_id(cur):
    return cur.execute("select ax_id.nextval from dual").fetchone()[0]


def audit(cur, actor, kind, key, action, request_id):
    cur.execute(
        """insert into audit_events values(ax_id.nextval,:actor,:kind,:key,:action,
                   systimestamp,:rid)""",
        actor=actor,
        kind=kind,
        key=key,
        action=action,
        rid=request_id,
    )
