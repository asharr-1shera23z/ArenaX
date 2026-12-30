from typing import Annotated

from fastapi import APIRouter
from pydantic import Field

from .auth import Input, User, role
from .db import DB, one, require, rows

router = APIRouter(tags=["Operational desks"])


class Profile(Input):
    display_name: Annotated[str, Field(min_length=1, max_length=80, pattern=r"\S")]


@router.patch("/me")
def profile(data: Profile, user: User, cur: DB):
    cur.execute(
        "update users set display_name=:n where user_id=:u",
        n=data.display_name,
        u=user["user_id"],
    )
    return dict(user, display_name=data.display_name)


@router.get("/me/competitors")
def my_competitors(user: User, cur: DB):
    return {
        "items": rows(
            cur,
            """select competitor_id,player_id,team_id from competitors c where c.player_id=:u
        or exists(select 1 from roster_memberships rm where rm.team_id=c.team_id and rm.player_id=:u
        and rm.member_role='CAPTAIN' and rm.left_at is null) order by competitor_id""",
            u=role(user, "PLAYER"),
        )
    }


@router.get("/referees")
def referees(user: User, cur: DB):
    role(user, "ORGANISER", "ADMIN")
    return {
        "items": rows(
            cur,
            """select f.user_id,u.display_name,f.certification from referees f join users u on u.user_id=f.user_id
        where u.status='ACTIVE' order by f.user_id""",
        )
    }


@router.get("/matches/{mid}/desk")
def match_desk(mid: int, user: User, cur: DB):
    info = one(
        cur,
        """select t.organiser_id,m.status,m.dispute_deadline from matches m join stages s on s.stage_id=m.stage_id
        join tournaments t on t.tournament_id=s.tournament_id where m.match_id=:m""",
        m=mid,
    )
    assigned = rows(
        cur,
        "select referee_id from referee_assignments where match_id=:m order by referee_id",
        m=mid,
    )
    require(
        user["user_id"] == info["organiser_id"]
        or any(a["referee_id"] == user["user_id"] for a in assigned)
    )
    return {
        **info,
        "officials": assigned,
        "slots": rows(
            cur,
            "select slot_no,registration_id,checked_in_at from match_participants where match_id=:m order by slot_no",
            m=mid,
        ),
        "games": rows(
            cur,
            "select game_no,score_a,score_b from match_games where match_id=:m order by game_no",
            m=mid,
        ),
        "incidents": rows(
            cur,
            "select incident_id,player_id,incident_type,notes from incident_reports where match_id=:m order by incident_id",
            m=mid,
        ),
    }


@router.get("/me/disputes")
def cases(user: User, cur: DB):
    return {
        "items": rows(
            cur,
            """select d.dispute_id,d.match_id,d.status,d.created_at from disputes d join matches m on m.match_id=d.match_id
        join stages s on s.stage_id=m.stage_id join tournaments t on t.tournament_id=s.tournament_id
        where d.raised_by=:u or t.organiser_id=:u or :is_admin=1 or exists(
          select 1 from dispute_decisions z where z.dispute_id=d.dispute_id and z.referee_id=:u)
        or :assignment=(select a.action_name from audit_events a where a.entity_type='CASE' and a.entity_id=d.dispute_id
          and a.action_name like 'REVIEWER:%' order by event_id desc fetch first 1 row only)
        order by d.dispute_id desc""",
            u=user["user_id"],
            is_admin=int("ADMIN" in user["roles"]),
            assignment=f"REVIEWER:{user['user_id']}",
        )
    }


@router.post("/demonstrations/retire-unused-teams")
def demo_retirement(user: User, cur: DB):
    role(user, "ADMIN")
    cur.execute("savepoint retirement_demo")
    try:
        cur.execute("""update teams set status='RETIRED' where team_id in
            (select team_id from competitors c where not exists(select 1 from registrations r
             where r.competitor_id=c.competitor_id))""")
        affected = cur.rowcount
        preview = rows(
            cur,
            "select team_id,name,status from teams where status='RETIRED' order by team_id",
        )
    finally:
        cur.execute("rollback to retirement_demo")
    return {
        "operation": "rollback_only_update",
        "affected": affected,
        "preview": preview,
        "rolled_back": True,
    }
