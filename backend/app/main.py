"""
Main FastAPI Application Entrypoint for IP-SAKTI Sahayak.
Backend service owned by Suresh (Phase 1 / Task Su-01).
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .config import PROJECT_NAME, VERSION, CORS_ORIGINS, validate_privacy_posture
from .db.database import init_database, get_db_connection
from .db.init_db import seed_fixtures, seed_real_corpus_if_available
from .api.routes.provisions import router as provisions_router
from .api.routes import (
    admin_router,
    answer_router,
    auth_router,
    classify_router,
    health_router,
    referral_router,
    sources_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application startup and shutdown lifecycle:
    Enforces privacy defaults, initializes SQLite tables, and seeds fixtures if empty.
    """
    validate_privacy_posture()
    init_database()
    conn = get_db_connection()
    try:
        # Check if sources table is empty; if so, seed fixtures
        cur = conn.cursor()
        cur.execute("SELECT count(*) FROM sources;")
        if cur.fetchone()[0] == 0:
            seed_fixtures(conn)
            seed_real_corpus_if_available(conn)
    finally:
        conn.close()
    yield


app = FastAPI(
    title=PROJECT_NAME,
    version=VERSION,
    description=(
        "IP-SAKTI Sahayak Backend API.\n\n"
        "Provides validated endpoints for formulation classification, evidence retrieval, "
        "source lookup, citation verification, user referral export, RBAC-protected staff corpus operations, "
        "and privacy-preserving audit retention.\n\n"
        "**Phase 4 (Su-04)**: Retention/deletion controls, session isolation, install tooling, and backup/restore."
    ),
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def sanitized_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """
    Fail malformed requests cleanly with HTTP 422 while stripping raw input echoes
    so submitted passwords, tokens, or formulation details are never echoed back.
    """
    sanitized_errors = [
        {
            "loc": list(err.get("loc", ())),
            "msg": err.get("msg", "Invalid input."),
            "type": err.get("type", "value_error"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": sanitized_errors})


# CORS middleware for Akshay's frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(classify_router)
app.include_router(answer_router)
app.include_router(sources_router)
app.include_router(provisions_router)
app.include_router(referral_router)


@app.get("/", tags=["Root"])
def root():
    return {
        "service": PROJECT_NAME,
        "version": VERSION,
        "phase": "Su-04: Retention, Deletion, Install & Restore (builds on Su-03)",
        "docs_url": "/docs",
        "health_url": "/api/v1/health",
        "status": "operational",
    }
