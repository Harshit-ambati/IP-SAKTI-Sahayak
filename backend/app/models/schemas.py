"""
Domain schemas and API contract models for IP-SAKTI Sahayak.
Frozen week-2 contract models per docs/work-plan/MASTER_PLAN.md:
Intake, ClassificationResult, SourceRecord, EvidencePassage, AnswerResult, ReferralPacket.
"""

from enum import Enum
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


_ALLOWED_INTENDED_USES = {"medicinal", "food_dietary", "cosmetic", "unspecified"}


class StaffRoleEnum(str, Enum):
    ADMIN = "admin"
    REVIEWER = "reviewer"


class CorpusReviewStatusEnum(str, Enum):
    APPROVED = "approved"
    PENDING = "pending"
    STALE = "stale"
    REJECTED = "rejected"


class JurisdictionEnum(str, Enum):
    INDIA = "India"
    INTERNATIONAL = "International"


class LanguageEnum(str, Enum):
    EN = "en"
    HI = "hi"
    KN = "kn"
    TA = "ta"
    TE = "te"


class ProvisionalRouteEnum(str, Enum):
    CLASSICAL_GENERIC = "classical_generic"
    PATENT_PROPRIETARY = "patent_proprietary"
    NOVEL_NON_CLASSICAL = "novel_non_classical"
    PHYTOPHARMACEUTICAL = "phytopharmaceutical"
    AYURVEDA_AAHARA = "ayurveda_aahara"
    COSMETIC = "cosmetic"
    UNKNOWN_AMBIGUOUS = "unknown_ambiguous"


class AnswerStatusEnum(str, Enum):
    CLARIFY = "clarify"
    ANSWERED = "answered"
    ABSTAINED = "abstained"
    REFERRAL = "referral"


class EvidenceStatusEnum(str, Enum):
    SUPPORTED = "supported"
    PARTIAL = "partial"
    INSUFFICIENT = "insufficient"


# --- 1. Intake Schema ---

class Intake(BaseModel):
    """
    Intake form payload submitted by the user or client interface.
    Captures formulation details without saving sensitive identity or unconsented data.
    """
    intake_id: Optional[str] = Field(
        default=None,
        description="Optional client-side session identifier (no personal data)."
    )
    formulation_title: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Name or title of the formulation or query subject."
    )
    ingredients: List[str] = Field(
        ...,
        min_length=1,
        description="List of ingredients, plant parts, or excipients."
    )
    classical_text_reference: Optional[str] = Field(
        default=None,
        description="Name of classical text (e.g. Charaka Samhita, Sushruta Samhita) if applicable."
    )
    processing_method: Optional[str] = Field(
        default=None,
        description="Method of preparation (e.g. Asava, Arishta, Taila, standardized extract)."
    )
    intended_use: str = Field(
        default="medicinal",
        description="Intended use: medicinal, food_dietary, cosmetic, or unspecified."
    )
    claims_disease_treatment: bool = Field(
        default=False,
        description="Whether therapeutic or curative claims are made."
    )
    claims_disease_cure: bool = Field(
        default=False,
        description="Whether prevention, treatment, or cure of human disease is claimed."
    )
    has_novel_ingredient: bool = Field(
        default=False,
        description="Whether modern chemical excipients, synthetic vitamins, or novel plants are added."
    )
    standardized_fraction: bool = Field(
        default=False,
        description="Whether a purified standardized fraction with >=4 bioactive markers is used."
    )
    is_proprietary_branded: bool = Field(
        default=False,
        description="Whether the formulation is an explicitly branded proprietary ASU drug not based on classical texts."
    )
    external_application_only: bool = Field(
        default=False,
        description="Whether formulation is strictly for external topical use for cleansing/beautifying."
    )
    jurisdiction: JurisdictionEnum = Field(
        default=JurisdictionEnum.INDIA,
        description="Selected legal jurisdiction."
    )
    language: LanguageEnum = Field(
        default=LanguageEnum.EN,
        description="Selected language."
    )

    @field_validator("jurisdiction", mode="before")
    @classmethod
    def _normalize_jurisdiction_token(cls, value):
        if isinstance(value, str) and value.strip() == "international_overview":
            return JurisdictionEnum.INTERNATIONAL.value
        return value

    @field_validator("formulation_title")
    @classmethod
    def _validate_non_blank_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2 or len(cleaned) > 200:
            raise ValueError("formulation_title must contain 2 to 200 non-whitespace characters.")
        return cleaned

    @field_validator("ingredients")
    @classmethod
    def _validate_ingredients_list(cls, values: List[str]) -> List[str]:
        if len(values) > 50:
            raise ValueError("ingredients cannot exceed 50 items.")
        cleaned: List[str] = []
        for item in values:
            part = item.strip()
            if not part:
                raise ValueError("ingredients entries must be non-empty.")
            if len(part) > 200:
                raise ValueError("Each ingredient entry must be at most 200 characters.")
            cleaned.append(part)
        return cleaned

    @field_validator("intended_use")
    @classmethod
    def _validate_intended_use(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned not in _ALLOWED_INTENDED_USES:
            allowed = ", ".join(sorted(_ALLOWED_INTENDED_USES))
            raise ValueError(f"intended_use must be one of: {allowed}.")
        return cleaned

    @field_validator("classical_text_reference", "processing_method", "intake_id")
    @classmethod
    def _normalize_optional_text(cls, value: Optional[str], info) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        max_len = 100 if info.field_name == "intake_id" else 300
        if len(cleaned) > max_len:
            raise ValueError(f"{info.field_name} cannot exceed {max_len} characters.")
        return cleaned

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "intake_id": "SYNTH-INTAKE-001",
                "formulation_title": "Synthetic Triphala Churna Sample",
                "ingredients": ["Terminalia chebula", "Terminalia bellirica", "Phyllanthus emblica"],
                "classical_text_reference": "Charaka Samhita, Chikitsasthana",
                "processing_method": "Churna (fine powder)",
                "intended_use": "medicinal",
                "claims_disease_treatment": True,
                "claims_disease_cure": False,
                "has_novel_ingredient": False,
                "standardized_fraction": False,
                "external_application_only": False,
                "jurisdiction": "India",
                "language": "en"
            }
        }
    )


# --- 2. Classification Result ---

class ClassificationResult(BaseModel):
    """
    Provisional classification outcome derived from decision rules.
    Statutorily grounds the 6 provisional routes and explicit unknown fallback.
    """
    provisional_route: ProvisionalRouteEnum = Field(
        ...,
        description="Identified provisional route."
    )
    confidence_label: str = Field(
        default="provisional_rule_based",
        description="Confidence label (explicitly provisional; never legal certification)."
    )
    governing_provisions: List[str] = Field(
        default_factory=list,
        description="Statutory provisions governing this route."
    )
    missing_facts: List[str] = Field(
        default_factory=list,
        description="Missing facts or clarifying questions if route is ambiguous."
    )
    referral_required: bool = Field(
        default=False,
        description="Whether human professional referral is mandatory."
    )
    disclaimer: str = Field(
        default="Provisional classification only; does not constitute legal or regulatory approval.",
        description="Mandatory legal disclaimer."
    )
    is_synthetic_fixture: bool = Field(
        default=True,
        description="Visible synthetic flag for mock/testing phase."
    )


# --- 3. Source & Evidence Schemas ---

class SourceRecord(BaseModel):
    """
    Official source document metadata matching data/corpus/documents.csv.
    """
    source_id: str = Field(..., description="Unique source identifier (e.g. REAL-001 or SYNTH-SRC-001).")
    topic: str = Field(..., description="Topic code (patents, ayurveda_product_classification, etc.).")
    authority: str = Field(..., description="Issuing authority (IP India, Ministry of Ayush, FSSAI, etc.).")
    title: str = Field(..., description="Document or Act title.")
    official_url: str = Field(..., description="Official verification URL.")
    format: str = Field(default="html", description="Document format (html, pdf).")
    role: str = Field(default="primary", description="Corpus role (primary, background).")
    priority: str = Field(default="required", description="Priority level (required, optional).")
    verification_status: str = Field(..., description="Verification status.")
    review_note: Optional[str] = Field(default=None, description="Notes on operative provisions/amendments.")
    is_synthetic: bool = Field(default=False, description="Flag indicating synthetic fixture.")


class EvidencePassage(BaseModel):
    """
    Provision passage excerpt matching data/corpus/passages.csv.
    """
    passage_id: str = Field(..., description="Unique passage identifier (e.g. PASS-001 or SYNTH-PASS-001).")
    source_id: str = Field(..., description="Foreign key to source_id.")
    jurisdiction: str = Field(..., description="Jurisdiction (India, International).")
    authority: str = Field(..., description="Issuing authority.")
    document_title: str = Field(..., description="Title of parent document.")
    locator: str = Field(..., description="Exact provision locator (e.g. Section 3(p), Regulation 2(b)).")
    paraphrased_content: str = Field(..., description="Statutory paraphrase or text.")
    source_url: str = Field(..., description="Official URL.")
    source_type: str = Field(default="statute", description="Type (statute, regulation, treaty).")
    review_status: str = Field(..., description="Review status.")
    review_note: Optional[str] = Field(default=None, description="Review notes.")
    is_synthetic: bool = Field(default=False, description="Flag indicating synthetic fixture.")


# --- 4. Answer Request & Result ---

class Claim(BaseModel):
    """
    Material claim made in an answer, linked to specific evidence IDs.
    """
    claim_id: str = Field(..., description="Claim identifier.")
    claim_text: str = Field(..., description="Statement of fact or legal provision summary.")
    evidence_ids: List[str] = Field(..., description="List of passage_ids supporting this claim.")


class AnswerRequest(BaseModel):
    """
    Request payload to generate an answer.
    """
    query: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="User query or legal question."
    )
    jurisdiction: JurisdictionEnum = Field(
        default=JurisdictionEnum.INDIA,
        description="Jurisdiction filter (India or International)."
    )
    language: LanguageEnum = Field(
        default=LanguageEnum.EN,
        description="Language code (en, hi, etc.)."
    )
    intake: Optional[Intake] = Field(
        default=None,
        description="Optional accompanying formulation intake."
    )

    @field_validator("query")
    @classmethod
    def _validate_non_blank_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3 or len(cleaned) > 1000:
            raise ValueError("query must contain 3 to 1000 non-whitespace characters.")
        return cleaned

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "query": "Is traditional knowledge patentable under Section 3(p) in India?",
                "jurisdiction": "India",
                "language": "en"
            }
        }
    )


class AnswerResult(BaseModel):
    """
    Structured answer constrained to retrieved evidence passages.
    """
    status: AnswerStatusEnum = Field(
        ...,
        description="Outcome status: answered, clarify, abstained, referral."
    )
    jurisdiction: JurisdictionEnum = Field(
        ...,
        description="Active jurisdiction."
    )
    language: LanguageEnum = Field(
        ...,
        description="Active language."
    )
    provisional_class: Optional[ProvisionalRouteEnum] = Field(
        default=None,
        description="Provisional formulation classification if determined."
    )
    answer_text: str = Field(
        ...,
        description="Constrained synthesis answering the query."
    )
    assumptions: List[str] = Field(
        default_factory=list,
        description="Explicit assumptions made in evaluating the query."
    )
    claims: List[Claim] = Field(
        default_factory=list,
        description="Claims with explicit evidence ID citations."
    )
    cited_provisions: List[str] = Field(
        default_factory=list,
        description="List of cited statutory provision locators."
    )
    evidence: List[EvidencePassage] = Field(
        default_factory=list,
        description="Retrieved evidence passages grounding the answer claims."
    )
    limitations: List[str] = Field(
        default_factory=list,
        description="Caveats and non-legal advice limitations."
    )
    evidence_status: EvidenceStatusEnum = Field(
        ...,
        description="Evidence status: supported, partial, insufficient."
    )
    corpus_version: str = Field(
        default="v0.1-synthetic",
        description="Version of corpus used."
    )
    model_version: str = Field(
        default="mock-stub-v1",
        description="Version of model or stub used."
    )
    is_synthetic_fixture: bool = Field(
        default=True,
        description="Visible synthetic flag: true for phase 1 mock responses."
    )


# --- 5. Referral Packet ---

ContractJurisdiction = Literal["India", "international_overview"]
ContractRoute = Literal[
    "classical_generic",
    "patent_proprietary",
    "novel_non_classical",
    "phytopharmaceutical",
    "ayurveda_aahara",
    "cosmetic",
    "unknown",
]


class ReferralPacket(BaseModel):
    """
    User-controlled referral packet strictly aligned with contracts/v1/sahayak.schema.json#/$defs/ReferralPacket.
    """
    model_config = ConfigDict(extra="forbid")

    contract_version: Literal["1.0.0"] = Field(
        default="1.0.0",
        description="Exchange contract version.",
    )
    request_id: str = Field(
        ...,
        min_length=1,
        description="Unique referral request identifier.",
    )
    jurisdiction: ContractJurisdiction = Field(
        default="India",
        description="Contract jurisdiction ('India' or 'international_overview').",
    )
    language: str = Field(
        default="en",
        pattern=r"^[a-z]{2,3}$",
        description="Selected two- or three-letter lowercase language code.",
    )
    question: str = Field(
        ...,
        min_length=1,
        description="Summary of the referral inquiry and formulation facts.",
    )
    route: ContractRoute = Field(
        default="unknown",
        description="Normalized provisional route token from the v1 exchange contract.",
    )
    assumptions: List[str] = Field(
        default_factory=list,
        description="Explicit scope and factual assumptions.",
    )
    evidence_ids: List[str] = Field(
        default_factory=list,
        description="Unique approved passage IDs supporting the referral, or [] when unmatched.",
    )
    unresolved_issues: List[str] = Field(
        ...,
        min_length=1,
        description="Unresolved factual, evidence, or regulatory points requiring counsel.",
    )

    @field_validator("evidence_ids")
    @classmethod
    def _validate_unique_evidence_ids(cls, values: List[str]) -> List[str]:
        cleaned: List[str] = []
        seen: set[str] = set()
        for item in values:
            part = item.strip()
            if not part:
                raise ValueError("evidence_ids entries must be non-empty strings.")
            if part in seen:
                raise ValueError(f"Duplicate passage ID in evidence_ids: {part}")
            seen.add(part)
            cleaned.append(part)
        return cleaned

    @field_validator("unresolved_issues")
    @classmethod
    def _validate_non_empty_unresolved_issues(cls, values: List[str]) -> List[str]:
        cleaned = [item.strip() for item in values if item.strip()]
        if not cleaned:
            raise ValueError("unresolved_issues must contain at least one non-empty item.")
        return cleaned


# --- 6. Health & Auxiliary Responses ---

class HealthStatus(BaseModel):
    """
    Service health status.
    """
    status: str = Field(default="healthy")
    service: str = Field(default="ip-sakti-backend")
    version: str = Field(default="0.1.0-su01")
    database: str = Field(..., description="Database connection status.")
    fts5_supported: bool = Field(default=True, description="SQLite FTS5 support status.")
    timestamp: str = Field(..., description="Server timestamp.")


class SourceListResponse(BaseModel):
    """
    Paginated source list response.
    """
    total: int
    items: List[SourceRecord]


class PassageListResponse(BaseModel):
    """
    Paginated passage list response.
    """
    total: int
    items: List[EvidencePassage]


class AuditEventRecord(BaseModel):
    """
    Minimal audit log entry adhering to strict privacy rules:
    NO user formulation text or secret ingredients are recorded.
    """
    audit_id: str
    request_id: str
    timestamp: str
    route: str
    jurisdiction: str
    evidence_ids: List[str]
    versions: str
    status: str


# --- 7. Staff Authentication & Admin Corpus Governance (Su-03) ---

class StaffLoginRequest(BaseModel):
    """Staff login credentials validated against bcrypt hashes in staff_users."""
    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def _strip_username(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("username must contain at least 3 non-whitespace characters.")
        return cleaned


class StaffUserSummary(BaseModel):
    """Authenticated staff session summary (never exposes password hashes or tokens)."""
    user_id: str
    username: str
    role: StaffRoleEnum
    expires_at: str


class StaffSessionResponse(BaseModel):
    """Bearer session response issued on valid staff login."""
    access_token: str
    token_type: str = "bearer"
    expires_at: str
    user: StaffUserSummary


class AdminPassageReviewCreate(BaseModel):
    """Independent staff review submission pinned to current passage content digest."""
    review_status: CorpusReviewStatusEnum
    review_note: Optional[str] = Field(default=None, max_length=500)
    expected_digest: Optional[str] = Field(default=None, max_length=128)


class AdminPassageReviewUpdate(BaseModel):
    """Staff review/activation transition payload for an individual passage."""
    review_status: CorpusReviewStatusEnum
    activated: bool = Field(default=False)
    review_note: Optional[str] = Field(default=None, max_length=500)
    expected_digest: Optional[str] = Field(default=None, max_length=128)


class AdminSourceActivationUpdate(BaseModel):
    """Staff activation or quarantine transition payload for a source document."""
    verification_status: str = Field(..., min_length=2, max_length=80)
    activated: bool = Field(default=False)
    review_note: Optional[str] = Field(default=None, max_length=500)

    @field_validator("verification_status")
    @classmethod
    def _strip_status(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("verification_status must be non-empty.")
        return cleaned


class AdminCorpusUpdateResponse(BaseModel):
    """Confirmation payload after a staff corpus state transition."""
    record_id: str
    activated: bool
    status: str
    updated_by_role: StaffRoleEnum
    timestamp: str


class AdminAuditListResponse(BaseModel):
    """Paginated list of privacy-preserving audit events for staff oversight."""
    total: int
    items: List[AuditEventRecord]


class PassageReviewRecord(BaseModel):
    """Recorded staff review decision pinned to a passage content digest."""
    review_id: str
    passage_id: str
    reviewer_user_id: str
    reviewer_username: str
    reviewer_role: StaffRoleEnum
    review_status: CorpusReviewStatusEnum
    content_digest: str
    review_note: Optional[str] = None
    reviewed_at: str


class PassageReviewListResponse(BaseModel):
    """List of recorded reviews and current content digest for a passage."""
    passage_id: str
    current_digest: str
    total: int
    items: List[PassageReviewRecord]


# --- 8. Privacy Retention Controls (Su-04) ---

class AdminRetentionPurgeRequest(BaseModel):
    """Admin-controlled retention purge request with optional dry-run preview."""
    audit_retention_days: Optional[int] = Field(default=None, ge=1, le=3650)
    expired_session_retention_days: Optional[int] = Field(default=None, ge=0, le=3650)
    dry_run: bool = Field(default=False)


class AdminRetentionPurgeResponse(BaseModel):
    """Summary of expired operational telemetry and session purge results."""
    dry_run: bool
    executed_at: str
    audit_cutoff: str
    session_cutoff: str
    audit_events_total_before: int
    audit_events_deleted: int
    audit_events_remaining: int
    staff_sessions_total_before: int
    staff_sessions_deleted: int
    staff_sessions_remaining: int
    persistent_case_storage_enabled: bool
    executed_by_role: StaffRoleEnum
