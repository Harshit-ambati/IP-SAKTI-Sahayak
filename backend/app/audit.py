"""
Privacy-preserving audit logging helpers for IP-SAKTI Sahayak (Su-01 / Su-03).

Records non-secret operational metadata (request_id, timestamp, route/action,
jurisdiction, evidence_ids, versions, status) without persisting user questions,
formulation titles, ingredient lists, passwords, or session tokens.
"""

import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from . import config

_CONTROL_CHARS_RE = re.compile(r"[\r\n\x00-\x1f\x7f]+")


def _sanitize_metadata_text(value: str, *, default: str = "unknown", max_len: int = 128) -> str:
    """Collapse control characters and bound operational metadata token length."""
    cleaned = _CONTROL_CHARS_RE.sub(" ", str(value or "")).strip()
    return (cleaned[:max_len] if cleaned else default)


def _sanitize_evidence_item(item: Any) -> Any:
    """Recursively sanitize nested evidence ID arrays while preserving structure."""
    if isinstance(item, (list, tuple)):
        return [_sanitize_evidence_item(sub) for sub in item if sub is not None]
    if item is None:
        return None
    return _sanitize_metadata_text(str(item), default="", max_len=64)


def _sanitize_evidence_ids(evidence_ids: list[Any]) -> list[Any]:
    """Sanitize evidence identifier lists without dropping nested claim structure."""
    sanitized: list[Any] = []
    for item in evidence_ids:
        if item is None:
            continue
        cleaned = _sanitize_evidence_item(item)
        if isinstance(cleaned, list):
            sanitized.append([sub for sub in cleaned if sub])
        elif cleaned:
            sanitized.append(cleaned)
    return sanitized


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
    req_id = _sanitize_metadata_text(request_id or str(uuid.uuid4()), max_len=128)
    ts = timestamp or datetime.now(timezone.utc).isoformat()
    safe_route = _sanitize_metadata_text(route, max_len=128)
    safe_jurisdiction = _sanitize_metadata_text(jurisdiction, max_len=64)
    safe_status = _sanitize_metadata_text(status, max_len=128)
    safe_evidence = _sanitize_evidence_ids(evidence_ids)
    safe_versions = {
        _sanitize_metadata_text(str(k), default="key", max_len=48): _sanitize_metadata_text(str(v), default="unknown", max_len=64)
        for k, v in versions.items()
    }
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
                safe_route,
                safe_jurisdiction,
                json.dumps(safe_evidence),
                json.dumps(safe_versions),
                safe_status,
            ),
        )
        conn.commit()
        return audit_id
    except Exception:
        return None
