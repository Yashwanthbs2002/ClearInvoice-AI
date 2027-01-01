"""The web API. Other programs, such as the dashboard, ask it for invoices."""

import logging
import secrets
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Security
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.assistant_api import router
from app.database import connect
from app.queries import OPEN, find_invoices, make_filters, totals_by

Status = Literal["Pending", "Rejected", "Approved"]
Group = Literal["status", "reason", "category", "vendor_name", "brand"]


class ApiSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    app_api_key: str = Field(min_length=20)


class Invoice(BaseModel):
    invoice_number: str
    vendor_name: str
    brand: str
    category: str
    amount: Decimal
    status: Status
    reason: str | None
    comment: str | None
    days_waiting: int


class Total(BaseModel):
    name: str | None
    invoices: int
    amount: Decimal


class Summary(BaseModel):
    report_date: date | None
    invoices: int
    amount: Decimal
    groups: list[Total]


def check_key(key: Annotated[str | None, Security(APIKeyHeader(name="X-API-Key", auto_error=False))]):
    expected = ApiSettings().app_api_key
    if key is None or not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Missing or wrong API key")


def get_connection():
    with connect() as connection:
        yield connection


def get_filters(
    name: Annotated[list[str], Query(max_length=20, description="Part of a vendor or brand name")] = [],
    status: Annotated[list[Status], Query()] = list(OPEN),
    reason: Annotated[list[str], Query(max_length=20)] = [],
):
    return make_filters(name, status, reason)


app = FastAPI(title="ClearInvoice AI")
Connection = Annotated[psycopg.Connection, Depends(get_connection)]
Filters = Annotated[dict, Depends(get_filters)]


@app.exception_handler(psycopg.OperationalError)
def database_is_down(request: Request, error: psycopg.OperationalError):
    logging.error("Database error on %s: %s", request.url.path, error)
    return JSONResponse(status_code=503, content={"detail": "The database is not available"})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/invoices", dependencies=[Depends(check_key)])
def invoices(connection: Connection, filters: Filters) -> list[Invoice]:
    return find_invoices(connection, filters)


@app.get("/summary", dependencies=[Depends(check_key)])
def summary(connection: Connection, filters: Filters, group_by: Group = "reason") -> Summary:
    day = connection.execute("SELECT max(report_date) AS day FROM invoice_daily_status").fetchone()["day"]
    groups = totals_by(connection, group_by, filters)
    return Summary(
        report_date=day,
        invoices=sum(row["invoices"] for row in groups),
        amount=sum((row["amount"] for row in groups), Decimal(0)),
        groups=groups,
    )


app.include_router(router, dependencies=[Depends(check_key)])
