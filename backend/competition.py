from typing import Annotated, Literal

from fastapi import APIRouter, Request
from pydantic import Field

from . import league
from .auth import Input, User, role
from .db import DB, audit, next_id, one, require, rows
from .resources import Positive
from .responses import Bracket

router = APIRouter(tags=["Competition"])
Text = Annotated[str, Field(min_length=1, max_length=300, pattern=r"\S")]
Ref = Annotated[str, Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9._/-]+$")]


class Entry(Input):
    competitor_id: Positive


class Receipt(Input):
    amount_paisa: Annotated[int, Field(ge=0, le=999999999999)]
    reference: Ref


class Reason(Input):
    reason: Text


class Decision(Reason):
    outcome: Literal["UPHOLD", "CORRECT", "REPLAY"]


class Score(Input):
    score_a: Annotated[int, Field(ge=0, le=99999)]
    score_b: Annotated[int, Field(ge=0, le=99999)]


def own(cur, event, user):
    uid = role(user, "ORGANISER")
    t = one(
        cur,
        "select organiser_id,status from tournaments where tournament_id=:e for update",
        e=event,
    )
    require(t["organiser_id"] == uid)
    return t["status"]


def public_event(cur, event):
    return one(
        cur,
        "select status,format from tournaments where tournament_id=:e and status<>'DRAFT'",
        e=event,
    )


def match(cur, mid):
    return one(
        cur,
        """select m.match_id,m.status,m.best_of,s.tournament_id,t.organiser_id
        from matches m join stages s on s.stage_id=m.stage_id join tournaments t on t.tournament_id=s.tournament_id
        where m.match_id=:m for update of m.status""",
        m=mid,
    )


def official(cur, mid, user):
    uid = role(user, "REFEREE")
    require(
        cur.execute(
            "select 1 from referee_assignments where match_id=:m and referee_id=:u",
            m=mid,
            u=uid,
        ).fetchone()
    )
    require(
        not cur.execute(
            """select 1 from match_participants p join registered_roster r
        on r.registration_id=p.registration_id where p.match_id=:m and r.player_id=:u""",
            m=mid,
            u=uid,
        ).fetchone()
    )
    return uid


def can_enter(cur, competitor, uid):
    return one(
        cur,
        """select player_id,team_id from competitors c where competitor_id=:c and
        (player_id=:u or exists(select 1 from roster_memberships rm where rm.team_id=c.team_id and
        rm.player_id=:u and rm.member_role='CAPTAIN' and rm.left_at is null))""",
        c=competitor,
        u=uid,
    )


@router.post("/tournaments/{event}/publish")
def publish(event: int, user: User, cur: DB, request: Request):
    require(own(cur, event, user) == "DRAFT", "Draft required", 409)
    cur.execute(
        "update tournaments set status='OPEN' where tournament_id=:e and deadline>systimestamp",
        e=event,
    )
    require(cur.rowcount, "Deadline has passed", 409)
    audit(cur, user["user_id"], "EVENT", event, "PUBLISH", request.state.rid)
    return {"status": "OPEN"}


@router.post("/tournaments/{event}/cancel")
def cancel(event: int, user: User, cur: DB, request: Request):
    status = own(cur, event, user)
    if status == "CANCELLED":
        return {"status": status}
    require(status in ("DRAFT", "OPEN"), "Competition already underway", 409)
    pending_money = cur.execute(
        """select 1 from registrations r join payments p
        on p.registration_id=r.registration_id where r.tournament_id=:e and p.status in ('PENDING','CONFIRMED')
        union all select 1 from tickets where tournament_id=:e and status='SOLD'
        union all select 1 from sponsorships f join registrations r on r.registration_id=f.registration_id
        where r.tournament_id=:e and f.status='APPROVED'""",
        e=event,
    ).fetchone()
    require(not pending_money, "Outstanding ledger requires manual reconciliation", 409)
    cur.execute(
        "update registrations set status='WITHDRAWN' where tournament_id=:e and status in ('PENDING','CONFIRMED')",
        e=event,
    )
    cur.execute(
        "update tournaments set status='CANCELLED' where tournament_id=:e", e=event
    )
    audit(cur, user["user_id"], "EVENT", event, "CANCEL", request.state.rid)
    return {"status": "CANCELLED"}


@router.post("/tournaments/{event}/registrations", status_code=201)
def register(event: int, data: Entry, user: User, cur: DB):
    uid = role(user, "PLAYER")
    c = can_enter(cur, data.competitor_id, uid)
    rid = next_id(cur)
    cur.execute(
        """insert into registrations(registration_id,tournament_id,competitor_id,fee_snapshot)
        select :r,tournament_id,:c,entry_fee from tournaments where tournament_id=:e and entry_type=:kind""",
        r=rid,
        c=data.competitor_id,
        e=event,
        kind="TEAM" if c["team_id"] else "SOLO",
    )
    require(cur.rowcount, "Tournament or entry type unavailable", 409)
    return {"registration_id": rid, "status": "PENDING"}


@router.get("/tournaments/{event}/registrations")
def registrations(event: int, user: User, cur: DB):
    return {
        "items": rows(
            cur,
            """select r.registration_id,r.competitor_id,r.status,r.fee_snapshot*100 fee_paisa,
        r.placement,(select count(*) from registered_roster rr where rr.registration_id=r.registration_id) roster_count
        from registrations r join tournaments t on t.tournament_id=r.tournament_id
        join competitors c on c.competitor_id=r.competitor_id where t.tournament_id=:e and
        (t.organiser_id=:u or c.player_id=:u or exists(select 1 from registered_roster p where
         p.registration_id=r.registration_id and p.player_id=:u) or exists(select 1 from roster_memberships rm
         where rm.team_id=c.team_id and rm.player_id=:u and rm.left_at is null and rm.member_role='CAPTAIN'))
        order by r.registration_id""",
            e=event,
            u=user["user_id"],
        )
    }


@router.post("/tournaments/{event}/registrations/{rid}/confirm")
def confirm(event: int, rid: int, data: Receipt, user: User, cur: DB):
    from decimal import Decimal

    own(cur, event, user)
    entrant = one(
        cur,
        """select c.player_id,c.team_id from registrations r join competitors c
        on c.competitor_id=r.competitor_id where r.registration_id=:r and r.tournament_id=:e""",
        r=rid,
        e=event,
    )
    if entrant["team_id"]:
        one(
            cur,
            "select team_id from teams where team_id=:t for update",
            t=entrant["team_id"],
        )
    cur.execute(
        """select player_id from players where player_id=:p or player_id in
        (select player_id from roster_memberships where team_id=:t and left_at is null)
        order by player_id for update""",
        p=entrant["player_id"],
        t=entrant["team_id"],
    ).fetchall()
    cur.callproc(
        "arena.confirm_registration",
        [
            event,
            rid,
            role(user, "ORGANISER"),
            Decimal(data.amount_paisa) / 100,
            data.reference,
        ],
    )
    return {"registration_id": rid, "status": "CONFIRMED"}


@router.post("/tournaments/{event}/registrations/{rid}/withdraw")
def withdraw(event: int, rid: int, user: User, cur: DB, request: Request):
    uid = role(user, "PLAYER")
    t = one(
        cur, "select status from tournaments where tournament_id=:e for update", e=event
    )
    require(t["status"] == "OPEN", "Registration locked", 409)
    r = one(
        cur,
        "select competitor_id,status from registrations where registration_id=:r and tournament_id=:e for update",
        r=rid,
        e=event,
    )
    can_enter(cur, r["competitor_id"], uid)
    require(r["status"] in ("PENDING", "CONFIRMED"), "Entry already closed", 409)
    cur.execute(
        "update registrations set status='WITHDRAWN' where registration_id=:r", r=rid
    )
    audit(cur, uid, "ENTRY", rid, "WITHDRAW", request.state.rid)
    return {"status": "WITHDRAWN"}


@router.post("/tournaments/{event}/seed")
def seed(event: int, user: User, cur: DB, request: Request):
    uid = role(user, "ORGANISER")
    target = league.tournament(cur, event, uid)
    if target["format"] == "LEAGUE":
        return league.seed(cur, target, uid, request.state.rid)
    cur.callproc("arena.lock_and_seed", [event, uid])
    return {"status": "IN_PROGRESS"}


@router.get("/tournaments/{event}/bracket", response_model=Bracket)
def bracket(event: int, cur: DB):
    public_event(cur, event)
    return {
        "stages": rows(
            cur,
            "select stage_id,name,stage_order,format from stages where tournament_id=:e order by stage_order",
            e=event,
        ),
        "matches": rows(
            cur,
            """select m.match_id,m.stage_id,m.round_no,m.scheduled_at,m.best_of,m.status,
            v.winner_registration_id from matches m join stages s on s.stage_id=m.stage_id left join v_public_results v
            on v.match_id=m.match_id where s.tournament_id=:e order by m.round_no,m.match_id""",
            e=event,
        ),
        "slots": rows(
            cur,
            """select p.match_id,p.slot_no,p.registration_id from match_participants p join matches m
            on m.match_id=p.match_id join stages s on s.stage_id=m.stage_id where s.tournament_id=:e order by p.match_id,p.slot_no""",
            e=event,
        ),
        "links": rows(
            cur,
            """select b.* from bracket_links b join matches m on m.match_id=b.source_match_id
            join stages s on s.stage_id=m.stage_id where s.tournament_id=:e order by source_match_id""",
            e=event,
        ),
    }


@router.get("/tournaments/{event}/prizes")
def public_prizes(event: int, cur: DB):
    public_event(cur, event)
    return {
        "items": rows(
            cur,
            """select placement,amount*100 amount_paisa
            from prize_allocations where tournament_id=:e order by placement""",
            e=event,
        )
    }


@router.get("/tournaments/{event}/leaderboard")
def standings(event: int, cur: DB):
    target = public_event(cur, event)
    if target["format"] == "LEAGUE":
        ranking, complete = league.standings(cur, event)
        official = target["status"] in ("COMPLETED", "SETTLED")
        if not official or (
            complete and all(entry["placement"] == entry["rank"] for entry in ranking)
        ):
            return {"items": ranking, "complete": complete, "official": official}
    return {
        "items": rows(
            cur,
            """select registration_id,competitor_id,placement from registrations
        where tournament_id=:e and placement is not null order by placement""",
            e=event,
        )
    }


@router.get("/matches/{mid}")
def match_detail(mid: int, cur: DB):
    info = one(
        cur,
        """select m.match_id,s.tournament_id,m.round_no,m.best_of,m.scheduled_at,m.status
        from matches m join stages s on s.stage_id=m.stage_id join tournaments t on t.tournament_id=s.tournament_id
        where m.match_id=:m and t.status<>'DRAFT'""",
        m=mid,
    )
    info["scores"] = rows(
        cur,
        """select h.game_no,h.score_a,h.score_b from game_history h join matches m
        on m.final_result_id=h.result_id where m.match_id=:m order by h.game_no""",
        m=mid,
    )
    return info


@router.put("/matches/{mid}/referees/{referee}")
def assign(mid: int, referee: int, user: User, cur: DB):
    uid = role(user, "ORGANISER")
    event = league.event_for_match(cur, mid)
    if event is not None:
        league.tournament(cur, event, uid)
    m = match(cur, mid)
    require(m["organiser_id"] == uid)
    require(m["status"] in ("SCHEDULED", "CHECKED_IN"), "Assignment locked", 409)
    require(
        not cur.execute(
            """select 1 from match_participants p join registered_roster rr on rr.registration_id=p.registration_id
            where p.match_id=:m and rr.player_id=:r""",
            m=mid,
            r=referee,
        ).fetchone(),
        "Participant conflict",
        409,
    )
    if event is not None:
        one(cur, "select user_id from referees where user_id=:r for update", r=referee)
        league.check_referee(cur, mid, referee)
    cur.execute(
        """insert into referee_assignments select :m,f.user_id,systimestamp from referees f join users u on u.user_id=f.user_id
        where f.user_id=:r and u.status='ACTIVE' and not exists(select 1 from referee_assignments where match_id=:m and referee_id=:r)""",
        m=mid,
        r=referee,
    )
    one(
        cur,
        "select referee_id from referee_assignments where match_id=:m and referee_id=:r",
        m=mid,
        r=referee,
    )
    return {"referee_id": referee}


@router.put("/matches/{mid}/slots/{slot}/check-in")
def check_in(mid: int, slot: int, user: User, cur: DB):
    m = match(cur, mid)
    require(m["status"] in ("SCHEDULED", "CHECKED_IN"), "Check-in closed", 409)
    uid = role(user, "PLAYER")
    cur.execute(
        """update match_participants p set checked_in_at=coalesce(checked_in_at,systimestamp)
        where match_id=:m and slot_no=:s and exists(select 1 from registered_roster r where
        r.registration_id=p.registration_id and r.player_id=:u and r.member_role in ('CAPTAIN','SOLO'))""",
        m=mid,
        s=slot,
        u=uid,
    )
    require(cur.rowcount)
    cur.execute(
        """update matches set status='CHECKED_IN' where match_id=:m and
        2=(select count(checked_in_at) from match_participants where match_id=:m)""",
        m=mid,
    )
    return {"slot_no": slot, "checked_in": True}


@router.put("/matches/{mid}/games/{game}")
def score(mid: int, game: int, data: Score, user: User, cur: DB, request: Request):
    m = match(cur, mid)
    uid = official(cur, mid, user)
    require(
        m["status"] == "CHECKED_IN"
        and 1 <= game <= m["best_of"]
        and data.score_a != data.score_b,
        "Invalid game or match state",
        409,
    )
    cur.execute(
        """merge into match_games g using (select :m mid,:n num from dual) k
        on (g.match_id=k.mid and g.game_no=k.num) when matched then update set score_a=:a,score_b=:b
        when not matched then insert values(k.mid,k.num,:a,:b)""",
        m=mid,
        n=game,
        a=data.score_a,
        b=data.score_b,
    )
    audit(cur, uid, "MATCH", mid, "SCORE", request.state.rid)
    return {"game_no": game, **data.model_dump()}


@router.post("/matches/{mid}/submit")
def submit(mid: int, user: User, cur: DB, request: Request):
    m = match(cur, mid)
    uid = official(cur, mid, user)
    require(m["status"] == "CHECKED_IN", "Check-in required", 409)
    games = rows(
        cur,
        "select game_no,score_a,score_b from match_games where match_id=:m order by game_no",
        m=mid,
    )
    a = b = 0
    goal = (m["best_of"] + 1) // 2
    for index, g in enumerate(games, 1):
        require(g["game_no"] == index and max(a, b) < goal, "Invalid series", 409)
        a += g["score_a"] > g["score_b"]
        b += g["score_b"] > g["score_a"]
    require(max(a, b) == goal, "Series incomplete", 409)
    cur.execute("update matches set status='RESULT_SUBMITTED' where match_id=:m", m=mid)
    audit(cur, uid, "MATCH", mid, "SUBMIT", request.state.rid)
    return {"status": "RESULT_SUBMITTED"}


@router.post("/matches/{mid}/verify")
def verify(mid: int, data: Reason, user: User, cur: DB):
    m = match(cur, mid)
    uid = official(cur, mid, user)
    require(m["status"] == "RESULT_SUBMITTED", "Submission required", 409)
    author = one(
        cur,
        """select actor_id from audit_events where entity_type='MATCH' and entity_id=:m and
        action_name='SUBMIT' order by event_id desc fetch first 1 row only""",
        m=mid,
    )["actor_id"]
    require(author != uid, "A second assigned referee must verify", 403)
    cur.callproc("arena.verify_result", [mid, author, uid, data.reason])
    return {"status": "VERIFIED_PENDING_WINDOW"}


@router.post("/matches/{mid}/disputes", status_code=201)
def dispute(mid: int, data: Reason, user: User, cur: DB):
    cur.callproc("arena.file_case", [mid, role(user, "PLAYER"), data.reason])
    return one(
        cur,
        "select dispute_id,status from disputes where match_id=:m and status='OPEN'",
        m=mid,
    )


@router.post("/disputes/{case_id}/decision")
def decision(case_id: int, data: Decision, user: User, cur: DB):
    uid = role(user, "REFEREE")
    one(
        cur, "select dispute_id from disputes where dispute_id=:c for update", c=case_id
    )
    require(
        assigned_reviewer(cur, case_id) == uid, "Assigned independent reviewer required"
    )
    cur.callproc("arena.decide", [case_id, uid, data.outcome, data.reason])
    return {"status": "RESOLVED"}


def assigned_reviewer(cur, case_id):
    record = cur.execute(
        """select action_name from audit_events where entity_type='CASE' and entity_id=:c
        and action_name like 'REVIEWER:%' order by event_id desc fetch first 1 row only""",
        c=case_id,
    ).fetchone()
    return int(record[0].split(":")[1]) if record else None


@router.put("/disputes/{case_id}/reviewer/{referee}")
def choose_reviewer(case_id: int, referee: int, user: User, cur: DB, request: Request):
    uid = role(user, "ORGANISER")
    case = one(
        cur,
        """select d.match_id,t.organiser_id from disputes d join matches m on m.match_id=d.match_id
        join stages s on s.stage_id=m.stage_id join tournaments t on t.tournament_id=s.tournament_id
        where d.dispute_id=:c and d.status<>'RESOLVED' for update of d.status""",
        c=case_id,
    )
    require(uid == case["organiser_id"])
    require(referee != uid, "Select an independent referee", 409)
    one(
        cur,
        "select f.user_id from referees f join users u on u.user_id=f.user_id where f.user_id=:r and u.status='ACTIVE'",
        r=referee,
    )
    conflict = cur.execute(
        """select referee_id from referee_assignments where match_id=:m and referee_id=:r
        union all select rr.player_id from match_participants p join registered_roster rr on rr.registration_id=p.registration_id
        where p.match_id=:m and rr.player_id=:r""",
        m=case["match_id"],
        r=referee,
    ).fetchone()
    require(not conflict, "Reviewer participated in this match", 409)
    audit(cur, uid, "CASE", case_id, f"REVIEWER:{referee}", request.state.rid)
    return {"reviewer_id": referee}


@router.post("/matches/{mid}/finalize")
def finalize(mid: int, user: User, cur: DB, request: Request):
    uid = role(user, "ORGANISER")
    event = league.event_for_match(cur, mid)
    if event is not None:
        target = league.tournament(cur, event, uid)
    cur.callproc("arena.finalize_match", [mid, uid])
    if event is not None:
        status = target["status"]
        if league.generated(cur, event):
            status = league.settle(cur, target, uid, request.state.rid, automatic=True)
        return {
            "status": "FINALIZED",
            "tournament_status": status,
        }
    return {"status": "FINALIZED"}


@router.post("/tournaments/{event}/settle")
def settle(event: int, user: User, cur: DB, request: Request):
    uid = role(user, "ORGANISER")
    target = league.tournament(cur, event, uid)
    require(
        target["format"] == "LEAGUE",
        "Only league events use this settlement action",
        409,
    )
    return {"status": league.settle(cur, target, uid, request.state.rid)}
