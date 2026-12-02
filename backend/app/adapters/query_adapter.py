"""
Query engine adapter interface and SQLite FTS5 implementation (Task Su-02).

Provides a stable query adapter interface bridging the FastAPI service layer
to local evidence retrieval and answer synthesis.

Key architectural invariants:
1. Strict jurisdiction isolation: India queries only search India passages;
   International queries only search International passages.
2. Strict activation gate: Only approved/activated corpus rows (p.activated = 1
   and parent s.activated = 1) can be retrieved for answer synthesis.
3. Answerability gate: Verifies that candidate retrieved passages materially support
   every substantive subject constraint and statutory locator in the query,
   using word-boundary morphological stemming rather than arbitrary substrings or
   permissive legal-regime filtering.
4. Synthetic fixture isolation: Synthetic demo passages are NEVER marked as 'supported'
   legal evidence. Responses derived from synthetic fixtures are explicitly labelled mock/demo
   and receive evidence_status='partial'. Normal answer use requiring approved non-synthetic
   evidence (require_approved_evidence=True) abstains if only synthetic fixtures exist, and
   public callers cannot override this gate.
5. Grounded claims: Every emitted claim's evidence_ids strictly map to retrieved
   and cited passages.
6. Safe abstention: Zero approved evidence matches result in clean abstention
   (status="abstained", evidence_status="insufficient", empty claims).
"""

from abc import ABC, abstractmethod
import re
import sqlite3
from typing import List, Optional, Set
from fastapi import Depends

from ..db.database import get_db
from ..models.schemas import (
    AnswerRequest,
    AnswerResult,
    AnswerStatusEnum,
    EvidencePassage,
    EvidenceStatusEnum,
    JurisdictionEnum,
    LanguageEnum,
    Claim,
)

_STOPWORDS = {
    "is", "a", "an", "the", "in", "on", "at", "to", "for", "of", "and", "or",
    "what", "how", "where", "when", "why", "which", "who", "whom", "whose",
    "under", "about", "with", "be", "are", "was", "were", "am",
    "do", "does", "did", "can", "could", "should", "would", "may", "might", "shall", "must",
    "by", "from", "as", "into", "through", "during", "before", "after", "between",
    "it", "its", "this", "that", "these", "those", "have", "has", "had",
    "use", "using", "used", "uses", "if", "so", "than", "then",
    "i", "me", "my", "we", "our", "they", "their", "there",
}

# Only generic statutory/question-framing words that do not alter the material subject matter
# or legal regime. Distinct IP regimes (e.g. trademark, copyright, WIPO) and jurisdiction
# words must NOT be blindly stripped.
_PROCEDURAL_TERMS = {
    "patent", "patents", "patentable", "patenting", "patentability", "patented",
    "law", "laws", "act", "acts", "section", "sections", "sec",
    "rule", "rules", "regulation", "regulations", "provision", "provisions",
    "legal", "statute", "statutory", "query", "question",
    "eligible", "eligibility", "govern", "governed", "governing",
    "applicable", "apply", "requirement", "requirements", "compliance", "comply",
    "defined", "define", "definition", "definitions",
    "classified", "classify", "classification", "classifications",
}

_CANONICAL_STEMS = {
    "formula": "formula",
    "formulas": "formula",
    "formulae": "formula",
    "ayurveda": "ayurved",
    "ayurvedic": "ayurved",
    "disclose": "disclos",
    "disclosed": "disclos",
    "discloses": "disclos",
    "disclosing": "disclos",
    "disclosure": "disclos",
    "disclosures": "disclos",
    "treaty": "treaty",
    "treaties": "treaty",
    "traditional": "tradition",
    "traditionally": "tradition",
    "tradition": "tradition",
    "knowledge": "knowledg",
    "property": "propert",
    "properties": "propert",
    "classical": "classic",
    "classic": "classic",
    "invention": "invent",
    "inventions": "invent",
    "inventive": "invent",
    "exclude": "exclud",
    "excluded": "exclud",
    "excludes": "exclud",
    "excluding": "exclud",
    "exclusion": "exclud",
    "exclusions": "exclud",
    "prohibit": "prohibit",
    "prohibits": "prohibit",
    "prohibited": "prohibit",
    "prohibiting": "prohibit",
    "prohibition": "prohibit",
    "aggregation": "aggregat",
    "aggregate": "aggregat",
    "aggregated": "aggregat",
    "genetic": "genet",
    "genetics": "genet",
    "resource": "resourc",
    "resources": "resourc",
    "applicant": "applic",
    "applicants": "applic",
    "application": "applic",
    "applications": "applic",
    "protective": "protect",
    "protection": "protect",
    "protect": "protect",
    "medicinal": "medicin",
    "medicine": "medicin",
    "medicines": "medicin",
    "proprietary": "proprietary",
    "computer": "computer",
    "component": "component",
    "components": "component",
}

_LOCATOR_PATTERN = re.compile(r"\b\d+\([a-zA-Z0-9]+\)")
_SYNTHETIC_BANNER_PATTERN = re.compile(r"\[synthetic\s+fixture(?:\s*-\s*international)?\]", re.IGNORECASE)


def _stem_word(word: str) -> str:
    """
    Lightweight, deterministic word-level morphological normalizer.
    Avoids aggressive 4-char truncation (so 'computer' never matches 'component',
    and 'proprietary' never matches 'properties') while normalizing common domain plurals
    and legal inflections.
    """
    w = word.lower()
    if w in _CANONICAL_STEMS:
        return _CANONICAL_STEMS[w]
    if len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("ally") and len(w) > 6:
        return w[:-4]
    if w.endswith("ing") and len(w) > 6:
        return w[:-3]
    if w.endswith("ed") and len(w) > 5:
        return w[:-2]
    if w.endswith("es") and len(w) > 5 and not w.endswith(("ses", "xes", "zes")):
        return w[:-2]
    if w.endswith("s") and len(w) >= 5 and not w.endswith(("ss", "us", "is", "as")):
        return w[:-1]
    return w


def _tokenize_query(query: str) -> List[str]:
    """
    Extracts FTS5 search terms, prioritizing substantive terms before procedural terms
    so rare subject keywords are never crowded out by generic legal words.
    """
    tokens = re.findall(r"\b[a-zA-Z0-9]+\b", query.lower())
    meaningful = [t for t in tokens if t not in _STOPWORDS and len(t) > 1]
    substantive = [t for t in meaningful if t not in _PROCEDURAL_TERMS]
    procedural = [t for t in meaningful if t in _PROCEDURAL_TERMS]
    ordered = substantive + procedural

    expanded: List[str] = []
    for t in ordered:
        tok = f"{t}*"
        if tok not in expanded:
            expanded.append(tok)
        if t.endswith("able") and len(t) > 5:
            stem = f"{t[:-4]}*"
            if stem not in expanded:
                expanded.append(stem)
        elif t.endswith("ability") and len(t) > 8:
            stem = f"{t[:-7]}*"
            if stem not in expanded:
                expanded.append(stem)
        elif t.endswith("ation") and len(t) > 6:
            stem = f"{t[:-5]}*"
            if stem not in expanded:
                expanded.append(stem)
        elif t.endswith("ies") and len(t) > 4:
            stem = f"{t[:-3]}y*"
            if stem not in expanded:
                expanded.append(stem)
        elif t == "disclosure":
            if "disclos*" not in expanded:
                expanded.append("disclos*")
    return expanded[:12]


def _extract_locators(query: str) -> List[str]:
    """Extracts explicit statutory locators like 3(p), 3(a), 2(b) from query."""
    return _LOCATOR_PATTERN.findall(query.lower())


def _has_non_latin_letters(text: str) -> bool:
    """Return True when query text includes non-ASCII alphabetic script characters."""
    return any(ch.isalpha() and not ch.isascii() for ch in text)


def _apply_english_fallback_metadata(
    requested_language: LanguageEnum,
    answer_text: str,
    assumptions: List[str],
    limitations: List[str],
) -> tuple[LanguageEnum, LanguageEnum, bool, str, List[str], List[str]]:
    """Return truthful output language metadata and explicit fallback disclosures."""
    output_language = LanguageEnum.EN
    fallback_applied = requested_language != output_language
    if not fallback_applied:
        return (
            output_language,
            requested_language,
            False,
            answer_text,
            list(assumptions),
            list(limitations),
        )

    req_code = requested_language.value
    updated_answer = (
        f"[ENGLISH FALLBACK NOTICE: Requested language '{req_code}' is unavailable for live "
        f"answer synthesis; response content is provided in English ('en').]\n\n"
        f"{answer_text}"
    )
    updated_assumptions = [
        *assumptions,
        f"Caller requested language '{req_code}'; live backend synthesis fell back to English ('en').",
    ]
    updated_limitations = [
        f"Language fallback disclosure: Requested language '{req_code}' is not yet supported for "
        "live legal guidance synthesis; this output is returned in English ('en').",
        *limitations,
    ]
    return (
        output_language,
        requested_language,
        True,
        updated_answer,
        updated_assumptions,
        updated_limitations,
    )


def _extract_substantive_terms(
    query: str,
    jurisdiction: Optional[JurisdictionEnum] = None,
) -> List[str]:
    """
    Extracts non-procedural substantive subject matter constraints from the query.
    Removes matched statutory locators (so e.g. '3(p)' doesn't inject standalone '3'/'p'),
    while retaining short acronyms/numbers ('AI', 'ML', '3D', '99') that constrain the subject.
    Jurisdiction words ('india'/'indian' or 'international') are treated as framing only when
    they match the active request jurisdiction.
    """
    cleaned = _LOCATOR_PATTERN.sub(" ", query.lower())
    words = re.findall(r"\b[a-z0-9]+\b", cleaned)

    framing_terms = set(_PROCEDURAL_TERMS)
    if jurisdiction == JurisdictionEnum.INDIA:
        framing_terms.update({"india", "indian"})
    elif jurisdiction == JurisdictionEnum.INTERNATIONAL:
        framing_terms.add("international")
    elif jurisdiction is None:
        framing_terms.update({"india", "indian", "international"})

    return [
        w for w in words
        if w not in _STOPWORDS and w not in framing_terms and (len(w) >= 2 or w.isdigit())
    ]


def _passage_word_stems(passage: EvidencePassage) -> Set[str]:
    """Extracts normalized word stems from a passage, stripping synthetic banner prefixes."""
    clean_title = re.sub(r"^synthetic\s+", "", passage.document_title, flags=re.IGNORECASE)
    clean_content = _SYNTHETIC_BANNER_PATTERN.sub(" ", passage.paraphrased_content)
    passage_text = f"{clean_title} {passage.locator} {clean_content}".lower()
    words = re.findall(r"\b[a-z0-9]+\b", passage_text)
    return {_stem_word(w) for w in words}


def _passage_supports_query(
    passage: EvidencePassage,
    substantive_terms: List[str],
    locators: List[str],
) -> bool:
    """
    Answerability Gate: checks if a candidate retrieved passage materially supports
    the substantive question.

    Invariants:
    1. If the query specifies explicit statutory locators (e.g. '3(p)'), the passage locator
       must match one of them.
    2. If the query specifies substantive subject terms, EVERY substantive term must match
       a whole-word normalized stem in the passage text. An unsupported material subject
       constraint (e.g. 'drone', 'AI', 'Rule 99', 'computer', 'proprietary', 'trademark')
       forces rejection even if a locator or other subject terms match.
    3. If neither substantive terms nor locators exist, the passage cannot be verified.
    """
    # 1. If explicit locators are present in query, passage MUST match at least one locator
    if locators:
        locator_matches = any(loc in passage.locator.lower() for loc in locators)
        if not locator_matches:
            return False

    # 2. If substantive subject terms are present in query, EVERY term must match
    # a normalized word stem in the passage text.
    if substantive_terms:
        stems = _passage_word_stems(passage)
        for term in substantive_terms:
            if _stem_word(term) not in stems:
                return False
        return True

    # 3. If no substantive terms were present, locator match above is sufficient
    if locators:
        return True

    # 4. Neither substantive terms nor locators present
    return False


class QueryEngineAdapter(ABC):
    """Abstract base class defining the contract for query and retrieval engines."""

    @abstractmethod
    def search_passages(
        self,
        query: str,
        jurisdiction: JurisdictionEnum,
        limit: int = 5,
        require_approved_evidence: bool = True,
    ) -> List[EvidencePassage]:
        """Retrieves activated evidence passages matching the query and jurisdiction."""
        pass

    @abstractmethod
    def generate_answer(
        self,
        request: AnswerRequest,
        require_approved_evidence: bool = True,
    ) -> AnswerResult:
        """Synthesizes an evidence-grounded answer or cleanly abstains if no evidence is found."""
        pass


class SQLiteFTS5QueryAdapter(QueryEngineAdapter):
    """Concrete query engine adapter backed by SQLite FTS5 index and relational database."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def search_passages(
        self,
        query: str,
        jurisdiction: JurisdictionEnum,
        limit: int = 5,
        require_approved_evidence: bool = True,
    ) -> List[EvidencePassage]:
        """
        Executes full-text retrieval on passages_fts joined with passages and sources tables.
        Strictly enforces:
        - p.jurisdiction = jurisdiction.value
        - p.activated = 1 AND s.activated = 1 (preliminary corpus rows are excluded)
        - If require_approved_evidence=True:
          p.is_synthetic = 0 AND s.is_synthetic = 0 AND p.review_status = 'approved'
        """
        terms = _tokenize_query(query)
        if not terms:
            return []

        fts_expression = " OR ".join(terms)
        passages: List[EvidencePassage] = []

        synthetic_filter = (
            "AND p.is_synthetic = 0 AND s.is_synthetic = 0 AND p.review_status = 'approved'"
            if require_approved_evidence
            else ""
        )

        try:
            cur = self.conn.cursor()
            cur.execute(
                f"""
                SELECT p.passage_id, p.source_id, p.jurisdiction, p.authority,
                       p.document_title, p.locator, p.paraphrased_content,
                       p.source_url, p.source_type, p.review_status,
                       p.review_note, p.is_synthetic, p.activated,
                       bm25(passages_fts) as rank
                FROM passages_fts
                JOIN passages p ON p.rowid = passages_fts.rowid
                JOIN sources s ON s.source_id = p.source_id
                WHERE passages_fts MATCH ?
                  AND p.jurisdiction = ?
                  AND p.activated = 1
                  AND s.activated = 1
                  {synthetic_filter}
                ORDER BY rank
                LIMIT ?
                """,
                (fts_expression, jurisdiction.value, limit),
            )
            rows = cur.fetchall()
            for r in rows:
                passages.append(
                    EvidencePassage(
                        passage_id=r["passage_id"],
                        source_id=r["source_id"],
                        jurisdiction=r["jurisdiction"],
                        authority=r["authority"],
                        document_title=r["document_title"],
                        locator=r["locator"],
                        paraphrased_content=r["paraphrased_content"],
                        source_url=r["source_url"],
                        source_type=r["source_type"],
                        review_status=r["review_status"],
                        review_note=r["review_note"],
                        is_synthetic=bool(r["is_synthetic"]),
                    )
                )
        except sqlite3.OperationalError:
            # Fallback to token LIKE if FTS syntax edge case occurs
            passages = self._fallback_like_search(terms, jurisdiction, limit, require_approved_evidence)

        return passages

    def _fallback_like_search(
        self,
        terms: List[str],
        jurisdiction: JurisdictionEnum,
        limit: int = 5,
        require_approved_evidence: bool = True,
    ) -> List[EvidencePassage]:
        """Graceful fallback search when FTS syntax encounters special characters."""
        cur = self.conn.cursor()
        clean_terms = [t.rstrip("*") for t in terms[:4]]
        if not clean_terms:
            return []

        like_clauses = " OR ".join(["p.paraphrased_content LIKE ? OR p.document_title LIKE ? OR p.locator LIKE ?" for _ in clean_terms])
        synthetic_filter = (
            "AND p.is_synthetic = 0 AND s.is_synthetic = 0 AND p.review_status = 'approved'"
            if require_approved_evidence
            else ""
        )

        params = []
        for ct in clean_terms:
            params.extend([f"%{ct}%", f"%{ct}%", f"%{ct}%"])
        params.extend([jurisdiction.value, limit])

        sql = f"""
            SELECT p.passage_id, p.source_id, p.jurisdiction, p.authority,
                   p.document_title, p.locator, p.paraphrased_content,
                   p.source_url, p.source_type, p.review_status,
                   p.review_note, p.is_synthetic, p.activated
            FROM passages p
            JOIN sources s ON s.source_id = p.source_id
            WHERE ({like_clauses})
              AND p.jurisdiction = ?
              AND p.activated = 1
              AND s.activated = 1
              {synthetic_filter}
            LIMIT ?
        """
        cur.execute(sql, tuple(params))
        rows = cur.fetchall()
        return [
            EvidencePassage(
                passage_id=r["passage_id"],
                source_id=r["source_id"],
                jurisdiction=r["jurisdiction"],
                authority=r["authority"],
                document_title=r["document_title"],
                locator=r["locator"],
                paraphrased_content=r["paraphrased_content"],
                source_url=r["source_url"],
                source_type=r["source_type"],
                review_status=r["review_status"],
                review_note=r["review_note"],
                is_synthetic=bool(r["is_synthetic"]),
            )
            for r in rows
        ]

    def generate_answer(
        self,
        request: AnswerRequest,
        require_approved_evidence: bool = True,
    ) -> AnswerResult:
        """
        Retrieves matching approved evidence passages and synthesizes a grounded response.
        Enforces:
        - Answerability Gate: mixed queries with common legal words + unsupported subjects abstain.
        - Strict evidence gate: synthetic fixtures are never marked as 'supported' legal evidence.
        - require_approved_evidence=True abstains if only synthetic fixtures are available.
        """
        provisional_class = (
            request.intake.provisional_route
            if request.intake and hasattr(request.intake, "provisional_route")
            else None
        )

        # 0. Unsupported query script check (e.g. Hindi-only query with no Latin/ASCII search tokens):
        # explain supported query languages clearly instead of implying the corpus lacks evidence.
        if not _tokenize_query(request.query) and _has_non_latin_letters(request.query):
            unsupported_text = (
                "Live backend retrieval did not execute because the current retrieval tokenizer supports "
                "English queries and Latin-script statutory locators (such as 'Section 3(p)' or "
                f"'Rule 2(eb)') only. Non-Latin script queries (such as Hindi-only text) under "
                f"{request.jurisdiction.value} jurisdiction cannot yet be matched safely, so this "
                "abstention reflects a query-language retrieval limitation rather than an absence of "
                "evidence in the corpus. Please retry with English keywords or a Latin-script "
                "statutory locator."
            )
            unsupported_assumptions = [
                "Submitted query contains non-Latin script without searchable English/Latin tokens "
                "or statutory locators; live corpus search did not run.",
            ]
            unsupported_limitations = [
                "Supported query-language limit: Live FTS5 search currently accepts English queries "
                "and ASCII Latin-script statutory locators only.",
                "Hindi-script retrieval expansion is tracked separately; this abstention does not "
                "indicate missing corpus coverage.",
                "Informational guidance only; does not constitute formal legal counsel.",
            ]
            (
                out_lang,
                req_lang,
                fallback_flag,
                final_text,
                final_assumptions,
                final_limitations,
            ) = _apply_english_fallback_metadata(
                request.language,
                unsupported_text,
                unsupported_assumptions,
                unsupported_limitations,
            )
            return AnswerResult(
                status=AnswerStatusEnum.ABSTAINED,
                jurisdiction=request.jurisdiction,
                language=out_lang,
                requested_language=req_lang,
                language_fallback=fallback_flag,
                provisional_class=provisional_class,
                answer_text=final_text,
                assumptions=final_assumptions,
                claims=[],
                cited_provisions=[],
                evidence=[],
                limitations=final_limitations,
                evidence_status=EvidenceStatusEnum.INSUFFICIENT,
                corpus_version="v0.2-fts5-adapter",
                model_version="fts5-retrieval-adapter-v1",
                is_synthetic_fixture=False,
            )

        # 1. Retrieve candidate pool from index (larger than final output limit so
        # rare substantive terms are not crowded out by generic legal terms).
        raw_passages = self.search_passages(
            query=request.query,
            jurisdiction=request.jurisdiction,
            limit=15,
            require_approved_evidence=require_approved_evidence,
        )

        # Defense-in-depth invariant in Python layer
        if require_approved_evidence:
            raw_passages = [
                p for p in raw_passages
                if not p.is_synthetic and p.review_status == "approved"
            ]

        # 2. Case: Zero passages found in DB
        if not raw_passages:
            reason = (
                f"No reviewed, non-synthetic approved evidence is available in the indexed corpus for this "
                f"question under {request.jurisdiction.value} jurisdiction. Synthetic test fixtures are excluded "
                "from production answers per safety policy. The system abstains."
                if require_approved_evidence
                else (
                    f"No approved statutory or regulatory evidence was found in the indexed corpus "
                    f"for the query under {request.jurisdiction.value} jurisdiction. To prevent "
                    "hallucination and ensure legal safety, the system abstains from answering without "
                    "verified source provisions."
                )
            )
            (
                out_lang,
                req_lang,
                fallback_flag,
                final_text,
                final_assumptions,
                final_limitations,
            ) = _apply_english_fallback_metadata(
                request.language,
                reason,
                [
                    "No matching passages with activated=1 status exist for this inquiry.",
                    "Strict safety gate prevents ungrounded legal assertions.",
                ],
                [
                    "Abstained due to absence of verified statutory evidence.",
                    "Informational guidance only; does not constitute formal legal counsel.",
                ],
            )
            return AnswerResult(
                status=AnswerStatusEnum.ABSTAINED,
                jurisdiction=request.jurisdiction,
                language=out_lang,
                requested_language=req_lang,
                language_fallback=fallback_flag,
                provisional_class=provisional_class,
                answer_text=final_text,
                assumptions=final_assumptions,
                claims=[],
                cited_provisions=[],
                evidence=[],
                limitations=final_limitations,
                evidence_status=EvidenceStatusEnum.INSUFFICIENT,
                corpus_version="v0.2-fts5-adapter",
                model_version="fts5-retrieval-adapter-v1",
                is_synthetic_fixture=False,
            )

        # 3. Answerability Gate: Check whether retrieved passages support the substantive query
        substantive_terms = _extract_substantive_terms(request.query, request.jurisdiction)
        locators = _extract_locators(request.query)

        supported_passages = [
            p for p in raw_passages
            if _passage_supports_query(p, substantive_terms, locators)
        ][:5]

        # If multiple locators were specified in the query, every locator must be satisfied
        if locators and supported_passages and not all(
            any(loc in p.locator.lower() for p in supported_passages)
            for loc in locators
        ):
            supported_passages = []

        # Mixed query rejection: query has substantive terms or locators, but candidate passages do not support them
        if not supported_passages:
            unsupported_subjects = (
                ", ".join(f"'{t}'" for t in substantive_terms[:3])
                if substantive_terms
                else "unsupported statutory subject"
            )
            (
                out_lang,
                req_lang,
                fallback_flag,
                final_text,
                final_assumptions,
                final_limitations,
            ) = _apply_english_fallback_metadata(
                request.language,
                (
                    f"The inquiry concerns subject matter ({unsupported_subjects}) for which no supporting "
                    f"statutory provisions or approved evidence exist in the indexed corpus under {request.jurisdiction.value} "
                    f"jurisdiction. While general or procedural patent provisions exist, they do not address this "
                    "specific subject. The system abstains from generating substantive claims to prevent ungrounded legal advice."
                ),
                [
                    f"Query contains substantive subject constraints ({unsupported_subjects}) absent from retrieved provisions.",
                    "Answerability gate prevents lexical overlap on procedural words or section locators from creating false support.",
                ],
                [
                    "Abstained: Retrieved passages do not address the query's material subject.",
                    "Procedural term overlap or locator presence alone does not establish legal answerability.",
                ],
            )
            return AnswerResult(
                status=AnswerStatusEnum.ABSTAINED,
                jurisdiction=request.jurisdiction,
                language=out_lang,
                requested_language=req_lang,
                language_fallback=fallback_flag,
                provisional_class=provisional_class,
                answer_text=final_text,
                assumptions=final_assumptions,
                claims=[],
                cited_provisions=[],
                evidence=[],
                limitations=final_limitations,
                evidence_status=EvidenceStatusEnum.INSUFFICIENT,
                corpus_version="v0.2-fts5-adapter",
                model_version="fts5-retrieval-adapter-v1",
                is_synthetic_fixture=False,
            )

        # 4. Synthesize Answer from Supported Passages
        claims: List[Claim] = []
        cited_provisions: List[str] = []
        synthesis_points: List[str] = []

        for p in supported_passages:
            claim_id = f"CLAIM-{p.passage_id}"
            claims.append(
                Claim(
                    claim_id=claim_id,
                    claim_text=p.paraphrased_content,
                    evidence_ids=[p.passage_id],
                )
            )
            provision_locator = f"{p.document_title}, {p.locator}"
            if provision_locator not in cited_provisions:
                cited_provisions.append(provision_locator)
            synthesis_points.append(f"- Under {p.document_title} ({p.locator}): {p.paraphrased_content}")

        is_synthetic = any(p.is_synthetic for p in supported_passages)

        if is_synthetic:
            # Synthetic fixtures are NEVER marked as SUPPORTED legal evidence
            evidence_status = EvidenceStatusEnum.PARTIAL
            header = (
                "[SYNTHETIC MOCK/DEMO - NOT PRODUCTION EVIDENCE]\n"
                "Notice: The following citations are synthetic testing fixtures and do not constitute approved "
                "statutory provisions. These mock citations illustrate retrieval format only:\n\n"
            )
            limitations = [
                "MOCK DEMO NOTICE: This response is derived from synthetic Phase 1 fixtures for skeleton testing.",
                "Synthetic fixtures are NOT approved legal evidence and cannot be relied upon for regulatory or legal decisions.",
                "Informational guidance only; not formal legal advice, patent certification, or regulatory clearance.",
            ]
        else:
            # Genuinely approved non-synthetic evidence
            if request.jurisdiction == JurisdictionEnum.INTERNATIONAL:
                evidence_status = EvidenceStatusEnum.PARTIAL
                header = (
                    "[INTERNATIONAL JURISDICTION - APPROVED MULTILATERAL EVIDENCE]\n"
                    "At the international level, multilateral treaties establish traditional knowledge "
                    "and genetic resource disclosure principles:\n\n"
                )
            else:
                evidence_status = EvidenceStatusEnum.SUPPORTED
                header = (
                    "[INDIA JURISDICTION - APPROVED STATUTORY EVIDENCE]\n"
                    "Under the Indian statutory framework, the following approved provisions were retrieved:\n\n"
                )
            limitations = [
                "Informational guidance only; not formal legal advice, patent certification, or regulatory clearance.",
                "Statutory interpretation depends on official gazette notifications and court precedents.",
                "Synthesized from reviewed, non-synthetic approved passages via the Su-02 retrieval adapter.",
            ]

        answer_text = header + "\n\n".join(synthesis_points)

        assumptions = [
            f"Query matched {len(supported_passages)} activated statutory evidence passage(s) in local index.",
            "Evidence is constrained strictly to the selected jurisdiction.",
        ]

        (
            out_lang,
            req_lang,
            fallback_flag,
            final_text,
            final_assumptions,
            final_limitations,
        ) = _apply_english_fallback_metadata(
            request.language,
            answer_text,
            assumptions,
            limitations,
        )

        return AnswerResult(
            status=AnswerStatusEnum.ANSWERED,
            jurisdiction=request.jurisdiction,
            language=out_lang,
            requested_language=req_lang,
            language_fallback=fallback_flag,
            provisional_class=provisional_class,
            answer_text=final_text,
            assumptions=final_assumptions,
            claims=claims,
            cited_provisions=cited_provisions,
            evidence=supported_passages,
            limitations=final_limitations,
            evidence_status=evidence_status,
            corpus_version="v0.2-fts5-adapter",
            model_version="fts5-retrieval-adapter-v1",
            is_synthetic_fixture=is_synthetic,
        )


def get_query_adapter(
    conn: sqlite3.Connection = Depends(get_db),
) -> QueryEngineAdapter:
    """FastAPI dependency provider for the active query engine adapter."""
    return SQLiteFTS5QueryAdapter(conn)
