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


def test_referral_export_international_strict_jurisdiction_isolation(client: TestClient):
    """International referral exports must NEVER cite India domestic Acts."""
    payload = {
        "formulation_title": "Synthetic Global Herbal Blend",
        "ingredients": ["Curcuma longa", "Piper nigrum"],
        "classical_text_reference": "Charaka Samhita",
        "intended_use": "medicinal",
        "jurisdiction": "International",
        "language": "en",
    }
    response = client.post("/api/v1/referral/export", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["jurisdiction"] == "International"
    joined_provs = " ".join(data["cited_provisions"]).lower()
    assert "drugs and cosmetics" not in joined_provs
    assert "patents act 1970" not in joined_provs
    assert "fssai" not in joined_provs
    assert "wipo" in joined_provs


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
