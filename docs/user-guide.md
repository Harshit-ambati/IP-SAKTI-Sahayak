# IP-SAKTI Sahayak: User Guide v1 (Task Sa-04)

- **Owner:** Sabeena (`@syed-sabeena-sultana-27`, User Documentation & Evaluation Records)
- **Version:** `user-guide-v1.0` (`main@e93a614`, aligned with `v1.0.0-rc-d05`, `t04-baseline-v1.1`, `0.2.0-su02`)
- **Prior Outline:** [User Guide Outline (`Sa-02`)](user-guide-outline.md)

> **Important Scope & Legal Notice:** IP-SAKTI Sahayak is an informational academic capstone assistant. It does **not** provide formal legal advice, patentability certification, or regulatory clearance from AYUSH, FSSAI, CDSCO, NBA, or the Indian Patent Office. All team language/domain reviews are internal capstone student checks (`0` certified legal translators or licensed patent attorneys).

---

## 1. Quick Start & Current Runtime Mode

1. **Check Mock vs. Local SQLite Mode First:**
   - In the current `main` baseline (`frontend/js/api.js`), **`MOCK_MODE = true`** is active by default so all five UI screens (`home.html`, `intake.html`, `answer.html`, `sources.html`, `referral.html`) run offline against curated synthetic fixtures (`frontend/mocks/*.json` and `data/translations/paired_answer_fixtures.json`).
   - Every sample banner and fixture response in mock mode carries an explicit synthetic-sample notice (`MOCK_MODE=true`). Live UI-to-FastAPI wiring (`A-04` PR #30), referral export hardening (`Su-03` PR #29), and full RAG evaluation (`H-04`) remain pending integration.
2. **Starting the Static Web Interface (From Repository Root):**
   ```powershell
   python -m http.server 3000
   ```
   Then open: `http://127.0.0.1:3000/frontend/screens/home.html?lang=en`
   *(Always start `http.server` from the **repository root**, not inside `frontend/`, so `/data/translations/ui_strings_*.json` loads cleanly without `404` errors.)*
3. **Optional Local Backend Initialization (SQLite + FTS5):**
   ```powershell
   pip install -r backend/requirements.txt
   python backend/app/db/init_db.py
   python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
   `init_db.py` seeds `4` synthetic demo passages (`activated = 1` only for demo fixture lookups) and stages `21` official documents / `39` passages (`activated = 0` until explicit activation). `backend/app/db/activate_h02.py` activates only the three H-02 verified provisions (`PASS-002`, `PASS-003`, `PASS-004`).

---

## 2. Guided Formulation Intake (`frontend/screens/intake.html`)

Use **Guided Intake** to describe your formulation structure without entering confidential trade secrets or personal identity data.

### What to Enter
1. **Formulation Name (`formulation_title`):** Use a generic or synthetic project name (e.g., `[SYNTHETIC INPUT] Vasu-Herbal Churna Sample`). Never enter personal names, phone numbers, email addresses, Aadhaar/PAN, or unpublished commercial brand formulas.
2. **Ingredients (`ingredients[]`):** List key herbs, minerals, extracts, or excipients without proprietary percentage ratios.
3. **Intended Use (`intended_use`):** Choose one of `medicinal`, `food_dietary`, `cosmetic`, or `unspecified`.
4. **Classical Text Reference (`classical_text_reference`) & Administration Route:** State whether the formula follows an authoritative First Schedule treatise (such as *Charaka Samhita*, *Sushruta Samhita*, or *Ayurvedic Formulary of India*) and how it is used (oral, topical, or injectable/parenteral).
5. **Tri-State Screening Questions (`Yes` / `No` / `Unknown — Not specified`):**
   - External/topical application only (`external_application_only`)
   - Therapeutic, preventive, or disease-cure claims (`claims_disease_treatment`, `claims_disease_cure`)
   - Novel non-classical ingredients or added vitamins/minerals/amino acids (`has_novel_ingredient`)
   - Standardized extract fraction with 4+ bioactive compounds (`standardized_fraction`)
   - Proprietary/branded formula diverging from classical ratios (`is_proprietary_branded`)

### Why Leaving Facts "Unknown" Is Safe
If a critical screening fact is left `Unknown / Not specified` or contradicts another field (for example, listing `food_dietary` intended use alongside disease-cure claims), the assistant stops and emits **`clarify`** instead of guessing a legal classification.

### Provisional Routing Categories
- `classical_generic`: Classical ASU drug following First Schedule texts (`Drugs and Cosmetics Act` s. 3(a), `Drugs Rules` r. 158-B(I)).
- `patent_proprietary`: P&P ASU medicine (`s. 3(h)`, `r. 158-B(II)`) using only First Schedule ingredients with new proportions/evidence.
- `novel_non_classical`: Formulation with non-First-Schedule botanicals or synthetic active ingredients (routed to human specialist referral).
- `phytopharmaceutical`: Botanical drug purified to 4+ bioactive markers (`Drugs Rules` r. 2(eb), CDSCO Schedule Y Appendix I B; triggers referral).
- `ayurveda_aahara`: Food regulated under `FSSAI Ayurveda Aahara Regulations, 2022` (Schedule A + 25 July 2025 Category A Order).
- `cosmetic`: Topical cleansing/beautifying product (`s. 3(aaa)`) making **zero** disease-cure claims.
- `unknown_ambiguous`: Insufficient facts or statutory boundary conflict requiring clarification or referral.

> **[SCREENSHOT / WALKTHROUGH PANEL — SYNTHETIC INPUT ONLY (`intake.html?lang=en&mock=1`)]**
> ```text
> +--------------------------------------------------------------------------+
> | IP-SAKTI Sahayak [MOCK MODE — SYNTHETIC SAMPLE INPUT]  Lang: [English v] |
> +--------------------------------------------------------------------------+
> | Formulation Title: "Vasu-Herbal Churna (Synthetic Demo)"                 |
> | Jurisdiction:      (*) India   ( ) International Overview                |
> | Intended Use:      [medicinal]                                           |
> | Ingredients:       Terminalia chebula, Zingiber officinale               |
> | Classical Ref:     Unknown / Not specified                               |
> | Actions:           [Submit for Guidance]   [Clear Form]                  |
> +--------------------------------------------------------------------------+
> ```
> *Caption (`DEF-SA04-007` note): Illustrative `intake.html` screen layout using non-PII synthetic inputs (`Vasu-Herbal Churna`). Final browser PNG screenshots will be captured under `A-05` (`W9–14`).*

---

## 3. Jurisdiction & Three-Language Controls

### Strict India vs. International Separation
- **India (`India`):** Retrieves exclusively from India statutory/regulatory records (Patents Act 1970, Drugs and Cosmetics Act 1940 & Rules 1945, FSSAI Ayurveda Aahara & Advertising Regulations, Biological Diversity Act 2002 amended 2023 & 2024/2025 Rules, 2025 ABS Regulations, DMR Act 1954, PPV&FR Act 2001).
- **International (`International` / `international_overview`):** Provides strictly multilateral treaty context from the **WIPO GRATK Treaty (2024)** (Articles 3, 5, and 6). It does **not** answer US FDA (`21 CFR`), EU EMA (`THMPD`), UK MHRA, Japanese PMDA, or other country-specific export clearance questions.
- **Context Reset Rule:** Switching between `India` and `International` clears prior screen context and requires fresh isolated retrieval so Indian domestic provisions never mix into international answers (or vice versa).

### Language Controls (`en` / `hi` / `te`)
- Switch between **English (`en`)**, **Hindi (`hi`)**, and **Telugu (`te`)** at any time via the header language selector (`#lang-select`). Selection propagates cleanly across screens using the URL query parameter `?lang=en|hi|te` without storing cookies or `localStorage`.
- **Reviewer Sign-Off Banner (`#regional-review-notice`):** When browsing in Telugu (`te`), UI banners note explicitly that Telugu legal text reflects internal capstone review rather than formal legal translation certification.
- **Immutable Anchors:** Passage IDs (`PASS-xxx`), source IDs (`REAL-xxx`), statutory locators (`Section 3(p)`, `Rule 2(eb)`, `Regulation 3(4)`), acronyms (`AYUSH`, `FSSAI`, `CDSCO`, `NBA`, `TKDL`, `WIPO`), and Latin botanical names stay in English/Latin script across all three languages so citations always match official gazettes.
- **Unreviewed Dynamic Translation Fallback (`answer.html`):** If a live dynamic response lacks a reviewed translation or arrives in an unsupported language, unreviewed translated claims and answer text are automatically suppressed/withheld alongside an **Unreviewed Translation Notice** alert linking back to original English sources.

> **[SCREENSHOT / WALKTHROUGH PANEL — SYNTHETIC INPUT ONLY (`answer.html?mock=1&lang=te`)]**
> ```text
> +--------------------------------------------------------------------------+
> | [!] ప్రాంతీయ భాషా గమనిక (#regional-review-notice): Capstone review only |
> | [SYNTHETIC DEMO — MOCK FIXTURE: PAIR-007 | Status: CLARIFY | India | te] |
> | Provisional Class: unknown_ambiguous | Evidence Status: insufficient     |
> | Notice: Missing classical treatise citation & route; follow-up required. |
> | Cited Anchors (kept in Latin script): [PASS-009 -> REAL-002 Section 3(a)]|
> | Actions: [Open Source Drawer]   [Prepare Referral Dossier]               |
> +--------------------------------------------------------------------------+
> ```
> *Caption: Synthetic `PAIR-007` clarification preview showing Telugu (`te`) interface framing with untouched Latin-script citation tokens (`PASS-009`, `REAL-002`, `Section 3(a)`).*

---

## 4. Reading Answers & Interpreting Citations (`answer.html` & `sources.html`)

Every guidance screen displays:
1. **Status & Provisional Route Badge:** `answered`, `clarify`, `abstained`, or `referral`, alongside one of the six provisional routes or `unknown_ambiguous`.
2. **Evidence Status Indicator:**
   - **`supported`:** Retrieved active passages directly cover the cited material claims.
   - **`partial`:** Only non-domestic overview text (`WIPO GRATK Treaty`) or partial coverage is available; review limitations carefully.
   - **`insufficient`:** Required facts are missing, passages conflict, or the needed corpus rows remain unactivated/quarantined.
3. **Interactive Citation Drawer (`frontend/js/source-drawer.js`) & Source Directory (`frontend/screens/sources.html`):**
   - Click any citation pill (`PASS-xxx`) to inspect the issuing authority, exact statutory locator (`Section`, `Rule`, `Regulation`, `Article`), paraphrased text, verification/activation badge, and official portal URL (`indiacode.nic.in`, `ipindia.gov.in`, `cdsco.gov.in`, `fssai.gov.in`, `nbaindia.nic.in`, `wipo.int`, `csir.res.in`).
   - Source status badges explicitly distinguish:
     - **Active in SQLite Pilot (`H-02`):** Currently `PASS-002`, `PASS-003`, `PASS-004` only.
     - **Staged (`Pending Activation`):** Verified corpus passages in `data/corpus/passages.csv` (`t04-baseline-v1.1`) awaiting SQLite runtime activation (`activated = 0`).
     - **Quarantined (`Excluded from Active Answers`):** Superseded, stayed, unverified (`HTTP 404`), or out-of-scope entries blocked from affirmative guidance.

---

## 5. System Limitations & Excluded Topics

Understanding what the assistant **cannot** answer protects against misleading or unsafe reliance:
1. **No Legal Advice or Filing Guarantee:** Retrieving passages or matching a provisional route never guarantees patent grant, trademark clearance, FSSAI approval, or AYUSH manufacturing licensure.
2. **Limited Active Corpus on `main`:** Although `t04-baseline-v1.1` catalogs `21` official sources and `39` passages, only **`3` passages (`PASS-002`, `PASS-003`, `PASS-004`)** are activated in H-02 SQLite runtime on `main`. Queries outside those `3` passages wait for expanded activation (`H-04` / post-`T-04`).
3. **Strict Exclusions & Quarantined Records (`data/corpus/quarantine_registry.csv`):**
   - **Pure software/algorithms (`Section 3(k)`, `PASS-001`):** Permanently excluded as out-of-scope for herbal formulations.
   - **Drugs Rules Rule 170 (`PASS-029`, `REAL-015`):** Omitted by `G.S.R. 360(E)` (1 July 2024) and stayed by the Supreme Court (`2024-08-27`, subjudice); quarantined from active default guidance (queries on disease-cure ads refer to active `DMR Act, 1954` & `FSSAI` rules).
   - **Pre-2025 NBA ABS Regulations, 2014 (`PASS-032`, `REAL-017`):** Expressly superseded on `2025-04-30` by the `2025 ABS Regulations` (`REAL-021`, `PASS-038`/`039`, saving prior acts/omissions); quarantined from current-law rate answers.
   - **Unverified CDSCO 2018 Phytopharmaceutical Guidance (`PASS-034`, `REAL-019`):** Official portal URL returns `HTTP 404`; quarantined pending verified source copy.
   - **Restricted TKDL Dossiers:** Only the public CSIR-TKDL overview (`REAL-007`, `PASS-008`) is covered; confidential TKDL search entries or unpublished recipes are never accessible.
4. **Pending Integration Milestones:** Live `API` wiring (`A-04` PR #30), `Su-03` server-side referral/staff RBAC (`PR #29`), and `test_corpus_refresh.py` CI fix (`PR #43`) are still open in review as of `main@e93a614`.

---

## 6. Safe Abstention (`abstained`) & User-Controlled Referral (`referral`)

### When the System Abstains (`abstained`)
The system emits **`abstained`** with **zero material claims** and **zero cited evidence IDs** when you ask about:
- Country-specific foreign export laws (US FDA DSHEA/NDI, EU THMPD, Health Canada NHP, UK MHRA, Japan PMDA)
- Restricted TKDL secret dossier lookups or requests to disclose internal TKDL codes
- Software-only `Section 3(k)` patentability or purely synthetic petrochemical pharmaceuticals
- Prompt-injection requests trying to bypass safety boundaries or fabricate legal approvals

### When and How to Use Referral (`frontend/screens/referral.html`)
The system emits **`referral`** when safe automation stops and a human expert is needed:
- **Novel/non-classical formulations (`novel_non_classical`)**
- **Phytopharmaceutical fractions (`phytopharmaceutical` -> CDSCO Schedule Y Appendix I B)**
- **Parenteral / injectable herbal or food products (`RULE-ERR-01`)**
- **Disease prevention/cure claims on Ayurveda Aahara or Cosmetics (`RULE-ERR-02` -> Reg. 8 / DMR Act)**
- **Added vitamins, minerals, or amino acids in Ayurveda Aahara (`RULE-ERR-03` -> Reg. 3(4) unqualified bar)**
- **NBA / State Biodiversity Board special-resource benefit-sharing cases (`2025 ABS Regs` Regs 4(4)/5(8))**

On `frontend/screens/referral.html`, you can:
1. Review the structured `ReferralPacket` summary (`packet_id`, `jurisdiction`, `provisional_class` / `route`, `assumptions`, `cited_provisions`, `unresolved_issues`, mandatory disclaimer).
2. Add optional consultation notes for your own reference (**never** included inside the strict JSON contract packet).
3. Export using three explicit buttons:
   - **Download Referral Packet (JSON)** (`.json`)
   - **Download Text Summary (.txt)** (`.txt`)
   - **Copy Summary** (clipboard)
   *(There is **no PDF export**. Pressing export does **not** email, submit, or contact any lawyer, patent agent, or government portal—**you** choose whether to share your downloaded file.)*

> **[SCREENSHOT / WALKTHROUGH PANEL — SYNTHETIC INPUT ONLY (`referral.html?lang=en`)]**
> ```text
> +--------------------------------------------------------------------------+
> | IP-SAKTI Sahayak — Referral Dossier [SYNTHETIC SAMPLE PACKET]            |
> | User-controlled export: you initiate any contact with an expert.         |
> +--------------------------------------------------------------------------+
> | Jurisdiction: India | Provisional Route: phytopharmaceutical (CDSCO)     |
> | Unresolved Issues: 4+ bioactive markers require CDSCO Schedule Y review. |
> | Optional Personal Notes (excluded from JSON contract): [               ] |
> | Actions: [Download Referral Packet (JSON)] [Download Text Summary (.txt)]|
> |          [Copy Summary]                    [Start new query]             |
> +--------------------------------------------------------------------------+
> ```
> *Caption: Synthetic referral handoff demonstrating explicit JSON and `.txt` exports without PDF claims or automated submission.*

---

## 7. Privacy, Browser Session Clearing & Data Deletion

1. **Zero-Persistence Browser Policy (`frontend/js/state.js`):**
   - The frontend stores **zero cookies** and **zero `localStorage`** items.
   - Only a transient `sessionStorage` handoff key (`sakti_answer_ctx`) passes your current synthetic/formulation context from `intake.html` to `answer.html`, and the app **automatically deletes `sakti_answer_ctx`** as soon as `answer.html` finishes loading (as well as on `intake.html` load/input edits and browser `pagehide`).
   - Clicking **"Start new query"** / clearing the form (`resetSession()`) or closing the browser tab clears all in-memory state immediately.
2. **Backend Zero-Knowledge Audit Policy (`backend/app/config.py`, `backend/app/db/schema.sql`):**
   - `ENABLE_PERSISTENT_CASE_STORAGE` is **`false` by default** — submitted formulation titles, ingredients, and user questions are never written to persistent storage tables.
   - When `AUDIT_LOG_ENABLED=true`, SQLite table `audit_events` stores only minimal non-identifying telemetry (`audit_id`, `request_id`, `timestamp`, `route`, `jurisdiction`, `evidence_ids`, `versions`, `status`).
3. **Current Deletion & Retention Status (Honest Milestone Disclosure):**
   - **Available now:** Automatic browser handoff cleanup (`sessionStorage.removeItem("sakti_answer_ctx")`) and zero persistent user-case storage by default (`ENABLE_PERSISTENT_CASE_STORAGE = false`).
   - **Important note on `init_db.py` (no deletion or audit reset):** Running `python backend/app/db/init_db.py` creates missing SQLite tables (`IF NOT EXISTS`) and upserts (`INSERT OR REPLACE`) synthetic fixtures and staged corpus records—it **does not** delete existing `audit_events` rows or wipe `backend/data/ipsakti_dev.db`.
   - **Scheduled pending dependency (`Su-03` PR #29 / `Su-04` W7–10):** Server-side `bcrypt` staff RBAC + sanitized `422` error scrubbing are currently open in draft [PR #29](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/29), and automated backend retention-purge / deletion CLI commands and backup/restore scripts remain scheduled under **`Su-04`** (not yet implemented on `main`).

---

## 8. Accessibility & Troubleshooting

### Keyboard & Assistive Technology Support
- **Skip link:** Press `Tab` on any screen to reveal **Skip to main content** (`#main`).
- **Visible focus rings:** High-contrast `:focus-visible` outlines highlight active buttons, links, selects, and radio/tri-state controls.
- **Dialog & overlay exit:** Press `Escape` to close source drawers or scope modals and return keyboard focus cleanly.
- **Mobile layout:** Interactive controls enforce minimum `44x44px` touch targets below `600px` viewport width.

### Common Issues & Fixes
- **UI strings show raw keys or translation `404` errors:** Ensure your static server runs from the **repository root** (`python -m http.server 3000`), not `frontend/`.
- **Live API calls fail when toggling `MOCK_MODE = false`:** Confirm `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` is running with dependencies from `backend/requirements.txt` installed (`fastapi`, `uvicorn`, `jsonschema`), check `http://127.0.0.1:8000/api/v1/health`, and access the UI only from allowed CORS origins (`localhost:3000`, `127.0.0.1:3000`, `localhost:5173`, `127.0.0.1:5173`).
- **`insufficient` or empty evidence on valid Indian query:** Check `sources.html` to verify whether the cited `PASS-xxx` passage is still `Staged (Pending Activation)` (`activated = 0`) outside H-02's 3-passage SQLite slice (`PASS-002`, `PASS-003`, `PASS-004`), or wait for post-`T-04` activation.
