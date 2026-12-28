import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Database configuration
DEFAULT_DB_PATH = BASE_DIR / "data" / "ipsakti_dev.db"
DB_PATH = Path(os.getenv("IPSAKTI_DB_PATH", str(DEFAULT_DB_PATH)))

# Service Metadata
API_V1_STR = "/api/v1"
PROJECT_NAME = "IP-SAKTI Sahayak API"
VERSION = "0.4.0-su04"

# Staff Authentication & Session Controls (Su-03)
STAFF_SESSION_TTL_MINUTES = max(5, int(os.getenv("IPSAKTI_STAFF_SESSION_TTL_MINUTES", "60")))

# Audit & Session Retention Windows (Su-04)
AUDIT_RETENTION_DAYS = max(1, int(os.getenv("IPSAKTI_AUDIT_RETENTION_DAYS", "30")))
EXPIRED_SESSION_RETENTION_DAYS = max(0, int(os.getenv("IPSAKTI_EXPIRED_SESSION_RETENTION_DAYS", "7")))

# Query Engine Adapter Configuration (Su-02)
# Supports 'fts5' for local SQLite full-text search adapter.
QUERY_ADAPTER_TYPE = os.getenv("QUERY_ADAPTER_TYPE", "fts5")

# Privacy & Storage Policy Defaults (Enforced by Master Plan & Module 04)
# Persistent user case storage is DISABLED by default.
ENABLE_PERSISTENT_CASE_STORAGE = os.getenv("ENABLE_PERSISTENT_CASE_STORAGE", "false").lower() == "true"
AUDIT_LOG_ENABLED = os.getenv("AUDIT_LOG_ENABLED", "true").lower() == "true"

# Synthetic Demo Gating (Su-02)
# Public API strictly requires reviewed, non-synthetic approved evidence.
# Synthetic fixtures are NEVER served to public callers.
# Server-side demo mode can only be enabled via server configuration (env var).
ALLOW_SYNTHETIC_DEMO = os.getenv("ALLOW_SYNTHETIC_DEMO", "false").lower() == "true"

# CORS origins for Akshay's frontend
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def validate_privacy_posture() -> None:
    """
    Enforce Master Plan Section 5 privacy boundary:
    persistent user-case storage must remain disabled unless an encrypted store exists.
    """
    if ENABLE_PERSISTENT_CASE_STORAGE:
        raise RuntimeError(
            "ENABLE_PERSISTENT_CASE_STORAGE cannot be enabled without an approved encrypted user-case store."
        )


def privacy_configuration_summary() -> dict[str, object]:
    """Return non-secret operational defaults for diagnostics and verification."""
    return {
        "persistent_case_storage_enabled": ENABLE_PERSISTENT_CASE_STORAGE,
        "audit_log_enabled": AUDIT_LOG_ENABLED,
        "synthetic_demo_enabled": ALLOW_SYNTHETIC_DEMO,
        "audit_retention_days": AUDIT_RETENTION_DAYS,
        "expired_session_retention_days": EXPIRED_SESSION_RETENTION_DAYS,
        "staff_session_ttl_minutes": STAFF_SESSION_TTL_MINUTES,
    }
