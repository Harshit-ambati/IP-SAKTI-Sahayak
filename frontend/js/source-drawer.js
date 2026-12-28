/**
 * source-drawer.js — Accessible Source-View Drawer (Task A-02 / D-02 §3)
 *
 * Implements Deepshika's D-02 accessible source drawer specification:
 * - role="dialog", aria-modal="true", aria-labelledby, aria-describedby
 * - Tab / Shift+Tab focus trap inside .source-drawer-panel + Escape/backdrop close
 * - Marks background landmarks inert while open; restores focus to trigger on close
 * - Strict EvidencePassage / SourceRecord field display (no fabricated corpus_version)
 * - Public UI Availability Gate:
 *     * Live mode (!isMockMode()): withholds excerpt unless review_status === "approved" && !is_synthetic
 *     * Mock mode (isMockMode()): preserves clearly marked synthetic preview with gate banner
 */

import { isMockMode } from "./api.js";

let _lastTrigger = null;

function setBackgroundInert(isInert) {
  document
    .querySelectorAll(".synthetic-banner, header.site-header, nav.site-nav, main#main, footer.site-footer")
    .forEach((el) => {
      el.inert = isInert;
      if (isInert) {
        el.setAttribute("aria-hidden", "true");
      } else {
        el.removeAttribute("aria-hidden");
      }
    });
}

function getFocusableElements(container) {
  const selector = [
    'button:not([disabled]):not([hidden])',
    'a[href]:not([aria-disabled="true"]):not([hidden])',
    'input:not([disabled]):not([hidden])',
    'select:not([disabled]):not([hidden])',
    'textarea:not([disabled]):not([hidden])',
    '[tabindex]:not([tabindex="-1"]):not([hidden])',
  ].join(", ");
  return Array.from(container.querySelectorAll(selector)).filter(
    (el) => el.offsetParent !== null || el === document.activeElement
  );
}

function handleDrawerKeydown(e) {
  const overlay = document.getElementById("source-modal");
  if (!overlay || overlay.hidden) return;

  if (e.key === "Escape") {
    e.preventDefault();
    closeSourceDrawer();
    return;
  }

  if (e.key === "Tab") {
    const panel = overlay.querySelector(".source-drawer-panel");
    const focusables = getFocusableElements(panel);
    if (focusables.length === 0) {
      e.preventDefault();
      panel.focus();
      return;
    }
    const first = focusables[0];
    const last = focusables[focusables.length - 1];
    if (e.shiftKey) {
      if (document.activeElement === first || document.activeElement === panel) {
        e.preventDefault();
        last.focus();
      }
    } else if (document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }
}

function ensureDrawerDom() {
  let overlay = document.getElementById("source-modal");
  if (overlay) return overlay;

  overlay = document.createElement("div");
  overlay.id = "source-modal";
  overlay.className = "source-drawer-overlay";
  overlay.setAttribute("role", "dialog");
  overlay.setAttribute("aria-modal", "true");
  overlay.setAttribute("aria-labelledby", "source-dialog-title");
  overlay.setAttribute("aria-describedby", "source-dialog-desc");
  overlay.hidden = true;

  overlay.innerHTML = `
    <div class="source-drawer-panel" tabindex="-1">
      <header class="source-drawer-header">
        <div class="source-header-titles">
          <span class="source-id-badge font-mono" id="drawer-source-id">—</span>
          <h2 id="source-dialog-title" class="source-title">—</h2>
        </div>
        <button type="button" class="source-close-btn" id="drawer-close-btn" aria-label="Close statutory source reference panel">
          <span aria-hidden="true">&times;</span>
        </button>
      </header>

      <div id="drawer-gate-notice" class="disclaimer-box mt-2" role="note" hidden></div>

      <section class="source-meta-grid" id="source-dialog-desc">
        <div class="meta-item">
          <span class="meta-label" id="drawer-lbl-locator">Provision Locator</span>
          <span class="meta-value font-mono" id="drawer-locator">—</span>
        </div>
        <div class="meta-item">
          <span class="meta-label" id="drawer-lbl-passage">Passage ID</span>
          <span class="meta-value font-mono" id="drawer-passage-id">—</span>
        </div>
        <div class="meta-item">
          <span class="meta-label" id="drawer-lbl-jurisdiction">Jurisdiction</span>
          <span class="meta-value" id="drawer-jurisdiction">—</span>
        </div>
        <div class="meta-item">
          <span class="meta-label" id="drawer-lbl-corpus">Corpus Version</span>
          <span class="meta-value font-mono" id="drawer-corpus-version">—</span>
        </div>
        <div class="meta-item full-width">
          <span class="meta-label" id="drawer-lbl-status">Review Status</span>
          <span class="support-badge" id="drawer-review-status">—</span>
        </div>
      </section>

      <section class="source-excerpt-container mt-2">
        <h3 class="section-heading" id="drawer-lbl-excerpt">Passage Excerpt</h3>
        <blockquote class="citation-excerpt" id="drawer-excerpt">—</blockquote>
      </section>

      <div class="mt-3 flex gap-2 flex-wrap" style="justify-content:space-between;">
        <button type="button" class="btn btn-secondary btn-sm" id="drawer-copy-btn">Copy Citation Locator</button>
        <a id="drawer-portal-link" href="#" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">
          Open Official Portal ↗
        </a>
      </div>
      <div id="drawer-copy-status" class="text-sm text-muted mt-1" role="status" aria-live="polite"></div>
    </div>
  `;

  document.body.appendChild(overlay);

  const close = () => closeSourceDrawer();
  overlay.querySelector("#drawer-close-btn").addEventListener("click", close);
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) close();
  });
  document.addEventListener("keydown", handleDrawerKeydown);

  // Mobile bottom-sheet swipe-down-to-dismiss gesture (D-02 §1)
  const panel = overlay.querySelector(".source-drawer-panel");
  let touchStartY = null;
  panel.addEventListener("touchstart", (e) => {
    if (panel.scrollTop === 0 && e.touches.length === 1) {
      touchStartY = e.touches[0].clientY;
    } else {
      touchStartY = null;
    }
  }, { passive: true });
  panel.addEventListener("touchend", (e) => {
    if (touchStartY !== null && e.changedTouches.length === 1) {
      const deltaY = e.changedTouches[0].clientY - touchStartY;
      if (deltaY > 80) close();
    }
    touchStartY = null;
  }, { passive: true });

  overlay.querySelector("#drawer-copy-btn").addEventListener("click", async () => {
    const srcId = overlay.querySelector("#drawer-source-id").textContent;
    const passId = overlay.querySelector("#drawer-passage-id").textContent;
    const locator = overlay.querySelector("#drawer-locator").textContent;
    const text = `${srcId} | ${passId} | ${locator}`;
    const statusEl = overlay.querySelector("#drawer-copy-status");
    const activeLang = overlay.dataset.drawerLang || document.documentElement.lang || "en";
    const isHi = activeLang === "hi";
    const isTe = activeLang === "te";
    try {
      await navigator.clipboard.writeText(text);
      statusEl.textContent = isHi
        ? `कॉपी किया गया: ${text}`
        : isTe
          ? `కాపీ చేయబడింది: ${text}`
          : `Copied: ${text}`;
    } catch (_) {
      statusEl.textContent = text;
    }
  });

  return overlay;
}

function getDrawerLabels(lang = "en") {
  const isHi = lang === "hi";
  const isTe = lang === "te";
  return {
    effLang: isHi ? "hi" : isTe ? "te" : "en",
    isHi,
    isTe,
    closeAria: isHi
      ? "वैधानिक स्रोत पैनल बंद करें"
      : isTe
        ? "చట్టపరమైన మూల ప్యానెల్ మూసివేయండి"
        : "Close statutory source reference panel",
    locator: isHi
      ? "प्रावधान स्थान (Locator)"
      : isTe
        ? "నిబంధన స్థానం (Provision Locator)"
        : "Provision Locator",
    passage: isHi
      ? "पैराग्राफ़ ID"
      : isTe
        ? "పేరా గుర్తింపు (Passage ID)"
        : "Passage ID",
    jurisdiction: isHi
      ? "न्यायक्षेत्र (Jurisdiction)"
      : isTe
        ? "చట్టపరమైన అధికార పరిధి (Jurisdiction)"
        : "Jurisdiction",
    corpus: isHi
      ? "कॉर्पस संस्करण"
      : isTe
        ? "కార్పస్ వెర్షన్ (Corpus Version)"
        : "Corpus Version",
    status: isHi
      ? "समीक्षा स्थिति"
      : isTe
        ? "సమీక్ష స్థితి (Review Status)"
        : "Review Status",
    excerpt: isHi
      ? "उद्धृत अंश"
      : isTe
        ? "కార్పస్ పాఠ్య సారాంశం"
        : "Passage Excerpt",
    copyBtn: isHi
      ? "उद्धरण कॉपी करें"
      : isTe
        ? "సైటేషన్ లొకేటర్ కాపీ చేయండి"
        : "Copy Citation Locator",
    portalBtn: isHi
      ? "आधिकारिक पोर्टल खोलें ↗"
      : isTe
        ? "అధికారిక పోర్టల్ తెరవండి ↗"
        : "Open Official Portal ↗",
  };
}

function applyDrawerLabels(overlay, lang = "en") {
  const labels = getDrawerLabels(lang);
  overlay.dataset.drawerLang = labels.effLang;
  overlay.querySelector("#drawer-close-btn").setAttribute("aria-label", labels.closeAria);
  overlay.querySelector("#drawer-lbl-locator").textContent = labels.locator;
  overlay.querySelector("#drawer-lbl-passage").textContent = labels.passage;
  overlay.querySelector("#drawer-lbl-jurisdiction").textContent = labels.jurisdiction;
  overlay.querySelector("#drawer-lbl-corpus").textContent = labels.corpus;
  overlay.querySelector("#drawer-lbl-status").textContent = labels.status;
  overlay.querySelector("#drawer-lbl-excerpt").textContent = labels.excerpt;
  overlay.querySelector("#drawer-copy-btn").textContent = labels.copyBtn;
  overlay.querySelector("#drawer-portal-link").textContent = labels.portalBtn;
  return labels;
}

export function isApprovedPublicEvidence(item) {
  const status = item?.review_status || item?.verification_status || "pending";
  return status === "approved" && item?.is_synthetic !== true;
}

export function openSourceDrawer(item, lang = "en", triggerEl = null, { mockMode = isMockMode() } = {}) {
  _lastTrigger = triggerEl || document.activeElement;
  const overlay = ensureDrawerDom();
  const { isHi, isTe } = applyDrawerLabels(overlay, lang);

  const sourceId = item.source_id || "—";
  const passageId = item.passage_id || "—";
  const title = item.source_title || item.document_title || item.title || "—";
  const locator = item.locator || "—";
  const jurisdiction = item.jurisdiction || (item.topic ? `Topic: ${item.topic}` : "—");
  // Never fabricate a corpus_version when absent on SourceRecord / EvidencePassage
  const corpusVersion = item.corpus_version || "—";
  const reviewStatus = item.review_status || item.verification_status || "pending";
  const rawExcerpt = item.text || item.paraphrased_content || item.review_note || "—";
  const url = String(item.source_url || item.official_url || "").trim();

  const approvedPublic = isApprovedPublicEvidence(item);
  const withholdExcerpt = !mockMode && !approvedPublic;

  overlay.querySelector("#drawer-source-id").textContent = sourceId;
  overlay.querySelector("#drawer-passage-id").textContent = passageId;
  overlay.querySelector("#source-dialog-title").textContent = title;
  overlay.querySelector("#drawer-locator").textContent = locator;
  overlay.querySelector("#drawer-jurisdiction").textContent = jurisdiction;
  overlay.querySelector("#drawer-corpus-version").textContent = corpusVersion;
  overlay.querySelector("#drawer-excerpt").textContent = withholdExcerpt
    ? (isHi
        ? "कॉर्पस अंश औपचारिक सक्रियण समीक्षा तक लंबित है; स्वीकृति तक पाठ प्रदर्शित नहीं किया जा सकता।"
        : isTe
          ? "కార్పస్ పాఠ్యం అధికారిక ఆమోద సమీక్ష వరకు పెండింగ్‌లో ఉంది; ఆమోదం వరకు పాఠ్యం చూపబడదు."
          : "Corpus passage pending formal activation review or synthetic; excerpt withheld until approved.")
    : rawExcerpt;
  overlay.querySelector("#drawer-copy-status").textContent = "";
  overlay.querySelector("#drawer-copy-btn").disabled = false;

  const statusBadge = overlay.querySelector("#drawer-review-status");
  const gateNotice = overlay.querySelector("#drawer-gate-notice");
  if (approvedPublic) {
    statusBadge.textContent = isHi
      ? "समीक्षित एवं स्वीकृत (Approved)"
      : isTe
        ? "సమీక్షించబడింది & ఆమోదించబడింది (Approved)"
        : "Reviewed & Approved";
    statusBadge.className = "support-badge supported";
    gateNotice.hidden = true;
  } else if (
    /out_of_scope|quarantined|404|superseded|omitted|excluded|rejected|stale/i.test(String(reviewStatus))
  ) {
    statusBadge.textContent = isHi
      ? `बहिष्कृत / संगरोधित / संशोधित (${reviewStatus})`
      : isTe
        ? `మినహాయించబడింది / క్వారంటైన్ / రద్దు (${reviewStatus})`
        : `Excluded / Quarantined / Superseded (${reviewStatus})`;
    statusBadge.className = "support-badge insufficient";
    gateNotice.hidden = false;
    gateNotice.textContent = isHi
      ? "कॉर्पस नियामक सीमा: यह अभिलेख सक्रिय उत्तर सूचकांक से बहिष्कृत, संगरोधित या संशोधित है।"
      : isTe
        ? "కార్పస్ పరిమితి గమనిక: ఈ రికార్డు చురుకైన సమాధాన సూచిక నుండి మినహాయించబడింది, క్వారంటైన్ చేయబడింది లేదా రద్దు చేయబడింది."
        : "Corpus Safety Gate: this record is excluded, quarantined, unverified, or superseded and must not be served as current-law answer evidence.";
  } else {
    statusBadge.textContent = isHi
      ? `सक्रियण लंबित / सिंथेटिक (${reviewStatus})`
      : isTe
        ? `యాక్టివేషన్ పెండింగ్ / సింథటిక్ (${reviewStatus})`
        : `Pending Activation / Synthetic (${reviewStatus})`;
    statusBadge.className = "support-badge partial";
    gateNotice.hidden = false;
    gateNotice.textContent = withholdExcerpt
      ? (isHi
          ? "सार्वजनिक UI उपलब्धता गेट: यह अंश स्वीकृत गैर-सिंथेटिक साक्ष्य नहीं है, इसलिए पाठ रोक दिया गया है।"
          : isTe
            ? "పబ్లిక్ UI లభ్యత ద్వారం: ఆమోదించని లేదా సింథటిక్ రికార్డు కావడంతో పాఠ్యం నిలిపివేయబడింది."
            : "Public UI Availability Gate: non-approved or synthetic record; excerpt withheld in live mode.")
      : (isHi
          ? "कॉर्पस सक्रियण या सिंथेटिक स्थिति: यह अंश औपचारिक रूप से स्वीकृत उत्तर साक्ष्य नहीं है।"
          : isTe
            ? "కార్పస్ పాఠ్యం యాక్టివేషన్ పెండింగ్ లేదా సింథటిక్ నమూనా మాత్రమే: అధికారిక ఆమోదిత సాక్ష్యం కాదు."
            : "Corpus passage pending formal activation or synthetic fixture: not approved legal-answer evidence.");
  }

  const portalLink = overlay.querySelector("#drawer-portal-link");
  const statusEl = overlay.querySelector("#drawer-copy-status");
  const hasValidPortalUrl = /^https?:\/\//i.test(url) && !url.includes("example.invalid");
  if (withholdExcerpt || !hasValidPortalUrl) {
    portalLink.setAttribute("aria-disabled", "true");
    portalLink.href = "#";
    portalLink.onclick = (e) => {
      e.preventDefault();
      statusEl.textContent = isHi
        ? "इस रिकॉर्ड के लिए कोई सक्रिय आधिकारिक पोर्टल लिंक उपलब्ध नहीं है।"
        : isTe
          ? "ఈ రికార్డుకు చురుకైన అధికారిక పోర్టల్ లింక్ అందుబాటులో లేదు."
          : "No active official portal link available for this record.";
    };
  } else {
    portalLink.removeAttribute("aria-disabled");
    portalLink.href = url;
    portalLink.onclick = null;
  }

  setBackgroundInert(true);
  overlay.hidden = false;
  overlay.querySelector("#drawer-close-btn").focus();
}

export function openUnavailableSourceDrawer(passageId, reason, lang = "en", triggerEl = null) {
  _lastTrigger = triggerEl || document.activeElement;
  const overlay = ensureDrawerDom();
  const { isHi, isTe } = applyDrawerLabels(overlay, lang);

  const fallbackReason = isHi
    ? "उद्धृत पैराग्राफ़ वर्तमान न्यायक्षेत्र में उपलब्ध या सक्रिय नहीं है।"
    : isTe
      ? "ఉదహరించబడిన పేరా ప్రస్తుత అధికార పరిధిలో అందుబాటులో లేదా సక్రియంగా లేదు."
      : "The cited passage could not be resolved within the active answer jurisdiction.";
  const displayReason = reason || fallbackReason;

  overlay.querySelector("#drawer-source-id").textContent = "UNAVAILABLE";
  overlay.querySelector("#drawer-passage-id").textContent = passageId || "—";
  overlay.querySelector("#source-dialog-title").textContent = isHi
    ? "साक्ष्य उपलब्ध नहीं है"
    : isTe
      ? "ఉదహరించిన ఆధారం అందుబాటులో లేదు"
      : "Cited Passage Unavailable";
  overlay.querySelector("#drawer-locator").textContent = "—";
  overlay.querySelector("#drawer-jurisdiction").textContent = "—";
  overlay.querySelector("#drawer-corpus-version").textContent = "—";
  overlay.querySelector("#drawer-excerpt").textContent = displayReason;
  overlay.querySelector("#drawer-copy-status").textContent = "";
  overlay.querySelector("#drawer-copy-btn").disabled = true;

  const statusBadge = overlay.querySelector("#drawer-review-status");
  statusBadge.textContent = isHi
    ? "अनुपलब्ध (Unavailable)"
    : isTe
      ? "అందుబాటులో లేదు (Unavailable)"
      : "Unavailable";
  statusBadge.className = "support-badge insufficient";

  const gateNotice = overlay.querySelector("#drawer-gate-notice");
  gateNotice.hidden = false;
  gateNotice.textContent = displayReason;

  const portalLink = overlay.querySelector("#drawer-portal-link");
  portalLink.setAttribute("aria-disabled", "true");
  portalLink.href = "#";
  portalLink.onclick = (e) => e.preventDefault();

  setBackgroundInert(true);
  overlay.hidden = false;
  overlay.querySelector("#drawer-close-btn").focus();
}

export function closeSourceDrawer() {
  const overlay = document.getElementById("source-modal");
  if (!overlay) return;
  overlay.hidden = true;
  setBackgroundInert(false);
  if (_lastTrigger && typeof _lastTrigger.focus === "function") {
    _lastTrigger.focus();
  }
}
