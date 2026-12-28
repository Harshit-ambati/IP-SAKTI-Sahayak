"""
Crash-consistent SQLite backup, integrity verification, and atomic restore tooling (Task Su-04).

Uses SQLite's online backup API (`Connection.backup`), SHA-256 verification manifests,
`PRAGMA integrity_check`, and FTS5 checks so corpus activation state, audit telemetry,
and staff records recover safely without exporting raw credentials or leaving half-written targets.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from typing import Optional

from .. import config
from .database import check_db_health

REQUIRED_TABLES = (
    "sources",
    "passages",
    "passages_fts",
    "audit_events",
    "staff_users",
    "staff_sessions",
    "passage_reviews",
)


def _sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _manifest_path_for(backup_path: Path, explicit: Optional[Path] = None) -> Path:
    if explicit is not None:
        return explicit
    return Path(f"{backup_path}.manifest.json")


def _connect_readonly(path: Path) -> sqlite3.Connection:
    resolved = path.resolve(strict=True)
    conn = sqlite3.connect(f"{resolved.as_uri()}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _collect_integrity_and_counts(conn: sqlite3.Connection) -> dict[str, object]:
    integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
    if str(integrity).lower() != "ok":
        raise ValueError(f"SQLite integrity check failed: {integrity}")

    existing_tables = {
        str(row[0])
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    missing = [tbl for tbl in REQUIRED_TABLES if tbl not in existing_tables]
    if missing:
        raise ValueError(f"SQLite database missing required schema table(s): {', '.join(missing)}")

    # Probe FTS5 virtual table readability directly.
    fts_rows = conn.execute("SELECT count(*) FROM passages_fts").fetchone()[0]

    table_counts = {
        "sources": conn.execute("SELECT count(*) FROM sources").fetchone()[0],
        "passages": conn.execute("SELECT count(*) FROM passages").fetchone()[0],
        "passages_fts": fts_rows,
        "audit_events": conn.execute("SELECT count(*) FROM audit_events").fetchone()[0],
        "staff_users": conn.execute("SELECT count(*) FROM staff_users").fetchone()[0],
        "staff_sessions": conn.execute("SELECT count(*) FROM staff_sessions").fetchone()[0],
        "passage_reviews": conn.execute("SELECT count(*) FROM passage_reviews").fetchone()[0],
    }
    activated_sources = conn.execute(
        "SELECT count(*) FROM sources WHERE is_synthetic = 0 AND activated = 1"
    ).fetchone()[0]
    activated_passages = conn.execute(
        "SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 1"
    ).fetchone()[0]
    synthetic_sources = conn.execute(
        "SELECT count(*) FROM sources WHERE is_synthetic = 1"
    ).fetchone()[0]
    synthetic_passages = conn.execute(
        "SELECT count(*) FROM passages WHERE is_synthetic = 1"
    ).fetchone()[0]

    return {
        "integrity_check": "ok",
        "table_counts": table_counts,
        "activated_real_sources": activated_sources,
        "activated_real_passages": activated_passages,
        "synthetic_sources": synthetic_sources,
        "synthetic_passages": synthetic_passages,
    }


@dataclass(frozen=True)
class BackupReport:
    """Metadata summary produced for a verified SQLite backup snapshot."""

    backup_path: str
    manifest_path: str
    backup_sha256: str
    created_at: str
    integrity_check: str
    table_counts: dict[str, int]
    activated_real_sources: int
    activated_real_passages: int
    synthetic_sources: int
    synthetic_passages: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def backup_database(
    source_db: Path,
    output_path: Path,
    *,
    manifest_path: Optional[Path] = None,
    overwrite: bool = False,
) -> BackupReport:
    """Create a transactional online SQLite snapshot and SHA-256 verification manifest."""
    if not source_db.exists():
        raise FileNotFoundError(f"Source SQLite database not found: {source_db}")
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Backup output already exists (pass --overwrite to replace): {output_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    m_path = _manifest_path_for(output_path, manifest_path)
    fd, tmp_name = tempfile.mkstemp(prefix=".ipsakti-bak-", suffix=".db", dir=str(output_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)

    try:
        with closing(_connect_readonly(source_db)) as src_conn:
            _collect_integrity_and_counts(src_conn)
            with closing(sqlite3.connect(str(tmp_path))) as dst_conn:
                src_conn.backup(dst_conn)
                dst_conn.commit()

        with closing(_connect_readonly(tmp_path)) as snap_conn:
            summary = _collect_integrity_and_counts(snap_conn)

        os.replace(tmp_path, output_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    digest = _sha256_file(output_path)
    created_at = datetime.now(timezone.utc).isoformat()
    report = BackupReport(
        backup_path=str(output_path),
        manifest_path=str(m_path),
        backup_sha256=digest,
        created_at=created_at,
        integrity_check=str(summary["integrity_check"]),
        table_counts=dict(summary["table_counts"]),  # type: ignore[arg-type]
        activated_real_sources=int(summary["activated_real_sources"]),  # type: ignore[arg-type]
        activated_real_passages=int(summary["activated_real_passages"]),  # type: ignore[arg-type]
        synthetic_sources=int(summary["synthetic_sources"]),  # type: ignore[arg-type]
        synthetic_passages=int(summary["synthetic_passages"]),  # type: ignore[arg-type]
    )
    m_path.parent.mkdir(parents=True, exist_ok=True)
    # Record only aggregate operational counts & digest—never user secrets or password hashes.
    manifest_payload = {
        "backup_filename": output_path.name,
        "backup_sha256": digest,
        "created_at": created_at,
        "integrity_check": report.integrity_check,
        "table_counts": report.table_counts,
        "activated_real_sources": report.activated_real_sources,
        "activated_real_passages": report.activated_real_passages,
        "synthetic_sources": report.synthetic_sources,
        "synthetic_passages": report.synthetic_passages,
    }
    m_path.write_text(json.dumps(manifest_payload, indent=2) + "\n", encoding="utf-8")
    return report


def verify_backup(
    backup_path: Path,
    *,
    manifest_path: Optional[Path] = None,
    expected_sha256: Optional[str] = None,
) -> dict[str, object]:
    """Verify backup SHA-256 digest (if present/supplied), SQLite integrity, schema, and FTS5."""
    if not backup_path.exists():
        raise FileNotFoundError(f"Backup SQLite file not found: {backup_path}")

    actual_sha = _sha256_file(backup_path)
    expected = expected_sha256.strip().lower() if expected_sha256 else None

    m_path = _manifest_path_for(backup_path, manifest_path)
    if manifest_path is not None and not m_path.exists():
        raise FileNotFoundError(f"Manifest file not found: {m_path}")
    manifest_sha = None
    manifest_counts = None
    if m_path.exists():
        manifest_data = json.loads(m_path.read_text(encoding="utf-8"))
        manifest_sha = str(manifest_data.get("backup_sha256", "")).strip().lower()
        manifest_counts = manifest_data.get("table_counts")
        if not manifest_sha or actual_sha != manifest_sha:
            raise ValueError("Backup SHA-256 does not match backup manifest.")

    if expected is not None and actual_sha != expected:
        raise ValueError("Backup SHA-256 does not match expected_sha256.")

    with closing(_connect_readonly(backup_path)) as conn:
        summary = _collect_integrity_and_counts(conn)

    if isinstance(manifest_counts, dict) and summary["table_counts"] != manifest_counts:
        raise ValueError("Backup table counts diverge from verification manifest.")

    return {
        "verified": True,
        "backup_path": str(backup_path),
        "manifest_checked": m_path.exists(),
        "backup_sha256": actual_sha,
        **summary,
    }


def _remove_sqlite_sidecars(db_path: Path) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(f"{db_path}{suffix}")
        if sidecar.exists():
            sidecar.unlink()


def restore_database(
    backup_path: Path,
    target_db: Path,
    *,
    manifest_path: Optional[Path] = None,
    expected_sha256: Optional[str] = None,
    force: bool = False,
    pre_backup_path: Optional[Path] = None,
) -> dict[str, object]:
    """
    Verify backup integrity/checksum first, stage an online SQLite restore cleanly,
    validate post-restore FTS5 & schema health, and promote atomically to target_db.
    """
    verified = verify_backup(
        backup_path,
        manifest_path=manifest_path,
        expected_sha256=expected_sha256,
    )

    if target_db.exists() and not force:
        raise FileExistsError(f"Target database already exists (pass --force to replace): {target_db}")

    pre_backup_sha = None
    if target_db.exists() and pre_backup_path is not None:
        pre_backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target_db, pre_backup_path)
        pre_backup_sha = _sha256_file(pre_backup_path)

    target_db.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".ipsakti-restore-", suffix=".db", dir=str(target_db.parent))
    os.close(fd)
    staging_path = Path(tmp_name)

    try:
        with closing(_connect_readonly(backup_path)) as src_conn:
            with closing(sqlite3.connect(str(staging_path))) as dst_conn:
                src_conn.backup(dst_conn)
                dst_conn.commit()

        with closing(_connect_readonly(staging_path)) as check_conn:
            post_summary = _collect_integrity_and_counts(check_conn)

        health = check_db_health(staging_path)
        if health.get("status") != "connected" or not health.get("fts5_supported") or not health.get("has_fts_table"):
            raise ValueError(f"Restored staging database failed health verification: {health}")

        _remove_sqlite_sidecars(target_db)
        os.replace(staging_path, target_db)
    except Exception:
        if staging_path.exists():
            staging_path.unlink(missing_ok=True)
        raise

    return {
        "restored": True,
        "backup_path": str(backup_path),
        "target_db": str(target_db),
        "backup_sha256": verified["backup_sha256"],
        "restored_sha256": _sha256_file(target_db),
        "pre_restore_snapshot_sha256": pre_backup_sha,
        "health": check_db_health(target_db),
        **post_summary,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="SQLite online backup, SHA-256 verification, and atomic restore CLI (Su-04)."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_bak = sub.add_parser("backup", help="Create a verified SQLite backup and manifest.")
    p_bak.add_argument("--db", type=Path, default=None, help="Source SQLite DB (defaults to config.DB_PATH).")
    p_bak.add_argument("--output", type=Path, required=True, help="Output backup file path.")
    p_bak.add_argument("--manifest", type=Path, default=None, help="Optional custom manifest output path.")
    p_bak.add_argument("--overwrite", action="store_true", help="Overwrite existing backup file.")
    p_bak.add_argument("--json", action="store_true", help="Print JSON output.")

    p_ver = sub.add_parser("verify", help="Verify backup SHA-256 manifest, integrity_check, and FTS5.")
    p_ver.add_argument("--backup", type=Path, required=True, help="Backup SQLite file path.")
    p_ver.add_argument("--manifest", type=Path, default=None, help="Optional manifest JSON path.")
    p_ver.add_argument("--expected-sha256", default=None, help="Optional explicit expected SHA-256 digest.")
    p_ver.add_argument("--json", action="store_true", help="Print JSON output.")

    p_res = sub.add_parser("restore", help="Verify a backup and restore atomically into target DB.")
    p_res.add_argument("--backup", type=Path, required=True, help="Verified backup SQLite file.")
    p_res.add_argument("--target", type=Path, default=None, help="Destination SQLite DB (defaults to config.DB_PATH).")
    p_res.add_argument("--manifest", type=Path, default=None, help="Optional manifest JSON path.")
    p_res.add_argument("--expected-sha256", default=None, help="Optional explicit expected SHA-256 digest.")
    p_res.add_argument("--pre-backup", type=Path, default=None, help="Optional pre-restore snapshot of existing target.")
    p_res.add_argument("--force", action="store_true", help="Allow replacing an existing target database.")
    p_res.add_argument("--json", action="store_true", help="Print JSON output.")

    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "backup":
            report = backup_database(
                args.db or config.DB_PATH,
                args.output,
                manifest_path=args.manifest,
                overwrite=args.overwrite,
            ).to_dict()
        elif args.command == "verify":
            report = verify_backup(
                args.backup,
                manifest_path=args.manifest,
                expected_sha256=args.expected_sha256,
            )
        else:
            report = restore_database(
                args.backup,
                args.target or config.DB_PATH,
                manifest_path=args.manifest,
                expected_sha256=args.expected_sha256,
                force=args.force,
                pre_backup_path=args.pre_backup,
            )
    except (OSError, sqlite3.Error, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Backup/restore command failed: {exc}\n")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"[{args.command}] {json.dumps(report)}")


if __name__ == "__main__":
    main()
