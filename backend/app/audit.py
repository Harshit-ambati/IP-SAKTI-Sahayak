"""
Privacy-preserving audit logging helpers for IP-SAKTI Sahayak (Su-01 / Su-03).

Records non-secret operational metadata (request_id, timestamp, route/action,
jurisdiction, evidence_ids, versions, status) without persisting user questions,
formulation titles, ingredient lists, passwords, or session tokens.
"""

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from . import config


def record_audit_event(
    conn: sqlite3.Connection,
    *,
    request_id: Optional[str] = None,
    route: str,
    jurisdiction: str,
    evidence_ids: list[Any],
    versions: dict[str, str],
    status: str,
    timestamp: Optional[str] = None,
) -> Optional[str]:
    """
    Inserts a single privacy-compliant record into audit_events when enabled.
    Swallows non-fatal logging failures so core safe-response paths remain resilient.
    """
    if not config.AUDIT_LOG_ENABLED:
        return None

    audit_id = str(uuid.uuid4())
    req_id = request_id or str(uuid.uuid4())
    ts = timestamp or datetime.now(timezone.utc).isoformat()
    try:
        conn.execute(
            """
            INSERT INTO audit_events (
                audit_id, request_id, timestamp, route, jurisdiction, evidence_ids, versions, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                audit_id,
                req_id,
                ts,
                route,
                jurisdiction,
                json.dumps(evidence_ids),
                json.dumps(versions),
                status,
            ),
        )
        conn.commit()
        return audit_id
    except Exception:
        return None
