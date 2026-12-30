import hashlib
import secrets
from threading import BoundedSemaphore, Lock
from time import monotonic
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

from .cloud_config import hosted, signup_open
from .db import DB, next_id, require, rows
from .responses import Identity, Session

router = APIRouter(tags=["Identity"])
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe(32))
sessions = {}
attempts = {}
lock = Lock()
bearer = HTTPBearer(auto_error=False)
TTL = 3600
login_workers = BoundedSemaphore(2)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: str = Field(max_length=200, pattern=r"^[^\s@]+@[^\s@]+$")
    password: SecretStr = Field(min_length=1, max_length=128)


class Signup(Login):
    email: EmailStr = Field(max_length=200)
    password: SecretStr = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=80, pattern=r"\S")
    gamer_tag: str = Field(pattern=r"^[a-z0-9_-]{2,50}$")


def digest(token):
    return hashlib.sha256(token.encode()).digest()


def prune(mapping, now):
    for key in [key for key, value in mapping.items() if value[1] <= now]:
        del mapping[key]


def throttle(request, account=None):
    now = monotonic()
    address = request.client.host if request.client else "local"
    with lock:
        prune(attempts, now)
        keys = [(("address", address), 30)]
        if account and hosted():
            keys.append((("account", digest(account)), 8))
        for key, limit in keys:
            count, expiry = attempts.get(key, (0, now + 60))
            require(count < limit, "Try again in one minute", 429)
            attempts[key] = (count + 1, expiry)


def issue(uid):
    token = secrets.token_urlsafe(32)
    with lock:
        prune(sessions, monotonic())
        sessions[digest(token)] = (uid, monotonic() + TTL)
    return {"access_token": token, "token_type": "bearer", "expires_in": TTL}


def actor(
    cur: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    with lock:
        uid, expiry = sessions.get(
            digest(credentials.credentials) if credentials else None, (None, 0)
        )
    require(uid and expiry > monotonic(), "Sign in required", 401)
    records = rows(
        cur,
        """select u.user_id,u.display_name,r.role_name from users u
        join user_roles ur on ur.user_id=u.user_id join roles r on r.role_id=ur.role_id
        where u.user_id=:actor_id and u.status='ACTIVE'""",
        actor_id=uid,
    )
    require(records, "Sign in required", 401)
    return {
        "user_id": uid,
        "display_name": records[0]["display_name"],
        "roles": sorted(r["role_name"] for r in records),
    }


User = Annotated[dict, Depends(actor)]


def role(user, *names):
    require(set(user["roles"]).intersection(names))
    return user["user_id"]


@router.post("/auth/signup", status_code=201)
def signup(data: Signup, request: Request, cur: DB):
    require(signup_open(), "Hosted sign-up is closed", 403)
    throttle(request)
    uid = next_id(cur)
    cur.execute(
        """insert into users(user_id,email,password_hash,display_name)
                   values(:actor_id,:mail,:pw,:name)""",
        actor_id=uid,
        mail=str(data.email).lower(),
        pw=hasher.hash(data.password.get_secret_value()),
        name=data.display_name,
    )
    cur.execute(
        "insert into user_roles select :actor_id,role_id from roles where role_name='PLAYER'",
        actor_id=uid,
    )
    cur.execute(
        "insert into players(player_id,gamer_tag) values(:actor_id,:tag)",
        actor_id=uid,
        tag=data.gamer_tag,
    )
    cur.execute(
        "insert into competitors(competitor_id,player_id) values(ax_id.nextval,:actor_id)",
        actor_id=uid,
    )
    return {"user_id": uid}


@router.post("/auth/login", response_model=Session)
def login(data: Login, request: Request, cur: DB):
    email = str(data.email).lower()
    throttle(request, email)
    record = cur.execute(
        "select user_id,password_hash,status from users where email=:mail",
        mail=email,
    ).fetchone()
    stored = record[1] if record and record[1] else dummy
    require(
        login_workers.acquire(blocking=False),
        "Login is busy. Please retry shortly.",
        429,
    )
    try:
        try:
            valid = hasher.verify(stored, data.password.get_secret_value())
        except (VerificationError, InvalidHashError):
            valid = False
    finally:
        login_workers.release()
    require(
        valid and record and record[1] and record[2] == "ACTIVE",
        "Invalid credentials",
        401,
    )
    return issue(record[0])


@router.get("/me", response_model=Identity)
def me(user: User):
    return user


@router.post("/auth/logout")
def logout(
    user: User, credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)]
):
    with lock:
        sessions.pop(digest(credentials.credentials), None)
    return {"signed_out": True}
