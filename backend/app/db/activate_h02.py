"""Activate the three exact provisions approved for the H-02 pilot."""

import argparse
import csv
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path


# Initial passage scope: https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/15#pullrequestreview-6117893488
# The H-02 source corrections are recorded in data/corpus/README.md.
# Hash of source ID, jurisdiction, title, locator, paraphrase and source URL as a JSON array.
APPROVED_DIGESTS = {
    "PASS-002": "856a8e00139d1275986040c717bdad1dae80f8ebfd5df6cf8f6c099789d6a137",
    "PASS-003": "ebe334fd446dc0227665689272f5bb3649ec5b1d32ba8d46e74f100d7630c694",
    "PASS-004": "40fee08ef6b212d00be9500a56ca5e204da66ab3eac68357295f6c6823b5c1b1",
}
LEGACY_DIGESTS = {
    "PASS-002": "f1675fcd4e1dd1c8f2e4e7e5924e41e43d4b58383a72a8f05937b67899db5e9d",
    "PASS-003": "7a2288e77748822e67030e1677d0bd30c6ac80586c0d536efcf62c88835bfa3c",
    "PASS-004": "c710b642638aea97f4543c1713624802ce39f7a81fc6496fd9fc8dbee2fa0ea4",
}
LEGACY_URLS = {
    "REAL-001": "https://www.indiacode.nic.in/bitstream/123456789/1392/1/A1970-39.pdf",
    "REAL-003": "https://fssai.gov.in/upload/notifications/2022/05/"
    "62789a20b54bdGazette_Notification_Ayurveda_Aahara_09_05_2022.pdf",
}
CORRECTED_SIBLINGS = {
    "REAL-001": ("PASS-001", "PASS-013", "PASS-014"),
    "REAL-003": ("PASS-024", "PASS-037"),
}
REVIEWED_FIELDS = (
    "source_id", "jurisdiction", "document_title", "locator", "paraphrased_content", "source_url",
)
CORPUS_DIR = Path(__file__).resolve().parents[3] / "data" / "corpus"


def _digest(values):
    payload = json.dumps(list(values), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _corrections() -> tuple[dict, dict]:
    with (CORPUS_DIR / "documents.csv").open(encoding="utf-8", newline="") as handle:
        urls = {
            row["source_id"]: row["official_url"]
            for row in csv.DictReader(handle) if row["source_id"] in LEGACY_URLS
        }
    with (CORPUS_DIR / "passages.csv").open(encoding="utf-8", newline="") as handle:
        passages = {
            row["passage_id"]: row
            for row in csv.DictReader(handle) if row["passage_id"] in APPROVED_DIGESTS
        }
    for passage_id, expected in APPROVED_DIGESTS.items():
        row = passages.get(passage_id)
        if (row is None or urls.get(row["source_id"]) != row["source_url"]
                or _digest(row[field] for field in REVIEWED_FIELDS) != expected):
            raise ValueError(f"{passage_id} no longer matches the bundled H-02 approval")
    return urls, passages


def _upgrade_records(conn: sqlite3.Connection) -> None:
    urls, passages = _corrections()
    for source_id, current_url in urls.items():
        row = conn.execute(
            "SELECT official_url FROM sources WHERE source_id = ? AND is_synthetic = 0 "
            "AND lower(verification_status) NOT IN ('stale', 'rejected') "
            "AND lower(verification_status) NOT LIKE '%superseded%'",
            (source_id,),
        ).fetchone()
        if row is None or row[0] not in (LEGACY_URLS[source_id], current_url):
            raise ValueError(f"{source_id} is missing, ineligible or has an unrecognized URL")

    for passage_id, current in passages.items():
        row = conn.execute(
            """
            SELECT source_id, jurisdiction, document_title, locator, paraphrased_content, source_url
            FROM passages WHERE passage_id = ? AND is_synthetic = 0
              AND review_status IN ('reviewed_t02_pending_activation', 'approved')
            """,
            (passage_id,),
        ).fetchone()
        if row is None or _digest(row) not in (LEGACY_DIGESTS[passage_id], APPROVED_DIGESTS[passage_id]):
            raise ValueError(f"{passage_id} is missing, ineligible or differs from known H-02 versions")
        conn.execute(
            "UPDATE passages SET paraphrased_content = ?, source_url = ? "
            "WHERE passage_id = ? AND (paraphrased_content <> ? OR source_url <> ?)",
            (current["paraphrased_content"], current["source_url"], passage_id,
             current["paraphrased_content"], current["source_url"]),
        )

    for source_id, current_url in urls.items():
        conn.execute(
            "UPDATE sources SET official_url = ? WHERE source_id = ? AND official_url = ?",
            (current_url, source_id, LEGACY_URLS[source_id]),
        )
        conn.executemany(
            "UPDATE passages SET source_url = ? "
            "WHERE passage_id = ? AND source_id = ? AND source_url = ? AND is_synthetic = 0",
            [(current_url, passage_id, source_id, LEGACY_URLS[source_id])
             for passage_id in CORRECTED_SIBLINGS[source_id]],
        )
        unaligned = conn.execute(
            "SELECT passage_id FROM passages WHERE source_id = ? AND is_synthetic = 0 "
            "AND activated = 1 AND source_url <> ? ORDER BY passage_id LIMIT 1",
            (source_id, current_url),
        ).fetchone()
        if unaligned is not None:
            raise ValueError(f"{unaligned[0]} is active under {source_id} with a different URL")


def activate_h02(conn: sqlite3.Connection, *, upgrade: bool = False) -> tuple[str, ...]:
    """Activate the entire batch in one transaction or leave all rows untouched."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if upgrade:
            _upgrade_records(conn)
        for passage_id, expected in APPROVED_DIGESTS.items():
            row = conn.execute(
                """
                SELECT p.source_id, p.jurisdiction, p.document_title, p.locator,
                       p.paraphrased_content, p.source_url
                FROM passages p JOIN sources s ON s.source_id = p.source_id
                WHERE p.passage_id = ? AND p.is_synthetic = 0 AND s.is_synthetic = 0
                  AND s.official_url = p.source_url
                  AND p.review_status IN ('reviewed_t02_pending_activation', 'approved')
                """,
                (passage_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f"{passage_id} is missing or ineligible for H-02 activation")
            if _digest(row) != expected:
                raise ValueError(f"{passage_id} differs from the reviewed H-02 record")
            conn.execute("UPDATE sources SET activated = 1 WHERE source_id = ?", (row[0],))
            conn.execute(
                "UPDATE passages SET activated = 1, review_status = 'approved' WHERE passage_id = ?",
                (passage_id,),
            )
    return tuple(APPROVED_DIGESTS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path, help="Existing staged corpus database")
    parser.add_argument(
        "--upgrade", action="store_true",
        help="Apply the reviewed H-02 corrections to known older staged records before activation",
    )
    args = parser.parse_args()
    try:
        uri = args.db.resolve(strict=True).as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            activated = activate_h02(conn, upgrade=args.upgrade)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(2, f"H-02 activation failed: {exc}\n")
    print("H-02 active provisions: " + ", ".join(activated))


if __name__ == "__main__":
    main()
