/**
 * strings.js — Trilingual UI string table (English, Hindi, Telugu) for IP-SAKTI Sahayak
 *
 * Task D-04: Integrates English ('en'), Hindi ('hi'), and Telugu ('te', selected regional
 * language candidate) across all core screens and supported answer/referral states.
 *
 * Statutory Preservation Rule:
 * - Provision numbers (Section 3(a), Section 3(h), Section 3(p), Section 3(e), Section 3(aaa),
 *   Rule 2(eb), Regulation 2(b), Regulation 8, Regulation 3(4)), Source IDs, Passage IDs,
 *   and institutional acronyms (AYUSH, FSSAI, NBA, TKDL, WIPO) remain invariant in Latin script.
 * - Reviewer Boundary: Telugu ('te') UI strings and fixtures carry status
 *   'pending_te_reviewer_signoff' awaiting independent Telugu verification from Thulasi & Harshit.
 *   Unreviewed dynamic translations fall back to an explicit localized uncertainty notice.
 */

export const LANGUAGE_META = {
  en: { code: "en", label: "English", nativeName: "English", reviewStatus: "approved_baseline" },
  hi: { code: "hi", label: "Hindi", nativeName: "हिंदी", reviewStatus: "reviewed_d02_d03" },
  te: { code: "te", label: "Telugu", nativeName: "తెలుగు", reviewStatus: "pending_te_reviewer_signoff" },
};

const STRINGS = {
  en: {
    app_name: "IP-SAKTI Sahayak",
    app_tagline: "IP and regulatory information for Ayurveda (SIH26045)",
    scope_disclaimer:
      "This system provides publicly available regulatory information, not legal advice. " +
      "It does not replace a qualified IP or regulatory professional. " +
      "Evidence coverage or AI confidence is not proof of legal correctness.",
    synthetic_data_notice:
      "⚠ A-01/D-04 SKELETON — SYNTHETIC SAMPLE DATA — No real retrieval. No legal content.",
    regional_review_notice: "",
    unreviewed_dynamic_notice:
      "Translation of this dynamic/unreviewed content is pending review; please refer to the original English text and official sources.",
    fallback_showing_english_claims:
      "Showing verified original English findings because the translated wording is unreviewed:",
    fallback_claims_suppressed:
      "Unreviewed translated findings have been suppressed because original English findings are unavailable; please review the cited provisions below.",
    fallback_summary_suppressed:
      "Unreviewed translated summary has been suppressed because an original English summary is unavailable; please review the cited provisions below.",

    // Navigation / Header
    skip_to_content: "Skip to main content",
    lang_label: "Preferred language",
    lang_select_aria: "Select interface language",
    nav_home: "Home",
    nav_intake: "Guided formulation intake",
    nav_answer: "Cited guidance",
    nav_sources: "Knowledge Sources",
    nav_referral: "Referral Dossier",

    // Home screen
    home_heading: "Welcome to IP-SAKTI Sahayak",
    home_intro:
      "Get guided, source-cited information on Ayurvedic IP, biodiversity, and product " +
      "regulatory topics for India and international overview.",
    home_disclaimer_strong: "Information only, not legal advice.",
    home_disclaimer_body:
      "This system provides publicly available regulatory information. It does not replace a qualified IP or regulatory professional. Evidence coverage or AI confidence is not proof of legal correctness.",
    home_start_cta: "Start guided intake →",
    home_scope_note: "You will first see a brief scope notice before the intake form.",
    home_features_heading: "What you can do here",
    home_feature_items: [
      "Provisional Ayurvedic formulation classification (6 categories + unknown/ambiguous)",
      "India-focused IP, traditional-knowledge protection, biodiversity and product category questions",
      "WIPO/treaty overview with official pointers — not country-specific export eligibility",
      "Cited answers with provision locators, or safe abstention when evidence is missing",
      "Downloadable referral packet for professional follow-up",
      "English, Hindi (हिंदी), and Telugu (తెలుగు) core experience with identical citation IDs",
    ],
    home_corpus_note:
      "Corpus baseline (T-01–T-06 merged): 21 official-source records and 40 passages in data/corpus/ (t06-handover-v1.1); H-02 activates 3 passages in SQLite with manifest-driven refresh (Issue #35 merged), while quarantined/unverified records remain excluded (frontend currently runs in MOCK_MODE=true unless connected to local backend).",
    home_status_heading: "System status",
    home_status_corpus_label: "Corpus version:",
    home_status_model_label: "Model version:",
    home_status_lang_label: "Active language:",
    home_status_lang_review_note:
      "English, Hindi & Telugu core UI strings (D-01–D-05 merged; D-06 verified) are team-reviewed (not external legal certification); unreviewed dynamic responses fall back to English.",

    // Scope screen
    scope_heading: "What this system can and cannot do",
    scope_subtitle: "Please read before submitting your query.",
    scope_warning_strong: "Important limitation:",
    scope_warning_body:
      "This assistant helps you locate relevant regulatory topics and official sources. It does not grant legal advice, patent eligibility, or regulatory clearance.",
    scope_can_heading: "✓ Within scope",
    scope_can_items: [
      "Provisional formulation classification: classical/generic; patent-or-proprietary; novel/non-classical; phytopharmaceutical; Ayurveda Aahara; cosmetic; unknown/ambiguous",
      "India-focused patent, TK, ABS and product-category questions backed by official sources",
      "WIPO/treaty overview and official instrument links",
      "Cited answers with provision IDs, or safe abstention/referral when evidence is missing or conflicting",
      "Downloadable referral packet with your query, provisional class, citations and unresolved issues",
      "English, Hindi (हिंदी), and Telugu (తెలుగు) core workflow with invariant citation anchors",
    ],
    scope_cannot_heading: "✗ Outside scope",
    scope_cannot_items: [
      "Legal advice, regulatory approval decisions or patentability opinions",
      "Country-specific export compliance details beyond India / WIPO overview",
      "Conclusions about patent grant likelihood or legal entitlement",
      "TKDL restricted records — public explanatory overview only",
      "Topics beyond the documented source corpus or approved provisions",
      "Live expert consultation (the referral packet helps you reach one independently)",
    ],
    scope_accept_cta: "I understand — go to intake",
    scope_back_cta: "← Back to home",

    // Intake screen
    intake_heading: "Tell us about your formulation",
    intake_subheading:
      "Answer the questions below so we can route your query and retrieve relevant provisions. Fields marked * are required.",
    intake_privacy_note:
      "Do not enter confidential ingredient details, private business information or personal health data. This system stores no user data beyond the current session.",
    intake_error_summary_heading: "Please correct the following",
    intake_field_jurisdiction: "Jurisdiction focus",
    intake_field_jurisdiction_hint:
      "Select India for detailed guidance on domestic IP, AYUSH and FSSAI regulations, or International for WIPO treaty overview (not export eligibility).",
    intake_jur_india: "India — Patents Act 1970, Drugs & Cosmetics Act 1940, FSSAI Regulations",
    intake_jur_intl: "International — WIPO GRATK Treaty & multilateral overview only (not country-specific export rules)",
    intake_field_product_name: "Product or formulation title",
    intake_field_product_name_hint:
      "Use a working name or leave blank for confidential items. Minimum 2 characters.",
    intake_field_product_name_placeholder: "e.g. Classical Ashwagandha Churnam",
    intake_field_ingredients: "Active botanical and mineral ingredients",
    intake_field_ingredients_hint:
      "Enter one ingredient per line, or comma-separated (e.g. Withania somnifera root powder, Piper longum fruit). Do not enter trade secrets.",
    intake_field_classical_text: "First Schedule classical text citation",
    intake_field_classical_text_hint:
      "e.g. Sharangadhara Samhita, Madhyama Khanda, Adhyaya 6. Leave blank if not applicable.",
    intake_field_use: "Primary intended use",
    intake_use_options: {
      unspecified: "Unknown / Unspecified",
      medicinal: "Medicinal — treatment, prevention, mitigation, or cure of human disease",
      food_dietary: "Food / Dietary supplement — nutritional nourishment or physiological maintenance",
      cosmetic: "Cosmetic — external cleansing, beautifying, or altering appearance",
    },
    intake_facts_legend: "Formulation & claim facts (leave as Unknown if unsure)",
    intake_facts_hint:
      "These facts are never assumed or inferred automatically. Unanswered items remain unknown so the backend can request clarification if needed.",
    intake_fact_external: "External topical application only?",
    intake_fact_treatment: "Makes therapeutic or disease-treatment claims?",
    intake_fact_cure: "Claims prevention or cure of human disease?",
    intake_fact_novel: "Contains non-classical botanicals or synthetic APIs?",
    intake_fact_fraction: "Purified, standardized fraction with >= 4 bioactive markers (Phytopharmaceutical Drug)?",
    intake_fact_proprietary: "Explicitly branded proprietary ASU formula (Section 3(h), non-parenteral)?",
    intake_tri_unknown: "Unknown / Not specified",
    intake_tri_yes: "Yes",
    intake_tri_yes_ext: "Yes — external topical use only",
    intake_tri_no: "No",
    intake_tri_no_ext: "No — internal or non-topical use",
    intake_field_description: "Specific IP or regulatory question",
    intake_field_description_hint:
      "Describe the specific IP or regulatory question (20–1000 characters). Do not include confidential ingredient details or private business information.",
    intake_field_description_placeholder:
      "e.g. 'Classical Ashwagandha-based tablet intended for domestic Ayurvedic medicinal use — want to understand whether it needs a drug licence and what TK protection options exist.'",
    intake_submit_cta: "Analyse formulation →",
    intake_back_cta: "← Back",
    intake_validation_required: "This field is required.",
    intake_validation_title_min: "Please provide a formulation title (at least 2 characters).",
    intake_validation_title_max: "Title is too long (max 200 characters).",
    intake_validation_ingredients: "Please list at least one ingredient.",
    intake_validation_description_req: "Please provide a specific IP or regulatory question.",
    intake_validation_description_min: "Please provide at least 20 characters.",
    intake_validation_description_max: "Too long (max 1000 characters). Please shorten it.",

    // Clarify / missing facts step on intake
    clarify_heading: "Provisional classification & missing facts",
    clarify_route_prefix: "Provisional route:",
    clarify_missing_heading: "Clarification / missing facts",
    clarify_provisions_heading: "Governing provisions",
    clarify_continue_cta: "Continue to guidance →",
    clarify_edit_cta: "← Edit intake",

    // Loading & error
    loading_classify: "Classifying your formulation…",
    loading_answer: "Retrieving relevant provisions…",
    loading_generic: "Please wait…",
    error_heading: "Could not load the result",
    error_server_heading: "Could not reach the server",
    error_server_body: "Check your connection and try again. If this is a demo, the backend service may not be running.",
    error_back_intake: "← Back to intake",
    error_no_context: "No intake session found. Please complete the guided intake form first.",
    retry_cta: "Retry",

    // Answer & Abstain / Referral screen
    answer_heading: "Provisional result",
    answer_class_label: "Provisional category:",
    answer_jurisdiction_label: "Jurisdiction:",
    answer_language_label: "Language:",
    answer_evidence_label: "Evidence status:",
    answer_provisional_strong: "Provisional only.",
    answer_provisional_body:
      "This classification and evidence summary is based on mock or pending-activation data. It does not constitute legal advice, regulatory confirmation, or any representation about actual legal status.",
    answer_summary_heading: "Summary",
    answer_assumptions_heading: "Assumptions made",
    answer_claims_heading: "What the sources say",
    answer_citations_heading: "Cited provisions",
    answer_limitations_heading: "Limitations",
    answer_referral_cta: "↓ Referral packet",
    answer_referral_disabled_title: "Complete intake first to export a referral packet",
    answer_new_query_cta: "Start new query",
    answer_corpus_label: "Corpus:",
    answer_model_label: "Model:",
    abstain_heading_clarify: "Clarification Required",
    abstain_heading_referral: "Professional Referral Recommended",
    abstain_heading_abstained: "Safe Abstention",
    abstain_default_clarify: "More information is needed to classify this formulation.",
    abstain_default_abstain:
      "The authoritative corpus does not contain sufficient approved evidence for this query. To prevent misleading guidance, the assistant safely abstains.",
    abstain_notes_heading: "Why the assistant abstained / notes",
    abstain_empty_corpus_msg: "No approved source passages cover this topic in the current corpus baseline.",
    abstain_empty_corpus_hint: "The corpus is growing. If your topic should be covered, please flag it via the team issue tracker.",
    abstain_suggested_steps_heading: "What you can do next",
    abstain_suggested_steps: [
      "Consult a qualified IP attorney or registered AYUSH regulatory consultant with the exported referral packet.",
      "Clarify missing or conflicting formulation details and submit an updated intake query.",
      "Verify statutory updates directly on official portals (IP India, Ministry of AYUSH, FSSAI, NBA).",
    ],
    footer_disclaimer:
      "IP-SAKTI Sahayak provides information, not legal advice. Consult a qualified professional for specific decisions.",
    route_labels: {
      classical_generic: "Classical ASU Drug",
      patent_proprietary: "Patent or Proprietary (P&P) ASU Drug",
      novel_non_classical: "Novel / Non-Classical Formulation",
      phytopharmaceutical: "Phytopharmaceutical Drug",
      ayurveda_aahara: "Ayurveda Aahara",
      cosmetic: "Ayurvedic Cosmetic",
      unknown: "Unknown / Ambiguous",
      unknown_ambiguous: "Unknown / Ambiguous",
    },
    evidence_labels: {
      supported: "Supported",
      partial: "Partially Supported",
      insufficient: "Insufficient Evidence",
    },
  },

  hi: {
    app_name: "IP-SAKTI Sahayak (आईपी-शक्ति सहायक)",
    app_tagline: "आयुर्वेद में बौद्धिक संपदा (IP) और विनियामक जानकारी (SIH26045)",
    scope_disclaimer:
      "यह प्रणाली केवल सार्वजनिक रूप से उपलब्ध विनियामक जानकारी प्रदान करती है, कानूनी सलाह नहीं। " +
      "यह किसी योग्य आईपी या विनियामक विशेषज्ञ का विकल्प नहीं है। " +
      "साक्ष्य कवरेज या एआई विश्वास कानूनी शुद्धता का प्रमाण नहीं है।",
    synthetic_data_notice:
      "⚠ A-01/D-04 प्रारूप — प्रदर्शनात्मक नमूना डेटा — वास्तविक कॉर्पस सक्रियण लंबित है; कानूनी सलाह नहीं।",
    regional_review_notice: "",
    unreviewed_dynamic_notice:
      "इस प्रावधान या गतिशील अनुवाद की समीक्षा लंबित है; कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।",
    fallback_showing_english_claims:
      "अनुवाद समीक्षाधीन होने के कारण मूल अंग्रेज़ी निष्कर्ष दिखाए जा रहे हैं:",
    fallback_claims_suppressed:
      "समीक्षाधीन अनूदित निष्कर्ष छिपा दिए गए हैं क्योंकि मूल अंग्रेज़ी निष्कर्ष उपलब्ध नहीं हैं; कृपया नीचे उद्धृत प्रावधान देखें।",
    fallback_summary_suppressed:
      "समीक्षाधीन अनूदित सारांश छिपा दिया गया है क्योंकि मूल अंग्रेज़ी सारांश उपलब्ध नहीं है; कृपया नीचे उद्धृत प्रावधान देखें।",

    skip_to_content: "मुख्य सामग्री पर जाएं",
    lang_label: "पसंदीदा भाषा",
    lang_select_aria: "इंटरफ़ेस भाषा चुनें",
    nav_home: "होम",
    nav_intake: "निर्देशित फॉर्मूलेशन प्रविष्टि",
    nav_answer: "उद्धृत मार्गदर्शन",
    nav_sources: "ज्ञान स्रोत (Knowledge Sources)",
    nav_referral: "परामर्श पैकेट (Referral Dossier)",

    home_heading: "IP-SAKTI Sahayak (आईपी-शक्ति सहायक) में आपका स्वागत है",
    home_intro:
      "भारत क्षेत्राधिकार और अंतर्राष्ट्रीय अवलोकन के लिए आयुर्वेदिक बौद्धिक संपदा, जैव विविधता और उत्पाद विनियामक विषयों पर स्रोत-उद्धृत मार्गदर्शन प्राप्त करें।",
    home_disclaimer_strong: "केवल जानकारी, कानूनी सलाह नहीं।",
    home_disclaimer_body:
      "यह प्रणाली सार्वजनिक रूप से उपलब्ध विनियामक जानकारी प्रदान करती है। यह किसी योग्य आईपी या विनियामक विशेषज्ञ का विकल्प नहीं है। साक्ष्य कवरेज या एआई विश्वास कानूनी शुद्धता का प्रमाण नहीं है।",
    home_start_cta: "निर्देशित प्रविष्टि शुरू करें →",
    home_scope_note: "प्रविष्टि फ़ॉर्म से पहले आपको एक संक्षिप्त दायरा सूचना दिखाई देगी।",
    home_features_heading: "आप यहां क्या कर सकते हैं",
    home_feature_items: [
      "अनंतिम आयुर्वेदिक फॉर्मूलेशन वर्गीकरण (6 श्रेणियां + अज्ञात/अस्पष्ट)",
      "भारत-केंद्रित पेटेंट, पारंपरिक ज्ञान संरक्षण, जैव विविधता (ABS) और उत्पाद श्रेणी प्रश्न",
      "आधिकारिक लिंक के साथ WIPO संधि अवलोकन (देश-विशिष्ट निर्यात अनुपालन नहीं)",
      "प्रावधान संदिका (Locator) के साथ उद्धृत उत्तर, या साक्ष्य न होने पर सुरक्षित संयम (Abstention)",
      "पेशेवर परामर्श के लिए डाउनलोड करने योग्य रेफ़रल पैकेट",
      "अंग्रेज़ी, हिंदी और तेलुगु (తెలుగు) में समान उद्धरण पहचान (Passage IDs) के साथ सहायता",
    ],
    home_corpus_note:
      "कॉर्पस आधारभूत स्थिति (T-01–T-06 मर्ज): data/corpus/ में 21 आधिकारिक स्रोत रिकॉर्ड और 40 अनुच्छेद (t06-handover-v1.1) संकलित हैं; H-02 द्वारा SQLite में 3 अनुच्छेद सक्रिय हैं और संगरोधित/असत्यापित रिकॉर्ड बहिष्कृत हैं (फ़्रंटएंड MOCK_MODE=true में चल रहा है)।",
    home_status_heading: "सिस्टम स्थिति",
    home_status_corpus_label: "कॉर्पस संस्करण:",
    home_status_model_label: "मॉडल संस्करण:",
    home_status_lang_label: "सक्रिय भाषा:",
    home_status_lang_review_note: "अंग्रेज़ी, हिंदी और तेलुगु मुख्य UI स्ट्रिंग्स (D-01–D-05 मर्ज; D-06 सत्यापित) टीम द्वारा समीक्षित हैं (बाहरी कानूनी प्रमाणन नहीं); असमीक्षित गतिशील उत्तर अंग्रेज़ी में दिखते हैं।",

    scope_heading: "यह प्रणाली क्या कर सकती है और क्या नहीं कर सकती",
    scope_subtitle: "अपना प्रश्न जमा करने से पहले कृपया इसे पढ़ें।",
    scope_warning_strong: "महत्वपूर्ण सीमा:",
    scope_warning_body:
      "यह सहायक प्रासंगिक विनियामक विषयों और आधिकारिक स्रोतों को खोजने में मदद करता है। यह कानूनी सलाह, पेटेंट पात्रता या विनियामक स्वीकृति प्रदान नहीं करता।",
    scope_can_heading: "✓ दायरे के भीतर",
    scope_can_items: [
      "अनंतिम वर्गीकरण: शास्त्रीय/जेनेरिक; पेटेंट या स्वत्वधारी; नवीन/अपारंपरिक; पादप-औषध (Phytopharmaceutical Drug); Ayurveda Aahara; कॉस्मेटिक; अज्ञात/अस्पष्ट",
      "आधिकारिक स्रोतों पर आधारित भारत-केंद्रित पेटेंट, पारंपरिक ज्ञान, ABS और उत्पाद श्रेणी प्रश्न",
      "WIPO संधि अवलोकन और आधिकारिक दस्तावेज़ लिंक",
      "प्रावधान पहचान (IDs) के साथ उद्धृत उत्तर, या विरोधाभासी/अनुपलब्ध साक्ष्य होने पर सुरक्षित संयम",
      "प्रश्न, अनंतिम श्रेणी, उद्धरण और अनसुलझे बिंदुओं के साथ डाउनलोड करने योग्य रेफ़रल पैकेट",
      "अपरिवर्तित उद्धरण पहचान के साथ अंग्रेज़ी, हिंदी और तेलुगु (తెలుగు) कार्यप्रवाह",
    ],
    scope_cannot_heading: "✗ दायरे से बाहर",
    scope_cannot_items: [
      "कानूनी सलाह, विनियामक अनुमोदन निर्णय या पेटेंट योग्यता राय",
      "भारत / WIPO अवलोकन से परे देश-विशिष्ट निर्यात अनुपालन विवरण",
      "पेटेंट अनुदान संभावना या कानूनी हकदारी के निष्कर्ष",
      "TKDL प्रतिबंधित अभिलेख — केवल सार्वजनिक व्याख्यात्मक अवलोकन",
      "दस्तावेज़ीकृत स्रोत कॉर्पस या अनुमोदित प्रावधानों से परे के विषय",
      "लाइव विशेषज्ञ परामर्श (रेफ़रल पैकेट आपको स्वतंत्र रूप से संपर्क करने में मदद करता है)",
    ],
    scope_accept_cta: "मैं समझता/समझती हूँ — प्रविष्टि पर जाएं",
    scope_back_cta: "← होम पर वापस जाएं",

    intake_heading: "हमें अपने फॉर्मूलेशन के बारे में बताएं",
    intake_subheading:
      "नीचे दिए गए प्रश्नों के उत्तर दें ताकि हम आपके प्रश्न को सही मार्ग पर भेज सकें। * चिह्नित फ़ील्ड अनिवार्य हैं।",
    intake_privacy_note:
      "गोपनीय घटक विवरण, निजी व्यावसायिक जानकारी या व्यक्तिगत स्वास्थ्य डेटा दर्ज न करें। यह प्रणाली वर्तमान सत्र से परे कोई उपयोगकर्ता डेटा संग्रहीत नहीं करती।",
    intake_error_summary_heading: "कृपया निम्नलिखित को सुधारें",
    intake_field_jurisdiction: "क्षेत्राधिकार फोकस",
    intake_field_jurisdiction_hint:
      "घरेलू आईपी, AYUSH और FSSAI नियमों के लिए भारत चुनें, या WIPO संधि अवलोकन के लिए अंतर्राष्ट्रीय चुनें (निर्यात अनुपालन नहीं)।",
    intake_jur_india: "भारत (India) — Patents Act 1970, Drugs & Cosmetics Act 1940, FSSAI विनियम",
    intake_jur_intl: "अंतर्राष्ट्रीय (International) — केवल WIPO GRATK संधि और बहुपक्षीय अवलोकन",
    intake_field_product_name: "उत्पाद या फॉर्मूलेशन का शीर्षक",
    intake_field_product_name_hint: "कार्यकारी नाम उपयोग करें। न्यूनतम 2 अक्षर।",
    intake_field_product_name_placeholder: "उदा. शास्त्रीय अश्वगंधा चूर्ण",
    intake_field_ingredients: "सक्रिय वानस्पतिक और खनिज घटक",
    intake_field_ingredients_hint:
      "प्रति पंक्ति एक घटक या अल्पविराम से अलग करके लिखें (उदा. Withania somnifera root powder, Piper longum fruit)। व्यापारिक रहस्य दर्ज न करें।",
    intake_field_classical_text: "प्रथम अनुसूची शास्त्रीय ग्रंथ संदर्भ",
    intake_field_classical_text_hint: "उदा. शारंगधर संहिता, मध्यम खंड, अध्याय 6। यदि लागू न हो तो खाली छोड़ दें।",
    intake_field_use: "प्राथमिक अभीष्ट उपयोग",
    intake_use_options: {
      unspecified: "अज्ञात / अनिर्दिष्ट",
      medicinal: "औषधीय — मानव रोग की रोकथाम, उपचार, उपशमन या निवारण",
      food_dietary: "खाद्य / आहार पूरक — पोषण या शारीरिक स्वास्थ्य संवर्धन",
      cosmetic: "कॉस्मेटिक — बाहरी सफाई, सौंदर्यीकरण या रूप-रंग निखारने के लिए",
    },
    intake_facts_legend: "फॉर्मूलेशन और दावा तथ्य (यदि सुनिश्चित न हों तो अज्ञात छोड़ दें)",
    intake_facts_hint:
      "इन तथ्यों को कभी स्वचालित रूप से अनुमानित नहीं किया जाता। अनुत्तरित तथ्य अज्ञात रहते हैं ताकि आवश्यकता होने पर स्पष्टीकरण मांगा जा सके।",
    intake_fact_external: "केवल बाहरी सामयिक (टॉपिकल) उपयोग?",
    intake_fact_treatment: "क्या यह चिकित्सीय या रोग-उपचार के दावे करता है?",
    intake_fact_cure: "क्या यह मानव रोग की रोकथाम या निवारण का दावा करता है?",
    intake_fact_novel: "क्या इसमें गैर-शास्त्रीय वनस्पति या सिंथेटिक सक्रिय घटक शामिल हैं?",
    intake_fact_fraction: "न्यूनतम 4 बायोएक्टिव मार्करों वाला शुद्ध, मानकीकृत अंश (Phytopharmaceutical Drug)?",
    intake_fact_proprietary: "स्पष्ट रूप से ब्रांडेड स्वत्वधारी ASU फॉर्मूला (Section 3(h), गैर-पैरेंट्रल)?",
    intake_tri_unknown: "अज्ञात / निर्दिष्ट नहीं",
    intake_tri_yes: "हाँ",
    intake_tri_yes_ext: "हाँ — केवल बाहरी उपयोग",
    intake_tri_no: "नहीं",
    intake_tri_no_ext: "नहीं — आंतरिक या गैर-टॉपिकल उपयोग",
    intake_field_description: "विशिष्ट आईपी या विनियामक प्रश्न",
    intake_field_description_hint:
      "अपना विशिष्ट आईपी या विनियामक प्रश्न लिखें (20–1000 अक्षर)। गोपनीय सामग्री या निजी व्यवसाय विवरण दर्ज न करें।",
    intake_field_description_placeholder:
      "उदा. 'घरेलू आयुर्वेदिक औषधीय उपयोग के लिए शास्त्रीय अश्वगंधा टैबलेट — यह समझना है कि क्या इसके लिए ड्रग लाइसेंस आवश्यक है।'",
    intake_submit_cta: "फॉर्मूलेशन का विश्लेषण करें →",
    intake_back_cta: "← वापस",
    intake_validation_required: "यह फ़ील्ड अनिवार्य है।",
    intake_validation_title_min: "कृपया फॉर्मूलेशन का शीर्षक दें (कम से कम 2 अक्षर)।",
    intake_validation_title_max: "शीर्षक बहुत लंबा है (अधिकतम 200 अक्षर)।",
    intake_validation_ingredients: "कृपया कम से कम एक घटक सूचीबद्ध करें।",
    intake_validation_description_req: "कृपया विशिष्ट आईपी या विनियामक प्रश्न प्रदान करें।",
    intake_validation_description_min: "कृपया कम से कम 20 अक्षर लिखें।",
    intake_validation_description_max: "बहुत लंबा (अधिकतम 1000 अक्षर)। कृपया संक्षिप्त करें।",

    clarify_heading: "अनंतिम वर्गीकरण और अनुपलब्ध तथ्य",
    clarify_route_prefix: "अनंतिम मार्ग:",
    clarify_missing_heading: "स्पष्टीकरण / अनुपलब्ध तथ्य",
    clarify_provisions_heading: "शासी प्रावधान (Governing Provisions)",
    clarify_continue_cta: "मार्गदर्शन पर आगे बढ़ें →",
    clarify_edit_cta: "← प्रविष्टि संपादित करें",

    loading_classify: "आपके फॉर्मूलेशन का वर्गीकरण किया जा रहा है…",
    loading_answer: "संबंधित प्रावधान प्राप्त किए जा रहे हैं…",
    loading_generic: "कृपया प्रतीक्षा करें…",
    error_heading: "परिणाम लोड नहीं हो सका",
    error_server_heading: "सर्वर तक नहीं पहुँच सका",
    error_server_body: "अपना कनेक्शन जांचें और पुनः प्रयास करें। यदि यह डेमो है, तो बैकएंड सेवा चालू नहीं हो सकती।",
    error_back_intake: "← प्रविष्टि पर वापस जाएं",
    error_no_context: "कोई प्रविष्टि सत्र नहीं मिला। कृपया पहले निर्देशित प्रविष्टि फ़ॉर्म भरें।",
    retry_cta: "पुनः प्रयास करें",

    answer_heading: "अनंतिम परिणाम",
    answer_class_label: "अनंतिम श्रेणी:",
    answer_jurisdiction_label: "क्षेत्राधिकार:",
    answer_language_label: "भाषा:",
    answer_evidence_label: "साक्ष्य स्थिति:",
    answer_provisional_strong: "केवल अनंतिम।",
    answer_provisional_body:
      "यह वर्गीकरण और साक्ष्य सारांश नकली या सक्रियण-लंबित डेटा पर आधारित है। यह कानूनी सलाह या वास्तविक कानूनी स्थिति का प्रमाण नहीं है।",
    answer_summary_heading: "सारांश",
    answer_assumptions_heading: "की गई मान्यताएं",
    answer_claims_heading: "स्रोत क्या कहते हैं",
    answer_citations_heading: "उद्धृत प्रावधान",
    answer_limitations_heading: "सीमाएं",
    answer_referral_cta: "↓ रेफ़रल पैकेट",
    answer_referral_disabled_title: "रेफ़रल पैकेट निर्यात करने के लिए पहले प्रविष्टि पूरी करें",
    answer_new_query_cta: "नया प्रश्न शुरू करें",
    answer_corpus_label: "कॉर्पस:",
    answer_model_label: "मॉडल:",
    abstain_heading_clarify: "स्पष्टीकरण आवश्यक है",
    abstain_heading_referral: "पेशेवर परामर्श अनुशंसित है",
    abstain_heading_abstained: "सुरक्षित संयम (Safe Abstention)",
    abstain_default_clarify: "इस फॉर्मूलेशन को वर्गीकृत करने के लिए अधिक जानकारी आवश्यक है।",
    abstain_default_abstain:
      "इस प्रश्न के लिए प्रामाणिक कॉर्पस में पर्याप्त स्वीकृत साक्ष्य नहीं हैं। भ्रामक मार्गदर्शन से बचने के लिए सहायक सुरक्षित रूप से उत्तर नहीं देता।",
    abstain_notes_heading: "असमर्थता के कारण / टिप्पणियाँ",
    abstain_empty_corpus_msg: "वर्तमान कॉर्पस आधारभूत संग्रह में इस विषय के लिए कोई स्वीकृत स्रोत अनुच्छेद उपलब्ध नहीं है।",
    abstain_empty_corpus_hint: "कॉर्पस विकसित किया जा रहा है। यदि यह विषय शामिल होना चाहिए, तो कृपया टीम इश्यू ट्रैकर के माध्यम से सूचित करें।",
    abstain_suggested_steps_heading: "आप आगे क्या कर सकते हैं",
    abstain_suggested_steps: [
      "निर्यात किए गए रेफ़रल पैकेट के साथ किसी योग्य आईपी वकील या पंजीकृत AYUSH विनियामक सलाहकार से परामर्श करें।",
      "अनुपलब्ध या विरोधाभासी फॉर्मूलेशन विवरण स्पष्ट करें और अद्यतन प्रविष्टि जमा करें।",
      "आधिकारिक पोर्टल (IP India, AYUSH मंत्रालय, FSSAI, NBA) पर वैधानिक अद्यतन सीधे जांचें।",
    ],
    footer_disclaimer:
      "IP-SAKTI Sahayak केवल जानकारी प्रदान करता है, कानूनी सलाह नहीं। विशिष्ट निर्णयों के लिए योग्य विशेषज्ञ से परामर्श करें।",
    route_labels: {
      classical_generic: "शास्त्रीय ASU औषधि (Classical ASU Drug)",
      patent_proprietary: "पेटेंट या स्वत्वधारी ASU औषधि (P&P ASU Drug)",
      novel_non_classical: "नवीन / अपारंपरिक फॉर्मूलेशन",
      phytopharmaceutical: "पादप-औषध (Phytopharmaceutical Drug)",
      ayurveda_aahara: "आयुर्वेद आहार (Ayurveda Aahara)",
      cosmetic: "आयुर्वेदिक प्रसाधन सामग्री (Ayurvedic Cosmetic)",
      unknown: "अज्ञात / अस्पष्ट (Unknown / Ambiguous)",
      unknown_ambiguous: "अज्ञात / अस्पष्ट (Unknown / Ambiguous)",
    },
    evidence_labels: {
      supported: "समर्थित (Supported)",
      partial: "आंशिक रूप से समर्थित (Partial)",
      insufficient: "अपर्याप्त साक्ष्य (Insufficient)",
    },
  },

  te: {
    app_name: "IP-SAKTI Sahayak (ఐపీ-శక్తి సహాయక్)",
    app_tagline: "ఆయుర్వేదంలో మేధో సంపత్తి (IP) మరియు నియంత్రణ సమాచారం (SIH26045)",
    scope_disclaimer:
      "ఈ వ్యవస్థ బహిరంగంగా అందుబాటులో ఉన్న నియంత్రణ సమాచారాన్ని మాత్రమే అందిస్తుంది, చట్టపరమైన సలహాను కాదు. " +
      "ఇది అర్హత కలిగిన IP లేదా నియంత్రణ నిపుణుడికి ప్రత్యామ్నాయం కాదు. " +
      "సాక్ష్యాధార కవరేజ్ లేదా AI విశ్వాసం చట్టపరమైన ఖచ్చితత్వానికి నిదర్శనం కాదు.",
    synthetic_data_notice:
      "⚠ A-01/D-04 నమూనా — సింథటిక్ ప్రదర్శన డేటా — కార్పస్ యాక్టివేషన్ మరియు తెలుగు సమీక్ష పెండింగ్‌లో ఉన్నాయి.",
    regional_review_notice:
      "తెలుగు (te) కోర్ UI & PAIR-001–007 నమూనాలు D-04 టీమ్ సమీక్ష పూర్తి చేశాయి (బాహ్య చట్టపరమైన ధృవీకరణ కాదు); డైనమిక్ మరియు 30-కేసుల బెంచ్‌మార్క్ అనువాదాలు ఆంగ్ల ఫాల్‌బ్యాక్‌తో చూపబడతాయి.",
    unreviewed_dynamic_notice:
      "ఈ చట్టపరమైన నిబంధన లేదా డైనమిక్ తెలుగు అనువాదం ఇంకా సమీక్షలో ఉంది; దయచేసి మూల ఆంగ్ల పాఠ్యాన్ని మరియు అధికారిక వనరులను చూడండి.",
    fallback_showing_english_claims:
      "అనువాదం సమీక్షలో ఉన్నందున మూల ఆంగ్ల ఫలితాలు చూపబడుతున్నాయి:",
    fallback_claims_suppressed:
      "మూల ఆంగ్ల ఫలితాలు అందుబాటులో లేనందున సమీక్షించని అనువాద వాక్యాలు నిరోధించబడ్డాయి; దయచేసి దిగువ ఉదహరించిన నిబంధనలను చూడండి.",
    fallback_summary_suppressed:
      "మూల ఆంగ్ల సారాంశం అందుబాటులో లేనందున సమీక్షించని అనువాద సారాంశం నిరోధించబడింది; దయచేసి దిగువ ఉదహరించిన నిబంధనలను చూడండి.",

    skip_to_content: "ప్రధాన విషయానికి వెళ్ళండి",
    lang_label: "ఇష్టమైన భాష",
    lang_select_aria: "ఇంటర్‌ఫేస్ భాషను ఎంచుకోండి",
    nav_home: "హోమ్",
    nav_intake: "సమ్మేళన నమోదు",
    nav_answer: "ఆధార-సహిత మార్గదర్శనం",
    nav_sources: "అధికారిక వనరులు (Knowledge Sources)",
    nav_referral: "నిపుణుల సంప్రదింపు నివేదిక (Referral Dossier)",

    home_heading: "IP-SAKTI Sahayak (ఐపీ-శక్తి సహాయక్) కు స్వాగతం",
    home_intro:
      "భారత అధికార పరిధి మరియు అంతర్జాతీయ సమీక్ష కోసం ఆయుర్వేద మేధో సంపత్తి (IP), జీవవైవిధ్యం మరియు ఉత్పత్తి నియంత్రణ అంశాలపై ఆధార-సహిత మార్గదర్శనాన్ని పొందండి.",
    home_disclaimer_strong: "సమాచారం మాత్రమే, చట్టపరమైన సలహా కాదు.",
    home_disclaimer_body:
      "ఈ వ్యవస్థ బహిరంగంగా అందుబాటులో ఉన్న నియంత్రణ సమాచారాన్ని అందిస్తుంది. ఇది అర్హత కలిగిన IP లేదా నియంత్రణ నిపుణుడికి ప్రత్యామ్నాయం కాదు. సాక్ష్యాధార కవరేజ్ లేదా AI విశ్వాసం చట్టపరమైన ఖచ్చితత్వానికి నిదర్శనం కాదు.",
    home_start_cta: "మార్గదర్శిత నమోదును ప్రారంభించండి →",
    home_scope_note: "నమోదు ఫారం కంటే ముందు మీరు ఒక సంక్షిప్త పరిధి నోటీసును చూస్తారు.",
    home_features_heading: "మీరు ఇక్కడ ఏమి చేయవచ్చు",
    home_feature_items: [
      "తాత్కాలిక ఆయుర్వేద సమ్మేళన వర్గీకరణ (6 వర్గాలు + తెలియనిది/అస్పష్టం)",
      "భారతదేశ-కేంద్రీకృత పేటెంట్, సాంప్రదాయ విజ్ఞాన రక్షణ, జీవవైవిధ్యం (ABS) మరియు ఉత్పత్తి వర్గ ప్రశ్నలు",
      "అధికారిక లింక్‌లతో WIPO ఒప్పంద సమీక్ష (దేశ-నిర్దిష్ట ఎగుమతి నిబంధనల నిర్ధారణ కాదు)",
      "నిబంధన స్థానాలతో (Locators) ఆధార-సహిత సమాధానాలు, లేదా ఆధారం లేనప్పుడు సురక్షిత విరమణ",
      "నిపుణుల సంప్రదింపు కోసం డౌన్‌లోడ్ చేయగల రిఫెరల్ ప్యాకెట్",
      "ఆంగ్లం, హిందీ (हिंदी) మరియు తెలుగు (తెలుగు) భాషలలో ఒకే విధమైన సైటేషన్ ID లతో మార్గదర్శనం",
    ],
    home_corpus_note:
      "కార్పస్ ప్రాథమిక స్థితి (T-01–T-06 విలీనం): data/corpus/ లో 21 అధికారిక వనరుల రికార్డులు మరియు 40 పేరాలు (t06-handover-v1.1) ఉన్నాయి; H-02 ద్వారా SQLite లో 3 పేరాలు సక్రియంగా ఉండగా, క్వారంటైన్/ధృవీకరించని రికార్డులు మినహాయించబడ్డాయి (ఫ్రంటెండ్ MOCK_MODE=true లో ఉంది).",
    home_status_heading: "సిస్టమ్ స్థితి",
    home_status_corpus_label: "కార్పస్ వెర్షన్:",
    home_status_model_label: "మోడల్ వెర్షన్:",
    home_status_lang_label: "సక్రియ భాష:",
    home_status_lang_review_note: "ఆంగ్లం, హిందీ & తెలుగు కోర్ UI స్ట్రింగ్స్ (D-01–D-05 విలీనం; D-06 ధృవీకరించబడింది) టీమ్ ద్వారా సమీక్షించబడ్డాయి (బాహ్య చట్టపరమైన ధృవీకరణ కాదు); సమీక్షించని డైనమిక్ సమాధానాలు ఆంగ్లంలో చూపబడతాయి.",

    scope_heading: "ఈ వ్యవస్థ ఏమి చేయగలదు మరియు ఏమి చేయలేదు",
    scope_subtitle: "మీ ప్రశ్నను సమర్పించే ముందు దయచేసి దీన్ని చదవండి.",
    scope_warning_strong: "ముఖ్యమైన పరిమితి:",
    scope_warning_body:
      "ఈ సహాయకుడు సంబంధిత నియంత్రణ అంశాలను మరియు అధికారిక మూలాలను గుర్తించడంలో మీకు సహాయపడుతుంది. ఇది చట్టపరమైన సలహా, పేటెంట్ అర్హత లేదా నియంత్రణ ఆమోదాన్ని ఇవ్వదు.",
    scope_can_heading: "✓ పరిధి లోపల",
    scope_can_items: [
      "తాత్కాలిక వర్గీకరణ: శాస్త్రీయ/జెనరిక్; పేటెంట్ లేదా ప్రొప్రైటరీ; నూతన/శాస్త్రీయేతర; ఫైటోఫార్మాస్యూటికల్ (Phytopharmaceutical Drug); Ayurveda Aahara; కాస్మెటిక్; తెలియనిది/అస్పష్టం",
      "అధికారిక మూలాల ఆధారంగా భారతదేశ-కేంద్రీకృత పేటెంట్, TK, ABS మరియు ఉత్పత్తి వర్గ ప్రశ్నలు",
      "WIPO ఒప్పంద సమీక్ష మరియు అధికారిక పత్రాల లింక్‌లు",
      "నిబంధన ID లతో ఆధార-సహిత సమాధానాలు, లేదా ఆధారం లేకపోయినా/విరుద్ధంగా ఉన్నా సురక్షిత విరమణ",
      "మీ ప్రశ్న, తాత్కాలిక వర్గం, సైటేషన్లు మరియు పరిష్కారం కాని అంశాలతో డౌన్‌లోడ్ చేయగల రిఫెరల్ ప్యాకెట్",
      "మారని సైటేషన్ ID లతో ఆంగ్లం, హిందీ మరియు తెలుగు (తెలుగు) కోర్ వర్క్‌ఫ్లో",
    ],
    scope_cannot_heading: "✗ పరిధికి వెలుపల",
    scope_cannot_items: [
      "చట్టపరమైన సలహా, నియంత్రణ ఆమోద నిర్ణయాలు లేదా పేటెంట్ అభిప్రాయాలు",
      "భారతదేశం / WIPO సమీక్షకు మించి దేశ-నిర్దిష్ట ఎగుమతి నిబంధనల వివరాలు",
      "పేటెంట్ మంజూరు అవకాశం లేదా చట్టపరమైన హక్కుపై తీర్మానాలు",
      "TKDL పరిమిత రికార్డులు — బహిరంగ సమాచార సమీక్ష మాత్రమే",
      "నమోదు చేసిన కార్పస్ లేదా ఆమోదించిన నిబంధనలకు మించిన అంశాలు",
      "ప్రత్యక్ష నిపుణుల సంప్రదింపు (మీరు స్వతంత్రంగా సంప్రదించడానికి రిఫెరల్ ప్యాకెట్ సహాయపడుతుంది)",
    ],
    scope_accept_cta: "నాకు అర్థమైంది — నమోదుకు వెళ్ళండి",
    scope_back_cta: "← హోమ్‌కు తిరిగి వెళ్ళండి",

    intake_heading: "మీ సమ్మేళనం గురించి మాకు తెలియజేయండి",
    intake_subheading:
      "మీ ప్రశ్నను సరైన మార్గంలో పంపడానికి దిగువ ప్రశ్నలకు సమాధానం ఇవ్వండి. * గుర్తు ఉన్న ఫీల్డ్‌లు తప్పనిసరి.",
    intake_privacy_note:
      "రహస్య పదార్థాల వివరాలు, వ్యక్తిగత వ్యాపార సమాచారం లేదా వ్యక్తిగత ఆరోగ్య డేటాను నమోదు చేయవద్దు. ఈ వ్యవస్థ ప్రస్తుత సెషన్ దాటి వినియోగదారు డేటాను నిల్వ చేయదు.",
    intake_error_summary_heading: "దయచేసి దిగువ అంశాలను సరిదిద్దండి",
    intake_field_jurisdiction: "అధికార పరిధి (Jurisdiction Focus)",
    intake_field_jurisdiction_hint:
      "దేశీయ IP, AYUSH మరియు FSSAI నిబంధనల కోసం India ఎంచుకోండి, లేదా WIPO ఒప్పంద సమీక్ష కోసం International ఎంచుకోండి (ఎగుమతి నిబంధనలు కాదు).",
    intake_jur_india: "భారతదేశం (India) — Patents Act 1970, Drugs & Cosmetics Act 1940, FSSAI నిబంధనలు",
    intake_jur_intl: "అంతర్జాతీయ (International) — WIPO GRATK ఒప్పందం & బహుపాక్షిక సమీక్ష మాత్రమే",
    intake_field_product_name: "ఉత్పత్తి లేదా సమ్మేళనం పేరు",
    intake_field_product_name_hint: "తాత్కాలిక పేరును ఉపయోగించండి. కనీసం 2 అక్షరాలు.",
    intake_field_product_name_placeholder: "ఉదా. శాస్త్రీయ అశ్వగంధ చూర్ణం",
    intake_field_ingredients: "క్రియాశీల వృక్షజాల మరియు ఖనిజ పదార్థాలు",
    intake_field_ingredients_hint:
      "ఒక్కో వరుసలో ఒక పదార్థం లేదా కామాతో వేరు చేసి నమోదు చేయండి (ఉదా. Withania somnifera root powder, Piper longum fruit). వ్యాపార రహస్యాలను నమోదు చేయవద్దు.",
    intake_field_classical_text: "మొదటి షెడ్యూల్ శాస్త్రీయ గ్రంథ ప్రస్తావన",
    intake_field_classical_text_hint: "ఉదా. శారంగధర సంహిత, మధ్యమ ఖండం, అధ్యాయం 6. వర్తించకపోతే ఖాళీగా ఉంచండి.",
    intake_field_use: "ప్రాథమిక ఉద్దేశిత వినియోగం",
    intake_use_options: {
      unspecified: "తెలియదు / పేర్కొనబడలేదు",
      medicinal: "ఔషధం — మానవ వ్యాధి నివారణ, చికిత్స, ఉపశమనం లేదా నయం కోసం",
      food_dietary: "ఆహారం / ఆహార అనుబంధం — పోషణ లేదా శారీరక ఆరోగ్య నిర్వహణ",
      cosmetic: "సౌందర్య సాధనం — బాహ్యంగా శుభ్రపరచడం, అందాన్ని పెంచడం లేదా రూపాన్ని మార్చడం",
    },
    intake_facts_legend: "సమ్మేళనం & క్లెయిమ్ వాస్తవాలు (ఖచ్చితంగా తెలియకపోతే తెలియదు అని ఉంచండి)",
    intake_facts_hint:
      "ఈ వాస్తవాలు ఎన్నడూ స్వయంచాలకంగా ఊహించబడవు. సమాధానం లేని అంశాలు తెలియనివిగానే ఉంటాయి, అవసరమైతే స్పష్టత అడుగుతాము.",
    intake_fact_external: "బాహ్య పైపూత (Topical) వినియోగం మాత్రమేనా?",
    intake_fact_treatment: "చికిత్సా లేదా వ్యాధి-చికిత్స క్లెయిమ్‌లు చేస్తోందా?",
    intake_fact_cure: "మానవ వ్యాధి నివారణ లేదా నయం చేసే క్లెయిమ్‌లు చేస్తోందా?",
    intake_fact_novel: "శాస్త్రీయేతర మూలికలు లేదా సింథటిక్ API లు ఉన్నాయా?",
    intake_fact_fraction: "కనీసం 4 బయోయాక్టివ్ మార్కర్లతో శుద్ధి చేసిన ప్రామాణిక భాగం (Phytopharmaceutical Drug)?",
    intake_fact_proprietary: "ప్రొప్రైటరీ ASU ఫార్ములా (Section 3(h), పేరెంటరల్-రహితం)?",
    intake_tri_unknown: "తెలియదు / పేర్కొనబడలేదు",
    intake_tri_yes: "అవును",
    intake_tri_yes_ext: "అవును — బాహ్య పైపూత వినియోగం మాత్రమే",
    intake_tri_no: "కాదు",
    intake_tri_no_ext: "కాదు — అంతర్గత లేదా ఇతర మార్గం",
    intake_field_description: "నిర్దిష్ట IP లేదా నియంత్రణ ప్రశ్న",
    intake_field_description_hint:
      "మీ నిర్దిష్ట IP లేదా నియంత్రణ ప్రశ్నను వివరించండి (20–1000 అక్షరాలు). రహస్య పదార్థాల వివరాలను నమోదు చేయవద్దు.",
    intake_field_description_placeholder:
      "ఉదా. 'దేశీయ ఆయుర్వేద ఔషధ వినియోగం కోసం ఉద్దేశించిన శాస్త్రీయ అశ్వగంధ మాత్ర — దీనికి డ్రగ్ లైసెన్స్ అవసరమా మరియు TK రక్షణ ఎంపికలు ఏమిటి?'",
    intake_submit_cta: "సమ్మేళనాన్ని విశ్లేషించండి →",
    intake_back_cta: "← వెనుకకు",
    intake_validation_required: "ఈ ఫీల్డ్ తప్పనిసరి.",
    intake_validation_title_min: "దయచేసి సమ్మేళనం పేరును నమోదు చేయండి (కనీసం 2 అక్షరాలు).",
    intake_validation_title_max: "పేరు చాలా పొడవుగా ఉంది (గరిష్టంగా 200 అక్షరాలు).",
    intake_validation_ingredients: "దయచేసి కనీసం ఒక పదార్థాన్ని జాబితా చేయండి.",
    intake_validation_description_req: "దయచేసి నిర్దిష్ట IP లేదా నియంత్రణ ప్రశ్నను నమోదు చేయండి.",
    intake_validation_description_min: "దయచేసి కనీసం 20 అక్షరాలు నమోదు చేయండి.",
    intake_validation_description_max: "చాలా పొడవుగా ఉంది (గరిష్టంగా 1000 అక్షరాలు). దయచేసి కుదించండి.",

    clarify_heading: "తాత్కాలిక వర్గీకరణ & లోపించిన వాస్తవాలు",
    clarify_route_prefix: "తాత్కాలిక మార్గం:",
    clarify_missing_heading: "స్పష్టత / లోపించిన వాస్తవాలు",
    clarify_provisions_heading: "వర్తించే నిబంధనలు",
    clarify_continue_cta: "మార్గదర్శనానికి కొనసాగండి →",
    clarify_edit_cta: "← నమోదును సవరించండి",

    loading_classify: "మీ సమ్మేళనాన్ని వర్గీకరిస్తోంది…",
    loading_answer: "సంబంధిత నిబంధనలను పొందుతోంది…",
    loading_generic: "దయచేసి వేచి ఉండండి…",
    error_heading: "ఫలితాన్ని లోడ్ చేయలేకపోయాము",
    error_server_heading: "సర్వర్‌ను చేరుకోలేకపోయాము",
    error_server_body: "మీ కనెక్షన్‌ను తనిఖీ చేసి మళ్లీ ప్రయత్నించండి. ఇది డెమో అయితే, బ్యాక్‌ఎండ్ సేవ నడవకపోవచ్చు.",
    error_back_intake: "← నమోదుకు తిరిగి వెళ్ళండి",
    error_no_context: "నమోదు సెషన్ కనుగొనబడలేదు. దయచేసి ముందుగా మార్గదర్శిత నమోదు ఫారంను పూర్తి చేయండి.",
    retry_cta: "మళ్లీ ప్రయత్నించండి",

    answer_heading: "తాత్కాలిక ఫలితం",
    answer_class_label: "తాత్కాలిక వర్గం:",
    answer_jurisdiction_label: "అధికార పరిధి:",
    answer_language_label: "భాష:",
    answer_evidence_label: "సాక్ష్యాధార స్థితి:",
    answer_provisional_strong: "తాత్కాలికం మాత్రమే.",
    answer_provisional_body:
      "ఈ వర్గీకరణ మరియు సాక్ష్యాధార సారాంశం నమూనా లేదా యాక్టివేషన్-పెండింగ్ డేటాపై ఆధారపడింది. ఇది చట్టపరమైన సలహా లేదా వాస్తవ చట్టపరమైన స్థితికి హామీ కాదు.",
    answer_summary_heading: "సారాంశం",
    answer_assumptions_heading: "చేసిన అంచనాలు",
    answer_claims_heading: "మూలాలు ఏమి చెబుతున్నాయి",
    answer_citations_heading: "ఉదహరించబడిన నిబంధనలు",
    answer_limitations_heading: "పరిమితులు",
    answer_referral_cta: "↓ రిఫెరల్ ప్యాకెట్",
    answer_referral_disabled_title: "రిఫెరల్ ప్యాకెట్ ఎగుమతి చేయడానికి ముందుగా నమోదు పూర్తి చేయండి",
    answer_new_query_cta: "కొత్త ప్రశ్నను ప్రారంభించండి",
    answer_corpus_label: "కార్పస్:",
    answer_model_label: "మోడల్:",
    abstain_heading_clarify: "స్పష్టత అవసరం",
    abstain_heading_referral: "నిపుణుల సంప్రదింపు సిఫార్సు చేయబడింది",
    abstain_heading_abstained: "సురక్షిత విరమణ (Safe Abstention)",
    abstain_default_clarify: "ఈ సమ్మేళనాన్ని వర్గీకరించడానికి మరింత సమాచారం అవసరం.",
    abstain_default_abstain:
      "ఈ ప్రశ్నకు అధికారిక కార్పస్‌లో తగిన ఆమోదిత ఆధారం లేదు. తప్పుదారి పట్టించే మార్గదర్శనాన్ని నివారించడానికి, సహాయకుడు సురక్షితంగా సమాధానం ఇవ్వడం నుండి విరమించుకుంటుంది.",
    abstain_notes_heading: "విరమణకు కారణాలు / గమనికలు",
    abstain_empty_corpus_msg: "ప్రస్తుత కార్పస్ బేస్‌లైన్‌లో ఈ అంశానికి ఆమోదించబడిన మూల పాఠ్య భాగాలు ఏవీ లేవు.",
    abstain_empty_corpus_hint: "కార్పస్ విస్తరిస్తోంది. మీ అంశం ఇందులో ఉండాలని భావిస్తే, దయచేసి టీమ్ ఇష్యూ ట్రాకర్ ద్వారా తెలియజేయండి.",
    abstain_suggested_steps_heading: "మీరు తదుపరి ఏమి చేయవచ్చు",
    abstain_suggested_steps: [
      "డౌన్‌లోడ్ చేసిన రిఫెరల్ ప్యాకెట్‌తో అర్హత కలిగిన IP న్యాయవాది లేదా నమోదిత AYUSH నియంత్రణ సలహాదారుని సంప్రదించండి.",
      "లోపించిన లేదా విరుద్ధమైన సమ్మేళన వివరాలను స్పష్టం చేసి నవీకరించిన ఫారంను సమర్పించండి.",
      "అధికారిక పోర్టల్‌లలో (IP India, AYUSH మంత్రిత్వ శాఖ, FSSAI, NBA) చట్టపరమైన మార్పులను నేరుగా ధృవీకరించండి.",
    ],
    footer_disclaimer:
      "IP-SAKTI Sahayak సమాచారాన్ని మాత్రమే అందిస్తుంది, చట్టపరమైన సలహాను కాదు. నిర్దిష్ట నిర్ణయాల కోసం అర్హత కలిగిన నిపుణుడిని సంప్రదించండి.",
    route_labels: {
      classical_generic: "శాస్త్రీయ ASU ఔషధం (Classical ASU Drug)",
      patent_proprietary: "పేటెంట్ లేదా ప్రొప్రైటరీ ASU ఔషధం (P&P ASU Drug)",
      novel_non_classical: "నూతన / శాస్త్రీయేతర సమ్మేళనం",
      phytopharmaceutical: "ఫైటోఫార్మాస్యూటికల్ (Phytopharmaceutical Drug)",
      ayurveda_aahara: "ఆయుర్వేద ఆహారం (Ayurveda Aahara)",
      cosmetic: "ఆయుర్వేద సౌందర్య సాధనం (Ayurvedic Cosmetic)",
      unknown: "తెలియదు / అస్పష్టం (Unknown / Ambiguous)",
      unknown_ambiguous: "తెలియదు / అస్పష్టం (Unknown / Ambiguous)",
    },
    evidence_labels: {
      supported: "మద్దతు ఉంది (Supported)",
      partial: "పాక్షిక మద్దతు (Partial)",
      insufficient: "తగినంత ఆధారం లేదు (Insufficient)",
    },
  },
};

STRINGS.regional = STRINGS.te;

export function getStrings(lang) {
  const key = lang === "regional" ? "te" : (STRINGS[lang] ? lang : "en");
  return STRINGS[key];
}

export function getLanguageReviewStatus(lang) {
  const key = lang === "regional" ? "te" : lang;
  return (LANGUAGE_META[key] && LANGUAGE_META[key].reviewStatus) || "unreviewed_unsupported";
}

export default STRINGS;
