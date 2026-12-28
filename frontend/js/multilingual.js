/**
 * multilingual.js
 * Frontend Trilingual Integration & Rendering Engine for IP-SAKTI Sahayak (Tasks D-03 & D-04).
 *
 * Supports:
 * - English ('en'), Hindi ('hi'), and Telugu ('te' / 'regional').
 * - 100% Citation Parity preservation: passage_ids, source_ids, and locators remain invariant in Latin script.
 * - Uncertainty / fallback handling: unsupported languages or unreviewed dynamic translations display a
 *   localized warning banner and avoid emitting unverified translated legal assertions.
 * - Keyboard accessibility and responsive structure across answered, clarify, abstained, and referral states.
 *
 * Author: Deepshika Palepu (Multilingual experience, terminology, and translation quality)
 */

export const UNREVIEWED_FALLBACK_BANNER_EN =
  'Translation of this statutory provision is unreviewed; please refer to the original English text and official sources.';
export const UNREVIEWED_FALLBACK_BANNER_HI =
  'इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।';
export const UNREVIEWED_FALLBACK_BANNER_TE =
  'ఈ చట్టపరమైన నిబంధన యొక్క అనువాదం సమీక్షలో ఉంది; దయచేసి మూల ఆంగ్ల పాఠ్యాన్ని మరియు అధికారిక వనరులను చూడండి.';

export const SUPPORTED_LANGUAGES = ['en', 'hi', 'te'];

export const ALL_UNREVIEWED_FALLBACK_BANNERS = [
  UNREVIEWED_FALLBACK_BANNER_EN,
  UNREVIEWED_FALLBACK_BANNER_HI,
  UNREVIEWED_FALLBACK_BANNER_TE,
];

const LABELS = {
  en: {
    status: {
      approved: 'Reviewed & Approved',
      pending: 'Demonstration Only - Pending Activation',
      stale: 'Superseded / Amendment Pending',
      rejected: 'Rejected from Corpus',
    },
    citationAria: (eid) => `View citation ${eid}`,
    fallbackBanner: UNREVIEWED_FALLBACK_BANNER_EN,
    demoNotice:
      '[DEMONSTRATION FIXTURE - PENDING CORPUS ACTIVATION] The cited provisions below are from unactivated corpus excerpts (review_status: pending). They illustrate multilingual layout and translation parity only and do not constitute approved answer evidence.',
    assumptionsTitle: 'Assumptions & Scope',
    claimsTitle: 'Evidence-Supported Findings',
    limitationsTitle: 'Statutory Limitations & Disclaimers',
    evidenceTitlePending: 'Demonstration Statutory Provisions (Pending Activation)',
    evidenceTitleCited: 'Cited Statutory Provisions & Treaties',
    referralTitle: 'Professional Referral Dossier',
    unresolvedTitle: 'Unresolved Factual & Regulatory Points',
    unsupportedLangNotice: (raw) =>
      `[UNCERTAINTY NOTICE] Language '${raw}' lacks an approved reviewer; reverting to verified English display.`,
    fallbackEnglishClaimsNote: 'Showing verified original English findings because the translated wording is unreviewed:',
    suppressedClaimNotice:
      'Unreviewed translated findings have been suppressed because original English findings are unavailable; please review the cited official provisions below.',
  },
  hi: {
    status: {
      approved: 'समीक्षित एवं स्वीकृत (Approved)',
      pending: 'प्रदर्शनात्मक - सक्रियण लंबित (Pending)',
      stale: 'संशोधन लंबित / पुराना (Stale)',
      rejected: 'कॉर्पस से अस्वीकृत (Rejected)',
    },
    citationAria: (eid) => `साक्ष्य उद्धरण देखें ${eid}`,
    fallbackBanner: UNREVIEWED_FALLBACK_BANNER_HI,
    demoNotice:
      '[प्रदर्शनात्मक नमूना - कॉर्पस सक्रियण लंबित] उद्धृत प्रावधान असक्रिय कॉर्पस अंशों (review_status: pending) से हैं। ये केवल बहुभाषी लेआउट और अनुवाद समतुल्यता परीक्षण हेतु हैं और स्वीकृत उत्तर साक्ष्य नहीं हैं।',
    assumptionsTitle: 'अनुमान और प्रारंभिक संदर्भ',
    claimsTitle: 'साक्ष्य-समर्थित निष्कर्ष',
    limitationsTitle: 'वैधानिक सीमाएं और अस्वीकरण',
    evidenceTitlePending: 'प्रदर्शनात्मक वैधानिक प्रावधान (सक्रियण लंबित)',
    evidenceTitleCited: 'उद्धृत वैधानिक प्रावधान एवं संधियां (Cited Provisions)',
    referralTitle: 'मानव विशेषज्ञ परामर्श पैकेट (Referral Dossier)',
    unresolvedTitle: 'अनसुलझे तथ्यात्मक एवं विनियामक बिंदु',
    unsupportedLangNotice: (raw) =>
      `[अनिश्चितता सूचना] भाषा '${raw}' के लिए सक्षम समीक्षक अनुपलब्ध है; अंग्रेज़ी आधारभूत पाठ दिखाया जा रहा है।`,
    fallbackEnglishClaimsNote: 'अनुवाद समीक्षाधीन होने के कारण मूल अंग्रेज़ी निष्कर्ष दिखाए जा रहे हैं:',
    suppressedClaimNotice:
      'समीक्षाधीन अनूदित निष्कर्ष छिपा दिए गए हैं क्योंकि मूल अंग्रेज़ी निष्कर्ष उपलब्ध नहीं हैं; कृपया नीचे उद्धृत आधिकारिक प्रावधान देखें।',
  },
  te: {
    status: {
      approved: 'సమీక్షించబడింది & ఆమోదించబడింది (Approved)',
      pending: 'ప్రదర్శన మాత్రమే - యాక్టివేషన్ పెండింగ్ (Pending)',
      stale: 'సవరణ పెండింగ్ / పాతది (Stale)',
      rejected: 'కార్పస్ నుండి తిరస్కరించబడింది (Rejected)',
    },
    citationAria: (eid) => `ఈ ఆధార ఉల్లేఖనాన్ని చూడండి ${eid}`,
    fallbackBanner: UNREVIEWED_FALLBACK_BANNER_TE,
    demoNotice:
      '[ప్రదర్శన నమూనా - కార్పస్ యాక్టివేషన్ పెండింగ్] దిగువ ఉదహరించబడిన నిబంధనలు ఇంకా యాక్టివేట్ కాని కార్పస్ పేరాల (review_status: pending) నుండి తీసుకోబడ్డాయి. ఇవి బహుభాషా లేఅవుట్ మరియు సైటేషన్ సమానత్వాన్ని మాత్రమే చూపుతాయి; ఆమోదిత సమాధాన సాక్ష్యం కాదు.',
    assumptionsTitle: 'అంచనాలు & పరిధి',
    claimsTitle: 'సాక్ష్యాధార ఫలితాలు',
    limitationsTitle: 'చట్టపరమైన పరిమితులు & నిరాకరణలు',
    evidenceTitlePending: 'ప్రదర్శన చట్టపరమైన నిబంధనలు (యాక్టివేషన్ పెండింగ్)',
    evidenceTitleCited: 'ఉదహరించబడిన చట్టపరమైన నిబంధనలు & ఒప్పందాలు (Cited Provisions)',
    referralTitle: 'నిపుణుల సంప్రదింపు నివేదిక (Referral Dossier)',
    unresolvedTitle: 'పరిష్కారం కాని వాస్తవ & నియంత్రణ అంశాలు',
    unsupportedLangNotice: (raw) =>
      `[అనిశ్చితి గమనిక] '${raw}' భాషకు అర్హత కలిగిన సమీక్షకుడు అందుబాటులో లేనందున ఆంగ్ల పాఠ్యం చూపబడుతోంది.`,
    fallbackEnglishClaimsNote: 'అనువాదం సమీక్షలో ఉన్నందున మూల ఆంగ్ల ఫలితాలు చూపబడుతున్నాయి:',
    suppressedClaimNotice:
      'మూల ఆంగ్ల ఫలితాలు అందుబాటులో లేనందున సమీక్షించని అనువాద వాక్యాలు నిరోధించబడ్డాయి; దయచేసి దిగువ ఉదహరించిన అధికారిక నిబంధనలను చూడండి.',
  },
};

export function resolveSupportedLanguage(lang) {
  const normalized = String(lang || 'en').trim().toLowerCase();
  if (normalized === 'regional') {
    return { lang: 'te', unsupportedOriginal: null };
  }
  if (SUPPORTED_LANGUAGES.includes(normalized)) {
    return { lang: normalized, unsupportedOriginal: null };
  }
  return { lang: 'en', unsupportedOriginal: String(lang) };
}

export function getUnsupportedLanguageNotice(uiLang, unsupportedOriginal) {
  const { lang } = resolveSupportedLanguage(uiLang);
  return LABELS[lang].unsupportedLangNotice(unsupportedOriginal);
}

/**
 * Computes one unified fallback decision for summary, claims, and abstention text.
 * Inspects the raw response language before normalizing unsupported tags to English.
 * @param {Object} data - AnswerResult / response object
 * @param {string} uiLang - Current UI language
 * @param {Object|null} englishAnswer - Optional original English master response
 */
export function evaluateAnswerFallback(data, uiLang = 'en', englishAnswer = null) {
  const safeData = data && typeof data === 'object' ? data : {};
  const rawResponseLang = String(safeData.language || uiLang || 'en').trim().toLowerCase();
  const { lang: resolvedResponseLang, unsupportedOriginal } = resolveSupportedLanguage(rawResponseLang);
  const effectiveUiLang = resolveSupportedLanguage(uiLang).lang;

  const limitations = Array.isArray(safeData.limitations) ? safeData.limitations : [];
  const hasLimBanner = limitations.some((lim) =>
    ALL_UNREVIEWED_FALLBACK_BANNERS.some((b) => String(lim).includes(b))
  );
  const hasUnreviewedFlag = safeData.unreviewed_dynamic_translation === true || hasLimBanner;
  const hasUnsupportedResponseLang = Boolean(unsupportedOriginal);
  const languageMismatch = effectiveUiLang !== 'en' && resolvedResponseLang !== effectiveUiLang;

  const showUncertaintyBanner = hasUnreviewedFlag || hasUnsupportedResponseLang || languageMismatch;
  const suppressUnreviewedContent =
    rawResponseLang !== 'en' && (hasUnreviewedFlag || hasUnsupportedResponseLang);

  const fallbackSource =
    englishAnswer ||
    (safeData.english_fallback && typeof safeData.english_fallback === 'object'
      ? safeData.english_fallback
      : null);
  const hasValidEnglishSource =
    Boolean(fallbackSource) &&
    String(fallbackSource.language || '').trim().toLowerCase() === 'en';

  const englishClaims =
    hasValidEnglishSource && Array.isArray(fallbackSource.claims) && fallbackSource.claims.length > 0
      ? fallbackSource.claims
      : (Array.isArray(safeData.english_claims) && safeData.english_claims.length > 0
          ? safeData.english_claims
          : null);

  const englishAnswerText =
    hasValidEnglishSource &&
    typeof fallbackSource.answer_text === 'string' &&
    fallbackSource.answer_text.trim()
      ? fallbackSource.answer_text
      : (typeof safeData.english_answer_text === 'string' && safeData.english_answer_text.trim()
          ? safeData.english_answer_text
          : null);

  return {
    rawResponseLang,
    resolvedResponseLang,
    unsupportedOriginal,
    hasUnreviewedFlag,
    hasUnsupportedResponseLang,
    showUncertaintyBanner,
    suppressUnreviewedContent,
    englishClaims,
    englishAnswerText,
  };
}

function buildAlertAside(className, role, iconChar, message) {
  const aside = document.createElement('aside');
  aside.className = className;
  aside.setAttribute('role', role);
  aside.setAttribute('aria-live', 'polite');

  const icon = document.createElement('span');
  icon.className = 'alert-icon';
  icon.setAttribute('aria-hidden', 'true');
  icon.textContent = `${iconChar} `;

  const msg = document.createElement('strong');
  msg.className = 'alert-text';
  msg.textContent = message;

  aside.appendChild(icon);
  aside.appendChild(msg);
  return aside;
}

/**
 * Renders an evidence passage drawer element keeping locators and anchors immutable.
 * @param {Object} passage - EvidencePassage object conforming to sahayak.schema.json
 * @param {string} lang - 'en', 'hi', or 'te'
 * @returns {HTMLElement}
 */
export function createEvidenceCard(passage, lang = 'en') {
  const { lang: effLang } = resolveSupportedLanguage(lang);
  const t = LABELS[effLang];

  const pid = passage?.passage_id || '—';
  const sid = passage?.source_id || '—';
  const loc = passage?.locator || '—';
  const revStatus = passage?.review_status || 'pending';
  const rawStatusLower = String(revStatus || "").toLowerCase();
  const mappedStatusKey = revStatus.startsWith('reviewed_') && revStatus.endsWith('_pending_activation')
    ? 'pending'
    : (rawStatusLower.includes('superseded') || rawStatusLower.includes('omitted') || rawStatusLower === 'stale'
      ? 'stale'
      : (rawStatusLower.includes('out_of_scope') ||
         rawStatusLower.includes('404') ||
         rawStatusLower.includes('quarantined') ||
         rawStatusLower.includes('excluded') ||
         rawStatusLower === 'rejected'
        ? 'rejected'
        : revStatus));

  const card = document.createElement('div');
  card.className = 'evidence-card';
  card.id = `evidence-${pid}`;
  card.setAttribute('data-passage-id', pid);
  card.setAttribute('data-source-id', sid);

  const header = document.createElement('div');
  header.className = 'evidence-header';

  // ID_IMMUTABLE: passage_id and source_id must remain Latin alphanumeric
  const pidBadge = document.createElement('span');
  pidBadge.className = 'evidence-id-badge';
  pidBadge.textContent = pid;

  const sidBadge = document.createElement('span');
  sidBadge.className = 'evidence-source-id';
  sidBadge.textContent = sid;

  // NUMBER_IMMUTABLE: locator (e.g. "Section 3(p)", "Rule 2(eb)")
  const locatorSpan = document.createElement('span');
  locatorSpan.className = 'evidence-locator';
  locatorSpan.textContent = loc;

  const statusBadge = document.createElement('span');
  statusBadge.className = `evidence-status-badge status-${mappedStatusKey}`;
  statusBadge.setAttribute('data-status', revStatus);
  statusBadge.textContent = t.status[mappedStatusKey] || revStatus;

  header.appendChild(pidBadge);
  header.appendChild(sidBadge);
  header.appendChild(locatorSpan);
  header.appendChild(statusBadge);

  const titleEl = document.createElement('h4');
  titleEl.className = 'evidence-title';
  const rawUrl = String(passage.source_url || passage.official_url || '').trim();
  const hasValidPortalUrl =
    /^https?:\/\//i.test(rawUrl) && !rawUrl.includes('example.invalid');
  const sourceTitle = passage?.source_title || passage?.document_title || '—';
  if (hasValidPortalUrl) {
    const link = document.createElement('a');
    link.href = rawUrl;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = sourceTitle;
    titleEl.appendChild(link);
  } else {
    const titleSpan = document.createElement('span');
    titleSpan.textContent = sourceTitle;
    titleEl.appendChild(titleSpan);
  }

  const excerpt = document.createElement('blockquote');
  excerpt.className = 'evidence-excerpt';
  excerpt.setAttribute('lang', 'en'); // Gazette excerpts remain original English text
  excerpt.textContent = passage?.text || passage?.paraphrased_content || '—';

  card.appendChild(header);
  card.appendChild(titleEl);
  card.appendChild(excerpt);

  return card;
}

/**
 * Renders a single claim item with keyboard-focusable citation pills.
 * @param {Object} claim - Claim object with text and evidence_ids
 * @param {string} lang - 'en', 'hi', or 'te'
 * @param {Function} onCitationClick - Callback when a citation pill is clicked
 * @returns {HTMLElement}
 */
export function createClaimItem(claim, lang = 'en', onCitationClick = null) {
  const { lang: effLang } = resolveSupportedLanguage(lang);
  const t = LABELS[effLang];

  const li = document.createElement('li');
  li.className = 'claim-item';

  const textSpan = document.createElement('span');
  textSpan.className = 'claim-text';
  textSpan.textContent = claim.text;
  li.appendChild(textSpan);

  const citationsSpan = document.createElement('span');
  citationsSpan.className = 'claim-citations';

  (claim.evidence_ids || []).forEach((eid) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'citation-pill';
    btn.setAttribute('data-passage-id', eid);
    btn.setAttribute('aria-label', t.citationAria(eid));
    btn.textContent = eid;

    if (onCitationClick) {
      btn.addEventListener('click', () => onCitationClick(eid));
    }

    citationsSpan.appendChild(btn);
  });

  li.appendChild(citationsSpan);
  return li;
}

/**
 * Renders the entire AnswerResult container across en/hi/te and answered/clarify/abstained/referral states.
 * Keeps unsupported dynamic translations or missing reviewer languages in an explicit uncertainty state,
 * displaying verified English claims when available and suppressing unreviewed translated claims otherwise.
 * @param {Object} answer - AnswerResult conforming to sahayak.schema.json
 * @param {Function} onCitationClick - Optional callback for drawer focus
 * @param {Object|null} englishAnswer - Optional original English AnswerResult for fallback display
 * @returns {HTMLElement}
 */
export function renderAnswerResult(answer, onCitationClick = null, englishAnswer = null) {
  const fb = evaluateAnswerFallback(answer, answer?.language, englishAnswer);
  const lang = fb.resolvedResponseLang;
  const t = LABELS[lang];

  const container = document.createElement('article');
  container.className = 'answer-container';
  container.setAttribute('lang', lang);
  container.setAttribute('data-route', answer.route || 'unknown');
  container.setAttribute('data-status', answer.status || 'answered');
  container.setAttribute('data-jurisdiction', answer.jurisdiction || 'India');

  if (fb.unsupportedOriginal) {
    container.appendChild(
      buildAlertAside('safety-fallback-banner alert-warning', 'alert', '⚠️', t.unsupportedLangNotice(fb.unsupportedOriginal))
    );
  }

  const limitations = answer.limitations || [];
  if (fb.hasUnreviewedFlag) {
    container.appendChild(
      buildAlertAside('safety-fallback-banner alert-warning', 'alert', '⚠️', t.fallbackBanner)
    );
  }

  const hasPendingEvidence = (answer.evidence || []).some((ep) => ep.review_status === 'pending');
  if (hasPendingEvidence) {
    container.appendChild(
      buildAlertAside('demonstration-pending-notice alert-info', 'status', 'ℹ️', t.demoNotice)
    );
  }

  if (answer.assumptions && answer.assumptions.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-assumptions';
    const h3 = document.createElement('h3');
    h3.textContent = t.assumptionsTitle;
    sec.appendChild(h3);

    const ul = document.createElement('ul');
    answer.assumptions.forEach((assump) => {
      const li = document.createElement('li');
      li.textContent = assump;
      ul.appendChild(li);
    });
    sec.appendChild(ul);
    container.appendChild(sec);
  }

  const hasValidEnglishFallback = Boolean(fb.englishClaims && fb.englishClaims.length > 0);
  if (fb.suppressUnreviewedContent) {
    const sec = document.createElement('section');
    sec.className = 'answer-claims';
    sec.setAttribute('data-fallback-mode', hasValidEnglishFallback ? 'english' : 'suppressed');
    const h3 = document.createElement('h3');
    h3.textContent = t.claimsTitle;
    sec.appendChild(h3);

    if (hasValidEnglishFallback) {
      const note = document.createElement('p');
      note.className = 'fallback-source-note';
      note.textContent = t.fallbackEnglishClaimsNote;
      sec.appendChild(note);

      const ul = document.createElement('ul');
      ul.className = 'claims-list';
      ul.setAttribute('lang', 'en');
      fb.englishClaims.forEach((claim) => {
        ul.appendChild(createClaimItem(claim, 'en', onCitationClick));
      });
      sec.appendChild(ul);
    } else {
      const notice = document.createElement('p');
      notice.className = 'suppressed-claims-notice';
      notice.setAttribute('role', 'status');
      notice.textContent = t.suppressedClaimNotice;
      sec.appendChild(notice);
    }
    container.appendChild(sec);
  } else if (answer.claims && answer.claims.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-claims';
    const h3 = document.createElement('h3');
    h3.textContent = t.claimsTitle;
    sec.appendChild(h3);

    const ul = document.createElement('ul');
    ul.className = 'claims-list';
    answer.claims.forEach((claim) => {
      ul.appendChild(createClaimItem(claim, lang, onCitationClick));
    });
    sec.appendChild(ul);
    container.appendChild(sec);
  }

  if (limitations.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-limitations';
    const h3 = document.createElement('h3');
    h3.textContent = t.limitationsTitle;
    sec.appendChild(h3);

    const ul = document.createElement('ul');
    limitations.forEach((lim) => {
      if (ALL_UNREVIEWED_FALLBACK_BANNERS.includes(lim)) return;
      const li = document.createElement('li');
      li.textContent = lim;
      ul.appendChild(li);
    });
    sec.appendChild(ul);
    container.appendChild(sec);
  }

  if (answer.evidence && answer.evidence.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-evidence-sources';
    const h3 = document.createElement('h3');
    h3.textContent = hasPendingEvidence ? t.evidenceTitlePending : t.evidenceTitleCited;
    sec.appendChild(h3);

    answer.evidence.forEach((passage) => {
      sec.appendChild(createEvidenceCard(passage, lang));
    });
    container.appendChild(sec);
  }

  return container;
}

/**
 * Renders a ReferralPacket summary keeping evidence_ids invariant in Latin script.
 * @param {Object} packet - ReferralPacket conforming to sahayak.schema.json#/$defs/ReferralPacket
 * @returns {HTMLElement}
 */
export function renderReferralSummary(packet) {
  const { lang } = resolveSupportedLanguage(packet.language);
  const t = LABELS[lang];

  const box = document.createElement('section');
  box.className = 'referral-summary card';
  box.setAttribute('lang', lang);

  const h3 = document.createElement('h3');
  h3.textContent = t.referralTitle;
  box.appendChild(h3);

  const q = document.createElement('p');
  q.textContent = packet.question;
  box.appendChild(q);

  if (packet.evidence_ids && packet.evidence_ids.length > 0) {
    const idsWrap = document.createElement('div');
    idsWrap.className = 'claim-citations';
    packet.evidence_ids.forEach((eid) => {
      const span = document.createElement('span');
      span.className = 'evidence-id-badge';
      span.textContent = eid;
      idsWrap.appendChild(span);
    });
    box.appendChild(idsWrap);
  }

  if (packet.unresolved_issues && packet.unresolved_issues.length > 0) {
    const sub = document.createElement('h4');
    sub.textContent = t.unresolvedTitle;
    box.appendChild(sub);

    const ul = document.createElement('ul');
    packet.unresolved_issues.forEach((issue) => {
      const li = document.createElement('li');
      li.textContent = issue;
      ul.appendChild(li);
    });
    box.appendChild(ul);
  }

  return box;
}
