from typing import Annotated, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from .auth import Input, User, role
from .db import DB, audit, one, require, rows

router = APIRouter(tags=["Administration"])


class Grant(Input):
    role_name: Literal["ORGANISER", "REFEREE", "SPONSOR"]
    qualification: Annotated[str, Field(min_length=1, max_length=80)] | None = None
    sponsor_id: Annotated[int, Field(gt=0)] | None = None


@router.post("/admin/users/{target}/roles")
def grant(target: int, data: Grant, request: Request, user: User, cur: DB):
    uid = role(user, "ADMIN")
    one(
        cur,
        "select user_id from users where user_id=:t and status='ACTIVE' for update",
        t=target,
    )
    name = data.role_name
    if name == "SPONSOR":
        require(data.sponsor_id is not None, "Choose a sponsor", 422)
        cur.execute(
            """insert into sponsor_users select :s,:t from dual where not exists
            (select 1 from sponsor_users where sponsor_id=:s and user_id=:t)""",
            s=data.sponsor_id,
            t=target,
        )
    else:
        require(data.qualification, "Enter the organization or certification", 422)
        table, col = (
            ("organisers", "organization_name")
            if name == "ORGANISER"
            else ("referees", "certification")
        )
        cur.execute(
            f"insert into {table}(user_id,{col}) select :t,:q from dual where not exists "
            f"(select 1 from {table} where user_id=:t)",
            t=target,
            q=data.qualification,
        )
    cur.execute(
        """insert into user_roles select :t,r.role_id from roles r where r.role_name=:n
        and not exists(select 1 from user_roles ur where ur.user_id=:t and ur.role_id=r.role_id)""",
        t=target,
        n=name,
    )
    audit(cur, uid, "USER", target, "GRANT_" + name, request.state.rid)
    return {"user_id": target, "role": name}


@router.get("/admin/users")
def accounts(user: User, cur: DB, after: int = 0):
    role(user, "ADMIN")
    return {
        "items": rows(
            cur,
            "select user_id,display_name,status from users where user_id>:k order by user_id fetch first 100 rows only",
            k=after,
        )
    }


@router.put("/admin/users/{target}/status/{status}")
def account_status(
    target: int,
    status: Literal["ACTIVE", "DISABLED"],
    user: User,
    cur: DB,
    request: Request,
):
    uid = role(user, "ADMIN")
    require(uid != target, "Use another administrator for this action", 409)
    cur.execute("update users set status=:st where user_id=:t", st=status, t=target)
    require(cur.rowcount, "Unknown user", 404)
    audit(cur, uid, "USER", target, status, request.state.rid)
    return {"user_id": target, "status": status}
