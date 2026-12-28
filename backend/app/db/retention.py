"""
Privacy retention, targeted deletion, and session-cleanup controls (Task Su-04).

Enforces bounded retention of zero-knowledge operational telemetry (`audit_events`)
and expired/revoked staff authentication records (`staff_sessions`) without touching
authoritative corpus, review, or user account tables.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from typing import Optional

from .. import config
from .database import get_db_connection, init_database


def parse_utc_timestamp(raw: str) -> datetime:
    """Parse an ISO-8601 timestamp strictly and normalize to UTC."""
    cleaned = str(raw or "").strip()
    if not cleaned:
        raise ValueError("Timestamp must be a non-empty ISO-8601 string.")
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_now(now: Optional[datetime]) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


def _validate_retention_days(audit_retention_days: int, session_retention_days: int) -> None:
    if audit_retention_days < 1:
        raise ValueError("audit_retention_days must be at least 1.")
    if session_retention_days < 0:
        raise ValueError("session_retention_days must be 0 or greater.")


def _find_expired_audit_ids(conn: sqlite3.Connection, cutoff: datetime) -> list[str]:
    rows = conn.execute("SELECT audit_id, timestamp FROM audit_events").fetchall()
    expired: list[str] = []
    for row in rows:
        if parse_utc_timestamp(row["timestamp"]) < cutoff:
            expired.append(str(row["audit_id"]))
    return expired


def _find_expired_or_revoked_session_ids(
    conn: sqlite3.Connection,
    cutoff: datetime,
) -> list[str]:
    rows = conn.execute(
        "SELECT session_id, expires_at, revoked_at FROM staff_sessions"
    ).fetchall()
    stale: list[str] = []
    for row in rows:
        expires_dt = parse_utc_timestamp(row["expires_at"])
        revoked_raw = row["revoked_at"]
        if revoked_raw is not None:
            if parse_utc_timestamp(revoked_raw) <= cutoff:
                stale.append(str(row["session_id"]))
        elif expires_dt <= cutoff:
            stale.append(str(row["session_id"]))
    return stale


def _delete_by_keys(
    conn: sqlite3.Connection,
    table: str,
    key_col: str,
    keys: list[str],
) -> int:
    if not keys:
        return 0
    total_deleted = 0
    # Chunk deletes well below SQLite's bind parameter limit.
    for start in range(0, len(keys), 500):
        batch = keys[start : start + 500]
        placeholders = ",".join("?" for _ in batch)
        cur = conn.execute(
            f"DELETE FROM {table} WHERE {key_col} IN ({placeholders})",
            batch,
        )
        total_deleted += max(0, cur.rowcount)
    return total_deleted


@dataclass(frozen=True)
class RetentionPurgeReport:
    """Summary of a retention evaluation or transactional purge run."""

    dry_run: bool
    executed_at: str
    audit_cutoff: str
    session_cutoff: str
    audit_events_total_before: int
    audit_events_deleted: int
    audit_events_remaining: int
    staff_sessions_total_before: int
    staff_sessions_deleted: int
    staff_sessions_remaining: int
    persistent_case_storage_enabled: bool

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def inspect_retention_status(
    conn: sqlite3.Connection,
    *,
    audit_retention_days: Optional[int] = None,
    session_retention_days: Optional[int] = None,
    now: Optional[datetime] = None,
) -> dict[str, object]:
    """Return read-only retention telemetry counts without mutating SQLite."""
    audit_days = config.AUDIT_RETENTION_DAYS if audit_retention_days is None else audit_retention_days
    sess_days = (
        config.EXPIRED_SESSION_RETENTION_DAYS
        if session_retention_days is None
        else session_retention_days
    )
    _validate_retention_days(audit_days, sess_days)

    now_dt = _normalize_now(now)
    audit_cutoff = now_dt - timedelta(days=audit_days)
    session_cutoff = now_dt - timedelta(days=sess_days)

    audit_total = conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    sess_total = conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0]
    audit_eligible = len(_find_expired_audit_ids(conn, audit_cutoff))
    sess_eligible = len(_find_expired_or_revoked_session_ids(conn, session_cutoff))
    active_sessions = 0
    for row in conn.execute("SELECT expires_at, revoked_at FROM staff_sessions").fetchall():
        if row["revoked_at"] is None and parse_utc_timestamp(row["expires_at"]) > now_dt:
            active_sessions += 1

    return {
        "checked_at": now_dt.isoformat(),
        "audit_retention_days": audit_days,
        "expired_session_retention_days": sess_days,
        "audit_cutoff": audit_cutoff.isoformat(),
        "session_cutoff": session_cutoff.isoformat(),
        "audit_events_total": audit_total,
        "audit_events_eligible_for_purge": audit_eligible,
        "staff_sessions_total": sess_total,
        "staff_sessions_active": active_sessions,
        "staff_sessions_eligible_for_purge": sess_eligible,
        "privacy_posture": config.privacy_configuration_summary(),
    }


def purge_expired_records(
    conn: sqlite3.Connection,
    *,
    audit_retention_days: Optional[int] = None,
    session_retention_days: Optional[int] = None,
    now: Optional[datetime] = None,
    dry_run: bool = False,
) -> RetentionPurgeReport:
    """
    Purge audit_events older than audit_retention_days and expired/revoked
    staff_sessions past session_retention_days in one atomic transaction.
    Active unexpired staff sessions are never removed.
    """
    config.validate_privacy_posture()
    audit_days = config.AUDIT_RETENTION_DAYS if audit_retention_days is None else audit_retention_days
    sess_days = (
        config.EXPIRED_SESSION_RETENTION_DAYS
        if session_retention_days is None
        else session_retention_days
    )
    _validate_retention_days(audit_days, sess_days)

    now_dt = _normalize_now(now)
    audit_cutoff = now_dt - timedelta(days=audit_days)
    session_cutoff = now_dt - timedelta(days=sess_days)

    audit_before = conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    sess_before = conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0]
    expired_audit_ids = _find_expired_audit_ids(conn, audit_cutoff)
    stale_session_ids = _find_expired_or_revoked_session_ids(conn, session_cutoff)

    if dry_run:
        return RetentionPurgeReport(
            dry_run=True,
            executed_at=now_dt.isoformat(),
            audit_cutoff=audit_cutoff.isoformat(),
            session_cutoff=session_cutoff.isoformat(),
            audit_events_total_before=audit_before,
            audit_events_deleted=len(expired_audit_ids),
            audit_events_remaining=audit_before - len(expired_audit_ids),
            staff_sessions_total_before=sess_before,
            staff_sessions_deleted=len(stale_session_ids),
            staff_sessions_remaining=sess_before - len(stale_session_ids),
            persistent_case_storage_enabled=config.ENABLE_PERSISTENT_CASE_STORAGE,
        )

    with conn:
        conn.execute("BEGIN IMMEDIATE")
        deleted_audits = _delete_by_keys(conn, "audit_events", "audit_id", expired_audit_ids)
        deleted_sessions = _delete_by_keys(conn, "staff_sessions", "session_id", stale_session_ids)

    audit_after = conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    sess_after = conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0]
    return RetentionPurgeReport(
        dry_run=False,
        executed_at=now_dt.isoformat(),
        audit_cutoff=audit_cutoff.isoformat(),
        session_cutoff=session_cutoff.isoformat(),
        audit_events_total_before=audit_before,
        audit_events_deleted=deleted_audits,
        audit_events_remaining=audit_after,
        staff_sessions_total_before=sess_before,
        staff_sessions_deleted=deleted_sessions,
        staff_sessions_remaining=sess_after,
        persistent_case_storage_enabled=config.ENABLE_PERSISTENT_CASE_STORAGE,
    )


def delete_audit_events(
    conn: sqlite3.Connection,
    *,
    request_id: Optional[str] = None,
    before: Optional[str] = None,
    delete_all: bool = False,
    dry_run: bool = False,
) -> dict[str, object]:
    """Delete audit_events by request_id, UTC cutoff timestamp, or explicit delete_all."""
    selectors = sum([bool(request_id), bool(before), bool(delete_all)])
    if selectors != 1:
        raise ValueError("Specify exactly one of request_id, before, or delete_all.")

    total_before = conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    if request_id is not None:
        clean_req = request_id.strip()
        if not clean_req:
            raise ValueError("request_id must be non-empty.")
        target_ids = [
            str(r["audit_id"])
            for r in conn.execute(
                "SELECT audit_id FROM audit_events WHERE request_id = ?",
                (clean_req,),
            ).fetchall()
        ]
        scope = f"request_id:{clean_req}"
    elif before is not None:
        cutoff = parse_utc_timestamp(before)
        target_ids = _find_expired_audit_ids(conn, cutoff)
        scope = f"before:{cutoff.isoformat()}"
    else:
        target_ids = [
            str(r["audit_id"])
            for r in conn.execute("SELECT audit_id FROM audit_events").fetchall()
        ]
        scope = "all"

    if dry_run:
        return {
            "dry_run": True,
            "scope": scope,
            "total_before": total_before,
            "deleted": len(target_ids),
            "remaining": total_before - len(target_ids),
        }

    with conn:
        conn.execute("BEGIN IMMEDIATE")
        deleted = _delete_by_keys(conn, "audit_events", "audit_id", target_ids)

    total_after = conn.execute("SELECT count(*) FROM audit_events").fetchone()[0]
    return {
        "dry_run": False,
        "scope": scope,
        "total_before": total_before,
        "deleted": deleted,
        "remaining": total_after,
    }


def cleanup_staff_sessions(
    conn: sqlite3.Connection,
    *,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    expired_only: bool = False,
    delete_all: bool = False,
    now: Optional[datetime] = None,
    dry_run: bool = False,
) -> dict[str, object]:
    """Delete targeted, expired/revoked, or all staff sessions atomically."""
    selectors = sum([bool(user_id), bool(session_id), bool(expired_only), bool(delete_all)])
    if selectors != 1:
        raise ValueError("Specify exactly one of user_id, session_id, expired_only, or delete_all.")

    now_dt = _normalize_now(now)
    total_before = conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0]
    if user_id is not None:
        clean_uid = user_id.strip()
        if not clean_uid:
            raise ValueError("user_id must be non-empty.")
        target_ids = [
            str(r["session_id"])
            for r in conn.execute(
                "SELECT session_id FROM staff_sessions WHERE user_id = ?",
                (clean_uid,),
            ).fetchall()
        ]
        scope = f"user_id:{clean_uid}"
    elif session_id is not None:
        clean_sid = session_id.strip()
        if not clean_sid:
            raise ValueError("session_id must be non-empty.")
        target_ids = [
            str(r["session_id"])
            for r in conn.execute(
                "SELECT session_id FROM staff_sessions WHERE session_id = ?",
                (clean_sid,),
            ).fetchall()
        ]
        scope = f"session_id:{clean_sid}"
    elif expired_only:
        target_ids = _find_expired_or_revoked_session_ids(conn, now_dt)
        scope = f"expired_or_revoked_at:{now_dt.isoformat()}"
    else:
        target_ids = [
            str(r["session_id"])
            for r in conn.execute("SELECT session_id FROM staff_sessions").fetchall()
        ]
        scope = "all"

    if dry_run:
        return {
            "dry_run": True,
            "scope": scope,
            "total_before": total_before,
            "deleted": len(target_ids),
            "remaining": total_before - len(target_ids),
        }

    with conn:
        conn.execute("BEGIN IMMEDIATE")
        deleted = _delete_by_keys(conn, "staff_sessions", "session_id", target_ids)

    total_after = conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0]
    return {
        "dry_run": False,
        "scope": scope,
        "total_before": total_before,
        "deleted": deleted,
        "remaining": total_after,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Privacy-preserving retention purge and deletion CLI for IP-SAKTI Sahayak."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def _add_db_flags(target: argparse.ArgumentParser) -> None:
        target.add_argument("--db", type=Path, default=None, help="Target SQLite DB (defaults to config.DB_PATH).")
        target.add_argument("--json", action="store_true", help="Output structured JSON.")

    p_status = sub.add_parser("status", help="Inspect audit/session retention status without modifying DB.")
    _add_db_flags(p_status)
    p_status.add_argument("--audit-days", type=int, default=None)
    p_status.add_argument("--session-days", type=int, default=None)

    p_purge = sub.add_parser("purge", help="Purge expired audit_events and stale/revoked staff_sessions.")
    _add_db_flags(p_purge)
    p_purge.add_argument("--audit-days", type=int, default=None)
    p_purge.add_argument("--session-days", type=int, default=None)
    p_purge.add_argument("--dry-run", action="store_true", help="Preview deletions without mutating SQLite.")

    p_del_audit = sub.add_parser("delete-audit", help="Explicitly delete audit_events by scope.")
    _add_db_flags(p_del_audit)
    p_del_audit.add_argument("--request-id", default=None, help="Delete events matching request_id.")
    p_del_audit.add_argument("--before", default=None, help="Delete events strictly before ISO-8601 UTC timestamp.")
    p_del_audit.add_argument("--all", dest="delete_all", action="store_true", help="Delete all audit_events rows.")
    p_del_audit.add_argument("--yes", action="store_true", help="Confirm destructive --all audit deletion.")
    p_del_audit.add_argument("--dry-run", action="store_true", help="Preview deletions without mutating SQLite.")

    p_del_sess = sub.add_parser("delete-sessions", help="Delete targeted or expired/revoked staff_sessions.")
    _add_db_flags(p_del_sess)
    p_del_sess.add_argument("--user-id", default=None, help="Delete all sessions belonging to user_id.")
    p_del_sess.add_argument("--session-id", default=None, help="Delete a single session_id.")
    p_del_sess.add_argument("--expired-only", action="store_true", help="Delete all expired or revoked sessions.")
    p_del_sess.add_argument("--all", dest="delete_all", action="store_true", help="Delete all staff sessions.")
    p_del_sess.add_argument("--yes", action="store_true", help="Confirm destructive --all session deletion.")
    p_del_sess.add_argument("--dry-run", action="store_true", help="Preview deletions without mutating SQLite.")

    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    db_path = args.db or config.DB_PATH
    if not db_path.exists():
        parser.exit(2, f"SQLite database not found: {db_path}\n")

    init_database(db_path)
    with closing(get_db_connection(db_path)) as conn:
        try:
            if args.command == "status":
                payload = inspect_retention_status(
                    conn,
                    audit_retention_days=args.audit_days,
                    session_retention_days=args.session_days,
                )
            elif args.command == "purge":
                payload = purge_expired_records(
                    conn,
                    audit_retention_days=args.audit_days,
                    session_retention_days=args.session_days,
                    dry_run=args.dry_run,
                ).to_dict()
            elif args.command == "delete-audit":
                if args.delete_all and not args.yes and not args.dry_run:
                    parser.exit(2, "Pass --yes with --all to delete all audit_events rows.\n")
                payload = delete_audit_events(
                    conn,
                    request_id=args.request_id,
                    before=args.before,
                    delete_all=args.delete_all,
                    dry_run=args.dry_run,
                )
            else:
                if args.delete_all and not args.yes and not args.dry_run:
                    parser.exit(2, "Pass --yes with --all to delete all staff_sessions rows.\n")
                payload = cleanup_staff_sessions(
                    conn,
                    user_id=args.user_id,
                    session_id=args.session_id,
                    expired_only=args.expired_only,
                    delete_all=args.delete_all,
                    dry_run=args.dry_run,
                )
        except (ValueError, RuntimeError, sqlite3.Error) as exc:
            parser.exit(2, f"Retention command failed: {exc}\n")

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"[{args.command}] {json.dumps(payload)}")


if __name__ == "__main__":
    main()
