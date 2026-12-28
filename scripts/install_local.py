"""
Local installation, dependency check, and isolated SQLite setup helper (Task Su-04).

Verifies prerequisites, enforces Master Plan privacy defaults, installs backend dependencies
when requested, initializes the local SQLite FTS5 database cleanly, and reports health without
creating hardcoded staff credentials or modifying existing audit/corpus rows.
"""

from __future__ import annotations

import argparse
from contextlib import closing, redirect_stdout
import importlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import config  # noqa: E402
from backend.app.db.database import check_db_health, get_db_connection, init_database  # noqa: E402
from backend.app.db.init_db import seed_fixtures, seed_real_corpus_if_available  # noqa: E402

REQUIRED_IMPORTS = ("fastapi", "uvicorn", "pydantic", "bcrypt", "httpx")


def _venv_python(venv_dir: Path) -> Path:
    win_py = venv_dir / "Scripts" / "python.exe"
    posix_py = venv_dir / "bin" / "python"
    return win_py if win_py.exists() or sys.platform.startswith("win") else posix_py


def check_environment(root: Path = ROOT) -> dict[str, object]:
    """Verify Python version, repository assets, installed packages, SQLite FTS5, and privacy defaults."""
    if sys.version_info < (3, 10):
        raise RuntimeError(f"Python 3.10+ required; found {sys.version.split()[0]}.")

    req_file = root / "backend" / "requirements.txt"
    schema_file = root / "contracts" / "v1" / "sahayak.schema.json"
    home_file = root / "frontend" / "screens" / "home.html"
    for expected_path in (req_file, schema_file, home_file):
        if not expected_path.exists():
            raise FileNotFoundError(f"Required repository artifact missing: {expected_path}")

    config.validate_privacy_posture()

    missing_packages: list[str] = []
    for pkg in REQUIRED_IMPORTS:
        try:
            importlib.import_module(pkg)
        except ImportError:
            missing_packages.append(pkg)

    fts_health = check_db_health(Path(":memory:"))
    if not fts_health.get("fts5_supported"):
        raise RuntimeError(f"SQLite FTS5 extension unavailable: {fts_health}")

    return {
        "python_version": sys.version.split()[0],
        "requirements_file": str(req_file.relative_to(root)),
        "missing_packages": missing_packages,
        "fts5_supported": bool(fts_health.get("fts5_supported")),
        "privacy_posture": config.privacy_configuration_summary(),
        "ready": len(missing_packages) == 0,
    }


def setup_local_environment(
    *,
    db_path: Optional[Path] = None,
    venv_dir: Optional[Path] = None,
    skip_install: bool = False,
    check_only: bool = False,
    root: Path = ROOT,
) -> dict[str, object]:
    """Verify prerequisites, optionally install requirements, and bootstrap empty SQLite DB cleanly."""
    precheck = check_environment(root=root)
    if check_only:
        return {"mode": "check", **precheck}

    target_python = Path(sys.executable)
    installed_packages = False
    if venv_dir is not None and not skip_install:
        resolved_venv = venv_dir.resolve()
        subprocess.run([sys.executable, "-m", "venv", str(resolved_venv)], check=True)
        target_python = _venv_python(resolved_venv)
        subprocess.run([str(target_python), "-m", "pip", "install", "--upgrade", "pip"], check=True)
        subprocess.run(
            [str(target_python), "-m", "pip", "install", "-r", str(root / "backend" / "requirements.txt")],
            check=True,
        )
        installed_packages = True
    elif not skip_install:
        subprocess.run(
            [str(target_python), "-m", "pip", "install", "-r", str(root / "backend" / "requirements.txt")],
            check=True,
        )
        installed_packages = True

    resolved_db = db_path or config.DB_PATH
    with redirect_stdout(sys.stderr):
        init_database(resolved_db)
    seeded = False
    with closing(get_db_connection(resolved_db)) as conn:
        source_count = conn.execute("SELECT count(*) FROM sources").fetchone()[0]
        if source_count == 0:
            with redirect_stdout(sys.stderr):
                seed_fixtures(conn)
                seed_real_corpus_if_available(conn)
            seeded = True
        sources_total = conn.execute("SELECT count(*) FROM sources").fetchone()[0]
        passages_total = conn.execute("SELECT count(*) FROM passages").fetchone()[0]
        activated_real = conn.execute(
            "SELECT count(*) FROM passages WHERE is_synthetic = 0 AND activated = 1"
        ).fetchone()[0]

    health = check_db_health(resolved_db)
    if health.get("status") != "connected" or not health.get("has_fts_table"):
        raise RuntimeError(f"Initialized database failed health check: {health}")

    return {
        "mode": "install",
        "python_executable": str(target_python),
        "installed_packages": installed_packages,
        "db_path": str(resolved_db),
        "seeded_initial_corpus": seeded,
        "sources_total": sources_total,
        "passages_total": passages_total,
        "activated_real_passages": activated_real,
        "health": health,
        "privacy_posture": config.privacy_configuration_summary(),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Install dependencies and bootstrap IP-SAKTI Sahayak locally without committed secrets."
    )
    parser.add_argument("--venv", type=Path, default=None, help="Optional virtualenv directory to create/use.")
    parser.add_argument("--db", type=Path, default=None, help="Target SQLite DB path (defaults to config.DB_PATH).")
    parser.add_argument("--skip-install", action="store_true", help="Skip pip install and initialize DB only.")
    parser.add_argument("--check", action="store_true", help="Verify environment prerequisites without mutating files.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        report = setup_local_environment(
            db_path=args.db,
            venv_dir=args.venv,
            skip_install=args.skip_install,
            check_only=args.check,
        )
    except (OSError, RuntimeError, sqlite3.Error, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"Local installation check failed: {exc}\n")

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(json.dumps(report))
        if report.get("mode") == "install":
            print("Next steps:")
            print("  1. Provision a local admin/reviewer if needed via IPSAKTI_STAFF_USERNAME & IPSAKTI_STAFF_PASSWORD.")
            print("  2. Start API:    python -B -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000")
            print("  3. Start static UI (repo root): python -m http.server 3000")


if __name__ == "__main__":
    main()
