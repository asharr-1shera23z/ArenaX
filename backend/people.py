from datetime import UTC
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import AwareDatetime, Field

from .auth import Input, User, role
from .db import DB, audit, next_id, one, require, rows

router = APIRouter(tags=["Players and teams"])


def manager(cur, team, user):
    uid = role(user, "PLAYER")
    t = one(
        cur, "select created_by,status from teams where team_id=:t for update", t=team
    )
    require(t["created_by"] == uid)
    require(t["status"] != "RETIRED", "Team retired", 409)
    return uid


@router.post("/teams/{team}/activate")
def activate(team: int, user: User, cur: DB):
    uid = manager(cur, team, user)
    cur.execute(
        "update teams set status='ACTIVE' where team_id=:t and status='DRAFT'", t=team
    )
    require(cur.rowcount, "Draft required", 409)
    cur.execute(
        "insert into roster_memberships values(ax_id.nextval,:t,:u,'CAPTAIN',systimestamp,null)",
        t=team,
        u=uid,
    )
    return {"status": "ACTIVE"}


@router.get("/teams/{team}/roster")
def roster(team: int, cur: DB):
    return {
        "items": rows(
            cur,
            """select r.player_id,p.gamer_tag,r.member_role,r.joined_at,r.left_at from roster_memberships r
        join players p on p.player_id=r.player_id join teams t on t.team_id=r.team_id where t.team_id=:t
        and t.status<>'DRAFT' order by r.joined_at,r.membership_id""",
            t=team,
        )
    }


@router.post("/teams/{team}/invites/{player}")
def invite(team: int, player: int, user: User, cur: DB, request: Request):
    uid = manager(cur, team, user)
    one(cur, "select player_id from players where player_id=:p", p=player)
    audit(cur, uid, "TEAM", team, "INVITE_" + str(player), request.state.rid)
    return {"player_id": player, "invited": True}


@router.post("/teams/{team}/join")
def join_team(team: int, user: User, cur: DB, request: Request):
    uid = role(user, "PLAYER")
    one(
        cur,
        "select team_id from teams where team_id=:t and status='ACTIVE' for update",
        t=team,
    )
    recent = one(
        cur,
        """select action_name from audit_events where entity_type='TEAM' and entity_id=:t and
        action_name in (:invite,:accept) order by event_id desc fetch first 1 row only""",
        t=team,
        invite=f"INVITE_{uid}",
        accept=f"JOIN_{uid}",
    )
    require(recent["action_name"] == f"INVITE_{uid}", "Current invitation required")
    cur.execute(
        "insert into roster_memberships values(ax_id.nextval,:t,:u,'MEMBER',systimestamp,null)",
        t=team,
        u=uid,
    )
    audit(cur, uid, "TEAM", team, f"JOIN_{uid}", request.state.rid)
    return {"joined": True}


@router.delete("/teams/{team}/roster/{player}")
def end_membership(team: int, player: int, user: User, cur: DB):
    t = one(cur, "select created_by from teams where team_id=:t for update", t=team)
    require(role(user, "PLAYER") in (player, t["created_by"]))
    cur.execute(
        """update roster_memberships set left_at=systimestamp where team_id=:t and player_id=:p
        and member_role='MEMBER' and left_at is null""",
        t=team,
        p=player,
    )
    require(cur.rowcount, "No removable membership", 409)
    return {"ended": True}


@router.get("/me/eligibility")
def eligible(user: User, cur: DB):
    uid = role(user, "PLAYER")
    active = rows(
        cur,
        """select start_at,end_at,reason from player_bans where player_id=:u and
        start_at<=systimestamp and (end_at is null or end_at>systimestamp)""",
        u=uid,
    )
    return {"eligible": not active, "active_bans": active}


class Ban(Input):
    reason: Annotated[str, Field(min_length=1, max_length=200)]
    until: AwareDatetime | None = None


@router.post("/players/{player}/bans", status_code=201)
def ban(player: int, data: Ban, user: User, cur: DB, request: Request):
    uid = role(user, "ADMIN")
    one(cur, "select player_id from players where player_id=:p for update", p=player)
    key = next_id(cur)
    cur.execute(
        "insert into player_bans values(:k,:p,systimestamp,:expiry,:reason)",
        k=key,
        p=player,
        expiry=data.until.astimezone(UTC).replace(tzinfo=None) if data.until else None,
        reason=data.reason,
    )
    audit(cur, uid, "PLAYER", player, "BAN", request.state.rid)
    return {"ban_id": key}
