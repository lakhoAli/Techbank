"""Additive CRM endpoints for the existing TechBank Global FastAPI application.

Uses the existing SQLite database file but independent tables. Every route
requires an approved recruiter or administrator through existing RBAC.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.auth import require_recruiter
from app.config import DATA_DIR

DB_FILE = DATA_DIR / "tracker.db"
router = APIRouter(prefix="/api/recruitment/clients", tags=["Client CRM"], dependencies=[Depends(require_recruiter)])


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connection():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(DB_FILE), timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=15000")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS crm_contacts (
 id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
 name TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
 phone TEXT NOT NULL DEFAULT '', is_primary INTEGER NOT NULL DEFAULT 0,
 notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crm_contacts_client ON crm_contacts(client_id);
CREATE TABLE IF NOT EXISTS crm_opportunities (
 id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
 title TEXT NOT NULL, estimated_value REAL NOT NULL DEFAULT 0,
 currency TEXT NOT NULL DEFAULT 'USD', stage TEXT NOT NULL DEFAULT 'Lead',
 expected_close_date TEXT NOT NULL DEFAULT '', owner TEXT NOT NULL DEFAULT '',
 notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crm_opportunities_client ON crm_opportunities(client_id);
CREATE TABLE IF NOT EXISTS crm_contracts (
 id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
 reference TEXT NOT NULL, title TEXT NOT NULL,
 type TEXT NOT NULL DEFAULT 'Other', start_date TEXT NOT NULL DEFAULT '',
 end_date TEXT NOT NULL DEFAULT '', fee_type TEXT NOT NULL DEFAULT 'Fixed',
 fee_value REAL NOT NULL DEFAULT 0, currency TEXT NOT NULL DEFAULT 'USD',
 status TEXT NOT NULL DEFAULT 'Draft', notes TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(client_id, reference)
);
CREATE INDEX IF NOT EXISTS idx_crm_contracts_client ON crm_contracts(client_id);
CREATE TABLE IF NOT EXISTS crm_activities (
 id INTEGER PRIMARY KEY AUTOINCREMENT, client_id INTEGER NOT NULL,
 type TEXT NOT NULL DEFAULT 'Note', subject TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '', occurred_at TEXT NOT NULL,
 created_by TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_crm_activities_client ON crm_activities(client_id);
"""


def init_crm() -> None:
    with connection() as db:
        db.executescript(SCHEMA)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ContactIn(StrictModel):
    name: str = Field(min_length=1, max_length=200)
    title: str = Field(default="", max_length=200)
    email: str = Field(default="", max_length=320)
    phone: str = Field(default="", max_length=60)
    is_primary: bool = False
    notes: str = Field(default="", max_length=10000)


class OpportunityIn(StrictModel):
    title: str = Field(min_length=1, max_length=250)
    estimated_value: float = Field(default=0, ge=0, le=1e12)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    stage: Literal["Lead", "Qualified", "Proposal", "Negotiation", "Won", "Lost"] = "Lead"
    expected_close_date: date | None = None
    owner: str = Field(default="", max_length=200)
    notes: str = Field(default="", max_length=10000)


class ContractIn(StrictModel):
    reference: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=250)
    type: Literal["Permanent placement", "Contract staffing", "Staff augmentation", "Other"] = "Other"
    start_date: date | None = None
    end_date: date | None = None
    fee_type: Literal["Fixed", "Percentage", "Hourly", "Monthly"] = "Fixed"
    fee_value: float = Field(default=0, ge=0, le=1e12)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    status: Literal["Draft", "Active", "Expired", "Terminated"] = "Draft"
    notes: str = Field(default="", max_length=10000)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class ActivityIn(StrictModel):
    type: Literal["Call", "Email", "Meeting", "Note", "Follow-up"] = "Note"
    subject: str = Field(min_length=1, max_length=250)
    description: str = Field(default="", max_length=10000)
    occurred_at: date | None = None


MODELS = {
    "contacts": ("crm_contacts", ContactIn),
    "opportunities": ("crm_opportunities", OpportunityIn),
    "contracts": ("crm_contracts", ContractIn),
    "activities": ("crm_activities", ActivityIn),
}


def ensure_client(db: sqlite3.Connection, client_id: int) -> None:
    # Existing backend's clients table is the source of truth.
    try:
        row = db.execute("SELECT id FROM clients WHERE id=?", (client_id,)).fetchone()
    except sqlite3.OperationalError as exc:
        raise HTTPException(503, "Existing clients table unavailable; check database path") from exc
    if row is None:
        raise HTTPException(404, "Client not found")


def as_dict(row: sqlite3.Row) -> dict[str, Any]:
    result = dict(row)
    if "is_primary" in result:
        result["is_primary"] = bool(result["is_primary"])
    return result


def fetch_record(db: sqlite3.Connection, table: str, client_id: int, item_id: int) -> dict[str, Any]:
    row = db.execute(f"SELECT * FROM {table} WHERE id=? AND client_id=?", (item_id, client_id)).fetchone()
    if row is None:
        raise HTTPException(404, "CRM record not found")
    return as_dict(row)


def payload_values(data: BaseModel) -> dict[str, Any]:
    values = data.model_dump(exclude_none=True)
    return {key: (value.isoformat() if isinstance(value, date) else int(value) if isinstance(value, bool) else value) for key, value in values.items()}


def insert(db: sqlite3.Connection, table: str, client_id: int, data: BaseModel) -> dict[str, Any]:
    values = payload_values(data)
    now = utc_now()
    if table == "crm_activities" and not values.get("occurred_at"):
        values["occurred_at"] = now
    values.update(client_id=client_id, created_at=now, updated_at=now)
    cols = ",".join(values)
    placeholders = ",".join("?" for _ in values)
    try:
        cursor = db.execute(f"INSERT INTO {table} ({cols}) VALUES ({placeholders})", tuple(values.values()))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Duplicate CRM record or constraint violation") from exc
    return fetch_record(db, table, client_id, cursor.lastrowid)


def update(db: sqlite3.Connection, table: str, client_id: int, item_id: int, data: BaseModel) -> dict[str, Any]:
    fetch_record(db, table, client_id, item_id)
    values = payload_values(data)
    values["updated_at"] = utc_now()
    assignments = ",".join(f"{key}=?" for key in values)
    try:
        db.execute(f"UPDATE {table} SET {assignments} WHERE id=? AND client_id=?", (*values.values(), item_id, client_id))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Duplicate CRM record or constraint violation") from exc
    return fetch_record(db, table, client_id, item_id)


# The route signatures are generated from a fixed whitelist; no user-provided
# table names or SQL identifiers are interpolated.
def register_crud(entity: str, table: str, model: type[BaseModel]) -> None:
    async def list_items(client_id: int, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
        with connection() as db:
            ensure_client(db, client_id)
            return [as_dict(r) for r in db.execute(f"SELECT * FROM {table} WHERE client_id=? ORDER BY id DESC LIMIT ? OFFSET ?", (client_id, limit, offset))]

    async def create_item(client_id: int, payload: BaseModel):
        with connection() as db:
            ensure_client(db, client_id)
            return insert(db, table, client_id, payload)

    async def patch_item(client_id: int, item_id: int, payload: BaseModel):
        with connection() as db:
            ensure_client(db, client_id)
            return update(db, table, client_id, item_id, payload)

    async def delete_item(client_id: int, item_id: int):
        with connection() as db:
            ensure_client(db, client_id)
            fetch_record(db, table, client_id, item_id)
            db.execute(f"DELETE FROM {table} WHERE id=? AND client_id=?", (item_id, client_id))
        return Response(status_code=204)

    # FastAPI resolves annotations against the function's global namespace.
    # Bind a unique model name per entity for Pydantic request validation.
    create_item.__annotations__["payload"] = model
    patch_item.__annotations__["payload"] = model
    router.add_api_route(f"/{{client_id}}/{entity}", list_items, methods=["GET"], name=f"crm_list_{entity}")
    router.add_api_route(f"/{{client_id}}/{entity}", create_item, methods=["POST"], status_code=201, name=f"crm_create_{entity}")
    router.add_api_route(f"/{{client_id}}/{entity}/{{item_id}}", patch_item, methods=["PATCH"], name=f"crm_update_{entity}")
    router.add_api_route(f"/{{client_id}}/{entity}/{{item_id}}", delete_item, methods=["DELETE"], status_code=204, name=f"crm_delete_{entity}")


for _entity, (_table, _model) in MODELS.items():
    register_crud(_entity, _table, _model)


@router.get("/{client_id}/overview")
async def crm_overview(client_id: int):
    with connection() as db:
        ensure_client(db, client_id)
        totals = {}
        for entity, (table, _) in MODELS.items():
            totals[entity] = db.execute(f"SELECT COUNT(*) FROM {table} WHERE client_id=?", (client_id,)).fetchone()[0]
        totals["open_opportunities"] = db.execute("SELECT COUNT(*) FROM crm_opportunities WHERE client_id=? AND stage NOT IN ('Won','Lost')", (client_id,)).fetchone()[0]
        totals["active_contracts"] = db.execute("SELECT COUNT(*) FROM crm_contracts WHERE client_id=? AND status='Active'", (client_id,)).fetchone()[0]
        return totals
