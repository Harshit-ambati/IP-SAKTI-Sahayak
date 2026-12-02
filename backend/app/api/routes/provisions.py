"""HTTP entry point for the bounded H-02 provision lookup."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ...db.database import get_db
from ...provision_lookup import lookup


router = APIRouter(prefix="/api/v1/provisions", tags=["Sources & Evidence"])


class ProvisionLookupRequest(BaseModel):
    jurisdiction: Literal["India", "international_overview"]
    phrase: str = Field(min_length=1, max_length=200)


@router.post("/lookup", summary="Look up an approved provision by ID or exact phrase")
def lookup_provision(
    request: ProvisionLookupRequest, conn: sqlite3.Connection = Depends(get_db)
) -> dict:
    try:
        return lookup(conn, request.jurisdiction, request.phrase)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
