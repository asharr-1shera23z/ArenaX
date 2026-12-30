"""Bound master-data and draft CRUD. Identifiers originate in the server registry."""

from datetime import UTC
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import (
    AwareDatetime,
    Field,
    ValidationError,
    create_model,
    model_validator,
)

from .auth import Input, User, role
from .db import DB, audit, next_id, one, require, rows
from .responses import Platform

router = APIRouter(tags=["Discovery and management"])
Name = Annotated[str, Field(min_length=1, max_length=90, pattern=r"\S")]
Positive = Annotated[int, Field(gt=0, le=9999999999)]


class Team(Input):
    name: Name


class Game(Team):
    publisher: Annotated[str, Field(max_length=80)] | None = None


class Venue(Team):
    city: Annotated[str, Field(min_length=1, max_length=60)]
    capacity: Annotated[int, Field(gt=0, le=999999)]


class Tournament(Input):
    name: Annotated[str, Field(min_length=1, max_length=100)]
    title_id: Positive
    format: Literal["SINGLE_ELIM", "LEAGUE"]
    entry_type: Literal["SOLO", "TEAM"]
    modality: Literal["ONLINE", "LAN"]
    platform: Annotated[str, Field(min_length=1, max_length=80)] | None = None
    venue_id: Positive | None = None
    ticket_capacity: Annotated[int, Field(ge=0, le=999999)] | None = None
    capacity: Literal[2, 4, 8, 16, 32, 64, 128, 256]
    roster_size: Annotated[int, Field(ge=1, le=99)]
    fee_paisa: Annotated[int, Field(ge=0, le=999999999999)]
    deadline: AwareDatetime
    start_at: AwareDatetime

    @model_validator(mode="after")
    def rules(self):
        if self.deadline >= self.start_at or (self.entry_type == "SOLO") != (
            self.roster_size == 1
        ):
            raise ValueError("Check roster size and dates")
        if self.modality == "LAN":
            if self.platform or self.venue_id is None or self.ticket_capacity is None:
                raise ValueError("Select a venue and ticket capacity")
        elif (
            not self.platform
            or self.venue_id is not None
            or self.ticket_capacity is not None
        ):
            raise ValueError("Select an online platform")
        return self


class Page(Input):
    cursor: Annotated[int, Field(ge=0)] | None = None
    limit: Annotated[int, Field(ge=1, le=100)] = 25
    search: Annotated[str, Field(max_length=90)] = ""
    sort: Literal["asc", "desc"] = "asc"


def paged(cur, sql, key, page, binds):
    ascending = page.sort == "asc"
    if page.cursor is not None:
        sql += f" and {key} {'>' if ascending else '<'} :cursor_id"
        binds["cursor_id"] = page.cursor
    items = rows(
        cur,
        sql + f" order by {key} {page.sort} fetch first :take rows only",
        **binds,
        take=page.limit + 1,
    )
    return {
        "items": items[: page.limit],
        "nextCursor": items[page.limit - 1][key] if len(items) > page.limit else None,
    }


EVENT_FIELDS = """tournament_id,organiser_id,title_id,name,format,entry_type,modality,platform,
    venue_id,ticket_capacity,capacity,roster_size,entry_fee*100 fee_paisa,deadline,start_at,status,
    (select count(*) from registrations r where r.tournament_id=tournaments.tournament_id
        and r.status='CONFIRMED') confirmed_count"""
TABLES = [
    (
        "game-titles",
        "game_titles",
        "title_id",
        Game,
        "title_id,name,publisher",
        None,
        "ADMIN",
    ),
    (
        "venues",
        "venues",
        "venue_id",
        Venue,
        "venue_id,name,city,capacity",
        None,
        "ADMIN",
    ),
    (
        "teams",
        "teams",
        "team_id",
        Team,
        "team_id,name,status,created_by",
        "created_by",
        "PLAYER",
    ),
    (
        "tournaments",
        "tournaments",
        "tournament_id",
        Tournament,
        EVENT_FIELDS,
        "organiser_id",
        "ORGANISER",
    ),
]


def install_resource(path, table, key, model, fields, owner, permission):
    prefix = "/" + path
    public = " and status<>'DRAFT'" if owner else ""
    patch_model = create_model(
        model.__name__ + "Patch",
        __base__=Input,
        **{
            k: (field.rebuild_annotation() | None, None)
            for k, field in model.model_fields.items()
        },
    )

    def listing(
        cur: DB,
        page: Annotated[Page, Depends()],
        status: str | None = None,
        title_id: int | None = None,
        format: Literal["SINGLE_ELIM", "LEAGUE"] | None = None,
    ):
        # Oracle treats an empty string as NULL.
        query = f"select {fields} from {table} where (:term is null or instr(lower(name),lower(:term))>0)"
        binds = {"term": page.search}
        if status:
            require(bool(owner), "Unsupported status filter", 422)
            query += " and status=:status"
            binds["status"] = status
        if title_id is not None:
            require(table == "tournaments", "Unsupported title filter", 422)
            query += " and title_id=:title_id"
            binds["title_id"] = title_id
        if format:
            require(table == "tournaments", "Unsupported tournament format filter", 422)
            query += " and format=:event_format"
            binds["event_format"] = format
        return paged(cur, query + public, key, page, binds)

    def detail(record_id: int, cur: DB):
        return one(
            cur, f"select {fields} from {table} where {key}=:k" + public, k=record_id
        )

    def owned_list(user: User, cur: DB, page: Annotated[Page, Depends()]):
        uid = role(user, permission)
        return paged(
            cur,
            f"select {fields} from {table} where {owner}=:actor_id and "
            "(:term is null or instr(lower(name),lower(:term))>0)",
            key,
            page,
            {"actor_id": uid, "term": page.search},
        )

    def values(data, cur):
        record = data.model_dump()
        if table == "tournaments":
            record["entry_fee"] = Decimal(record.pop("fee_paisa")) / 100
            for col in ("deadline", "start_at"):
                record[col] = record[col].astimezone(UTC).replace(tzinfo=None)
            if record["venue_id"]:
                venue = one(
                    cur,
                    "select capacity from venues where venue_id=:k for update",
                    k=record["venue_id"],
                )
                require(
                    record["ticket_capacity"] <= venue["capacity"],
                    "Venue capacity exceeded",
                    409,
                )
        return record

    def create(data: model, request: Request, user: User, cur: DB):
        uid = role(user, permission)
        record = values(data, cur)
        record[key] = next_id(cur)
        if owner:
            record[owner] = uid
        cur.execute(
            f"insert into {table} ({','.join(record)}) values "
            f"({','.join(':' + k for k in record)})",
            record,
        )
        if table == "teams":
            cur.execute(
                "insert into competitors(competitor_id,team_id) values(ax_id.nextval,:k)",
                k=record[key],
            )
        audit(cur, uid, table, record[key], "CREATE", request.state.rid)
        return one(cur, f"select {fields} from {table} where {key}=:k", k=record[key])

    def editable(cur, user, record_id):
        uid = role(user, permission)
        row = one(cur, f"select * from {table} where {key}=:k for update", k=record_id)
        if owner:
            require(row[owner] == uid)
            require(
                row["status"] == "DRAFT", "Only drafts can be edited or deleted", 409
            )
        return uid

    def replace(record_id: int, data: model, request: Request, user: User, cur: DB):
        uid = editable(cur, user, record_id)
        record = values(data, cur)
        if table == "venues":
            max_tickets = cur.execute(
                "select max(ticket_capacity) from tournaments where venue_id=:k",
                k=record_id,
            ).fetchone()[0]
            require(
                record["capacity"] >= (max_tickets or 0),
                "Existing tournament needs more seats",
                409,
            )
        cur.execute(
            f"update {table} set "
            + ",".join(k + "=:" + k for k in record)
            + f" where {key}=:k",
            dict(record, k=record_id),
        )
        audit(cur, uid, table, record_id, "UPDATE", request.state.rid)
        return one(cur, f"select {fields} from {table} where {key}=:k", k=record_id)

    def patch(record_id: int, data: patch_model, request: Request, user: User, cur: DB):
        editable(cur, user, record_id)
        existing = one(cur, f"select {fields} from {table} where {key}=:k", k=record_id)
        changes = data.model_dump(exclude_unset=True)
        require(changes, "Provide at least one change", 422)
        current = {k: existing[k] for k in model.model_fields}
        for k in ("start_at", "deadline"):
            if k in current and current[k].tzinfo is None:
                current[k] = current[k].replace(tzinfo=UTC)
        try:
            merged = model.model_validate(current | changes)
        except ValidationError:
            require(False, "Incompatible field values", 422)
        return replace(record_id, merged, request, user, cur)

    def delete(record_id: int, request: Request, user: User, cur: DB):
        uid = editable(cur, user, record_id)
        if table == "teams":
            cur.execute("delete from competitors where team_id=:k", k=record_id)
        cur.execute(f"delete from {table} where {key}=:k", k=record_id)
        audit(cur, uid, table, record_id, "DELETE", request.state.rid)
        return {"deleted": record_id}

    if owner:
        router.add_api_route(
            "/me" + prefix, owned_list, methods=["GET"], name="my_" + table
        )

        def my_record(record_id: int, user: User, cur: DB):
            return one(
                cur,
                f"select {fields} from {table} where {key}=:k and {owner}=:u",
                k=record_id,
                u=role(user, permission),
            )

        router.add_api_route(
            "/me" + prefix + "/{record_id}",
            my_record,
            methods=["GET"],
            name="my_record_" + table,
        )
    for route, fn, verb in [
        (prefix, listing, "GET"),
        (prefix, create, "POST"),
        (prefix + "/{record_id}", detail, "GET"),
        (prefix + "/{record_id}", replace, "PUT"),
        (prefix + "/{record_id}", patch, "PATCH"),
        (prefix + "/{record_id}", delete, "DELETE"),
    ]:
        router.add_api_route(
            route,
            fn,
            methods=[verb],
            name=fn.__name__ + "_" + table,
            status_code=201 if fn == create else 200,
        )


for spec in TABLES:
    install_resource(*spec)


@router.get("/platform", response_model=Platform)
def platform(cur: DB):
    return one(
        cur,
        """select (select count(*) from tournaments where status<>'DRAFT') tournaments,
        (select count(*) from players) players,(select count(*) from teams where status='ACTIVE') teams,
        (select count(*) from v_public_results) finalized_matches from dual""",
    )


@router.get("/featured")
def featured(cur: DB):
    return {
        "items": rows(
            cur,
            """select tournament_id,name,status,start_at,entry_fee*100 fee_paisa from tournaments
        where status='OPEN' and start_at>systimestamp order by start_at,tournament_id fetch first 8 rows only""",
        )
    }


@router.get("/players")
def players(cur: DB, page: Annotated[Page, Depends()]):
    return paged(
        cur,
        "select player_id,gamer_tag from players where (:term is null or instr(gamer_tag,lower(:term))>0)",
        "player_id",
        page,
        {"term": page.search},
    )


@router.get("/players/{player_id}")
def player(player_id: int, cur: DB):
    return one(
        cur, "select player_id,gamer_tag from players where player_id=:p", p=player_id
    )
