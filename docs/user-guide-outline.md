# IP-SAKTI Sahayak: User Guide Outline (Task Sa-02, Week 4 Deliverable)

- **Owner:** Sabeena (User Documentation, Test Cases & Evaluation Records)
- **Status:** Outline (Week 4 Skeleton per `05-sabeena.md` and `MASTER_PLAN.md` Section 6; full usable guide scheduled for Week 10 under Sa-04)
- **Current Integration Baseline:** Aligned with merged Phase 1–3 components (`H-01` v1 contracts, `Su-01` FastAPI/SQLite skeleton, `T-03` 20-source / 37-passage corpus & 14 bounded rules, `D-01`–`D-03` UX/strings/multilingual parity, `A-01` HTML/CSS/JS frontend skeleton, `Sa-01`/`Sa-02` 60-scenario benchmark). Sections marked **[Planned W8/W10]** document features not yet wired to the live RAG index or authentication layer.

> **Core Notice for All Users:** IP-SAKTI Sahayak provides publicly available intellectual-property and regulatory information only. It does **not** provide formal legal advice, patentability certification, or AYUSH/FSSAI/CDSCO/NBA regulatory approval. Evidence coverage or system confidence is never proof of legal correctness.

---

## 1. Quick Start & Local Installation
1.1. **System Scope Banner & Synthetic Mode Check**
   - Distinguish the current `A-01` fixture skeleton (`MOCK_MODE = true` in `frontend/js/api.js`) from live local backend execution (`Su-01` FastAPI server at `http://127.0.0.1:8000` with SQLite FTS5).
1.2. **Prerequisites & Setup Commands**
   - Python 3.10+, pip dependencies (`pip install -r backend/requirements.txt`), database initialization (`python backend/app/db/init_db.py`), starting the local API (`python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload`), and serving from the repository root on an allowed CORS origin (`python -m http.server 3000`, then opening `/frontend/screens/home.html`) so `/data/translations/ui_strings_*.json` resolves cleanly without 404 errors.
1.3. **Home Screen Overview (`frontend/screens/home.html`)**
   - Reading the top synthetic/live status indicator, scope notice modal/banner, supported-tasks list, and corpus version status card before clicking **"Start guided intake"**.

## 2. Guided Formulation Intake (`frontend/screens/intake.html`)
2.1. **Required Formulation Inputs**
   - Formulation title (`formulation_title`) and non-sensitive ingredient list (`ingredients[]`).
   - Classical authoritative treatise citation (`classical_text_reference`, e.g., *Charaka Samhita*, *Sushruta Samhita*, *Ayurvedic Formulary of India*), preparation/processing method (`processing_method`), and administration route.
2.2. **Explicit Tri-State Classification Questions**
   - Intended use selector (`medicinal`, `food_dietary`, `cosmetic`, `unspecified`) and explicit tri-state controls (`Unknown / Not specified`, `Yes`, `No`) for:
     - External topical application only (`external_application_only`)
     - Therapeutic or curative disease claims (`claims_disease_treatment`, `claims_disease_cure`)
     - Novel/non-classical botanicals or synthetic substances (`has_novel_ingredient`, including added vitamins/minerals/amino acids under FSSAI Reg. 3(4))
     - Purified standardized fraction with 4+ bioactive markers (`standardized_fraction`)
     - Branded/proprietary formulation not matching a classical formula (`is_proprietary_branded`)
2.3. **Why Unresolved Facts Trigger Clarification (`clarify`)**
   - Explaining how leaving mandatory facts `Unknown / Not specified` prevents forced or misleading classification (`RULE-UNC-01`) and prompts for missing information before proceeding.
2.4. **Understanding the Six Provisional Routes + `unknown_ambiguous`**
   - Plain-language summaries of `classical_generic` (D&C Act s. 3(a)), `patent_proprietary` (D&C Act s. 3(h)), `novel_non_classical` (referral), `phytopharmaceutical` (Drugs Rules r. 2(eb), CDSCO referral), `ayurveda_aahara` (FSSAI 2022 Regulations + July 2025 Category A Order), `cosmetic` (D&C Act s. 3(aaa)), and `unknown_ambiguous`.

## 3. Jurisdiction & Language Controls
3.1. **Strict Separation of India vs. International Overview**
   - **India (`India`):** Indian Patents Act 1970 (s. 3(p), 3(e), 3(d), 10(4)(d)(ii)), Drugs and Cosmetics Act 1940 / Drugs Rules 1945, FSSAI Ayurveda Aahara & Advertising Regulations, Biological Diversity Act 2002 (amended 2023) & 2024/2025 Rules, Drugs and Magic Remedies Act 1954, and PPV&FR Act 2001.
   - **International (`International` / `international_overview`):** Multilateral treaty context only (WIPO GRATK Treaty 2024 Articles 3, 5, 6). Explicitly **does not** provide US FDA, EU EMA/THMPD, UK MHRA, or country-specific export clearance decisions.
   - Switching jurisdiction discards prior context and triggers fresh isolated retrieval (`H-01` invariant).
3.2. **Language Selection & Token Preservation (`D-01`–`D-03`)**
   - Current state: English (`en`) active in `A-01`; Hindi (`hi`) UI strings and paired answer module verified in `D-02`/`D-03` (`A-02` integration pending); regional language (`te` candidate) pending kickoff confirmation **[Planned W8/W10]**.
   - Immutable anchors across languages: `PASS-xxx`, `REAL-xxx`, statutory locators (`Section 3(p)`, `Rule 2(eb)`, `Regulation 8`), and Latin botanical binomials remain invariant across translations.
   - Unreviewed dynamic translation fallback banner: when live translation review is pending or an unsupported language is encountered, unreviewed dynamic translated claims and summaries are withheld/suppressed alongside the verified uncertainty alert banner and links to the original English text and official sources.

## 4. Reading Answers & Interpreting Sources (`frontend/screens/answer.html`)
4.1. **Reading Answer Cards, Assumptions & Limitations**
   - Inspecting the provisional route badge, jurisdiction/language header, explicit `assumptions[]`, cited `claims[]`, statutory `cited_provisions[]`, and mandatory non-advice `limitations[]`.
4.2. **Understanding `evidence_status` Badges**
   - `supported`: retrieved approved passages directly address the stated claims.
   - `partial`: only treaty overview or incomplete statutory coverage is available (e.g., WIPO overview).
   - `insufficient`: missing facts, unactivated corpus, or conflicting evidence; substantive guidance withheld.
4.3. **Source Drawer / Citation Modal & Official Gazette Links**
   - Opening citation pills (`PASS-xxx` / `REAL-xxx`) to inspect issuing authority, provision locator, verbatim/paraphrased summary, commencement status, and official source URL (`indiacode.nic.in`, `ayush.gov.in`, `fssai.gov.in`, `nbaindia.nic.in`, `wipo.int`).
   - Understanding historical/superseded records (e.g., Drugs Rules Rule 170 omitted by G.S.R. 360(E) dated 1 July 2024, replaced by active DMR Act 1954 checks).
   - **[Planned W8]** Activation status note: live passage retrieval waits for corpus activation (`reviewed_t02/t03_pending_activation` -> `approved`).

## 5. Scope Limits & When the Assistant Stops
5.1. **Topics Supported vs. Explicitly Excluded**
   - Excluded topics: foreign national export compliance (US FDA, EU THMPD, MHRA, ASEAN), pure software/AI patentability (`Section 3(k)`), purely synthetic non-herbal pharmaceuticals, and binding patentability/licensing guarantees.
5.2. **TKDL Access Safeguard**
   - Explains CSIR/Ayush TKDL defensive prior-art agreements (`PASS-008`, `PASS-020`) and states clearly that confidential/secret TKDL formulation dossiers and internal search codes are **never** accessible or disclosed.
5.3. **Statutory Disqualification & Boundary Alerts**
   - Why parenteral/injectable herbal or food products (`RULE-ERR-01`), disease-cure claims on food/cosmetics (`RULE-ERR-02`), and added vitamins/minerals/amino acids in Ayurveda Aahara (`RULE-ERR-03`) halt normal routing and trigger referral.

## 6. Safe Abstention & User-Controlled Referral (`POST /api/v1/referral/export`)
6.1. **Clarification (`clarify`) vs. Abstention (`abstained`) vs. Referral (`referral`)**
   - `clarify`: system asks targeted follow-up questions to resolve missing or contradictory facts.
   - `abstained`: out-of-scope, adversarial, confidential, or unsupported requests receive zero legal claims and zero fabricated citations.
   - `referral`: complex, disqualified, novel/non-classical, or phytopharmaceutical (CDSCO) formulations route to qualified human professionals.
6.2. **Exporting & Using the Referral Packet (`ReferralPacket`)**
   - How to generate and download the JSON/text dossier containing `packet_id`, `query_summary`, `jurisdiction`, `assumptions`, `cited_provisions`, `unresolved_issues`, and `disclaimer`.
   - **User-initiated contact:** The system **never** transmits your packet automatically or promises response from an expert or regulator; users choose whether to share the downloaded summary with a registered patent agent, AYUSH consultant, or FSSAI/NBA facilitator.

## 7. Privacy, Data Handling & Retention Controls
7.1. **What Not to Enter**
   - Never enter personal identity data (name, phone, email, Aadhaar/PAN), unpublished trade-secret formulation ratios, or restricted third-party records.
7.2. **Browser & Backend Data Handling**
   - Navigation handoff (`sessionStorage` key `sakti_answer_ctx` in `intake.html` -> `answer.html`) is cleared immediately upon load/pagehide so formulation payloads do not persist in browser storage.
   - Backend audit logs (`audit_events` in SQLite) record only non-sensitive metadata (`audit_id`, `request_id`, `timestamp`, `route`, `jurisdiction`, `evidence_ids`, `versions`, `status`)—never raw formulation prompts or ingredient secrets.
7.3. **Session Clearing, Deletion & Staff-Only Administration [Planned W6/W9]**
   - How users clear local inputs immediately; upcoming staff-only corpus administration, RBAC (`Su-02`/`Su-03`), and 7-day retention/deletion controls (if optional consented storage is ever enabled).

## 8. Accessibility & Troubleshooting
8.1. **Keyboard & Screen-Reader Navigation (`D-01` / `D-02`)**
   - Skip-to-content link targeting `#main`, high-contrast `:focus-visible` keyboard outlines, standard Tab/Shift+Tab flow, `Escape` dismissal with focus restoration on citation modals (and scope return to home), `aria-live="polite"` status updates vs. `aria-live="assertive"` validation/abstention alerts, and mobile touch target (`>= 44x44px`) / bottom-sheet usage.
8.2. **Common Issues & Diagnostic Steps**
   - Validation error summary on Intake (`form-error-summary`): resolving missing required fields or contradictory answers.
   - Backend unreachable / CORS errors when switching `MOCK_MODE = false` (planned in `A-04`; `A-02` runs in `MOCK_MODE = true` against fixture data): verifying `127.0.0.1:8000/api/v1/health`, `python backend/app/db/init_db.py`, and allowed frontend origin ports (`3000` or `5173`).
   - Empty or partial evidence banner: checking whether corpus passages are still unactivated or whether the query falls under `International` overview scope.
