"""
Staff-only corpus administration routes for IP-SAKTI Sahayak (Task Su-03).

Strictly enforced RBAC boundary:
- Anonymous callers -> HTTP 401 Unauthorized.
- Staff ('reviewer' or 'admin') -> Read access to staged (activated=0) sources & passages.
- Admin only -> Corpus activation / quarantine / review state transitions and audit inspection.
"""

from datetime import datetime, timezone
import json
import sqlite3
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ... import config
from ...audit import record_audit_event
from ...auth import StaffContext, require_staff_role
from ...db.database import get_db
from ...models.schemas import (
    AdminAuditListResponse,
    AdminCorpusUpdateResponse,
    AdminPassageReviewUpdate,
    AdminSourceActivationUpdate,
    AuditEventRecord,
    CorpusReviewStatusEnum,
    PassageListResponse,
    SourceListResponse,
    StaffRoleEnum,
)
from .sources import _row_to_passage, _row_to_source

router = APIRouter(prefix="/api/v1/admin", tags=["Staff Corpus Admin"])


def _flatten_evidence_ids(raw_json: str) -> list[str]:
    """Normalize flat or claim-nested evidence ID JSON into a flat list of strings."""
    try:
        parsed = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError):
        return []
    if not isinstance(parsed, list):
        return []
    flat: list[str] = []
    for item in parsed:
        if isinstance(item, list):
            flat.extend(str(sub) for sub in item)
        elif item is not None:
            flat.append(str(item))
    return flat


@router.get(
    "/sources",
    response_model=SourceListResponse,
    summary="List All Sources (Staff Only)",
    description="Inspect both activated and staged preliminary source documents. Anonymous callers are rejected (401).",
)
def admin_list_sources(
    activated: Optional[bool] = Query(None, description="Optional activation flag filter"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    staff: StaffContext = Depends(require_staff_role("admin", "reviewer")),
    conn: sqlite3.Connection = Depends(get_db),
) -> SourceListResponse:
    cur = conn.cursor()
    if activated is not None:
        flag = int(activated)
        total = cur.execute("SELECT count(*) FROM sources WHERE activated = ?", (flag,)).fetchone()[0]
        rows = cur.execute(
            """
            SELECT source_id, topic, authority, title, official_url, format, role, priority,
                   verification_status, review_note, is_synthetic
            FROM sources
            WHERE activated = ?
            ORDER BY source_id ASC
            LIMIT ? OFFSET ?
            """,
            (flag, limit, offset),
        ).fetchall()
    else:
        total = cur.execute("SELECT count(*) FROM sources").fetchone()[0]
        rows = cur.execute(
            """
            SELECT source_id, topic, authority, title, official_url, format, role, priority,
                   verification_status, review_note, is_synthetic
            FROM sources
            ORDER BY source_id ASC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()
    return SourceListResponse(total=total, items=[_row_to_source(r) for r in rows])


@router.get(
    "/passages",
    response_model=PassageListResponse,
    summary="List All Passages (Staff Only)",
    description="Inspect both activated and staged preliminary passage rows. Anonymous callers are rejected (401).",
)
def admin_list_passages(
    activated: Optional[bool] = Query(None, description="Optional activation flag filter"),
    jurisdiction: Optional[str] = Query(None, description="Optional jurisdiction filter"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    staff: StaffContext = Depends(require_staff_role("admin", "reviewer")),
    conn: sqlite3.Connection = Depends(get_db),
) -> PassageListResponse:
    clauses = []
    params: list[object] = []
    if activated is not None:
        clauses.append("activated = ?")
        params.append(int(activated))
    if jurisdiction is not None:
        clauses.append("jurisdiction = ?")
        params.append(jurisdiction)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    cur = conn.cursor()
    total = cur.execute(f"SELECT count(*) FROM passages {where_sql}", params).fetchone()[0]
    rows = cur.execute(
        f"""
        SELECT passage_id, source_id, jurisdiction, authority, document_title, locator,
               paraphrased_content, source_url, source_type, review_status, review_note, is_synthetic
        FROM passages
        {where_sql}
        ORDER BY passage_id ASC
        LIMIT ? OFFSET ?
        """,
        (*params, limit, offset),
    ).fetchall()
    return PassageListResponse(total=total, items=[_row_to_passage(r) for r in rows])


@router.patch(
    "/sources/{source_id}/activation",
    response_model=AdminCorpusUpdateResponse,
    summary="Update Source Activation Status (Admin Only)",
    description="Activate or quarantine a source record. Requires 'admin' role; reviewers receive 403.",
)
def admin_update_source_activation(
    source_id: str,
    payload: AdminSourceActivationUpdate,
    staff: StaffContext = Depends(require_staff_role("admin")),
    conn: sqlite3.Connection = Depends(get_db),
) -> AdminCorpusUpdateResponse:
    row = conn.execute(
        """
        SELECT source_id, official_url, verification_status, review_note, is_synthetic
        FROM sources WHERE source_id = ?
        """,
        (source_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Source record '{source_id}' not found.",
        )

    if payload.activated:
        if bool(row["is_synthetic"]):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Synthetic fixtures cannot be activated as real corpus sources through admin promotion.",
            )
        if not str(row["official_url"]).startswith("https://"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Source official_url must use https:// before activation.",
            )
        lowered = payload.verification_status.lower()
        if lowered in {"stale", "rejected"} or "superseded" in lowered:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Cannot activate a stale, rejected, or superseded source record.",
            )

    new_note = payload.review_note if payload.review_note is not None else row["review_note"]
    conn.execute(
        """
        UPDATE sources
        SET activated = ?, verification_status = ?, review_note = ?
        WHERE source_id = ?
        """,
        (int(payload.activated), payload.verification_status, new_note, source_id),
    )
    if not payload.activated:
        # Deactivating a parent source immediately quarantines child passages from public lookup.
        conn.execute("UPDATE passages SET activated = 0 WHERE source_id = ?", (source_id,))
    conn.commit()

    ts = datetime.now(timezone.utc).isoformat()
    record_audit_event(
        conn,
        timestamp=ts,
        route="admin_source_activation",
        jurisdiction="admin",
        evidence_ids=[source_id],
        versions={"admin": config.VERSION},
        status=f"{'activated' if payload.activated else 'deactivated'}:{payload.verification_status}",
    )
    return AdminCorpusUpdateResponse(
        record_id=source_id,
        activated=payload.activated,
        status=payload.verification_status,
        updated_by_role=StaffRoleEnum(staff.role),
        timestamp=ts,
    )


@router.patch(
    "/passages/{passage_id}/review",
    response_model=AdminCorpusUpdateResponse,
    summary="Update Passage Review & Activation Gate (Admin Only)",
    description=(
        "Transition a passage review status or activation gate. Activating requires non-synthetic source, "
        "review_status='approved', active parent source, matching HTTPS URL, and non-empty locator/text."
    ),
)
def admin_update_passage_review(
    passage_id: str,
    payload: AdminPassageReviewUpdate,
    staff: StaffContext = Depends(require_staff_role("admin")),
    conn: sqlite3.Connection = Depends(get_db),
) -> AdminCorpusUpdateResponse:
    row = conn.execute(
        """
        SELECT p.passage_id, p.source_id, p.locator, p.paraphrased_content, p.source_url,
               p.review_note, p.is_synthetic,
               s.activated AS parent_activated, s.official_url AS parent_url,
               s.is_synthetic AS parent_synthetic, s.verification_status AS parent_status
        FROM passages p
        JOIN sources s ON s.source_id = p.source_id
        WHERE p.passage_id = ?
        """,
        (passage_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evidence passage '{passage_id}' not found.",
        )

    if payload.activated:
        if payload.review_status != CorpusReviewStatusEnum.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Only passages with review_status='approved' can be activated.",
            )
        if bool(row["is_synthetic"]) or bool(row["parent_synthetic"]):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Synthetic fixtures cannot be activated via the real corpus gate.",
            )
        if not bool(row["parent_activated"]):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Parent source '{row['source_id']}' must be activated before activating its passages.",
            )
        if row["source_url"] != row["parent_url"] or not str(row["source_url"]).startswith("https://"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Passage source_url must match parent official_url and use https://.",
            )
        if not str(row["locator"]).strip() or not str(row["paraphrased_content"]).strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Passage must have non-empty locator and paraphrased_content.",
            )
        parent_lower = str(row["parent_status"]).lower()
        if parent_lower in {"stale", "rejected"} or "superseded" in parent_lower:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Cannot activate passage under a stale, rejected, or superseded parent source.",
            )

    new_note = payload.review_note if payload.review_note is not None else row["review_note"]
    conn.execute(
        """
        UPDATE passages
        SET review_status = ?, activated = ?, review_note = ?
        WHERE passage_id = ?
        """,
        (payload.review_status.value, int(payload.activated), new_note, passage_id),
    )
    conn.commit()

    ts = datetime.now(timezone.utc).isoformat()
    record_audit_event(
        conn,
        timestamp=ts,
        route="admin_passage_review",
        jurisdiction="admin",
        evidence_ids=[passage_id],
        versions={"admin": config.VERSION},
        status=f"{'activated' if payload.activated else 'updated'}:{payload.review_status.value}",
    )
    return AdminCorpusUpdateResponse(
        record_id=passage_id,
        activated=payload.activated,
        status=payload.review_status.value,
        updated_by_role=StaffRoleEnum(staff.role),
        timestamp=ts,
    )


@router.get(
    "/audit-events",
    response_model=AdminAuditListResponse,
    summary="List Minimal Audit Events (Admin Only)",
    description="Inspect zero-knowledge audit events (no query text, formulations, or secrets). Requires 'admin' role.",
)
def admin_list_audit_events(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    staff: StaffContext = Depends(require_staff_role("admin")),
    conn: sqlite3.Connection = Depends(get_db),
) -> AdminAuditListResponse:
    total = conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    rows = conn.execute(
        """
        SELECT audit_id, request_id, timestamp, route, jurisdiction, evidence_ids, versions, status
        FROM audit_events
        ORDER BY timestamp DESC, audit_id DESC
        LIMIT ? OFFSET ?
        """,
        (limit, offset),
    ).fetchall()
    items = [
        AuditEventRecord(
            audit_id=r["audit_id"],
            request_id=r["request_id"],
            timestamp=r["timestamp"],
            route=r["route"],
            jurisdiction=r["jurisdiction"],
            evidence_ids=_flatten_evidence_ids(r["evidence_ids"]),
            versions=r["versions"],
            status=r["status"],
        )
        for r in rows
    ]
    return AdminAuditListResponse(total=total, items=items)
