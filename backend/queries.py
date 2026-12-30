import json
import re
from datetime import UTC, datetime
from time import perf_counter

from bson import ObjectId
from fastapi import APIRouter, Request
from fastapi.encoders import jsonable_encoder
from pydantic import Field, StrictInt, StrictStr

from .auth import Input, User, role
from .db import DB, ROOT, fetched_rows, require
from .responses import Results

router = APIRouter(tags=["Academic Query Center"])
mongo_specs = json.loads((ROOT / "backend/mongo_queries.json").read_text())
defaults = dict(
    title="Valorant",
    mode_name="LAN",
    term="Falcons",
    from_time="2024-01-01 00:00 +00:00",
    to_time="2030-01-01 00:00 +00:00",
    event_id=1,
    team_id=1,
    match_id=11,
    stage_id=1,
    sponsor_id=1,
    league_id=55,
    first_id=1,
    second_id=3,
    minimum=3,
    open_id=56,
    match=11,
    game=1,
    player=1,
    map="Ascent",
    dispute=1,
    until="2026-01-01",
    source="fixture",
    limit=10,
    **{"from": "2024-01-01"},
)
catalog = {}
for section in (
    (ROOT / "docs/query_catalog.md").read_text(encoding="utf-8").split("\n## ")[1:]
):
    heading, _, description, *_ = section.splitlines()
    qid, title = heading.split(" · ", 1)
    concept, screen, *_ = description.split(" · ")
    source = "Oracle" if qid not in mongo_specs else "MongoDB"
    sql = (
        (ROOT / "database/oracle/queries" / (qid + ".sql"))
        .read_text()
        .strip()
        .rstrip(";")
        if source == "Oracle"
        else None
    )
    if sql and not re.match(r"^(SELECT|WITH)\b", sql, re.I):
        raise ValueError("Unexpected operation in retrieval catalog")
    keys = sorted(
        set(
            re.findall(r":([a-z_]\w*)", sql)
            if sql
            else re.findall(r"p\.(\w+)", description)
        )
    )
    catalog[qid] = dict(
        id=qid,
        title=title,
        purpose=title,
        source=source,
        concept=concept,
        screen=screen,
        parameters={k: defaults[k] for k in keys},
        operation="read",
        statement=sql or mongo_specs[qid],
    )


class QueryInput(Input):
    filters: dict[str, StrictStr | StrictInt] = Field(
        default_factory=dict, max_length=8
    )
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=200)


def parameters(entry, overrides):
    values = entry["parameters"].copy()
    require(not overrides.keys() - values.keys(), "Unsupported filter", 422)
    values.update(overrides)
    for k, v in list(values.items()):
        if type(defaults[k]) is int:
            require(
                type(v) is int and 0 < v <= (100 if k == "limit" else 9999999999),
                "Invalid numeric filter",
                422,
            )
        else:
            require(
                isinstance(v, str) and 0 < len(v) <= 100, "Invalid text filter", 422
            )
        try:
            if k in ("from", "until"):
                stamp = datetime.fromisoformat(v)
                values[k] = stamp.replace(tzinfo=UTC) if stamp.tzinfo is None else stamp
            if k in ("from_time", "to_time"):
                datetime.strptime(v, "%Y-%m-%d %H:%M %z")
        except ValueError:
            require(False, "Invalid date filter", 422)
    return values


def resolve(template, params):
    if isinstance(template, dict):
        if set(template) == {"$parameter"}:
            return params[template["$parameter"]]
        return {k: resolve(v, params) for k, v in template.items()}
    if isinstance(template, list):
        return [resolve(v, params) for v in template]
    return template


def mongo_result(db, qid, params):
    spec = resolve(mongo_specs[qid], params)
    collection = db[spec["collection"]]
    if "pipeline" in spec:
        return list(collection.aggregate(spec["pipeline"], maxTimeMS=10000))
    cursor = collection.find(spec["filter"], spec.get("projection")).max_time_ms(10000)
    if "sort" in spec:
        cursor = cursor.sort(list(spec["sort"].items()))
    if "limit" in spec:
        cursor = cursor.limit(spec["limit"])
    return list(cursor)


@router.get("/queries")
def query_catalog(user: User):
    role(user, "ADMIN")
    return {"items": list(catalog.values())}


@router.post("/queries/{qid}/run", response_model=Results)
def run_query(qid: str, data: QueryInput, request: Request, user: User, cur: DB):
    role(user, "ADMIN")
    require(qid in catalog, "Unknown query", 404)
    entry = catalog[qid]
    params = parameters(entry, data.filters)
    start = perf_counter()
    if entry["source"] == "Oracle":
        cur.execute(entry["statement"], params)
        columns = [c.name.lower() for c in cur.description]
        items = fetched_rows(cur)
    else:
        items = mongo_result(request.app.state.mongo, qid, params)
        columns = list(dict.fromkeys(k for doc in items for k in doc))
    page = items[data.offset : data.offset + data.limit]
    return {
        "query_id": qid,
        "source": entry["source"],
        "columns": columns,
        "items": jsonable_encoder(page, custom_encoder={ObjectId: str}),
        "returned_count": len(page),
        "total": len(items),
        "elapsed_ms": round((perf_counter() - start) * 1000, 3),
        "next_offset": data.offset + len(page)
        if data.offset + len(page) < len(items)
        else None,
    }
