"""HTTP entry point for the bounded provision lookup."""

import os
import sqlite3
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ...db.database import get_db
from ...provision_lookup import lookup
from ...semantic_retrieval import load_encoder


router = APIRouter(prefix="/api/v1/provisions", tags=["Sources & Evidence"])


class ProvisionLookupRequest(BaseModel):
    jurisdiction: Literal["India", "international_overview"]
    phrase: str = Field(min_length=1, max_length=200)
    mode: Literal["exact", "hybrid"] = "exact"
    missing_facts: bool = False
    conflicting_facts: bool = False


@router.post("/lookup", summary="Look up an approved provision by ID, phrase, or semantic suggestion")
def lookup_provision(
    request: ProvisionLookupRequest, conn: sqlite3.Connection = Depends(get_db)
) -> dict:
    encoder = None
    if request.mode == "hybrid" and not (request.missing_facts or request.conflicting_facts):
        model_dir = os.getenv("IPSAKTI_EMBEDDER_DIR")
        if not model_dir:
            raise HTTPException(status_code=503, detail="Semantic lookup is not configured. Use exact mode.")
        try:
            encoder = load_encoder(Path(model_dir).resolve())
        except Exception as exc:
            raise HTTPException(status_code=503, detail="The local semantic model is unavailable.") from exc
    try:
        return lookup(
            conn, request.jurisdiction, request.phrase, encoder=encoder,
            missing_facts=request.missing_facts, conflicting_facts=request.conflicting_facts,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
