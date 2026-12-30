"""Shared wire formats for authentication, tables, charts and competition views."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel


class Session(BaseModel):
    access_token: str
    token_type: Literal["bearer"]
    expires_in: int


class Identity(BaseModel):
    user_id: int
    display_name: str
    roles: list[str]


class Results(BaseModel):
    query_id: str
    source: Literal["Oracle", "MongoDB"]
    columns: list[str]
    items: list[dict[str, Any]]
    returned_count: int
    total: int
    elapsed_ms: float
    next_offset: int | None


class Stage(BaseModel):
    stage_id: int
    name: str
    stage_order: int
    format: str


class Fixture(BaseModel):
    match_id: int
    stage_id: int
    round_no: int
    scheduled_at: datetime
    best_of: int
    status: str
    winner_registration_id: int | None


class Slot(BaseModel):
    match_id: int
    slot_no: int
    registration_id: int | None


class Link(BaseModel):
    source_match_id: int
    target_match_id: int
    target_slot: int


class Bracket(BaseModel):
    stages: list[Stage]
    matches: list[Fixture]
    slots: list[Slot]
    links: list[Link]


class Platform(BaseModel):
    tournaments: int
    players: int
    teams: int
    finalized_matches: int


class ErrorDetail(BaseModel):
    code: str
    message: str
    requestId: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
