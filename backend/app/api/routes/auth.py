"""
Staff authentication endpoints for IP-SAKTI Sahayak (Task Su-03).

Provides bcrypt-authenticated login, server-side session revocation on logout,
and authenticated staff session inspection without leaking password hashes or tokens.
"""

import sqlite3
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ... import config
from ...audit import record_audit_event
from ...auth import (
    StaffContext,
    authenticate_staff,
    get_current_staff,
    revoke_staff_session,
)
from ...db.database import get_db
from ...models.schemas import (
    StaffLoginRequest,
    StaffRoleEnum,
    StaffSessionResponse,
    StaffUserSummary,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Staff Auth"])
_BEARER_SCHEME = HTTPBearer(auto_error=False)


@router.post(
    "/login",
    response_model=StaffSessionResponse,
    summary="Staff Login",
    description="Authenticates a provisioned staff member using bcrypt and issues a revocable bearer token.",
)
def staff_login(
    credentials: StaffLoginRequest,
    conn: sqlite3.Connection = Depends(get_db),
) -> StaffSessionResponse:
    auth_result = authenticate_staff(
        conn,
        username=credentials.username,
        password=credentials.password,
    )
    if auth_result is None:
        record_audit_event(
            conn,
            route="staff_login",
            jurisdiction="system",
            evidence_ids=[],
            versions={"auth": config.VERSION},
            status="denied",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid staff credentials or inactive account.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    raw_token, staff_ctx = auth_result
    record_audit_event(
        conn,
        request_id=staff_ctx.session_id,
        route="staff_login",
        jurisdiction="system",
        evidence_ids=[staff_ctx.user_id],
        versions={"auth": config.VERSION},
        status=f"authenticated:{staff_ctx.role}",
    )
    return StaffSessionResponse(
        access_token=raw_token,
        expires_at=staff_ctx.expires_at,
        user=StaffUserSummary(
            user_id=staff_ctx.user_id,
            username=staff_ctx.username,
            role=StaffRoleEnum(staff_ctx.role),
            expires_at=staff_ctx.expires_at,
        ),
    )


@router.post(
    "/logout",
    summary="Staff Logout",
    description="Revokes the active staff bearer token server-side so subsequent requests are denied.",
)
def staff_logout(
    staff: StaffContext = Depends(get_current_staff),
    bearer: HTTPAuthorizationCredentials = Depends(_BEARER_SCHEME),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, str]:
    revoked = revoke_staff_session(conn, bearer.credentials)
    record_audit_event(
        conn,
        request_id=staff.session_id,
        route="staff_logout",
        jurisdiction="system",
        evidence_ids=[staff.user_id],
        versions={"auth": config.VERSION},
        status="logged_out" if revoked else "already_revoked",
    )
    return {"status": "logged_out"}


@router.get(
    "/me",
    response_model=StaffUserSummary,
    summary="Current Staff Identity",
    description="Returns the authenticated staff user summary and role without secrets.",
)
def read_staff_me(staff: StaffContext = Depends(get_current_staff)) -> StaffUserSummary:
    return StaffUserSummary(
        user_id=staff.user_id,
        username=staff.username,
        role=StaffRoleEnum(staff.role),
        expires_at=staff.expires_at,
    )
