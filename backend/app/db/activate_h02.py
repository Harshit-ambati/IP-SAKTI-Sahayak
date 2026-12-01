"""Activate the three exact provisions approved for the H-02 pilot."""

import argparse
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
