"""Compare H-02 exact and H-03 hybrid lookup on a fixed pilot corpus."""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.db.activate_h02 import activate_h02
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.provision_lookup import lookup, retrieve_provisions
from backend.app.semantic_retrieval import load_encoder


QUESTIONS = (
    ("India", "traditional knowledge", "PASS-002"),
    ("India", "Schedule A", "PASS-003"),
    ("India", "prevent, treat or cure", "PASS-004"),
    ("India", "patent eligibility of an invention based on longstanding community knowledge", "PASS-002"),
    ("India", "which Ayurveda texts guide preparation of this food category", "PASS-003"),
    ("India", "restrictions on saying the food can cure an illness", "PASS-004"),
    ("India", "how to renew a driving licence", None),
    ("international_overview", "traditional knowledge", None),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, help="Also evaluate the local embedding checkpoint")
    args = parser.parse_args()
    encoder = load_encoder(args.model_dir.resolve()) if args.model_dir else None
    schema_path = Path(__file__).resolve().parents[1] / "backend/app/db/schema.sql"
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        seed_real_corpus_if_available(conn)
        activate_h02(conn)
        for jurisdiction, question, expected in QUESTIONS:
            exact = lookup(conn, jurisdiction, question)
            row = {
                "jurisdiction": jurisdiction, "question": question, "expected": expected,
                "exact": [item["passage_id"] for item in exact["evidence"]],
            }
            if encoder:
                _, matches, suggestions = retrieve_provisions(conn, jurisdiction, question, encoder)
                row["hybrid_candidates"] = [item["passage_id"] for item in matches] or [
                    passage_id for passage_id, _ in suggestions
                ]
                row["semantic_scores"] = [[pid, round(score, 3)] for pid, score in suggestions]
                hybrid = lookup(conn, jurisdiction, question, encoder=encoder)
                row["hybrid_status"] = hybrid["status"]
                row["hybrid_claim_count"] = len(hybrid["claims"])
            print(json.dumps(row))


if __name__ == "__main__":
    main()
