"""
Tests for referral export endpoints, exchange contract alignment, and
jurisdiction/privacy isolation (Tasks Su-01 / Su-03).
"""

import json
from pathlib import Path
import re
from fastapi.testclient import TestClient
from app.db.database import get_db_connection

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "contracts" / "v1" / "sahayak.schema.json"
EXCHANGE_SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
REFERRAL_SCHEMA = EXCHANGE_SCHEMA["$defs"]["ReferralPacket"]

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:  # Optional in minimal Backend CI environment
    Draft202012Validator = None
    FormatChecker = None


def _assert_matches_exchange_contract(data: dict) -> None:
    """Verify ReferralPacket strictly matches contracts/v1/sahayak.schema.json#/$defs/ReferralPacket."""
    required = set(REFERRAL_SCHEMA["required"])
    assert set(data.keys()) == required, f"Contract keys mismatch: {set(data.keys())} != {required}"
    assert data["contract_version"] == "1.0.0"
    assert isinstance(data["request_id"], str) and len(data["request_id"]) >= 1
    assert data["jurisdiction"] in EXCHANGE_SCHEMA["$defs"]["Jurisdiction"]["enum"]
    assert re.fullmatch(r"^[a-z]{2,3}$", data["language"])
    assert isinstance(data["question"], str) and len(data["question"]) >= 1
    assert data["route"] in EXCHANGE_SCHEMA["$defs"]["Route"]["enum"]
    assert isinstance(data["assumptions"], list) and all(isinstance(a, str) for a in data["assumptions"])
    assert isinstance(data["evidence_ids"], list)
    assert all(isinstance(eid, str) and len(eid) >= 1 for eid in data["evidence_ids"])
    assert len(data["evidence_ids"]) == len(set(data["evidence_ids"]))
    assert isinstance(data["unresolved_issues"], list) and len(data["unresolved_issues"]) >= 1
    assert all(isinstance(issue, str) and len(issue) >= 1 for issue in data["unresolved_issues"])

    if Draft202012Validator is not None:
        validator = Draft202012Validator(
            {**EXCHANGE_SCHEMA, "$ref": "#/$defs/ReferralPacket"},
            format_checker=FormatChecker(),
        )
        validator.validate(data)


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
    _assert_matches_exchange_contract(data)
    assert data["request_id"].startswith("REF-")
    assert data["jurisdiction"] == "India"
    assert data["language"] == "en"
    assert data["route"] == "novel_non_classical"
    assert "referral intake dossier" in data["question"].lower()
    assert data["evidence_ids"] == []
    assert len(data["unresolved_issues"]) >= 2

    # Preserves caller request_id when intake_id is provided
    req_payload = {**payload, "intake_id": "REQ-CUSTOM-001"}
    resp_custom = client.post("/api/v1/referral/export", json=req_payload)
    assert resp_custom.status_code == 200
    custom_data = resp_custom.json()
    _assert_matches_exchange_contract(custom_data)
    assert custom_data["request_id"] == "REQ-CUSTOM-001"


def test_referral_export_route_alignment_and_unresolved_points(client: TestClient):
    """Referral export populates contract routes, evidence_ids, and flag-driven issues."""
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
    _assert_matches_exchange_contract(data)
    assert data["route"] == "phytopharmaceutical"
    assert data["evidence_ids"] == []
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
    food_data = resp_food.json()
    _assert_matches_exchange_contract(food_data)
    assert food_data["route"] == "ayurveda_aahara"
    assert food_data["evidence_ids"] == []


def test_referral_export_international_strict_jurisdiction_isolation(client: TestClient, test_db_path: Path):
    """International referrals align to international_overview and exclude Indian law across JSON and text."""
    forbidden_india_terms = (
        "india",
        "ayurveda",
        "ayush",
        "asu",
        "cdsco",
        "fssai",
        "first schedule",
        "drugs and cosmetics",
        "drugs rules",
        "patents act",
        "classical",
        "proprietary",
        "novel_non_classical",
        "phytopharmaceutical",
        "ayurveda_aahara",
    )

    for input_jurisdiction in ("International", "international_overview"):
        payload = {
            "formulation_title": "Synthetic Global Herbal Blend",
            "ingredients": ["Curcuma longa", "Piper nigrum"],
            "classical_text_reference": "Charaka Samhita",
            "intended_use": "medicinal",
            "claims_disease_treatment": True,
            "claims_disease_cure": True,
            "has_novel_ingredient": True,
            "standardized_fraction": True,
            "is_proprietary_branded": True,
            "jurisdiction": input_jurisdiction,
            "language": "en",
        }
        response = client.post("/api/v1/referral/export", json=payload)
        assert response.status_code == 200
        data = response.json()
        _assert_matches_exchange_contract(data)
        assert data["jurisdiction"] == "international_overview"
        assert data["route"] == "unknown"
        assert data["evidence_ids"] == []

        json_blob = " ".join(
            [
                data["question"],
                *data["assumptions"],
                *data["unresolved_issues"],
            ]
        ).lower()
        for term in forbidden_india_terms:
            assert term not in json_blob, f"Unexpected Indian-law term '{term}' in International JSON export"

        unresolved_blob = " ".join(data["unresolved_issues"]).lower()
        assert "wipo" in unresolved_blob
        assert "provisional" in unresolved_blob

        text_resp = client.post("/api/v1/referral/export/text", json=payload)
        assert text_resp.status_code == 200
        text_body = text_resp.text.lower()
        assert "jurisdiction: international_overview" in text_body
        assert "provisional route: unknown" in text_body
        for term in forbidden_india_terms:
            assert term not in text_body, f"Unexpected Indian-law term '{term}' in International text export"

        conn = get_db_connection(test_db_path)
        try:
            row = conn.execute(
                "SELECT jurisdiction, route, evidence_ids FROM audit_events WHERE request_id = ?",
                (data["request_id"],),
            ).fetchone()
            assert row is not None
            assert row["jurisdiction"] == "international_overview"
            assert row["route"] == "unknown"
            assert row["evidence_ids"] == "[]"
        finally:
            conn.close()


def test_referral_cosmetic_with_h02_corpus_returns_no_evidence_ids(client: TestClient, test_db_path: Path):
    """Unmatched cosmetic/unknown referrals return empty evidence_ids even when H-02 passages are approved."""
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
        _assert_matches_exchange_contract(data)
        assert data["route"] == "cosmetic"
        assert data["evidence_ids"] == []
        unresolved_blob = " ".join(data["unresolved_issues"]).lower()
        assert "provisional routing pointer" in unresolved_blob
        assert "not verified legal-answer evidence" in unresolved_blob
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in json.dumps(data)

        text_resp = client.post("/api/v1/referral/export/text", json=cosmetic_payload)
        assert text_resp.status_code == 200
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in text_resp.text

        audit_row = conn.execute(
            "SELECT evidence_ids FROM audit_events WHERE request_id = ?", (data["request_id"],)
        ).fetchone()
        assert audit_row is not None
        assert audit_row["evidence_ids"] == "[]"

        # International export with H-02 India corpus active also returns empty evidence_ids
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
        _assert_matches_exchange_contract(intl_data)
        assert intl_data["jurisdiction"] == "international_overview"
        assert intl_data["route"] == "unknown"
        assert intl_data["evidence_ids"] == []
        for unrelated in ("PASS-002", "PASS-003", "PASS-004"):
            assert unrelated not in json.dumps(intl_data)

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
        _assert_matches_exchange_contract(unk_data)
        assert unk_data["route"] == "unknown"
        assert unk_data["evidence_ids"] == []
        unk_audit = conn.execute(
            "SELECT evidence_ids FROM audit_events WHERE request_id = ?", (unk_data["request_id"],)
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
        aa_data = aa_resp.json()
        _assert_matches_exchange_contract(aa_data)
        assert aa_data["route"] == "ayurveda_aahara"
        assert aa_data["evidence_ids"] == ["PASS-003", "PASS-004"]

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
                "jurisdiction": "international_overview",
                "language": "en",
            },
        )
        assert intl_wipo_resp.status_code == 200
        intl_wipo_data = intl_wipo_resp.json()
        _assert_matches_exchange_contract(intl_wipo_data)
        assert intl_wipo_data["jurisdiction"] == "international_overview"
        assert intl_wipo_data["route"] == "unknown"
        assert intl_wipo_data["evidence_ids"] == ["PASS-007"]
        assert "WIPO GRATK Treaty, Article 3 [PASS-007]" in " ".join(intl_wipo_data["assumptions"])
    finally:
        for pid in inserted_passages:
            conn.execute("DELETE FROM passages WHERE passage_id = ?", (pid,))
        for sid in inserted_sources:
            conn.execute("DELETE FROM sources WHERE source_id = ?", (sid,))
        conn.commit()
        conn.close()


def test_referral_export_uses_approved_real_passages_not_synthetic(client: TestClient, test_db_path: Path):
    """Approved, activated real passages resolve into evidence_ids; synthetic fixtures do not."""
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
        _assert_matches_exchange_contract(data)
        assert data["route"] == "classical_generic"
        assert data["evidence_ids"] == ["PASS-REF-3A"]
        assert not any("SYNTH-PASS" in a for a in data["assumptions"])

        # Privacy check: formulation title & ingredients must never enter audit_events
        row = conn.execute(
            "SELECT audit_id, request_id, timestamp, route, jurisdiction, evidence_ids, versions, status FROM audit_events WHERE request_id = ?",
            (data["request_id"],),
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
    assert "Contract Version: 1.0.0" in response.text
    assert "Disclaimer:" in response.text


def test_referral_export_json_and_text_id_parity_with_cors(client: TestClient):
    """Client forwarding request_id as intake_id keeps JSON and .txt exports synchronized with CORS."""
    payload = {
        "formulation_title": "Synthetic Export Alignment Blend",
        "ingredients": ["Withania somnifera", "Novel Isolate Q"],
        "intended_use": "medicinal",
        "has_novel_ingredient": True,
        "jurisdiction": "International",
        "language": "en",
    }
    json_resp = client.post(
        "/api/v1/referral/export",
        json=payload,
        headers={"Origin": "http://127.0.0.1:3000"},
    )
    assert json_resp.status_code == 200
    assert json_resp.headers.get("access-control-allow-origin") == "http://127.0.0.1:3000"
    json_data = json_resp.json()
    _assert_matches_exchange_contract(json_data)
    assert json_data["jurisdiction"] == "international_overview"

    txt_resp = client.post(
        "/api/v1/referral/export/text",
        json={**payload, "intake_id": json_data["request_id"]},
        headers={"Origin": "http://127.0.0.1:3000"},
    )
    assert txt_resp.status_code == 200
    assert txt_resp.headers.get("access-control-allow-origin") == "http://127.0.0.1:3000"
    assert json_data["request_id"] in txt_resp.text
    for forbidden in ("cdsco", "ayush", "fssai", "charaka", "india"):
        assert forbidden not in txt_resp.text.lower()
