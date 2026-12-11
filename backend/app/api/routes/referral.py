"""
Referral packet export endpoints for IP-SAKTI Sahayak (Task Su-01 / Su-03).

Generates structured, user-controlled referral dossiers aligned with provisional
intake classification, strict India/International separation, and activated
approved evidence citations without automated dispatch or secret retention.
"""

from datetime import datetime, timezone
import sqlite3
import uuid
from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse

from ... import config
from ...audit import record_audit_event
from ...db.database import get_db
from ...models.schemas import (
    Intake,
    JurisdictionEnum,
    ProvisionalRouteEnum,
    ReferralPacket,
)
from .classify import classify_formulation

router = APIRouter(prefix="/api/v1/referral", tags=["Referral"])

_ROUTE_LOCATOR_HINTS: dict[ProvisionalRouteEnum, tuple[str, ...]] = {
    ProvisionalRouteEnum.CLASSICAL_GENERIC: ("Section 3(a)", "First Schedule", "Rule 158"),
    ProvisionalRouteEnum.PATENT_PROPRIETARY: ("Section 3(h)", "First Schedule"),
    ProvisionalRouteEnum.NOVEL_NON_CLASSICAL: ("Section 3(h)", "New Drug", "CDSCO"),
    ProvisionalRouteEnum.PHYTOPHARMACEUTICAL: ("Rule 2(eb)", "Schedule Y"),
    ProvisionalRouteEnum.AYURVEDA_AAHARA: ("Regulation 2(b)", "Regulation 8", "Schedule A"),
    ProvisionalRouteEnum.COSMETIC: ("Section 3(aaa)",),
    ProvisionalRouteEnum.UNKNOWN_AMBIGUOUS: (),
}
_INTERNATIONAL_LOCATOR_HINTS: tuple[str, ...] = (
    "article",
    "treaty",
    "wipo",
    "gratk",
    "nagoya",
    "cbd",
)


def _lookup_approved_referral_citations(
    conn: sqlite3.Connection,
    jurisdiction: JurisdictionEnum,
    route: ProvisionalRouteEnum,
) -> tuple[list[str], list[str]]:
    """
    Resolve reviewed, activated, non-synthetic citations scoped strictly to
    the requested jurisdiction and matched route without falling back to
    unrelated passages when no route-specific passage matches.
    """
    rows = conn.execute(
        """
        SELECT p.passage_id, p.document_title, p.locator, p.paraphrased_content
        FROM passages p
        JOIN sources s ON s.source_id = p.source_id
        WHERE p.jurisdiction = ?
          AND p.activated = 1
          AND s.activated = 1
          AND p.is_synthetic = 0
          AND s.is_synthetic = 0
          AND p.review_status = 'approved'
        ORDER BY p.passage_id ASC
        """,
        (jurisdiction.value,),
    ).fetchall()

    if not rows:
        return [], []

    if jurisdiction == JurisdictionEnum.INTERNATIONAL:
        hints = _INTERNATIONAL_LOCATOR_HINTS
    else:
        hints = tuple(h.lower() for h in _ROUTE_LOCATOR_HINTS.get(route, ()))

    if not hints:
        return [], []

    matched = [
        row
        for row in rows
        if any(h in str(row["locator"]).lower() for h in hints)
    ]
    if not matched:
        return [], []

    provisions = [f"{r['document_title']}, {r['locator']} [{r['passage_id']}]" for r in matched]
    evidence_ids = [r["passage_id"] for r in matched]
    return provisions, evidence_ids


def _dedupe_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        clean = item.strip()
        if clean and clean not in seen:
            seen.add(clean)
            ordered.append(clean)
    return ordered


def _normalize_contract_route(route: ProvisionalRouteEnum) -> str:
    if route == ProvisionalRouteEnum.UNKNOWN_AMBIGUOUS:
        return "unknown"
    return route.value


def _build_referral_packet(
    intake: Intake,
    conn: sqlite3.Connection,
) -> tuple[ReferralPacket, str, list[str]]:
    request_id = intake.intake_id or f"REF-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.now(timezone.utc).isoformat()
    jurisdiction = intake.jurisdiction or JurisdictionEnum.INDIA
    is_international = jurisdiction == JurisdictionEnum.INTERNATIONAL
    contract_jurisdiction = "international_overview" if is_international else "India"

    if is_international:
        raw_route = ProvisionalRouteEnum.UNKNOWN_AMBIGUOUS
        contract_route = "unknown"
        classification_provisions: list[str] = []
        unresolved_issues: list[str] = []
    else:
        classification = classify_formulation(intake)
        raw_route = classification.provisional_route
        contract_route = _normalize_contract_route(raw_route)
        classification_provisions = list(classification.governing_provisions)
        unresolved_issues = list(classification.missing_facts)

    matched_provisions, raw_evidence_ids = _lookup_approved_referral_citations(conn, jurisdiction, raw_route)
    evidence_ids = _dedupe_preserve_order(raw_evidence_ids)

    if is_international:
        if not evidence_ids:
            unresolved_issues.append(
                "Provisional international pointer (not verified legal-answer evidence; country-specific rules excluded): "
                "WIPO GRATK Treaty Overview — formal passage activation pending."
            )
        if intake.has_novel_ingredient:
            unresolved_issues.append(
                "Novel ingredients require target-jurisdiction safety, toxicology, and pre-market regulatory assessment in each destination market."
            )
        if intake.claims_disease_cure or intake.claims_disease_treatment:
            unresolved_issues.append(
                "Therapeutic or curative claims require destination-country clinical substantiation and health-claim review in target markets."
            )
        if intake.standardized_fraction:
            unresolved_issues.append(
                "Standardized botanical fractions require destination-country botanical drug or active-ingredient characterization and filing assessment."
            )
        if intake.intended_use not in {"medicinal", "food_dietary", "cosmetic"}:
            unresolved_issues.append(
                "Unspecified intended use requires clarification to determine applicable product regulatory category in target jurisdictions."
            )
        unresolved_issues.append(
            "Multilateral treaty overview covers international genetic-resource and traditional-knowledge disclosure principles only; target-country import/export and patent counsel is required separately."
        )
        assumptions = [
            "Formulation facts reflect user declarations from an anonymous, non-persistent intake session.",
            "Legal scope is strictly isolated to international multilateral overview; country-specific domestic regulatory rules are excluded.",
            "Multilateral WIPO treaty overview does not confer direct domestic compliance or target-country export clearance.",
        ]
        question = (
            f"International multilateral overview referral for: {intake.formulation_title}. "
            f"Jurisdiction: {contract_jurisdiction}. "
            f"Intended use: {intake.intended_use}. "
            f"Route: {contract_route}. "
            f"Ingredients listed: {', '.join(intake.ingredients)}."
        )
    else:
        if not evidence_ids:
            for prov in classification_provisions:
                unresolved_issues.append(
                    f"Provisional routing pointer (not verified legal-answer evidence; formal passage activation pending): {prov}"
                )
            unresolved_issues.append(
                "No activated approved corpus passages matched this provisional route; verify provisions directly against official portals."
            )
        if intake.has_novel_ingredient:
            unresolved_issues.append(
                "Novel or non-classical ingredients require safety, toxicology, and CDSCO/Ayush regulatory validation."
            )
        if intake.claims_disease_cure:
            unresolved_issues.append(
                "Curative disease claims require formal clinical evidence or recognized First Schedule authoritative basis."
            )
        if intake.claims_disease_treatment and not intake.classical_text_reference and intake.intended_use == "medicinal":
            unresolved_issues.append(
                "Therapeutic claims without a classical authoritative text reference require proprietary licensing assessment."
            )
        if intake.standardized_fraction:
            unresolved_issues.append(
                "Standardized phytopharmaceutical fractions (>=4 bioactive markers) fall outside routine ASU licensing and require CDSCO review."
            )
        if not intake.classical_text_reference and intake.intended_use == "medicinal":
            unresolved_issues.append(
                "Lack of classical authoritative text citation requires proprietary or non-classical regulatory verification."
            )
        if not unresolved_issues:
            unresolved_issues.append(
                "Independent verification by a qualified Ayurveda regulatory expert or patent attorney is required prior to formal regulatory or patent filing."
            )
        assumptions = [
            "Formulation facts reflect user declarations from an anonymous, non-persistent intake session.",
            "Legal scope is strictly isolated to India jurisdiction.",
            "Independent verification of botanical species identity, plant parts, and First Schedule compliance is required.",
        ]
        question = (
            f"Referral intake dossier for: {intake.formulation_title}. "
            f"Jurisdiction: {contract_jurisdiction}. "
            f"Intended use: {intake.intended_use}. "
            f"Route: {contract_route}. "
            f"Ingredients listed: {', '.join(intake.ingredients)}."
        )

    for prov in matched_provisions:
        assumptions.append(f"Matched approved corpus provision: {prov}")

    packet = ReferralPacket(
        contract_version="1.0.0",
        request_id=request_id,
        jurisdiction=contract_jurisdiction,
        language=intake.language.value,
        question=question,
        route=contract_route,
        assumptions=assumptions,
        evidence_ids=evidence_ids,
        unresolved_issues=_dedupe_preserve_order(unresolved_issues),
    )
    return packet, timestamp, matched_provisions


def _format_plain_text_dossier(
    packet: ReferralPacket,
    export_timestamp: str,
    matched_provisions: list[str],
) -> str:
    assumptions = packet.assumptions or ["None recorded"]
    provisions = matched_provisions or [
        "None (no approved corpus passage matched; see provisional pointers under Unresolved Issues)"
    ]
    unresolved = packet.unresolved_issues or ["None recorded"]
    if packet.jurisdiction == "international_overview":
        disclaimer = (
            "This informational packet was generated by IP-SAKTI Sahayak for user consultation "
            "with a qualified patent attorney or international intellectual property counsel. It does not constitute legal counsel."
        )
    else:
        disclaimer = (
            "This informational packet was generated by IP-SAKTI Sahayak for user consultation "
            "with a qualified Ayurveda regulatory expert or patent attorney. It does not constitute legal counsel."
        )
    lines = [
        f"IP-SAKTI Sahayak — Referral Dossier ({packet.request_id})",
        f"Contract Version: {packet.contract_version}",
        f"Exported At: {export_timestamp}",
        f"Jurisdiction: {packet.jurisdiction}",
        f"Language: {packet.language}",
        f"Provisional Route: {packet.route}",
        "",
        "Summary:",
        packet.question,
        "",
        "Assumptions:",
        *[f"- {item}" for item in assumptions],
        "",
        "Matched Evidence IDs:",
        *(
            [f"- {eid}" for eid in packet.evidence_ids]
            if packet.evidence_ids
            else ["- None (no verified legal-answer passage IDs cited)"]
        ),
        "",
        "Cited Provisions:",
        *[f"- {item}" for item in provisions],
        "",
        "Unresolved Issues:",
        *[f"- {item}" for item in unresolved],
        "",
        "Disclaimer:",
        disclaimer,
    ]
    return "\n".join(lines) + "\n"


@router.post(
    "/export",
    response_model=ReferralPacket,
    summary="Export Referral Packet",
    description=(
        "Generates a structured, user-downloadable referral packet conforming to contracts/v1/sahayak.schema.json "
        "with jurisdiction-scoped evidence IDs and unresolved issues. "
        "User initiates any contact; no automated dispatch or persistent case saving."
    ),
)
def export_referral_packet(
    intake: Intake,
    conn: sqlite3.Connection = Depends(get_db),
) -> ReferralPacket:
    packet, timestamp, _ = _build_referral_packet(intake, conn)
    record_audit_event(
        conn,
        request_id=packet.request_id,
        timestamp=timestamp,
        route=packet.route,
        jurisdiction=packet.jurisdiction,
        evidence_ids=packet.evidence_ids,
        versions={"referral": config.VERSION, "contract": packet.contract_version},
        status="referral_exported",
    )
    return packet


@router.post(
    "/export/text",
    response_class=PlainTextResponse,
    summary="Export Referral Packet as Plain Text (.txt)",
    description=(
        "Generates the same jurisdiction-scoped referral dossier formatted as downloadable UTF-8 plain text."
    ),
)
def export_referral_packet_text(
    intake: Intake,
    conn: sqlite3.Connection = Depends(get_db),
) -> PlainTextResponse:
    packet, timestamp, matched_provisions = _build_referral_packet(intake, conn)
    record_audit_event(
        conn,
        request_id=packet.request_id,
        timestamp=timestamp,
        route=packet.route,
        jurisdiction=packet.jurisdiction,
        evidence_ids=packet.evidence_ids,
        versions={"referral": config.VERSION, "contract": packet.contract_version},
        status="referral_exported_text",
    )
    return PlainTextResponse(
        content=_format_plain_text_dossier(packet, timestamp, matched_provisions),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="referral-{packet.request_id}.txt"'},
    )
