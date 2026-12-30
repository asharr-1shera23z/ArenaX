from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import Field

from . import league
from .auth import Input, User, role
from .competition import Receipt, Ref, own
from .db import DB, audit, next_id, one, require, rows
from .resources import Positive

router = APIRouter(tags=["Finance"])


class Refund(Receipt):
    reason: Annotated[str, Field(min_length=1, max_length=120)]


class Allocation(Input):
    placement: Annotated[int, Field(ge=1, le=256)]
    amount_paisa: Annotated[int, Field(gt=0, le=999999999999)]


class Payout(Input):
    placement: Positive
    registration_id: Positive
    reference: Ref


class Ticket(Receipt):
    buyer_id: Positive


class Funding(Input):
    sponsor_id: Positive
    registration_id: Positive
    amount_paisa: Annotated[int, Field(gt=0, le=999999999999)]


@router.get("/tournaments/{event}/finance")
def finance(event: int, user: User, cur: DB):
    one(
        cur,
        "select tournament_id from tournaments where tournament_id=:e and organiser_id=:u",
        e=event,
        u=role(user, "ORGANISER"),
    )
    return {
        "summary": one(
            cur,
            """select confirmed_count,gross*100 gross_paisa,refunded*100 refunded_paisa,
        ticket_sales*100 ticket_sales_paisa,paid_out*100 paid_out_paisa from v_tournament_revenue where tournament_id=:e""",
            e=event,
        ),
        "payments": rows(
            cur,
            """select p.payment_id,p.registration_id,p.amount*100 amount_paisa,p.status,p.recorded_at
            from payments p join registrations r on r.registration_id=p.registration_id where r.tournament_id=:e order by p.payment_id""",
            e=event,
        ),
        "refunds": rows(
            cur,
            """select f.refund_id,f.payment_id,f.amount*100 amount_paisa,f.status from refunds f join payments p
            on p.payment_id=f.payment_id join registrations r on r.registration_id=p.registration_id where r.tournament_id=:e order by f.refund_id""",
            e=event,
        ),
        "allocations": rows(
            cur,
            "select placement,amount*100 amount_paisa from prize_allocations where tournament_id=:e order by placement",
            e=event,
        ),
        "payouts": rows(
            cur,
            "select payout_id,placement,registration_id,amount*100 amount_paisa from prize_payouts where tournament_id=:e order by placement",
            e=event,
        ),
        "sponsorships": rows(
            cur,
            """select f.sponsorship_id,f.sponsor_id,f.amount*100 amount_paisa,f.status from sponsorships f
            join registrations r on r.registration_id=f.registration_id where r.tournament_id=:e order by sponsorship_id""",
            e=event,
        ),
    }


@router.post("/tournaments/{event}/payments/{payment}/refunds", status_code=201)
def refund(
    event: int, payment: int, data: Refund, user: User, cur: DB, request: Request
):
    own(cur, event, user)
    p = one(
        cur,
        """select p.amount from payments p join registrations r on r.registration_id=p.registration_id
        where r.tournament_id=:e and p.payment_id=:p and p.status='CONFIRMED' for update of p.amount""",
        e=event,
        p=payment,
    )
    used = cur.execute(
        "select nvl(sum(amount),0) from refunds where payment_id=:p", p=payment
    ).fetchone()[0]
    amount = Decimal(data.amount_paisa) / 100
    require(
        0 < amount <= Decimal(str(p["amount"])) - Decimal(str(used)),
        "Refund exceeds remaining receipt",
        409,
    )
    key = next_id(cur)
    cur.execute(
        "insert into refunds values(:k,:p,:a,:reason,:ref,'RECORDED',systimestamp)",
        k=key,
        p=payment,
        a=amount,
        reason=data.reason,
        ref=data.reference,
    )
    audit(cur, user["user_id"], "REFUND", key, "RECORD", request.state.rid)
    return {"refund_id": key, "amount_paisa": data.amount_paisa}


@router.post("/tournaments/{event}/allocations", status_code=201)
def allocate(event: int, data: Allocation, user: User, cur: DB):
    require(
        own(cur, event, user) == "DRAFT", "Configure awards before publication", 409
    )
    cur.execute(
        "insert into prize_allocations values(:e,:p,:a)",
        e=event,
        p=data.placement,
        a=Decimal(data.amount_paisa) / 100,
    )
    return data


@router.post("/tournaments/{event}/payouts", status_code=201)
def payout(event: int, data: Payout, user: User, cur: DB):
    uid = role(user, "ORGANISER")
    target = league.tournament(cur, event, uid)
    if target["format"] == "LEAGUE":
        prior = cur.execute(
            """select registration_id,reference from prize_payouts
               where tournament_id=:event and placement=:placement""",
            event=event,
            placement=data.placement,
        ).fetchone()
        if prior:
            require(
                prior == (data.registration_id, data.reference),
                "This placement already has a payout",
                409,
            )
            return {"status": "RECORDED"}
    cur.callproc(
        "arena.record_payout",
        [
            event,
            data.placement,
            data.registration_id,
            uid,
            data.reference,
        ],
    )
    return {"status": "RECORDED"}


@router.post("/tournaments/{event}/tickets", status_code=201)
def sell_ticket(event: int, data: Ticket, user: User, cur: DB, request: Request):
    require(
        own(cur, event, user) in ("OPEN", "LOCKED", "IN_PROGRESS"), "Sales closed", 409
    )
    capacity = one(
        cur,
        """select least(t.ticket_capacity,v.capacity) seats from tournaments t join venues v
        on v.venue_id=t.venue_id where t.tournament_id=:e and t.modality='LAN'""",
        e=event,
    )["seats"]
    sold = cur.execute(
        "select count(*) from tickets where tournament_id=:e and status='SOLD'", e=event
    ).fetchone()[0]
    require(sold < capacity, "Ticket capacity reached", 409)
    key = next_id(cur)
    cur.execute(
        "insert into tickets values(:k,:e,:buyer,:price,'SOLD',:ref)",
        k=key,
        e=event,
        buyer=data.buyer_id,
        price=Decimal(data.amount_paisa) / 100,
        ref=data.reference,
    )
    audit(cur, user["user_id"], "TICKET", key, "SELL", request.state.rid)
    return {"ticket_id": key}


@router.post("/sponsorships", status_code=201)
def sponsor(data: Funding, user: User, cur: DB):
    uid = role(user, "SPONSOR")
    one(
        cur,
        "select sponsor_id from sponsor_users where user_id=:u and sponsor_id=:s",
        u=uid,
        s=data.sponsor_id,
    )
    key = next_id(cur)
    cur.execute(
        """insert into sponsorships select :k,:s,r.registration_id,:a,systimestamp,'PENDING'
        from registrations r join tournaments t on t.tournament_id=r.tournament_id where r.registration_id=:r
        and r.status in ('PENDING','CONFIRMED') and t.status in ('OPEN','IN_PROGRESS')""",
        k=key,
        s=data.sponsor_id,
        r=data.registration_id,
        a=Decimal(data.amount_paisa) / 100,
    )
    require(cur.rowcount, "Entry unavailable", 409)
    return {"sponsorship_id": key, "status": "PENDING"}


@router.post("/tournaments/{event}/sponsorships/{funding}/approve")
def approve(event: int, funding: int, user: User, cur: DB):
    own(cur, event, user)
    cur.execute(
        """update sponsorships set status='APPROVED' where sponsorship_id=:s and status='PENDING'
        and registration_id in (select registration_id from registrations where tournament_id=:e)""",
        s=funding,
        e=event,
    )
    require(cur.rowcount, "Funding unavailable", 409)
    return {"status": "APPROVED"}
