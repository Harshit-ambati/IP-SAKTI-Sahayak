/**
 * multilingual.js
 * Frontend Multilingual Integration & Hindi Display Engine for IP-SAKTI Sahayak (Task D-03).
 *
 * Handoff component for Akshay (Tasks A-02/A-03):
 * - Language state management ('en' | 'hi').
 * - 100% Citation Parity preservation: keeps passage_ids, source_ids, and locators strictly unchanged in Latin notation.
 * - Dual-script presentation for statutory entities (e.g. "Ayurveda Aahara (आयुर्वेद आहार)").
 * - Safe dynamic translation fallback banner injection when an unreviewed statutory term or provision is detected.
 *
 * Author: Deepshika Palepu (Multilingual experience, terminology, and translation quality)
 */

export const UNREVIEWED_FALLBACK_BANNER_HI = "इस प्रावधान का अनुवाद समीक्षाधीन है। कृपया मूल अंग्रेज़ी पाठ और आधिकारिक स्रोत देखें।";
export const UNREVIEWED_FALLBACK_BANNER_EN = "Translation of this statutory provision is unreviewed; please refer to the original English text and official sources.";

/**
 * Renders an evidence passage drawer element keeping locators and anchors immutable.
 * @param {Object} passage - EvidencePassage object conforming to sahayak.schema.json
 * @param {string} lang - 'en' or 'hi'
 * @returns {HTMLElement}
 */
export function createEvidenceCard(passage, lang = 'en') {
  const card = document.createElement('div');
  card.className = 'evidence-card';
  card.id = `evidence-${passage.passage_id}`;
  card.setAttribute('data-passage-id', passage.passage_id);
  card.setAttribute('data-source-id', passage.source_id);

  const header = document.createElement('div');
  header.className = 'evidence-header';

  // ID_IMMUTABLE: passage_id and source_id must remain Latin alphanumeric
  const pidBadge = document.createElement('span');
  pidBadge.className = 'evidence-id-badge';
  pidBadge.textContent = passage.passage_id;

  const sidBadge = document.createElement('span');
  sidBadge.className = 'evidence-source-id';
  sidBadge.textContent = passage.source_id;

  // NUMBER_IMMUTABLE: locator (e.g. "Section 3(p)", "Rule 2(eb)")
  const locatorSpan = document.createElement('span');
  locatorSpan.className = 'evidence-locator';
  locatorSpan.textContent = passage.locator;

  // Review Status Badge
  const statusBadge = document.createElement('span');
  statusBadge.className = `evidence-status-badge status-${passage.review_status}`;
  statusBadge.setAttribute('data-status', passage.review_status);
  if (passage.review_status === 'approved') {
    statusBadge.textContent = lang === 'hi' ? 'समीक्षित एवं स्वीकृत (Approved)' : 'Reviewed & Approved';
  } else if (passage.review_status === 'pending') {
    statusBadge.textContent = lang === 'hi' ? 'प्रदर्शनात्मक - सक्रियण लंबित (Pending)' : 'Demonstration Only - Pending Activation';
  } else if (passage.review_status === 'stale') {
    statusBadge.textContent = lang === 'hi' ? 'संशोधन लंबित / पुराना (Stale)' : 'Superseded / Amendment Pending';
  } else if (passage.review_status === 'rejected') {
    statusBadge.textContent = lang === 'hi' ? 'कॉर्पस से अस्वीकृत (Rejected)' : 'Rejected from Corpus';
  }

  header.appendChild(pidBadge);
  header.appendChild(sidBadge);
  header.appendChild(locatorSpan);
  header.appendChild(statusBadge);

  const titleEl = document.createElement('h4');
  titleEl.className = 'evidence-title';
  const link = document.createElement('a');
  link.href = passage.source_url;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  link.textContent = passage.source_title;
  titleEl.appendChild(link);

  const excerpt = document.createElement('blockquote');
  excerpt.className = 'evidence-excerpt';
  excerpt.textContent = passage.text;

  card.appendChild(header);
  card.appendChild(titleEl);
  card.appendChild(excerpt);

  return card;
}

/**
 * Renders a single claim item with clickable citation pills.
 * @param {Object} claim - Claim object with text and evidence_ids
 * @param {string} lang - 'en' or 'hi'
 * @param {Function} onCitationClick - Callback when a citation pill is clicked
 * @returns {HTMLElement}
 */
export function createClaimItem(claim, lang = 'en', onCitationClick = null) {
  const li = document.createElement('li');
  li.className = 'claim-item';

  const textSpan = document.createElement('span');
  textSpan.className = 'claim-text';
  textSpan.textContent = claim.text;
  li.appendChild(textSpan);

  const citationsSpan = document.createElement('span');
  citationsSpan.className = 'claim-citations';

  (claim.evidence_ids || []).forEach(eid => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'citation-pill';
    btn.setAttribute('data-passage-id', eid);
    btn.setAttribute('aria-label', lang === 'hi' ? `साक्ष्य उद्धरण देखें ${eid}` : `View citation ${eid}`);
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
 * Renders the entire AnswerResult container.
 * @param {Object} answer - AnswerResult conforming to sahayak.schema.json
 * @param {Function} onCitationClick - Optional callback for drawer focus
 * @returns {HTMLElement}
 */
export function renderAnswerResult(answer, onCitationClick = null) {
  const container = document.createElement('article');
  const lang = answer.language || 'en';
  container.className = 'answer-container';
  container.setAttribute('lang', lang);
  container.setAttribute('data-route', answer.route);
  container.setAttribute('data-jurisdiction', answer.jurisdiction);

  // Check for unreviewed dynamic translation limitation banner
  const limitations = answer.limitations || [];
  const hasUnreviewedFallback = limitations.some(
    lim => lim.includes(UNREVIEWED_FALLBACK_BANNER_HI) || lim.includes(UNREVIEWED_FALLBACK_BANNER_EN)
  );

  if (hasUnreviewedFallback) {
    const banner = document.createElement('aside');
    banner.className = 'safety-fallback-banner alert-warning';
    banner.setAttribute('role', 'alert');
    banner.setAttribute('aria-live', 'polite');

    const icon = document.createElement('span');
    icon.className = 'alert-icon';
    icon.setAttribute('aria-hidden', 'true');
    icon.textContent = '⚠️ ';

    const msg = document.createElement('strong');
    msg.className = 'alert-text';
    msg.textContent = lang === 'hi' ? UNREVIEWED_FALLBACK_BANNER_HI : UNREVIEWED_FALLBACK_BANNER_EN;

    banner.appendChild(icon);
    banner.appendChild(msg);
    container.appendChild(banner);
  }

  // Demonstration / Pending Activation Banner
  const hasPendingEvidence = (answer.evidence || []).some(ep => ep.review_status === 'pending');
  if (hasPendingEvidence) {
    const demoNotice = document.createElement('aside');
    demoNotice.className = 'demonstration-pending-notice alert-info';
    demoNotice.setAttribute('role', 'status');
    demoNotice.setAttribute('aria-live', 'polite');

    const demoIcon = document.createElement('span');
    demoIcon.className = 'alert-icon';
    demoIcon.setAttribute('aria-hidden', 'true');
    demoIcon.textContent = 'ℹ️ ';

    const demoMsg = document.createElement('strong');
    demoMsg.className = 'alert-text';
    demoMsg.textContent = lang === 'hi'
      ? '[प्रदर्शनात्मक नमूना - कॉर्पस सक्रियण लंबित] उद्धृत प्रावधान असक्रिय कॉर्पस अंशों (review_status: pending) से हैं। ये केवल बहुभाषी लेआउट और अनुवाद समतुल्यता परीक्षण हेतु हैं और स्वीकृत उत्तर साक्ष्य नहीं हैं।'
      : '[DEMONSTRATION FIXTURE - PENDING CORPUS ACTIVATION] The cited provisions below are from unactivated corpus excerpts (review_status: pending). They illustrate multilingual layout and translation parity only and do not constitute approved answer evidence.';

    demoNotice.appendChild(demoIcon);
    demoNotice.appendChild(demoMsg);
    container.appendChild(demoNotice);
  }

  // Assumptions
  if (answer.assumptions && answer.assumptions.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-assumptions';
    const h3 = document.createElement('h3');
    h3.textContent = lang === 'hi' ? 'अनुमान और प्रारंभिक संदर्भ' : 'Assumptions & Scope';
    sec.appendChild(h3);

    const ul = document.createElement('ul');
    answer.assumptions.forEach(assump => {
      const li = document.createElement('li');
      li.textContent = assump;
      ul.appendChild(li);
    });
    sec.appendChild(ul);
    container.appendChild(sec);
  }

  // Claims
  if (answer.claims && answer.claims.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-claims';
    const h3 = document.createElement('h3');
    h3.textContent = lang === 'hi' ? 'साक्ष्य-समर्थित निष्कर्ष' : 'Evidence-Supported Findings';
    sec.appendChild(h3);

    const ul = document.createElement('ul');
    ul.className = 'claims-list';
    answer.claims.forEach(claim => {
      ul.appendChild(createClaimItem(claim, lang, onCitationClick));
    });
    sec.appendChild(ul);
    container.appendChild(sec);
  }

  // Limitations
  if (limitations.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-limitations';
    const h3 = document.createElement('h3');
    h3.textContent = lang === 'hi' ? 'वैधानिक सीमाएं और अस्वीकरण' : 'Statutory Limitations & Disclaimers';
    sec.appendChild(h3);

    const ul = document.createElement('ul');
    limitations.forEach(lim => {
      if (lim === UNREVIEWED_FALLBACK_BANNER_HI || lim === UNREVIEWED_FALLBACK_BANNER_EN) {
        return; // Avoid duplicating top alert banner
      }
      const li = document.createElement('li');
      li.textContent = lim;
      ul.appendChild(li);
    });
    sec.appendChild(ul);
    container.appendChild(sec);
  }

  // Evidence Drawer / Passages List
  if (answer.evidence && answer.evidence.length > 0) {
    const sec = document.createElement('section');
    sec.className = 'answer-evidence-sources';
    const h3 = document.createElement('h3');
    if (hasPendingEvidence) {
      h3.textContent = lang === 'hi'
        ? 'प्रदर्शनात्मक वैधानिक प्रावधान (सक्रियण लंबित)'
        : 'Demonstration Statutory Provisions (Pending Activation)';
    } else {
      h3.textContent = lang === 'hi'
        ? 'उद्धृत वैधानिक प्रावधान एवं संधियां (Cited Provisions)'
        : 'Cited Statutory Provisions & Treaties';
    }
    sec.appendChild(h3);

    answer.evidence.forEach(passage => {
      sec.appendChild(createEvidenceCard(passage, lang));
    });
    container.appendChild(sec);
  }

  return container;
}
