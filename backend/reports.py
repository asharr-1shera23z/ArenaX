import json
from datetime import UTC, datetime
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Query, Request
from pydantic import AwareDatetime

from database.migration import migrate

from .auth import User, role
from .cloud_config import hosted, snapshot_pin
from .db import DB, ROOT, one, require, rows
from .queries import mongo_result

router = APIRouter(tags=["Dashboards and integration"])
sync_lock = Lock()


@router.get("/dashboard")
def dashboard(
    user: User,
    cur: DB,
    request: Request,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
):
    uid = user["user_id"]
    require(not start or not end or start < end, "Invalid date range", 422)
    date_binds = {
        k: v.astimezone(UTC).replace(tzinfo=None) if v else None
        for k, v in (("first_at", start), ("last_at", end))
    }
    scope = """from tournaments t where (:all_events=1 or t.organiser_id=:actor_id) and
        (:first_at is null or t.start_at>=:first_at) and (:last_at is null or t.start_at<:last_at)"""
    owner_binds = dict(
        date_binds, all_events=int("ADMIN" in user["roles"]), actor_id=uid
    )
    output = {
        "source": "live",
        "user_id": uid,
        "upcoming": rows(
            cur,
            """select tournament_id,name,start_at from tournaments
                  where status='OPEN' and start_at>systimestamp and (:first_at is null or start_at>=:first_at)
                  and (:last_at is null or start_at<:last_at) order by start_at,tournament_id fetch first 12 rows only""",
            **date_binds,
        ),
    }
    if "PLAYER" in user["roles"]:
        output["entries"] = rows(
            cur,
            """select r.tournament_id,r.registration_id,r.status,r.placement from registrations r
            join registered_roster rr on rr.registration_id=r.registration_id where rr.player_id=:u order by r.registration_id desc""",
            u=uid,
        )
    if "REFEREE" in user["roles"]:
        output["assignments"] = rows(
            cur,
            """select m.match_id,m.status,m.scheduled_at from referee_assignments a
            join matches m on m.match_id=a.match_id where a.referee_id=:u order by m.scheduled_at,m.match_id""",
            u=uid,
        )
    if "SPONSOR" in user["roles"]:
        output["funding"] = rows(
            cur,
            """select sponsorship_id,registration_id,amount*100 amount_paisa,status from sponsorships
            where sponsor_id in(select sponsor_id from sponsor_users where user_id=:u) order by sponsorship_id""",
            u=uid,
        )
    if set(user["roles"]).intersection({"ADMIN", "ORGANISER"}):
        output["statuses"] = rows(
            cur,
            "select status,count(*) events "
            + scope
            + " group by status order by status",
            **owner_binds,
        )
        output["capacity_finance"] = rows(
            cur,
            """select v.tournament_id,t.capacity,v.confirmed_count,v.gross*100 gross_paisa,
            v.refunded*100 refunded_paisa,v.paid_out*100 paid_out_paisa,v.ticket_sales*100 ticket_sales_paisa
            from v_tournament_revenue v join tournaments t on t.tournament_id=v.tournament_id where v.tournament_id in
            (select t.tournament_id """
            + scope
            + ") order by v.tournament_id",
            **owner_binds,
        )
        output["match_statuses"] = rows(
            cur,
            """select m.status,count(*) matches from matches m join stages s on s.stage_id=m.stage_id
            where s.tournament_id in(select t.tournament_id """
            + scope
            + ") group by m.status order by m.status",
            **owner_binds,
        )
        output["dispute_trend"] = rows(
            cur,
            """select to_char(d.created_at at time zone 'UTC','YYYY-MM') month_key,count(*) cases
            from disputes d join matches m on m.match_id=d.match_id join stages s on s.stage_id=m.stage_id
            where s.tournament_id in(select t.tournament_id """
            + scope
            + ") group by to_char(d.created_at at time zone 'UTC','YYYY-MM') order by month_key",
            **owner_binds,
        )
    return output


@router.get("/analytics/performance")
def performance(request: Request, user: User):
    db = request.app.state.mongo
    return {
        "source": "live_mongodb",
        "kills": mongo_result(db, "Q55", {}),
        "kd": mongo_result(db, "Q56", {}),
        "assists": mongo_result(db, "Q57", {}),
        "maps": mongo_result(db, "Q58", {}),
        "rounds": mongo_result(db, "Q59", {}),
    }


@router.get("/me/activity")
def activity(
    user: User, request: Request, limit: Annotated[int, Query(ge=1, le=100)] = 25
):
    docs = (
        request.app.state.mongo.player_activity.find(
            {"player_id": role(user, "PLAYER")}, {"_id": 0}
        )
        .sort("occurred_at", -1)
        .limit(limit)
    )
    return {"source": "live_mongodb", "items": list(docs)}


@router.get("/matches/{mid}/telemetry")
def telemetry(mid: int, request: Request, cur: DB):
    result = one(
        cur,
        """select x.revision_no from matches m join match_results x on x.result_id=m.final_result_id
         where m.match_id=:m and m.status='FINALIZED'""",
        m=mid,
    )
    docs = request.app.state.mongo.match_telemetry.find(
        {"match_id": mid, "result_revision": result["revision_no"]}, {"_id": 0}
    ).sort("game_no", 1)
    return {
        "source": "live_mongodb",
        "revision_no": result["revision_no"],
        "items": list(docs),
    }


def latest():
    for path in sorted((ROOT / "evidence").glob("joint-*/verify.json"), reverse=True):
        phases = [path.with_name(n + ".json") for n in ("initial", "retry", "verify")]
        if not all(p.is_file() for p in phases):
            continue
        reports = [json.loads(p.read_text(encoding="utf-8")) for p in phases]
        if (
            len({r["version"] for r in reports}) == 1
            and all(
                len(r["comparisons"]) == 3
                and all(c["match"] for c in r["comparisons"])
                and all(v["exact_match"] for v in r["collections"].values())
                for r in reports
            )
            and all(v["inserted"] == 0 for v in reports[1]["collections"].values())
        ):
            return reports[-1]
    return None


@router.get("/reports/integration-status")
def integration_status(user: User, request: Request):
    role(user, "ADMIN")
    previous = None if hosted() else latest()
    if not hosted() and previous is None:
        return {"state": "UNVERIFIED", "version": None}
    version = snapshot_pin() if hosted() else previous["version"]
    last_verified = previous["completed_utc"] if previous else None
    with request.app.state.pool.acquire() as conn, conn.cursor() as cur:
        try:
            current = migrate.sync(
                cur, request.app.state.mongo, False, version, emit=lambda *args: None
            )
        except (ValueError, RuntimeError):
            return {
                "state": "STALE_OR_DRIFTED",
                "version": version,
                "last_verified": last_verified,
            }
    return {
        "state": "VERIFIED",
        "version": version,
        "last_verified": last_verified or datetime.now(UTC).isoformat(),
        "comparisons": [
            {"name": c["label"], "matched": c["match"], "rows": len(c["oracle"])}
            for c in current["comparisons"]
        ],
    }


@router.post("/reports/synchronize")
def synchronize(user: User, request: Request):
    role(user, "ADMIN")
    require(sync_lock.acquire(blocking=False), "Synchronization is running", 409)
    try:
        directory = (
            ROOT / "evidence" / datetime.now(UTC).strftime("joint-%Y%m%dT%H%M%S%fZ")
        )
        directory.mkdir(parents=True)
        with request.app.state.pool.acquire() as conn:
            try:
                migrate.joint(
                    conn,
                    request.app.state.mongo,
                    directory,
                    baseline=False,
                    emit=lambda *args: None,
                )
            except (ValueError, RuntimeError):
                require(False, "Snapshot verification failed", 409)
        report = json.loads((directory / "verify.json").read_text())
        return {
            "state": "PENDING_PUBLICATION"
            if hosted() and report["version"] != snapshot_pin()
            else "VERIFIED",
            "version": report["version"],
            "verified_at": report["completed_utc"],
        }
    finally:
        sync_lock.release()
