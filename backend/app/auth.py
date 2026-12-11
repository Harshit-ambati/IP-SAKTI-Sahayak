"""
Staff authentication, password hashing, and role-based access control (Su-03).

Enforces server-side privilege checks so anonymous visitors cannot inspect or
modify preliminary corpus records, staff passwords use bcrypt, and bearer
sessions are cryptographically random, time-bounded, and revocable on logout.
"""

import argparse
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import secrets
import sqlite3
import sys
from typing import Callable, Optional
import uuid

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config
from .db.database import get_db, get_db_connection, init_database

_BEARER_SCHEME = HTTPBearer(auto_error=False)
_VALID_ROLES = {"admin", "reviewer"}
# Precomputed dummy bcrypt hash keeps timing consistent when a username is absent.
_DUMMY_BCRYPT_HASH = bcrypt.hashpw(b"ip-sakti-dummy-timing-guard", bcrypt.gensalt()).decode("ascii")


@dataclass(frozen=True)
class StaffContext:
    """Authenticated staff session identity verified from staff_sessions."""

    user_id: str
    username: str
    role: str
    session_id: str
    expires_at: str


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_password(plain_password: str) -> str:
    """Hash a staff password using bcrypt after validating policy bounds."""
    if not plain_password or len(plain_password.strip()) < 8:
        raise ValueError("Password must be at least 8 non-whitespace characters.")
    encoded = plain_password.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("Password exceeds bcrypt 72-byte maximum length.")
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode("ascii")


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a password against a stored bcrypt hash safely."""
    if not plain_password or not stored_hash:
        return False
    encoded = plain_password.encode("utf-8")
    if len(encoded) > 72:
        return False
    try:
        return bcrypt.checkpw(encoded, stored_hash.encode("ascii"))
    except ValueError:
        return False


def create_staff_user(
    conn: sqlite3.Connection,
    *,
    username: str,
    password: str,
    role: str,
    is_active: bool = True,
) -> str:
    """Create or upsert a staff account cleanly using a bcrypt password hash."""
    clean_user = username.strip()
    if len(clean_user) < 3 or len(clean_user) > 64:
        raise ValueError("Staff username must be between 3 and 64 characters.")
    if role not in _VALID_ROLES:
        raise ValueError(f"Unsupported staff role '{role}'. Allowed: {sorted(_VALID_ROLES)}.")

    pw_hash = hash_password(password)
    now = datetime.now(timezone.utc).isoformat()
    existing = conn.execute(
        "SELECT user_id FROM staff_users WHERE username = ?",
        (clean_user,),
    ).fetchone()
    if existing:
        user_id = existing["user_id"]
        conn.execute(
            """
            UPDATE staff_users
            SET password_hash = ?, role = ?, is_active = ?
            WHERE user_id = ?
            """,
            (pw_hash, role, int(bool(is_active)), user_id),
        )
        # Rotate sessions whenever credentials, role, or activation state change.
        conn.execute(
            "UPDATE staff_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
            (now, user_id),
        )
    else:
        user_id = f"STAFF-{uuid.uuid4().hex[:10].upper()}"
        conn.execute(
            """
            INSERT INTO staff_users (user_id, username, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, clean_user, pw_hash, role, int(bool(is_active)), now),
        )
    conn.commit()
    return user_id


def authenticate_staff(
    conn: sqlite3.Connection,
    *,
    username: str,
    password: str,
    ttl_minutes: Optional[int] = None,
) -> Optional[tuple[str, StaffContext]]:
    """Verify staff credentials and create a server-side revocable session."""
    clean_user = username.strip()
    row = conn.execute(
        """
        SELECT user_id, username, password_hash, role, is_active
        FROM staff_users
        WHERE username = ?
        """,
        (clean_user,),
    ).fetchone()

    if row is None:
        verify_password(password or "fallback", _DUMMY_BCRYPT_HASH)
        return None

    if not verify_password(password, row["password_hash"]) or not bool(row["is_active"]):
        return None

    ttl = ttl_minutes if ttl_minutes is not None else config.STAFF_SESSION_TTL_MINUTES
    now_dt = datetime.now(timezone.utc)
    expires_dt = now_dt + timedelta(minutes=ttl)
    raw_token = secrets.token_urlsafe(32)
    session_id = f"SESS-{uuid.uuid4().hex[:12].upper()}"

    conn.execute(
        """
        INSERT INTO staff_sessions (session_id, user_id, token_hash, role, created_at, expires_at, revoked_at)
        VALUES (?, ?, ?, ?, ?, ?, NULL)
        """,
        (
            session_id,
            row["user_id"],
            _hash_token(raw_token),
            row["role"],
            now_dt.isoformat(),
            expires_dt.isoformat(),
        ),
    )
    conn.commit()
    return raw_token, StaffContext(
        user_id=row["user_id"],
        username=row["username"],
        role=row["role"],
        session_id=session_id,
        expires_at=expires_dt.isoformat(),
    )


def verify_staff_token(conn: sqlite3.Connection, raw_token: str) -> Optional[StaffContext]:
    """Validate bearer token against non-revoked, non-expired staff sessions."""
    if not raw_token or not raw_token.strip():
        return None
    token_hash = _hash_token(raw_token.strip())
    row = conn.execute(
        """
        SELECT s.session_id, s.user_id, s.expires_at, s.revoked_at,
               u.username, u.role, u.is_active
        FROM staff_sessions s
        JOIN staff_users u ON u.user_id = s.user_id
        WHERE s.token_hash = ?
        """,
        (token_hash,),
    ).fetchone()
    if row is None or row["revoked_at"] is not None or not bool(row["is_active"]):
        return None

    try:
        expires_dt = datetime.fromisoformat(row["expires_at"])
    except ValueError:
        return None
    if expires_dt <= datetime.now(timezone.utc):
        return None

    return StaffContext(
        user_id=row["user_id"],
        username=row["username"],
        role=row["role"],
        session_id=row["session_id"],
        expires_at=row["expires_at"],
    )


def revoke_staff_session(conn: sqlite3.Connection, raw_token: str) -> bool:
    """Revoke an active bearer session so subsequent requests are denied."""
    if not raw_token or not raw_token.strip():
        return False
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        """
        UPDATE staff_sessions
        SET revoked_at = ?
        WHERE token_hash = ? AND revoked_at IS NULL
        """,
        (now, _hash_token(raw_token.strip())),
    )
    conn.commit()
    return cur.rowcount > 0


def get_current_staff(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_BEARER_SCHEME),
    conn: sqlite3.Connection = Depends(get_db),
) -> StaffContext:
    """FastAPI dependency enforcing valid bearer authentication for staff endpoints."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Staff authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    staff = verify_staff_token(conn, credentials.credentials)
    if staff is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked staff session.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return staff


def require_staff_role(*allowed_roles: str) -> Callable[[StaffContext], StaffContext]:
    """Return a FastAPI dependency enforcing server-side RBAC role membership."""
    allowed = set(allowed_roles)

    def _checker(staff: StaffContext = Depends(get_current_staff)) -> StaffContext:
        if staff.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient staff privileges for this operation.",
            )
        return staff

    return _checker


def main() -> None:
    """Opt-in CLI to provision a local staff user from env or arguments without committed secrets."""
    parser = argparse.ArgumentParser(description="Create or update a local IP-SAKTI Sahayak staff user.")
    parser.add_argument("--db", type=Path, default=None, help="Target SQLite DB (defaults to config.DB_PATH).")
    parser.add_argument("--username", default=os.getenv("IPSAKTI_STAFF_USERNAME"), help="Staff username.")
    parser.add_argument("--role", choices=sorted(_VALID_ROLES), default="reviewer", help="Staff role.")
    args = parser.parse_args()

    password = os.getenv("IPSAKTI_STAFF_PASSWORD")
    if not args.username or not password:
        parser.exit(2, "Provide --username (or IPSAKTI_STAFF_USERNAME) and IPSAKTI_STAFF_PASSWORD.\n")

    init_database(args.db)
    with closing(get_db_connection(args.db)) as conn:
        try:
            user_id = create_staff_user(conn, username=args.username, password=password, role=args.role)
        except ValueError as exc:
            parser.exit(2, f"Provisioning failed: {exc}\n")
    print(f"Provisioned staff account {user_id} (role={args.role}).")


if __name__ == "__main__":
    main()
