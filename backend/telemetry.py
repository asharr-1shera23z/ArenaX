from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Request
from pydantic import Field

from .auth import Input, User, role
from .db import DB, one, require, rows

router = APIRouter(tags=["Telemetry"])
Stat = Annotated[int, Field(ge=0, le=99999)]
Label = Annotated[str, Field(min_length=1, max_length=80)]
ID = Annotated[int, Field(gt=0, le=9999999999)]


class StatLine(Input):
    player_id: ID
    kills: Stat | None = None
    deaths: Stat | None = None
    assists: Stat | None = None
    character: Label | None = None
    agent: Label | None = None
    rounds_won: Stat | None = None


class GameTelemetry(Input):
    game_no: ID
    revision_no: ID
    map: Label
    players: Annotated[list[StatLine], Field(min_length=2, max_length=198)]


@router.post("/matches/{mid}/telemetry", status_code=201)
def capture(mid: int, data: GameTelemetry, user: User, request: Request, cur: DB):
    role(user, "ADMIN")
    info = one(
        cur,
        """select g.name from match_results r join game_history h on h.result_id=r.result_id
        join matches m on m.match_id=r.match_id join stages s on s.stage_id=m.stage_id join tournaments t
        on t.tournament_id=s.tournament_id join game_titles g on g.title_id=t.title_id
        where r.match_id=:m and r.revision_no=:v and h.game_no=:n""",
        m=mid,
        v=data.revision_no,
        n=data.game_no,
    )
    lineup = rows(
        cur,
        """select rr.player_id from match_participants p join registered_roster rr
        on rr.registration_id=p.registration_id where p.match_id=:m""",
        m=mid,
    )
    ids = {line.player_id for line in data.players}
    require(
        ids == {r["player_id"] for r in lineup} and len(ids) == len(data.players),
        "Frozen lineup mismatch",
        422,
    )
    docs = [p.model_dump(exclude_none=True) for p in data.players]
    needed = {
        "Valorant": {"kills", "deaths", "assists"},
        "Tekken 8": {"character", "rounds_won"},
    }.get(info["name"], set())
    require(
        all(needed <= p.keys() for p in docs), "Required game statistics missing", 422
    )
    request.app.state.mongo.match_telemetry.insert_one(
        dict(
            match_id=mid,
            game_no=data.game_no,
            result_revision=data.revision_no,
            title=info["name"],
            map=data.map,
            source="official",
            recorded_at=datetime.now(UTC),
            players=docs,
        )
    )
    return {"match_id": mid, "game_no": data.game_no, "revision_no": data.revision_no}
