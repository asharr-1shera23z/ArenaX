import json
import logging
import os
from uuid import uuid4

import oracledb
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError, PyMongoError
from starlette.exceptions import HTTPException

from . import (
    admin,
    auth,
    competition,
    desks,
    finance,
    integrity,
    people,
    queries,
    reports,
    resources,
    telemetry,
)
from .db import DB, lifespan
from .responses import ErrorResponse

app = FastAPI(
    title="ArenaX",
    version="1.0.0",
    lifespan=lifespan,
    responses={
        n: {"model": ErrorResponse} for n in (401, 403, 404, 409, 422, 429, 500, 503)
    },
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "ARENAX_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
log = logging.getLogger("uvicorn.error")


def error(request, status, code, message):
    return JSONResponse(
        {"error": {"code": code, "message": message, "requestId": request.state.rid}},
        status_code=status,
    )


@app.middleware("http")
async def identify(request: Request, call_next):
    request.state.rid = uuid4().hex
    try:
        response = await call_next(request)
    except Exception as exc:
        log.error(
            json.dumps(
                {"requestId": request.state.rid, "exception": type(exc).__name__}
            )
        )
        response = error(request, 500, "INTERNAL", "Request could not be completed")
    response.headers["X-Request-ID"] = request.state.rid
    response.headers["Cache-Control"] = "no-store"
    log.info(
        json.dumps(
            {
                "requestId": request.state.rid,
                "method": request.method,
                "status": response.status_code,
                "route": getattr(request.scope.get("route"), "path", None),
            }
        )
    )
    return response


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return error(
        request,
        exc.status_code,
        {
            401: "UNAUTHENTICATED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "INVALID_INPUT",
        }.get(exc.status_code, "REQUEST_FAILED"),
        exc.detail,
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    fields = [str(e["loc"][-1]) for e in exc.errors()]
    return error(request, 422, "INVALID_INPUT", "Check fields: " + ", ".join(fields))


@app.exception_handler(oracledb.Error)
async def oracle_error(request, exc):
    code = getattr(exc.args[0], "code", 0)
    if code == 1403:
        return error(request, 404, "NOT_FOUND", "Record unavailable")
    if code in (1, 54, 60, 1400, 2290, 2291, 2292, 12899) or 20000 <= code <= 20999:
        message = {
            1: "Duplicate identifier or reference",
            2292: "Dependent records exist",
            2291: "Referenced record unavailable",
            54: "Record is busy",
        }.get(code, "Action conflicts with the current record or competition rules")
        return error(request, 409, "CONFLICT", message)
    if code in (0, 1017, 3113, 3114) or 12000 <= code < 12700:
        return error(request, 503, "ORACLE_UNAVAILABLE", "Oracle unavailable")
    log.error(json.dumps({"requestId": request.state.rid, "oracleCode": code}))
    return error(request, 500, "DATABASE_ERROR", "Database operation failed")


@app.exception_handler(PyMongoError)
async def mongo_error(request, exc):
    if isinstance(exc, DuplicateKeyError):
        return error(request, 409, "DUPLICATE", "Duplicate document")
    return error(request, 503, "MONGO_UNAVAILABLE", "Document service unavailable")


@app.get("/api/v1/health", tags=["Service"])
def health(request: Request, cur: DB):
    cur.execute("select 1 from dual").fetchone()
    request.app.state.mongo.command("ping")
    return {"oracle": "up", "mongodb": "up"}


app.include_router(auth.router, prefix="/api/v1")
for module in (
    resources,
    people,
    competition,
    desks,
    integrity,
    finance,
    reports,
    queries,
    admin,
    telemetry,
):
    app.include_router(module.router, prefix="/api/v1")
