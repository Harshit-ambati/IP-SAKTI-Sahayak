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


def _build_referral_packet(intake: Intake, conn: sqlite3.Connection) -> tuple[ReferralPacket, list[str]]:
    packet_id = f"REF-{uuid.uuid4().hex[:8].upper()}"
    timestamp = datetime.now(timezone.utc).isoformat()
    jurisdiction = intake.jurisdiction or JurisdictionEnum.INDIA
    is_international = jurisdiction == JurisdictionEnum.INTERNATIONAL

    if is_international:
        route = ProvisionalRouteEnum.UNKNOWN_AMBIGUOUS
        classification_provisions: list[str] = []
        unresolved_issues: list[str] = []
    else:
        classification = classify_formulation(intake)
        route = classification.provisional_route
        classification_provisions = list(classification.governing_provisions)
        unresolved_issues = list(classification.missing_facts)

    cited_provisions, evidence_ids = _lookup_approved_referral_citations(conn, jurisdiction, route)

    if not cited_provisions:
        if is_international:
            cited_provisions = [
                "WIPO GRATK Treaty Overview [Provisional international pointer — not verified legal-answer evidence; country-specific export rules excluded]"
            ]
        else:
            cited_provisions = [
                f"{prov} [Provisional routing pointer — not verified legal-answer evidence; formal passage activation pending]"
                for prov in classification_provisions
            ] or [
                "Provisional routing pointer — not verified legal-answer evidence; no matching approved provisions loaded"
            ]

    if is_international:
        if intake.has_novel_ingredient:
            unresolved_issues.append(
                "Novel ingredients require target-jurisdiction safety, toxicology, and pre-market regulatory assessment in each destination country."
            )
        if intake.claims_disease_cure or intake.claims_disease_treatment:
            unresolved_issues.append(
                "Therapeutic or curative claims require jurisdiction-specific clinical substantiation and health-claim review in target markets."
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
            "International scope covers multilateral disclosure overview only; target-country import/export and patent counsel is required separately."
        )
        if not evidence_ids:
            unresolved_issues.append(
                "No activated approved International corpus passages matched in this snapshot; verify multilateral treaty texts directly against official portals."
            )
        assumptions = [
            "Formulation facts reflect user declarations from an anonymous, non-persistent intake session.",
            "Legal scope is strictly isolated to International multilateral overview; India domestic statutory classifications and rules are excluded.",
            "Multilateral WIPO treaty overview does not confer direct domestic compliance or country-specific export clearance.",
        ]
        summary = (
            f"Referral intake dossier for: {intake.formulation_title}. "
            f"Jurisdiction: {jurisdiction.value}. "
            f"Intended use: {intake.intended_use}. "
            f"Provisional route: {route.value} (multilateral international overview only; India domestic statutory routes excluded). "
            f"Ingredients listed: {', '.join(intake.ingredients)}."
        )
    else:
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
        if not evidence_ids:
            unresolved_issues.append(
                "No activated approved corpus passages matched this provisional route; verify provisions directly against official portals."
            )
        assumptions = [
            "Formulation facts reflect user declarations from an anonymous, non-persistent intake session.",
            f"Legal citations are strictly isolated to {jurisdiction.value} scope.",
            "Independent verification of botanical species identity, plant parts, and First Schedule compliance is required.",
        ]
        summary = (
            f"Referral intake dossier for: {intake.formulation_title}. "
            f"Jurisdiction: {jurisdiction.value}. "
            f"Intended use: {intake.intended_use}. "
            f"Provisional route: {route.value}. "
            f"Ingredients listed: {', '.join(intake.ingredients)}."
        )

    packet = ReferralPacket(
        packet_id=packet_id,
        query_summary=summary,
        provisional_route=route,
        jurisdiction=jurisdiction,
        assumptions=assumptions,
        cited_provisions=cited_provisions,
        unresolved_issues=_dedupe_preserve_order(unresolved_issues),
        export_timestamp=timestamp,
        disclaimer=(
            "This informational packet was generated by IP-SAKTI Sahayak for user consultation "
            "with a qualified Ayurveda regulatory expert or patent attorney. It does not constitute legal counsel."
        ),
    )
    return packet, evidence_ids


def _format_plain_text_dossier(packet: ReferralPacket) -> str:
    assumptions = packet.assumptions or ["None recorded"]
    provisions = packet.cited_provisions or ["None recorded"]
    unresolved = packet.unresolved_issues or ["None recorded"]
    lines = [
        f"IP-SAKTI Sahayak — Referral Dossier ({packet.packet_id})",
        f"Exported At: {packet.export_timestamp}",
        f"Jurisdiction: {packet.jurisdiction.value}",
        f"Provisional Route: {packet.provisional_route.value if packet.provisional_route else 'unknown_ambiguous'}",
        "",
        "Summary:",
        packet.query_summary,
        "",
        "Assumptions:",
        *[f"- {item}" for item in assumptions],
        "",
        "Cited Provisions:",
        *[f"- {item}" for item in provisions],
        "",
        "Unresolved Issues:",
        *[f"- {item}" for item in unresolved],
        "",
        "Disclaimer:",
        packet.disclaimer,
    ]
    return "\n".join(lines) + "\n"


@router.post(
    "/export",
    response_model=ReferralPacket,
    summary="Export Referral Packet",
    description=(
        "Generates a structured, user-downloadable referral packet containing intake facts, "
        "provisional classification route, jurisdiction-scoped provisions, and unresolved issues. "
        "User initiates any contact; no automated dispatch or persistent case saving."
    ),
)
def export_referral_packet(
    intake: Intake,
    conn: sqlite3.Connection = Depends(get_db),
) -> ReferralPacket:
    packet, evidence_ids = _build_referral_packet(intake, conn)
    record_audit_event(
        conn,
        request_id=packet.packet_id,
        timestamp=packet.export_timestamp,
        route=packet.provisional_route.value if packet.provisional_route else "unknown_ambiguous",
        jurisdiction=packet.jurisdiction.value,
        evidence_ids=evidence_ids,
        versions={"referral": config.VERSION},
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
    packet, evidence_ids = _build_referral_packet(intake, conn)
    record_audit_event(
        conn,
        request_id=packet.packet_id,
        timestamp=packet.export_timestamp,
        route=packet.provisional_route.value if packet.provisional_route else "unknown_ambiguous",
        jurisdiction=packet.jurisdiction.value,
        evidence_ids=evidence_ids,
        versions={"referral": config.VERSION},
        status="referral_exported_text",
    )
    return PlainTextResponse(
        content=_format_plain_text_dossier(packet),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="referral-{packet.packet_id}.txt"'},
    )
