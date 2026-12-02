"""
Tests for referral export endpoints and jurisdiction/privacy isolation (Tasks Su-01 / Su-03).
"""

from pathlib import Path
from fastapi.testclient import TestClient
from app.db.database import get_db_connection


def test_referral_export_success(client: TestClient):
    payload = {
        "formulation_title": "Synthetic Triphala Extract with Excipients",
        "ingredients": ["Terminalia chebula", "Terminalia bellirica", "Modern Excipient X"],
        "intended_use": "medicinal",
        "claims_disease_treatment": True,
        "claims_disease_cure": True,
        "has_novel_ingredient": True,
        "standardized_fraction": False,
        "external_application_only": False,
        "jurisdiction": "India",
        "language": "en",
    }
    response = client.post("/api/v1/referral/export", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["packet_id"].startswith("REF-")
    assert data["provisional_route"] == "novel_non_classical"
    assert "referral intake dossier" in data["query_summary"].lower()
    assert len(data["unresolved_issues"]) >= 2
    assert "disclaimer" in data


def test_referral_export_route_alignment_and_unresolved_points(client: TestClient):
    """Referral export populates concrete provisional routes and flag-driven issues."""
    phyto_payload = {
        "formulation_title": "Synthetic Standardized Ashwagandha Fraction",
        "ingredients": ["Withania somnifera standardized extract"],
        "intended_use": "medicinal",
        "standardized_fraction": True,
        "claims_disease_treatment": True,
        "jurisdiction": "India",
        "language": "en",
    }
    resp = client.post("/api/v1/referral/export", json=phyto_payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["provisional_route"] == "phytopharmaceutical"
    assert any("cdsco" in issue.lower() for issue in data["unresolved_issues"])

    aahara_payload = {
        "formulation_title": "Synthetic Spiced Chyawanprash Food Blend",
        "ingredients": ["Emblica officinalis", "Honey"],
        "intended_use": "food_dietary",
        "jurisdiction": "India",
        "language": "en",
    }
    resp_food = client.post("/api/v1/referral/export", json=aahara_payload)
    assert resp_food.status_code == 200
    assert resp_food.json()["provisional_route"] == "ayurveda_aahara"


def test_referral_export_international_strict_jurisdiction_isolation(client: TestClient, test_db_path: Path):
    """International medicinal/novel referrals exclude domestic routes, advisories, and citations in JSON and text."""
    payload = {
        "formulation_title": "Synthetic Global Herbal Blend",
        "ingredients": ["Curcuma longa", "Piper nigrum"],
        "classical_text_reference": "Charaka Samhita",
        "intended_use": "medicinal",
        "claims_disease_treatment": True,
        "claims_disease_cure": True,
        "has_novel_ingredient": True,
        "standardized_fraction": True,
        "jurisdiction": "International",
        "language": "en",
    }
    response = client.post("/api/v1/referral/export", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["jurisdiction"] == "International"
    assert data["provisional_route"] == "unknown_ambiguous"

    forbidden_india_terms = (
        "cdsco",
        "ayush",
        "asu",
        "first schedule",
        "fssai",
        "drugs and cosmetics",
        "patents act",
        "classical authoritative text",
        "novel_non_classical",
        "phytopharmaceutical",
    )
    json_advisory_blob = " ".join(
        [
            data["query_summary"],
            *data["assumptions"],
            *data["cited_provisions"],
            *data["unresolved_issues"],
        ]
    ).lower()
    for term in forbidden_india_terms:
        assert term not in json_advisory_blob, f"Unexpected India guidance '{term}' in International JSON export"

    joined_provs = " ".join(data["cited_provisions"]).lower()
    assert "wipo" in joined_provs
    assert "provisional" in joined_provs

    text_resp = client.post("/api/v1/referral/export/text", json=payload)
    assert text_resp.status_code == 200
    text_body = text_resp.text.lower()
    assert "provisional route: unknown_ambiguous" in text_body
    for term in forbidden_india_terms:
        assert term not in text_body, f"Unexpected India guidance '{term}' in International text export"

    conn = get_db_connection(test_db_path)
    try:
        for packet_id in (data["packet_id"],):
            row = conn.execute("SELECT evidence_ids FROM audit_events WHERE request_id = ?", (packet_id,)).fetchone()
            assert row is not None
            assert row["evidence_ids"] == "[]"
    finally:
        conn.close()


def test_referral_cosmetic_with_h02_corpus_returns_no_evidence_ids(client: TestClient, test_db_path: Path):
    """Unmatched cosmetic referrals must never fall back to unrelated approved passages (PASS-002/003/004)."""
    conn = get_db_connection(test_db_path)
    h02_sources = [
        ("REAL-001", "patents", "IP India", "Patents Act 1970", "https://www.ipindia.gov.in/patents.pdf"),
        ("REAL-003", "ayurveda_aahara", "FSSAI", "Food Safety and Standards Ayurveda Aahara Regulations 2022", "https://fssai.gov.in/aa.pdf"),
    ]
    h02_passages = [
        ("PASS-002", "REAL-001", "Patents Act 1970", "Section 3(p)", "Traditional knowledge exclusion.", "https://www.ipindia.gov.in/patents.pdf"),
        ("PASS-003", "REAL-003", "Food Safety and Standards Ayurveda Aahara Regulations 2022", "Regulation 2(b) & Regulation 3(4)", "Ayurveda Aahara definition and exclusions.", "https://fssai.gov.in/aa.pdf"),
        ("PASS-004", "REAL-003", "Food Safety and Standards Ayurveda Aahara Regulations 2022", "Regulation 8 & Regulation 13(a)", "No disease cure claims for food.", "https://fssai.gov.in/aa.pdf"),
    ]
    inserted_sources = []
    inserted_passages = []
    try:
        for sid, topic, auth, title, url in h02_sources:
            if not conn.execute("SELECT 1 FROM sources WHERE source_id = ?", (sid,)).fetchone():
                inserted_sources.append(sid)
            conn.execute(
                """
                INSERT OR REPLACE INTO sources (
                    source_id, topic, authority, title, official_url, verification_status, is_synthetic, activated
                ) VALUES (?, ?, ?, ?, ?, 'verified', 0, 1)
                """,
                (sid, topic, auth, title, url),
            )
        for pid, sid, title, locator, para, url in h02_passages:
            if not conn.execute("SELECT 1 FROM passages WHERE passage_id = ?", (pid,)).fetchone():
                inserted_passages.append(pid)
            conn.execute(
                """
                INSERT OR REPLACE INTO passages (
                    passage_id, source_id, jurisdiction, authority, document_title, locator,
                    paraphrased_content, source_url, source_type, review_status, is_synthetic, activated
                ) VALUES (?, ?, 'India', 'Authority', ?, ?, ?, ?, 'statute', 'approved', 0, 1)
                """,
                (pid, sid, title, locator, para, url),
            )
        conn.commit()

        cosmetic_payload = {
            "formulation_title": "Synthetic Kumkumadi Facial Oil",
            "ingredients": ["Crocus sativus", "Sesamum indicum"],
            "intended_use": "cosmetic",
            "external_application_only": True,
            "jurisdiction": "India",
            "language": "en",
        }
        resp = client.post("/api/v1/referral/export", json=cosmetic_payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["provisional_route"] == "cosmetic"
        joined = " ".join(data["cited_provisions"])
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in joined
        assert "provisional routing pointer" in joined.lower()
        assert "not verified legal-answer evidence" in joined.lower()

        text_resp = client.post("/api/v1/referral/export/text", json=cosmetic_payload)
        assert text_resp.status_code == 200
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in text_resp.text

        audit_row = conn.execute(
            "SELECT evidence_ids FROM audit_events WHERE request_id = ?", (data["packet_id"],)
        ).fetchone()
        assert audit_row is not None
        assert audit_row["evidence_ids"] == "[]"

        # International export with H-02 India corpus active also returns zero India evidence IDs
        intl_resp = client.post(
            "/api/v1/referral/export",
            json={
                "formulation_title": "Synthetic Global Herbal Blend",
                "ingredients": ["Curcuma longa"],
                "intended_use": "medicinal",
                "has_novel_ingredient": True,
                "jurisdiction": "International",
                "language": "en",
            },
        )
        assert intl_resp.status_code == 200
        intl_data = intl_resp.json()
        assert intl_data["provisional_route"] == "unknown_ambiguous"
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in " ".join(intl_data["cited_provisions"])

        # Unknown/ambiguous India route also cites zero arbitrary approved passages
        unk_resp = client.post(
            "/api/v1/referral/export",
            json={
                "formulation_title": "Synthetic Unspecified Blend",
                "ingredients": ["Withania somnifera"],
                "intended_use": "unspecified",
                "jurisdiction": "India",
                "language": "en",
            },
        )
        assert unk_resp.status_code == 200
        unk_data = unk_resp.json()
        assert unk_data["provisional_route"] == "unknown_ambiguous"
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in " ".join(unk_data["cited_provisions"])
        unk_audit = conn.execute(
            "SELECT evidence_ids FROM audit_events WHERE request_id = ?", (unk_data["packet_id"],)
        ).fetchone()
        assert unk_audit is not None and unk_audit["evidence_ids"] == "[]"

        # Ayurveda Aahara route cites matching PASS-003 & PASS-004 and excludes unrelated PASS-002
        aa_resp = client.post(
            "/api/v1/referral/export",
            json={
                "formulation_title": "Synthetic Classical Food Blend",
                "ingredients": ["Emblica officinalis", "Honey"],
                "intended_use": "food_dietary",
                "jurisdiction": "India",
                "language": "en",
            },
        )
        assert aa_resp.status_code == 200
        aa_provs = " ".join(aa_resp.json()["cited_provisions"])
        assert "PASS-003" in aa_provs and "PASS-004" in aa_provs
        assert "PASS-002" not in aa_provs

        # Approved International treaty passage cites only International evidence
        if not conn.execute("SELECT 1 FROM sources WHERE source_id = 'REAL-006'").fetchone():
            inserted_sources.append("REAL-006")
        conn.execute(
            """
            INSERT OR REPLACE INTO sources (
                source_id, topic, authority, title, official_url, verification_status, is_synthetic, activated
            ) VALUES ('REAL-006', 'wipo', 'WIPO', 'WIPO GRATK Treaty', 'https://www.wipo.int/gratk.pdf', 'verified', 0, 1)
            """
        )
        if not conn.execute("SELECT 1 FROM passages WHERE passage_id = 'PASS-007'").fetchone():
            inserted_passages.append("PASS-007")
        conn.execute(
            """
            INSERT OR REPLACE INTO passages (
                passage_id, source_id, jurisdiction, authority, document_title, locator,
                paraphrased_content, source_url, source_type, review_status, is_synthetic, activated
            ) VALUES ('PASS-007', 'REAL-006', 'International', 'WIPO', 'WIPO GRATK Treaty',
                      'Article 3', 'Country of origin disclosure for genetic resources.',
                      'https://www.wipo.int/gratk.pdf', 'treaty', 'approved', 0, 1)
            """
        )
        conn.commit()
        intl_wipo_resp = client.post(
            "/api/v1/referral/export",
            json={
                "formulation_title": "Synthetic Global Herbal Blend",
                "ingredients": ["Curcuma longa"],
                "intended_use": "medicinal",
                "has_novel_ingredient": True,
                "jurisdiction": "International",
                "language": "en",
            },
        )
        assert intl_wipo_resp.status_code == 200
        intl_wipo_provs = " ".join(intl_wipo_resp.json()["cited_provisions"])
        assert "PASS-007" in intl_wipo_provs
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in intl_wipo_provs
    finally:
        for pid in inserted_passages:
            conn.execute("DELETE FROM passages WHERE passage_id = ?", (pid,))
        for sid in inserted_sources:
            conn.execute("DELETE FROM sources WHERE source_id = ?", (sid,))
        conn.commit()
        conn.close()


def test_referral_export_uses_approved_real_passages_not_synthetic(client: TestClient, test_db_path: Path):
    """Approved, activated real passages resolve into cited_provisions; synthetic fixtures do not."""
    conn = get_db_connection(test_db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO sources (
                source_id, topic, authority, title, official_url, verification_status, is_synthetic, activated
            ) VALUES ('REAL-REF-SRC', 'ayurveda_product_classification', 'Ministry of Ayush',
                      'Drugs and Cosmetics Act 1940', 'https://ayush.gov.in/dc-act.pdf', 'verified', 0, 1)
            """
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO passages (
                passage_id, source_id, jurisdiction, authority, document_title, locator,
                paraphrased_content, source_url, source_type, review_status, is_synthetic, activated
            ) VALUES ('PASS-REF-3A', 'REAL-REF-SRC', 'India', 'Ministry of Ayush',
                      'Drugs and Cosmetics Act 1940', 'Section 3(a)',
                      'Classical Ayurvedic drugs follow First Schedule authoritative texts.',
                      'https://ayush.gov.in/dc-act.pdf', 'statute', 'approved', 0, 1)
            """
        )
        conn.commit()

        response = client.post(
            "/api/v1/referral/export",
            json={
                "formulation_title": "Synthetic Classical Triphala",
                "ingredients": ["Terminalia chebula"],
                "classical_text_reference": "Charaka Samhita",
                "intended_use": "medicinal",
                "jurisdiction": "India",
                "language": "en",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["provisional_route"] == "classical_generic"
        assert any("PASS-REF-3A" in p and "Section 3(a)" in p for p in data["cited_provisions"])
        assert not any("SYNTH-PASS" in p for p in data["cited_provisions"])

        # Privacy check: formulation title & ingredients must never enter audit_events
        row = conn.execute(
            "SELECT audit_id, request_id, timestamp, route, jurisdiction, evidence_ids, versions, status FROM audit_events WHERE request_id = ?",
            (data["packet_id"],),
        ).fetchone()
        assert row is not None
        assert row["status"] == "referral_exported"
        assert row["route"] == "classical_generic"
        assert "PASS-REF-3A" in row["evidence_ids"]
        row_dump = " ".join(str(row[k]) for k in row.keys())
        assert "Triphala" not in row_dump
        assert "Terminalia" not in row_dump
    finally:
        conn.execute("DELETE FROM passages WHERE passage_id = 'PASS-REF-3A'")
        conn.execute("DELETE FROM sources WHERE source_id = 'REAL-REF-SRC'")
        conn.commit()
        conn.close()


def test_referral_export_plain_text_endpoint(client: TestClient):
    """POST /api/v1/referral/export/text returns downloadable plain text dossier."""
    payload = {
        "formulation_title": "Synthetic Cooling Decoction",
        "ingredients": ["Coriandrum sativum"],
        "intended_use": "medicinal",
        "jurisdiction": "India",
        "language": "en",
    }
    response = client.post("/api/v1/referral/export/text", json=payload)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "attachment; filename=\"referral-REF-" in response.headers["content-disposition"]
    assert "Synthetic Cooling Decoction" in response.text
    assert "Disclaimer:" in response.text
