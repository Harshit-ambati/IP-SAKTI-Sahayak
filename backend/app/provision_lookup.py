"""H-02 local lookup for a named provision or an exact keyword phrase."""

import argparse
import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

from .semantic_retrieval import Encoder

JURISDICTIONS = {"India": "India", "international_overview": "International"}
SEMANTIC_MIN_SIMILARITY = 0.35


def retrieve_provisions(
    conn: sqlite3.Connection, jurisdiction: str, phrase: str, encoder: Encoder | None = None,
) -> tuple[list[sqlite3.Row], list[sqlite3.Row], list[tuple[str, float]]]:
    """Return one eligible snapshot, exact matches and fallback semantic suggestions."""
    phrase = phrase.strip()
    if not 1 <= len(phrase) <= 200 or not any(char.isalnum() for char in phrase):
        raise ValueError("Enter a passage ID or keyword phrase of 1–200 characters.")
    if jurisdiction not in JURISDICTIONS:
        raise ValueError("Select India or international_overview.")

    passage_id = phrase.upper() if re.fullmatch(r"PASS-\d+", phrase, re.IGNORECASE) else ""
    literal = '{document_title locator paraphrased_content} : "' + phrase.replace('"', '""') + '"'
    cursor = conn.cursor()
    cursor.row_factory = sqlite3.Row
    rows = cursor.execute(
        """
        SELECT p.passage_id, p.source_id, p.document_title, p.source_url, p.locator,
               p.paraphrased_content, p.jurisdiction, p.review_status,
               CASE WHEN ? <> '' THEN upper(p.passage_id) = ?
                    ELSE p.rowid IN (
                        SELECT rowid FROM passages_fts WHERE passages_fts MATCH ?
                    )
               END AS matched
        FROM passages p JOIN sources s ON s.source_id = p.source_id
        WHERE p.jurisdiction = ? AND p.review_status = 'approved'
          AND p.activated = 1 AND s.activated = 1
          AND p.is_synthetic = 0 AND s.is_synthetic = 0
          AND s.official_url = p.source_url
          AND lower(s.verification_status) NOT IN ('stale', 'rejected')
          AND lower(s.verification_status) NOT LIKE '%superseded%'
          AND length(trim(p.locator)) > 0
          AND length(trim(p.paraphrased_content)) > 0
          AND p.source_url LIKE 'https://_%'
        ORDER BY p.passage_id
        """,
        (passage_id, passage_id, literal, JURISDICTIONS[jurisdiction]),
    ).fetchall()
    exact = [row for row in rows if row["matched"]]
    if passage_id or exact or not rows or encoder is None:
        return rows, exact, []

    passages = tuple(
        f"{row['document_title']}. {row['locator']}. {row['paraphrased_content']}"
        for row in rows
    )
    query, = encoder.encode([phrase])
    scores = [
        (row["passage_id"], sum(a * b for a, b in zip(query, vector, strict=True)))
        for row, vector in zip(rows, encoder.encode_passages(passages), strict=True)
    ]
    suggestions = sorted(
        (item for item in scores if item[1] >= SEMANTIC_MIN_SIMILARITY),
        key=lambda item: (-item[1], item[0]),
    )[:3]
    return rows, exact, suggestions


def bind_claim(
    text: str, passage_id: str, retrieved: list[sqlite3.Row],
    jurisdiction: str, corpus_version: str,
) -> tuple[dict, dict] | None:
    """Build a citation from the eligible snapshot only for a verbatim passage claim."""
    row = next((row for row in retrieved if row["passage_id"] == passage_id), None)
    if (
        row is None or not text or text != row["paraphrased_content"]
        or row["jurisdiction"] != JURISDICTIONS[jurisdiction]
        or row["review_status"] != "approved" or not row["locator"].strip()
    ):
        return None
    return {"text": text, "evidence_ids": [passage_id]}, {
        "passage_id": passage_id,
        "source_id": row["source_id"],
        "jurisdiction": jurisdiction,
        "source_title": row["document_title"],
        "source_url": row["source_url"],
        "locator": row["locator"],
        "text": row["paraphrased_content"],
        "review_status": "approved",
        "corpus_version": corpus_version,
    }


def lookup(
    conn: sqlite3.Connection, jurisdiction: str, phrase: str, *,
    encoder: Encoder | None = None, missing_facts: bool = False, conflicting_facts: bool = False,
) -> dict:
    """Return a bounded H-01 answer object with claims copied from eligible passages."""
    rows, matches, suggestions = retrieve_provisions(
        conn, jurisdiction, phrase, None if missing_facts or conflicting_facts else encoder
    )
    snapshot = json.dumps([tuple(row)[:-1] for row in rows], ensure_ascii=False).encode("utf-8")
    corpus_version = "h03-" + hashlib.sha256(snapshot).hexdigest()
    result = {
        "contract_version": "1.0.0",
        "request_id": str(uuid.uuid4()),
        "status": "abstained",
        "jurisdiction": jurisdiction,
        "language": "en",
        "route": "unknown",
        "assumptions": [],
        "claims": [],
        "evidence": [],
        "limitations": ["No approved, active evidence is available for this lookup."],
        "corpus_version": corpus_version,
        "model_version": "none",
    }
    if conflicting_facts:
        result["status"] = "referral"
        result["limitations"] = ["The supplied facts conflict. Ask a qualified reviewer to reconcile them."]
        return result
    if missing_facts:
        result["status"] = "clarify"
        result["limitations"] = ["Provide the missing intake facts before requesting a provision."]
        return result
    if not matches:
        if suggestions:
            result["status"] = "clarify"
            ids = ", ".join(passage_id for passage_id, _ in suggestions)
            result["limitations"] = [
                f"Possible matches: {ids}. Choose a passage ID to inspect the reviewed text."
            ]
        return result
    matching_locators = {(row["source_id"], row["locator"].strip().casefold()) for row in matches}
    variants: dict[tuple[str, str], set[str]] = {}
    for row in rows:
        locator = (row["source_id"], row["locator"].strip().casefold())
        if locator in matching_locators:
            variants.setdefault(locator, set()).add(row["paraphrased_content"].strip())
    if any(len(texts) > 1 for texts in variants.values()):
        result["status"] = "referral"
        result["limitations"] = ["Reviewed records disagree at the same provision locator. Seek review."]
        return result
    if len(matches) != 1:
        result["status"] = "clarify"
        result["limitations"] = ["Multiple provisions match. Enter the specific passage ID."]
        return result

    row = matches[0]
    bound = bind_claim(
        row["paraphrased_content"], row["passage_id"], matches, jurisdiction, corpus_version
    )
    if bound is None:
        result["limitations"] = ["No claim could be bound to a retrieved approved provision."]
        return result
    claim, evidence = bound
    result["status"] = "answered"
    result["limitations"] = [
        "Reviewed corpus paraphrase. Consult the official source at the cited locator.",
        "This lookup does not assess how a provision applies to a specific formulation.",
    ]
    result["claims"] = [claim]
    result["evidence"] = [evidence]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path, help="Path to the staged SQLite corpus")
    parser.add_argument("--jurisdiction", required=True, choices=JURISDICTIONS)
    parser.add_argument("phrase", help="Passage ID, provision locator, or precise keyword phrase")
    args = parser.parse_args()
    try:
        uri = args.db.resolve(strict=True).as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            result = lookup(conn, args.jurisdiction, args.phrase)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(2, f"Provision lookup failed: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
