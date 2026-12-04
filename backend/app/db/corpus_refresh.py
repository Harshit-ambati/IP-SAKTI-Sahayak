"""
Versioned, operator-run SQLite corpus refresh/migration using corpus_manifest.json (Issue #35).

Complements the pinned H-02 pilot upgrade (`backend.app.db.activate_h02 --upgrade`) by accepting
a checksummed `corpus_manifest.json` bundle (e.g. `t04-baseline-v1.1`) and applying transactional,
review-safe updates to an existing SQLite database:
- Verifies manifest version, canonical UTF-8 LF SHA-256 digests, counts, and referential integrity
  before mutating any row (rolling back cleanly on any mismatch or invalid status).
- Preserves existing approval and `activated = 1` visibility for materially unchanged records.
- Updates materially changed records and inserts new records as staged (`activated = 0`), revoking
  prior activation until formally reviewed and approved.
- Enforces quarantine exclusions (`activated = 0`) and explicitly transitions withdrawn corpus
  records (`activated = 0`, status `'withdrawn'`) while preserving audit logs and synthetic rows.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from contextlib import closing
from typing import Any, Mapping, Optional

from .activate_h02 import CORPUS_DIR, REVIEWED_FIELDS, _digest

SUPPORTED_BYTE_NORMALIZATION = "utf-8-lf"

SOURCE_MATERIAL_FIELDS = (
    "source_id",
    "topic",
    "authority",
    "title",
    "official_url",
    "format",
    "role",
    "priority",
)
PASSAGE_MATERIAL_FIELDS = REVIEWED_FIELDS + ("authority", "source_type")

REQUIRED_DOCUMENT_COLUMNS = frozenset((
    "source_id",
    "topic",
    "authority",
    "title",
    "official_url",
    "verification_status",
))
REQUIRED_PASSAGE_COLUMNS = frozenset((
    "passage_id",
    "source_id",
    "jurisdiction",
    "authority",
    "document_title",
    "locator",
    "paraphrased_content",
    "source_url",
    "source_type",
    "review_status",
))

_STAGED_REVIEW_PATTERN = re.compile(r"^reviewed_[a-z0-9_]+_pending_activation$")
_QUARANTINE_SUBSTRINGS = (
    "superseded",
    "quarantined",
    "omitted",
    "unverified",
    "rejected",
    "stale",
    "out_of_scope",
    "withdrawn",
)
_EXPLICIT_QUARANTINED_STATUSES = frozenset({
    "omitted_superseded_gsr360e",
    "superseded_quarantined_2014_abs",
    "unverified_source_url_404",
    "preliminary_out_of_scope_for_formulation",
    "quarantined_out_of_scope",
    "rejected",
    "stale",
    "withdrawn",
})


class CorpusRefreshError(ValueError):
    """Raised when manifest verification or corpus refresh validation fails."""

    def __init__(self, message: str, *, rejected_ids: tuple[str, ...] = ()) -> None:
        super().__init__(message)
        self.rejected_ids = tuple(rejected_ids)


@dataclass(frozen=True)
class CorpusRefreshReport:
    """Structured summary of a corpus refresh transaction (or dry-run)."""

    corpus_version: str
    previous_version: Optional[str]
    manifest_sha256: str
    dry_run: bool
    unchanged_sources: tuple[str, ...]
    changed_sources: tuple[str, ...]
    staged_sources: tuple[str, ...]
    withdrawn_sources: tuple[str, ...]
    quarantined_sources: tuple[str, ...]
    unchanged_passages: tuple[str, ...]
    changed_passages: tuple[str, ...]
    staged_passages: tuple[str, ...]
    withdrawn_passages: tuple[str, ...]
    quarantined_passages: tuple[str, ...]
    preserved_approved_passages: tuple[str, ...]
    rejected_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def sha256_canonical_text(path: Path) -> str:
    """Compute SHA-256 of UTF-8 text normalized to LF line endings."""
    normalized = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def _source_material_digest(row: Mapping[str, Any]) -> str:
    return _digest(str(row.get(field) or "").strip() for field in SOURCE_MATERIAL_FIELDS)


def _passage_material_digest(row: Mapping[str, Any]) -> str:
    return _digest(str(row.get(field) or "").strip() for field in PASSAGE_MATERIAL_FIELDS)


_GLOBAL_EXCLUDE_POLICIES = frozenset({
    "exclude_from_active_index_pending_verification",
    "exclude_from_current_law_index",
    "exclude_permanently_from_formulation_index",
})


def _is_quarantined(status: str, policy: str = "") -> bool:
    clean_status = (status or "").strip().lower()
    clean_policy = (policy or "").strip().lower()
    if clean_policy in _GLOBAL_EXCLUDE_POLICIES:
        return True
    if clean_status in _EXPLICIT_QUARANTINED_STATUSES:
        return True
    return any(token in clean_status for token in _QUARANTINE_SUBSTRINGS)


def _is_allowed_source_status(status: str, policy: str = "") -> bool:
    clean = (status or "").strip()
    if not clean:
        return False
    if _is_quarantined(clean, policy):
        return True
    if clean in {"pending", "verified"} or clean.startswith("preliminary"):
        return True
    return bool(_STAGED_REVIEW_PATTERN.fullmatch(clean))


def _is_allowed_passage_status(status: str, policy: str = "") -> bool:
    clean = (status or "").strip()
    if not clean:
        return False
    if _is_quarantined(clean, policy):
        return True
    # Raw CSV batches must stage passages for review; direct 'approved' bypass in CSV is rejected.
    if clean in {"pending"} or clean.startswith("preliminary"):
        return True
    return bool(_STAGED_REVIEW_PATTERN.fullmatch(clean))


def _resolve_bundle_root(manifest_path: Path, bundle_root: Optional[Path]) -> Path:
    if bundle_root is not None:
        return bundle_root.resolve(strict=True)
    resolved = manifest_path.resolve(strict=True)
    if resolved.parent.name == "corpus" and resolved.parent.parent.name == "data":
        return resolved.parents[2]
    return resolved.parent


def _resolve_artifact_path(root: Path, manifest_dir: Path, rel_path: str) -> Path:
    candidate = (root / rel_path).resolve()
    root_resolved = root.resolve()
    if not candidate.is_relative_to(root_resolved):
        raise CorpusRefreshError(
            f"Artifact path escapes bundle root: {rel_path}",
            rejected_ids=(rel_path,),
        )
    if candidate.exists():
        return candidate
    fallback = (manifest_dir / Path(rel_path).name).resolve()
    if fallback.is_relative_to(root_resolved) and fallback.exists():
        return fallback
    raise CorpusRefreshError(
        f"Missing manifest artifact: {rel_path}",
        rejected_ids=(rel_path,),
    )


def _read_csv_rows(path: Path, required_cols: frozenset[str], label: str) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = set(reader.fieldnames or ())
        missing = sorted(required_cols - fieldnames)
        if missing:
            raise CorpusRefreshError(
                f"{label} missing required columns: {', '.join(missing)}",
                rejected_ids=(path.name,),
            )
        return list(reader)


def _find_manifest_artifact_by_suffix(resolved_artifacts: dict[str, Path], suffix: str) -> Optional[Path]:
    for key, path in resolved_artifacts.items():
        if key == suffix or key.endswith("/" + suffix) or Path(key).name == suffix:
            return path
    return None


def _load_and_verify_manifest(
    manifest_path: Path,
    *,
    bundle_root: Optional[Path],
    expected_corpus_version: Optional[str],
) -> tuple[
    dict[str, Any],
    str,
    list[dict[str, str]],
    list[dict[str, str]],
    dict[str, str],
]:
    if not manifest_path.exists():
        raise CorpusRefreshError(
            f"Corpus manifest not found: {manifest_path}",
            rejected_ids=(str(manifest_path),),
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CorpusRefreshError(
            f"Invalid JSON in corpus manifest {manifest_path}: {exc}",
            rejected_ids=(manifest_path.name,),
        ) from exc

    if not isinstance(manifest, dict):
        raise CorpusRefreshError("Corpus manifest must be a JSON object.", rejected_ids=(manifest_path.name,))

    corpus_version = str(manifest.get("corpus_version") or "").strip()
    if not corpus_version:
        raise CorpusRefreshError("Manifest missing non-empty corpus_version.", rejected_ids=(manifest_path.name,))
    if expected_corpus_version and corpus_version != expected_corpus_version:
        raise CorpusRefreshError(
            f"Manifest corpus_version '{corpus_version}' does not match expected '{expected_corpus_version}'.",
            rejected_ids=(corpus_version,),
        )

    normalization = manifest.get("artifact_byte_normalization")
    if normalization != SUPPORTED_BYTE_NORMALIZATION:
        raise CorpusRefreshError(
            f"Unsupported artifact_byte_normalization '{normalization}'; expected '{SUPPORTED_BYTE_NORMALIZATION}'.",
            rejected_ids=(manifest_path.name,),
        )

    artifact_hashes = manifest.get("artifact_sha256")
    if not isinstance(artifact_hashes, dict) or not artifact_hashes:
        raise CorpusRefreshError("Manifest missing non-empty artifact_sha256 map.", rejected_ids=(manifest_path.name,))

    root = _resolve_bundle_root(manifest_path, bundle_root)
    manifest_dir = manifest_path.resolve(strict=True).parent

    resolved_artifacts: dict[str, Path] = {}
    digest_failures: list[str] = []
    for rel_path, expected_hex in artifact_hashes.items():
        if not isinstance(expected_hex, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hex):
            digest_failures.append(rel_path)
            continue
        artifact_path = _resolve_artifact_path(root, manifest_dir, rel_path)
        actual_hex = sha256_canonical_text(artifact_path)
        if actual_hex != expected_hex:
            digest_failures.append(rel_path)
        else:
            resolved_artifacts[rel_path] = artifact_path

    if digest_failures:
        raise CorpusRefreshError(
            f"Manifest SHA-256 verification failed for: {', '.join(digest_failures)}",
            rejected_ids=tuple(digest_failures),
        )

    docs_path = _find_manifest_artifact_by_suffix(resolved_artifacts, "documents.csv")
    passages_path = _find_manifest_artifact_by_suffix(resolved_artifacts, "passages.csv")
    if docs_path is None or passages_path is None:
        raise CorpusRefreshError(
            "Manifest artifact_sha256 must include both documents.csv and passages.csv.",
            rejected_ids=("documents.csv", "passages.csv"),
        )

    doc_rows = _read_csv_rows(docs_path, REQUIRED_DOCUMENT_COLUMNS, "documents.csv")
    passage_rows = _read_csv_rows(passages_path, REQUIRED_PASSAGE_COLUMNS, "passages.csv")

    counts = manifest.get("counts")
    if isinstance(counts, dict):
        if counts.get("total_sources") is not None and len(doc_rows) != int(counts["total_sources"]):
            raise CorpusRefreshError(
                f"documents.csv count {len(doc_rows)} != manifest counts.total_sources {counts['total_sources']}.",
                rejected_ids=("documents.csv",),
            )
        if counts.get("total_passages") is not None and len(passage_rows) != int(counts["total_passages"]):
            raise CorpusRefreshError(
                f"passages.csv count {len(passage_rows)} != manifest counts.total_passages {counts['total_passages']}.",
                rejected_ids=("passages.csv",),
            )

    quarantine_policies: dict[str, str] = {}
    quarantine_path = _find_manifest_artifact_by_suffix(resolved_artifacts, "quarantine_registry.csv")
    if quarantine_path is not None:
        for q_row in _read_csv_rows(
            quarantine_path, frozenset({"record_id", "answer_index_policy"}), "quarantine_registry.csv"
        ):
            rec_id = (q_row.get("record_id") or "").strip()
            if rec_id:
                quarantine_policies[rec_id] = (q_row.get("answer_index_policy") or "").strip()

    rejected: list[str] = []
    docs_by_id: dict[str, dict[str, str]] = {}
    for row in doc_rows:
        sid = (row.get("source_id") or "").strip()
        url = (row.get("official_url") or "").strip()
        status = (row.get("verification_status") or "").strip()
        policy = quarantine_policies.get(sid, "")
        if not sid or sid in docs_by_id or not (row.get("title") or "").strip() or not (row.get("authority") or "").strip():
            rejected.append(sid or "UNKNOWN_SOURCE")
            continue
        if not _is_allowed_source_status(status, policy):
            rejected.append(sid)
            continue
        if not _is_quarantined(status, policy) and not url.startswith("https://"):
            rejected.append(sid)
            continue
        docs_by_id[sid] = row

    manifest_sources = manifest.get("sources")
    if isinstance(manifest_sources, list):
        by_manifest_sid = {
            str(item.get("source_id") or "").strip(): item
            for item in manifest_sources if isinstance(item, dict)
        }
        if set(by_manifest_sid.keys()) != set(docs_by_id.keys()):
            missing_or_extra = sorted(set(by_manifest_sid.keys()) ^ set(docs_by_id.keys()))
            rejected.extend(missing_or_extra)
        for sid, doc in docs_by_id.items():
            m_src = by_manifest_sid.get(sid)
            if m_src is None:
                continue
            if (m_src.get("official_url") != doc.get("official_url")
                    or m_src.get("activation_status") != doc.get("verification_status")):
                rejected.append(sid)

    passages_by_id: dict[str, dict[str, str]] = {}
    for row in passage_rows:
        pid = (row.get("passage_id") or "").strip()
        sid = (row.get("source_id") or "").strip()
        url = (row.get("source_url") or "").strip()
        status = (row.get("review_status") or "").strip()
        policy = quarantine_policies.get(pid, "") or quarantine_policies.get(sid, "")
        doc = docs_by_id.get(sid)
        if (not pid or pid in passages_by_id or doc is None
                or not (row.get("locator") or "").strip()
                or not (row.get("paraphrased_content") or "").strip()
                or url != (doc.get("official_url") or "").strip()):
            rejected.append(pid or "UNKNOWN_PASSAGE")
            continue
        if not _is_allowed_passage_status(status, policy):
            rejected.append(pid)
            continue
        if not _is_quarantined(status, policy) and not url.startswith("https://"):
            rejected.append(pid)
            continue
        passages_by_id[pid] = row

    h02_digests = manifest.get("h02_approved_passage_record_digests")
    if isinstance(h02_digests, dict):
        for pid, expected_digest in h02_digests.items():
            p_row = passages_by_id.get(pid)
            if p_row is None or _digest(p_row[field] for field in REVIEWED_FIELDS) != expected_digest:
                rejected.append(pid)

    if rejected:
        unique_rejected = tuple(dict.fromkeys(rejected))
        raise CorpusRefreshError(
            f"Corpus refresh validation rejected record(s): {', '.join(unique_rejected)}",
            rejected_ids=unique_rejected,
        )

    manifest_sha256 = sha256_canonical_text(manifest_path)
    return manifest, manifest_sha256, doc_rows, passage_rows, quarantine_policies


def _ensure_refresh_log_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS corpus_refresh_log (
            refresh_id INTEGER PRIMARY KEY AUTOINCREMENT,
            corpus_version TEXT NOT NULL,
            applied_at TEXT NOT NULL,
            manifest_sha256 TEXT NOT NULL,
            summary_json TEXT NOT NULL
        );
        """
    )


def _load_tracked_real_ids(conn: sqlite3.Connection) -> tuple[set[str], set[str]]:
    row = conn.execute(
        "SELECT summary_json FROM corpus_refresh_log ORDER BY refresh_id DESC LIMIT 1"
    ).fetchone()
    if not row:
        return set(), set()
    try:
        summary = json.loads(row[0])
    except (TypeError, json.JSONDecodeError):
        return set(), set()
    return (
        set(summary.get("managed_source_ids", ())),
        set(summary.get("managed_passage_ids", ())),
    )


def refresh_corpus_from_manifest(
    conn: sqlite3.Connection,
    manifest_path: Path,
    *,
    bundle_root: Optional[Path] = None,
    expected_corpus_version: Optional[str] = None,
    dry_run: bool = False,
) -> CorpusRefreshReport:
    """
    Transactionally refresh staged/existing SQLite corpus rows from a verified `corpus_manifest.json`.
    Rolls back atomically on any manifest checksum, validation, or SQLite/FTS5 error.
    """
    (
        manifest,
        manifest_sha256,
        doc_rows,
        passage_rows,
        quarantine_policies,
    ) = _load_and_verify_manifest(
        manifest_path,
        bundle_root=bundle_root,
        expected_corpus_version=expected_corpus_version,
    )

    corpus_version = str(manifest["corpus_version"]).strip()
    explicit_withdrawn_sources = {str(x).strip() for x in manifest.get("withdrawn_source_ids", ()) if str(x).strip()}
    explicit_withdrawn_passages = {str(x).strip() for x in manifest.get("withdrawn_passage_ids", ()) if str(x).strip()}

    started_tx = not conn.in_transaction
    if started_tx:
        conn.execute("BEGIN IMMEDIATE")
    else:
        conn.execute("SAVEPOINT corpus_refresh_sp")

    prev_row_factory = conn.row_factory
    try:
        conn.row_factory = sqlite3.Row
        _ensure_refresh_log_table(conn)

        prev_row = conn.execute(
            "SELECT corpus_version FROM corpus_refresh_log ORDER BY refresh_id DESC LIMIT 1"
        ).fetchone()
        previous_version = prev_row[0] if prev_row else None
        prev_managed_sources, prev_managed_passages = _load_tracked_real_ids(conn)

        existing_sources = {
            r["source_id"]: dict(r)
            for r in conn.execute("SELECT * FROM sources WHERE is_synthetic = 0").fetchall()
        }
        existing_passages = {
            r["passage_id"]: dict(r)
            for r in conn.execute("SELECT * FROM passages WHERE is_synthetic = 0").fetchall()
        }

        unchanged_sources: list[str] = []
        changed_sources: list[str] = []
        staged_sources: list[str] = []
        withdrawn_sources: list[str] = []
        quarantined_sources: list[str] = []

        unchanged_passages: list[str] = []
        changed_passages: list[str] = []
        staged_passages: list[str] = []
        withdrawn_passages: list[str] = []
        quarantined_passages: list[str] = []
        preserved_approved_passages: list[str] = []

        demoted_parent_sources: set[str] = set()
        quarantined_parent_sources: set[str] = set()

        incoming_source_ids = {row["source_id"].strip() for row in doc_rows}
        incoming_passage_ids = {row["passage_id"].strip() for row in passage_rows}

        for row in doc_rows:
            sid = row["source_id"].strip()
            status = row["verification_status"].strip()
            policy = quarantine_policies.get(sid, "")
            quarantined = _is_quarantined(status, policy)
            fmt = (row.get("format") or "html").strip()
            role = (row.get("role") or "primary").strip()
            priority = (row.get("priority") or "required").strip()
            note = (row.get("review_note") or "").strip()
            title = row["title"].strip()
            authority = row["authority"].strip()
            topic = row["topic"].strip()
            url = row["official_url"].strip()

            normalized_incoming = {
                "source_id": sid,
                "topic": topic,
                "authority": authority,
                "title": title,
                "official_url": url,
                "format": fmt,
                "role": role,
                "priority": priority,
            }

            existing = existing_sources.get(sid)
            if quarantined:
                quarantined_sources.append(sid)
                quarantined_parent_sources.add(sid)
                if existing is not None:
                    was_active = int(existing.get("activated") or 0) == 1
                    mat_changed = _source_material_digest(existing) != _source_material_digest(normalized_incoming)
                    if was_active or mat_changed:
                        changed_sources.append(sid)
                        demoted_parent_sources.add(sid)
                    conn.execute(
                        """
                        UPDATE sources
                        SET topic = ?, authority = ?, title = ?, official_url = ?,
                            format = ?, role = ?, priority = ?, verification_status = ?,
                            review_note = ?, activated = 0
                        WHERE source_id = ? AND is_synthetic = 0
                        """,
                        (topic, authority, title, url, fmt, role, priority, status, note, sid),
                    )
                else:
                    staged_sources.append(sid)
                    conn.execute(
                        """
                        INSERT INTO sources (
                            source_id, topic, authority, title, official_url,
                            format, role, priority, verification_status, review_note,
                            is_synthetic, activated
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
                        """,
                        (sid, topic, authority, title, url, fmt, role, priority, status, note),
                    )
                continue

            if existing is not None:
                existing_quarantined = _is_quarantined(existing.get("verification_status") or "")
                mat_same = _source_material_digest(existing) == _source_material_digest(normalized_incoming)
                if mat_same and not existing_quarantined:
                    unchanged_sources.append(sid)
                    conn.execute(
                        "UPDATE sources SET review_note = ? WHERE source_id = ? AND is_synthetic = 0",
                        (note, sid),
                    )
                else:
                    changed_sources.append(sid)
                    staged_sources.append(sid)
                    demoted_parent_sources.add(sid)
                    conn.execute(
                        """
                        UPDATE sources
                        SET topic = ?, authority = ?, title = ?, official_url = ?,
                            format = ?, role = ?, priority = ?, verification_status = ?,
                            review_note = ?, activated = 0
                        WHERE source_id = ? AND is_synthetic = 0
                        """,
                        (topic, authority, title, url, fmt, role, priority, status, note, sid),
                    )
            else:
                staged_sources.append(sid)
                conn.execute(
                    """
                    INSERT INTO sources (
                        source_id, topic, authority, title, official_url,
                        format, role, priority, verification_status, review_note,
                        is_synthetic, activated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
                    """,
                    (sid, topic, authority, title, url, fmt, role, priority, status, note),
                )

        # Explicitly withdraw removed corpus sources without deleting history rows
        for sid, existing in sorted(existing_sources.items()):
            if sid in incoming_source_ids:
                continue
            if not (sid.startswith("REAL-") or sid in prev_managed_sources or sid in explicit_withdrawn_sources):
                continue
            if existing.get("verification_status") == "withdrawn" and int(existing.get("activated") or 0) == 0:
                continue
            withdrawn_sources.append(sid)
            demoted_parent_sources.add(sid)
            conn.execute(
                """
                UPDATE sources
                SET activated = 0, verification_status = 'withdrawn'
                WHERE source_id = ? AND is_synthetic = 0
                """,
                (sid,),
            )

        for row in passage_rows:
            pid = row["passage_id"].strip()
            sid = row["source_id"].strip()
            jurisdiction = row["jurisdiction"].strip()
            authority = row["authority"].strip()
            doc_title = row["document_title"].strip()
            locator = row["locator"].strip()
            content = row["paraphrased_content"].strip()
            url = row["source_url"].strip()
            src_type = (row.get("source_type") or "statute").strip()
            status = row["review_status"].strip()
            note = (row.get("review_note") or "").strip()

            policy = quarantine_policies.get(pid, "") or quarantine_policies.get(sid, "")
            quarantined = _is_quarantined(status, policy) or (sid in quarantined_parent_sources)

            normalized_incoming = {
                "source_id": sid,
                "jurisdiction": jurisdiction,
                "document_title": doc_title,
                "locator": locator,
                "paraphrased_content": content,
                "source_url": url,
                "authority": authority,
                "source_type": src_type,
            }

            existing = existing_passages.get(pid)
            if quarantined:
                quarantined_passages.append(pid)
                if existing is not None:
                    was_active = int(existing.get("activated") or 0) == 1
                    mat_changed = _passage_material_digest(existing) != _passage_material_digest(normalized_incoming)
                    if was_active or mat_changed:
                        changed_passages.append(pid)
                    conn.execute(
                        """
                        UPDATE passages
                        SET source_id = ?, jurisdiction = ?, authority = ?, document_title = ?,
                            locator = ?, paraphrased_content = ?, source_url = ?, source_type = ?,
                            review_status = ?, review_note = ?, activated = 0
                        WHERE passage_id = ? AND is_synthetic = 0
                        """,
                        (sid, jurisdiction, authority, doc_title, locator, content, url, src_type, status, note, pid),
                    )
                else:
                    staged_passages.append(pid)
                    conn.execute(
                        """
                        INSERT INTO passages (
                            passage_id, source_id, jurisdiction, authority, document_title,
                            locator, paraphrased_content, source_url, source_type,
                            review_status, review_note, is_synthetic, activated
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
                        """,
                        (pid, sid, jurisdiction, authority, doc_title, locator, content, url, src_type, status, note),
                    )
                continue

            if existing is not None:
                existing_quarantined = _is_quarantined(existing.get("review_status") or "")
                mat_same = _passage_material_digest(existing) == _passage_material_digest(normalized_incoming)
                parent_demoted = sid in demoted_parent_sources
                if mat_same and not existing_quarantined and not parent_demoted:
                    unchanged_passages.append(pid)
                    if int(existing.get("activated") or 0) == 1 and existing.get("review_status") == "approved":
                        preserved_approved_passages.append(pid)
                    conn.execute(
                        "UPDATE passages SET review_note = ? WHERE passage_id = ? AND is_synthetic = 0",
                        (note, pid),
                    )
                else:
                    changed_passages.append(pid)
                    staged_passages.append(pid)
                    conn.execute(
                        """
                        UPDATE passages
                        SET source_id = ?, jurisdiction = ?, authority = ?, document_title = ?,
                            locator = ?, paraphrased_content = ?, source_url = ?, source_type = ?,
                            review_status = ?, review_note = ?, activated = 0
                        WHERE passage_id = ? AND is_synthetic = 0
                        """,
                        (sid, jurisdiction, authority, doc_title, locator, content, url, src_type, status, note, pid),
                    )
            else:
                staged_passages.append(pid)
                conn.execute(
                    """
                    INSERT INTO passages (
                        passage_id, source_id, jurisdiction, authority, document_title,
                        locator, paraphrased_content, source_url, source_type,
                        review_status, review_note, is_synthetic, activated
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)
                    """,
                    (pid, sid, jurisdiction, authority, doc_title, locator, content, url, src_type, status, note),
                )

        # Handle existing real passages absent from the incoming bundle:
        # 1) Withdraw removed corpus passages or children of withdrawn sources
        # 2) Deactivate locally added children beneath quarantined or materially changed parents
        for pid, existing in sorted(existing_passages.items()):
            if pid in incoming_passage_ids:
                continue
            sid = existing.get("source_id", "")
            is_managed = (
                pid.startswith("PASS-")
                or pid in prev_managed_passages
                or pid in explicit_withdrawn_passages
                or sid in withdrawn_sources
            )
            if is_managed:
                if existing.get("review_status") == "withdrawn" and int(existing.get("activated") or 0) == 0:
                    continue
                withdrawn_passages.append(pid)
                conn.execute(
                    """
                    UPDATE passages
                    SET activated = 0, review_status = 'withdrawn'
                    WHERE passage_id = ? AND is_synthetic = 0
                    """,
                    (pid,),
                )
                continue

            if sid in quarantined_parent_sources:
                quarantined_passages.append(pid)
                was_active = int(existing.get("activated") or 0) == 1
                prev_status = (existing.get("review_status") or "").strip()
                if was_active or prev_status == "approved":
                    changed_passages.append(pid)
                    conn.execute(
                        """
                        UPDATE passages
                        SET activated = 0, review_status = 'stale'
                        WHERE passage_id = ? AND is_synthetic = 0
                        """,
                        (pid,),
                    )
                continue

            if sid in demoted_parent_sources:
                was_active = int(existing.get("activated") or 0) == 1
                prev_status = (existing.get("review_status") or "").strip()
                if was_active or prev_status == "approved":
                    changed_passages.append(pid)
                    staged_passages.append(pid)
                    conn.execute(
                        """
                        UPDATE passages
                        SET activated = 0, review_status = 'stale'
                        WHERE passage_id = ? AND is_synthetic = 0
                        """,
                        (pid,),
                    )
                continue

        # Ensure FTS5 virtual table and triggers remain strictly consistent before commit
        has_fts = conn.execute(
            "SELECT count(*) FROM sqlite_master WHERE type='table' AND name='passages_fts'"
        ).fetchone()[0]
        if has_fts:
            conn.execute("INSERT INTO passages_fts(passages_fts) VALUES('integrity-check')")

        report = CorpusRefreshReport(
            corpus_version=corpus_version,
            previous_version=previous_version,
            manifest_sha256=manifest_sha256,
            dry_run=dry_run,
            unchanged_sources=tuple(unchanged_sources),
            changed_sources=tuple(changed_sources),
            staged_sources=tuple(staged_sources),
            withdrawn_sources=tuple(withdrawn_sources),
            quarantined_sources=tuple(quarantined_sources),
            unchanged_passages=tuple(unchanged_passages),
            changed_passages=tuple(changed_passages),
            staged_passages=tuple(staged_passages),
            withdrawn_passages=tuple(withdrawn_passages),
            quarantined_passages=tuple(quarantined_passages),
            preserved_approved_passages=tuple(preserved_approved_passages),
            rejected_ids=(),
        )

        if dry_run:
            if started_tx:
                conn.rollback()
            else:
                conn.execute("ROLLBACK TO SAVEPOINT corpus_refresh_sp")
                conn.execute("RELEASE SAVEPOINT corpus_refresh_sp")
            return report

        summary_payload = {
            **report.to_dict(),
            "managed_source_ids": sorted(incoming_source_ids),
            "managed_passage_ids": sorted(incoming_passage_ids),
        }
        conn.execute(
            """
            INSERT INTO corpus_refresh_log (corpus_version, applied_at, manifest_sha256, summary_json)
            VALUES (?, ?, ?, ?)
            """,
            (
                corpus_version,
                datetime.now(timezone.utc).isoformat(),
                manifest_sha256,
                json.dumps(summary_payload, sort_keys=True),
            ),
        )
        if started_tx:
            conn.commit()
        else:
            conn.execute("RELEASE SAVEPOINT corpus_refresh_sp")
        return report
    except Exception:
        if started_tx:
            if conn.in_transaction:
                conn.rollback()
        else:
            conn.execute("ROLLBACK TO SAVEPOINT corpus_refresh_sp")
            conn.execute("RELEASE SAVEPOINT corpus_refresh_sp")
        raise
    finally:
        conn.row_factory = prev_row_factory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path, help="Existing SQLite corpus database")
    parser.add_argument(
        "--manifest",
        default=CORPUS_DIR / "corpus_manifest.json",
        type=Path,
        help="Path to versioned corpus_manifest.json (e.g. t04-baseline-v1.1)",
    )
    parser.add_argument(
        "--root",
        default=None,
        type=Path,
        help="Optional bundle root directory for artifact_sha256 paths",
    )
    parser.add_argument(
        "--expected-version",
        default=None,
        type=str,
        help="Fail unless manifest corpus_version matches this exact version string",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify manifest and compute diff without committing database changes",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the structured refresh report as JSON",
    )
    args = parser.parse_args()

    try:
        db_uri = args.db.resolve(strict=True).as_uri() + "?mode=rw"
        with closing(sqlite3.connect(db_uri, uri=True)) as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            report = refresh_corpus_from_manifest(
                conn,
                args.manifest,
                bundle_root=args.root,
                expected_corpus_version=args.expected_version,
                dry_run=args.dry_run,
            )
    except CorpusRefreshError as exc:
        if args.json:
            print(json.dumps({"error": str(exc), "rejected_ids": list(exc.rejected_ids)}, indent=2))
        parser.exit(2, f"Corpus refresh failed: {exc}\n")
    except (OSError, sqlite3.Error, ValueError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc), "rejected_ids": []}, indent=2))
        parser.exit(2, f"Corpus refresh failed: {exc}\n")

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
        return

    mode_label = "DRY-RUN" if report.dry_run else "APPLIED"
    print(f"[{mode_label}] Corpus refresh version: {report.corpus_version}")
    print(
        f"  Sources  — unchanged: {len(report.unchanged_sources)}, "
        f"changed: {list(report.changed_sources)}, "
        f"staged: {len(report.staged_sources)}, "
        f"quarantined: {list(report.quarantined_sources)}, "
        f"withdrawn: {list(report.withdrawn_sources)}"
    )
    print(
        f"  Passages — unchanged: {len(report.unchanged_passages)}, "
        f"preserved approved: {list(report.preserved_approved_passages)}, "
        f"changed: {list(report.changed_passages)}, "
        f"staged: {len(report.staged_passages)}, "
        f"quarantined: {list(report.quarantined_passages)}, "
        f"withdrawn: {list(report.withdrawn_passages)}, "
        f"rejected: {list(report.rejected_ids)}"
    )


if __name__ == "__main__":
    main()
