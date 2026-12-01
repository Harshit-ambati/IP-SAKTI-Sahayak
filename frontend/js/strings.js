/**
 * strings.js — UI string table for IP-SAKTI Sahayak frontend skeleton
 *
 * A-01 STATUS: English skeleton string table aligned to Deepshika D-01/D-02 (PR #2, PR #10 merged).
 * Full multilingual string integration with data/translations/ui_strings_*.json is scheduled for A-02.
 *
 * Do NOT add translated legal conclusions here without Deepshika's review.
 * Legal term IDs (provision numbers, source IDs) must remain identical across languages.
 */

const STRINGS = {
  en: {
    // App-wide
    app_name: "IP-SAKTI Sahayak",
    app_tagline: "IP and regulatory information for Ayurveda",
    scope_disclaimer:
      "This system provides publicly available regulatory information, not legal advice. " +
      "It does not replace a qualified IP or regulatory professional. " +
      "Evidence coverage or AI confidence is not proof of legal correctness.",
    synthetic_data_notice:
      "⚠ SYNTHETIC SAMPLE DATA — This screen is running on mock fixtures for A-01 skeleton testing. " +
      "No real retrieval or legal analysis has been performed.",

    // Home screen
    home_heading: "Welcome to IP-SAKTI Sahayak",
    home_intro:
      "Get guided, source-cited information on Ayurvedic IP, biodiversity, and product " +
      "regulatory topics for India and international overview.",
    home_start_cta: "Start guided intake",
    home_learn_more: "About this system",

    // Scope notice
    scope_heading: "What this system can and cannot do",
    scope_can_heading: "Within scope",
    scope_can_items: [
      "Provisional formulation classification (6 categories + unknown/ambiguous)",
      "India-focused IP, TK protection, biodiversity and product category questions",
      "WIPO/treaty overview and official links (not country-specific export eligibility)",
      "Cited answers with provision locators, or safe abstention when evidence is missing",
      "Downloadable referral packet for professional follow-up",
    ],
    scope_cannot_heading: "Outside scope",
    scope_cannot_items: [
      "Legal advice or regulatory approval decisions",
      "Country-specific export compliance details",
      "Conclusions about patent validity, grant likelihood, or legal entitlement",
      "TKDL restricted records (public overview only)",
      "Answers beyond the documented source corpus",
    ],
    scope_accept_cta: "I understand — continue to intake",

    // Intake screen
    intake_heading: "Tell us about your formulation",
    intake_subheading:
      "Answer the questions below so we can route your query. Fields marked * are required.",
    intake_field_product_name: "Product or formulation name (optional)",
    intake_field_product_name_hint:
      "Use a working name or leave blank. Do not enter confidential or proprietary details here.",
    intake_field_jurisdiction: "Jurisdiction focus *",
    intake_field_jurisdiction_hint: "Select India for detailed guidance, or International for treaty overview.",
    intake_field_jurisdiction_options: ["India", "International overview"],
    intake_field_language: "Preferred language *",
    intake_field_language_options: ["English", "Hindi", "Regional (to be confirmed)"],
    intake_field_description: "Brief description of the formulation or question *",
    intake_field_description_hint:
      "Describe the base, intended use, or the specific IP/regulatory question. " +
      "Do not include confidential ingredient details or private business information.",
    intake_field_description_placeholder:
      "e.g. 'Classical Ashwagandha-based tablet intended for domestic Ayurvedic medicinal use — " +
      "want to understand whether it needs a drug licence.'",
    intake_submit_cta: "Get provisional classification",
    intake_validation_required: "This field is required.",
    intake_validation_description_min: "Please provide at least 20 characters.",
    intake_validation_description_max: "Please keep the description under 1000 characters.",

    // Clarification / follow-up questions
    clarify_heading: "A few more questions",
    clarify_subheading: "Your answers help narrow the provisional classification.",
    clarify_submit_cta: "Continue",

    // Loading states
    loading_classify: "Classifying your formulation…",
    loading_answer: "Retrieving relevant provisions…",
    loading_sources: "Loading source list…",
    loading_generic: "Please wait…",

    // Answer screen
    answer_heading: "Provisional result",
    answer_class_label: "Provisional category",
    answer_jurisdiction_label: "Jurisdiction",
    answer_language_label: "Language",
    answer_assumptions_heading: "Assumptions made",
    answer_claims_heading: "What the sources say",
    answer_evidence_label: "Evidence",
    answer_support_supported: "Supported",
    answer_support_partial: "Partial support",
    answer_support_insufficient: "Insufficient evidence",
    answer_citations_heading: "Cited provisions",
    answer_open_source_cta: "View source",
    answer_limitations_heading: "Limitations",
    answer_referral_cta: "Download referral packet",
    answer_new_query_cta: "Start a new query",
    answer_corpus_version_label: "Corpus version",
    answer_model_version_label: "Model version",

    // Abstention state
    abstain_heading: "Unable to provide a supported answer",
    abstain_explanation:
      "The system did not find sufficient approved evidence to answer this query. " +
      "This may be because the topic is outside the current corpus scope, evidence is conflicting, " +
      "or key facts are missing.",
    abstain_referral_cta: "Download referral packet",
    abstain_new_query_cta: "Start a new query",

    // Empty state
    empty_sources_heading: "No sources loaded",
    empty_sources_body:
      "The source list is empty. The corpus may still be loading or no sources cover the current topic.",

    // Error states
    error_network_heading: "Could not reach the server",
    error_network_body:
      "Check your connection and try again. If this is a demo, the backend service may not be running.",
    error_network_retry: "Retry",
    error_server_heading: "Server error",
    error_server_body: "Something went wrong on the server. Please try again or contact the team.",
    error_server_retry: "Retry",
    error_validation_heading: "Please correct the form",

    // Source card
    source_card_id_label: "Source ID",
    source_card_authority_label: "Authority",
    source_card_jurisdiction_label: "Jurisdiction",
    source_card_type_label: "Instrument type",
    source_card_date_label: "Effective date",
    source_card_version_label: "Version",
    source_card_status_label: "Approval status",
    source_card_not_approved: "Not approved for answers — synthetic fixture",
    source_card_open_cta: "Open official source",

    // Footer / global notice
    footer_disclaimer:
      "IP-SAKTI Sahayak provides information, not legal advice. " +
      "Consult a qualified professional for specific decisions.",
    footer_corpus_note: "Source corpus: 12 official records, 25 passages (T-01/T-02 baseline; activation gate applies). Real coverage varies by topic.",
  },

  // Hindi and regional strings: D-01/D-02 merged; full integration in A-02.
  hi: null,
  regional: null,
};

export default STRINGS;
