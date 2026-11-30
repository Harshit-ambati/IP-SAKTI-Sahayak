"""Activate the three exact provisions approved for the H-02 pilot."""

import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path


# Thulasi's approval: https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/15#pullrequestreview-6117893488
# Hash of source ID, jurisdiction, title, locator, paraphrase and source URL as a JSON array.
APPROVED_DIGESTS = {
    "PASS-002": "f1675fcd4e1dd1c8f2e4e7e5924e41e43d4b58383a72a8f05937b67899db5e9d",
    "PASS-003": "7a2288e77748822e67030e1677d0bd30c6ac80586c0d536efcf62c88835bfa3c",
    "PASS-004": "c710b642638aea97f4543c1713624802ce39f7a81fc6496fd9fc8dbee2fa0ea4",
}


def activate_h02(conn: sqlite3.Connection) -> tuple[str, ...]:
    """Activate the entire batch in one transaction or leave all rows untouched."""
    with conn:
        conn.execute("BEGIN IMMEDIATE")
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
            payload = json.dumps(list(row), ensure_ascii=False, separators=(",", ":"))
            if hashlib.sha256(payload.encode("utf-8")).hexdigest() != expected:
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
    args = parser.parse_args()
    try:
        uri = args.db.resolve(strict=True).as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            activated = activate_h02(conn)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(2, f"H-02 activation failed: {exc}\n")
    print("H-02 active provisions: " + ", ".join(activated))


if __name__ == "__main__":
    main()
