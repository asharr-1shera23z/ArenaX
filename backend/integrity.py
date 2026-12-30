from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Request
from pydantic import AwareDatetime, Field

from . import league
from .auth import Input, User, role
from .competition import Reason, assigned_reviewer, match, official
from .db import DB, next_id, one, require, rows
from .resources import Positive

router = APIRouter(tags=["Match desk and integrity"])


class Schedule(Input):
    scheduled_at: AwareDatetime
    best_of: Literal[1, 3, 5, 7]


@router.put("/matches/{mid}/schedule")
def schedule(mid: int, data: Schedule, user: User, cur: DB):
    uid = role(user, "ORGANISER")
    event = league.event_for_match(cur, mid)
    if event is not None:
        target = league.tournament(cur, event, uid)
        league.lock_calendar(cur, target)
    m = match(cur, mid)
    require(m["organiser_id"] == uid)
    require(m["status"] == "SCHEDULED", "Match locked", 409)
    if event is not None:
        league.lock_referees(cur, mid)
        league.check_schedule(cur, target, mid, data.scheduled_at)
    cur.execute(
        """update matches set scheduled_at=:s,best_of=:b where match_id=:m and not exists
        (select 1 from match_participants where match_id=:m and checked_in_at is not null)""",
        m=mid,
        b=data.best_of,
        s=data.scheduled_at.astimezone(UTC).replace(tzinfo=None),
    )
    require(cur.rowcount, "Check-in already started", 409)
    return {"match_id": mid, **data.model_dump()}


class Incident(Reason):
    player_id: Positive
    incident_type: Annotated[str, Field(min_length=1, max_length=50)]


@router.post("/matches/{mid}/incidents", status_code=201)
def incident(mid: int, data: Incident, user: User, cur: DB):
    uid = official(cur, mid, user)
    key = next_id(cur)
    cur.execute(
        """insert into incident_reports select :k,:u,:m,:p,:kind,:reason,systimestamp from dual
        where exists(select 1 from match_participants p join registered_roster rr on rr.registration_id=p.registration_id
        where p.match_id=:m and rr.player_id=:p)""",
        k=key,
        u=uid,
        m=mid,
        p=data.player_id,
        kind=data.incident_type,
        reason=data.reason,
    )
    require(cur.rowcount, "Player was not in this match", 409)
    return {"incident_id": key}


def case_access(cur, case_id, user):
    d = one(
        cur,
        """select d.dispute_id,d.match_id,d.result_id,d.reason,d.status,d.raised_by,t.organiser_id,z.referee_id
        from disputes d join matches m on m.match_id=d.match_id join stages s on s.stage_id=m.stage_id
        join tournaments t on t.tournament_id=s.tournament_id left join dispute_decisions z on z.dispute_id=d.dispute_id
        where d.dispute_id=:k""",
        k=case_id,
    )
    require(
        "ADMIN" in user["roles"]
        or user["user_id"]
        in (
            d["raised_by"],
            d["organiser_id"],
            d["referee_id"],
            assigned_reviewer(cur, case_id),
        )
    )
    return d


@router.get("/disputes/{case_id}")
def case(case_id: int, user: User, cur: DB):
    return case_access(cur, case_id, user)


@router.get("/disputes/{case_id}/evidence")
def evidence(case_id: int, request: Request, user: User, cur: DB):
    case_access(cur, case_id, user)
    return {
        "items": list(
            request.app.state.mongo.dispute_evidence.find(
                {"dispute_id": case_id}, {"_id": 0, "file_ref": 0}
            ).sort("uploaded_at", 1)
        )
    }


class Evidence(Input):
    evidence_type: Literal["SCREENSHOT", "REPLAY", "LOG"]
    file_key: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")]
    checksum: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


@router.post("/disputes/{case_id}/evidence", status_code=201)
def add_evidence(case_id: int, data: Evidence, request: Request, user: User, cur: DB):
    # Serialize metadata attachment against the decision's Oracle row lock.
    one(
        cur, "select dispute_id from disputes where dispute_id=:k for update", k=case_id
    )
    d = case_access(cur, case_id, user)
    require(
        d["raised_by"] == user["user_id"] and d["status"] in ("OPEN", "UNDER_REVIEW"),
        "Case closed or unauthorised",
        403,
    )
    doc = dict(
        dispute_id=case_id,
        uploader_id=user["user_id"],
        evidence_type=data.evidence_type,
        file_ref="private/" + data.file_key,
        checksum=data.checksum,
        uploaded_at=datetime.now(UTC),
    )
    request.app.state.mongo.dispute_evidence.insert_one(doc)
    return {"dispute_id": case_id, "checksum": data.checksum}


@router.get("/matches/{mid}/history")
def history(mid: int, user: User, cur: DB):
    m = one(
        cur,
        """select t.organiser_id from matches m join stages s on s.stage_id=m.stage_id
        join tournaments t on t.tournament_id=s.tournament_id where m.match_id=:m""",
        m=mid,
    )
    uid = user["user_id"]
    allowed = (
        "ADMIN" in user["roles"]
        or m["organiser_id"] == uid
        or cur.execute(
            """select 1 from referee_assignments
        where match_id=:m and referee_id=:u union all select 1 from match_participants p join registered_roster r
        on r.registration_id=p.registration_id where p.match_id=:m and r.player_id=:u""",
            m=mid,
            u=uid,
        ).fetchone()
    )
    require(allowed)
    return {
        "revisions": rows(
            cur,
            "select result_id,revision_no,winner_registration_id,reason,created_at from match_results where match_id=:m order by revision_no",
            m=mid,
        ),
        "games": rows(
            cur,
            """select h.* from game_history h join match_results r on r.result_id=h.result_id
                where r.match_id=:m order by r.revision_no,h.game_no""",
            m=mid,
        ),
    }


@router.get("/audit")
def audit_history(user: User, cur: DB, after: int = 0):
    role(user, "ADMIN")
    return {
        "items": rows(
            cur,
            "select * from audit_events where event_id>:k order by event_id fetch first 100 rows only",
            k=after,
        )
    }
