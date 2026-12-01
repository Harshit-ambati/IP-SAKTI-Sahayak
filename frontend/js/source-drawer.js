/**
 * source-drawer.js — Accessible Source-View Drawer (Task A-02 / D-02 §3)
 *
 * Implements Deepshika's D-02 accessible source drawer specification:
 * - role="dialog", aria-modal="true", aria-labelledby, aria-describedby
 * - Escape key to close + backdrop click to close + focus return to trigger element
 * - Strict EvidencePassage / SourceRecord field display (no invented metadata)
 * - Public UI Availability Gate: highlights non-approved / pending / synthetic status
 * - Copy citation locator button
 */

let _lastTrigger = null;

function escHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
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
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !overlay.hidden) close();
  });

  overlay.querySelector("#drawer-copy-btn").addEventListener("click", async () => {
    const srcId = overlay.querySelector("#drawer-source-id").textContent;
    const passId = overlay.querySelector("#drawer-passage-id").textContent;
    const locator = overlay.querySelector("#drawer-locator").textContent;
    const text = `${srcId} | ${passId} | ${locator}`;
    const statusEl = overlay.querySelector("#drawer-copy-status");
    try {
      await navigator.clipboard.writeText(text);
      statusEl.textContent = `Copied: ${text}`;
    } catch (_) {
      statusEl.textContent = text;
    }
  });

  return overlay;
}

export function openSourceDrawer(item, lang = "en", triggerEl = null) {
  _lastTrigger = triggerEl || document.activeElement;
  const overlay = ensureDrawerDom();
  const isHi = lang === "hi";

  const sourceId = item.source_id || "—";
  const passageId = item.passage_id || "—";
  const title = item.source_title || item.document_title || item.title || "—";
  const locator = item.locator || "—";
  const jurisdiction = item.jurisdiction || "—";
  const corpusVersion = item.corpus_version || "v0.1-synthetic-a02";
  const reviewStatus = item.review_status || item.verification_status || "pending";
  const excerpt = item.text || item.paraphrased_content || item.review_note || "—";
  const url = item.source_url || item.official_url || "#";

  overlay.querySelector("#drawer-source-id").textContent = sourceId;
  overlay.querySelector("#drawer-passage-id").textContent = passageId;
  overlay.querySelector("#source-dialog-title").textContent = title;
  overlay.querySelector("#drawer-locator").textContent = locator;
  overlay.querySelector("#drawer-jurisdiction").textContent = jurisdiction;
  overlay.querySelector("#drawer-corpus-version").textContent = corpusVersion;
  overlay.querySelector("#drawer-excerpt").textContent = excerpt;
  overlay.querySelector("#drawer-copy-status").textContent = "";

  // Labels EN / HI
  overlay.querySelector("#drawer-lbl-locator").textContent = isHi ? "प्रावधान स्थान (Locator)" : "Provision Locator";
  overlay.querySelector("#drawer-lbl-passage").textContent = isHi ? "पैराग्राफ़ ID" : "Passage ID";
  overlay.querySelector("#drawer-lbl-jurisdiction").textContent = isHi ? "न्यायक्षेत्र (Jurisdiction)" : "Jurisdiction";
  overlay.querySelector("#drawer-lbl-corpus").textContent = isHi ? "कॉर्पस संस्करण" : "Corpus Version";
  overlay.querySelector("#drawer-lbl-status").textContent = isHi ? "समीक्षा स्थिति" : "Review Status";
  overlay.querySelector("#drawer-lbl-excerpt").textContent = isHi ? "उद्धृत अंश" : "Passage Excerpt";
  overlay.querySelector("#drawer-copy-btn").textContent = isHi ? "उद्धरण कॉपी करें" : "Copy Citation Locator";
  overlay.querySelector("#drawer-portal-link").textContent = isHi ? "आधिकारिक पोर्टल खोलें ↗" : "Open Official Portal ↗";

  const statusBadge = overlay.querySelector("#drawer-review-status");
  const gateNotice = overlay.querySelector("#drawer-gate-notice");
  if (reviewStatus === "approved") {
    statusBadge.textContent = isHi ? "समीक्षित एवं स्वीकृत (Approved)" : "Reviewed & Approved";
    statusBadge.className = "support-badge supported";
    gateNotice.hidden = true;
  } else {
    statusBadge.textContent = isHi
      ? `सक्रियण लंबित / सिंथेटिक (${reviewStatus})`
      : `Pending Activation / Synthetic (${reviewStatus})`;
    statusBadge.className = "support-badge partial";
    gateNotice.hidden = false;
    gateNotice.textContent = isHi
      ? "कॉर्पस सक्रियण या सिंथेटिक स्थिति: यह अंश औपचारिक रूप से स्वीकृत उत्तर साक्ष्य नहीं है।"
      : "Corpus passage pending formal activation or synthetic fixture: not approved legal-answer evidence.";
  }

  const portalLink = overlay.querySelector("#drawer-portal-link");
  if (!url || url === "#" || url.includes("example.invalid")) {
    portalLink.setAttribute("aria-disabled", "true");
    portalLink.href = "#";
    portalLink.onclick = (e) => {
      e.preventDefault();
      alert(isHi ? "सिंथेटिक प्लेसहोल्डर — कोई वास्तविक बाहरी URL नहीं।" : "Synthetic placeholder — no external URL in mock mode.");
    };
  } else {
    portalLink.removeAttribute("aria-disabled");
    portalLink.href = url;
    portalLink.onclick = null;
  }

  overlay.hidden = false;
  overlay.querySelector(".source-drawer-panel").focus();
}

export function closeSourceDrawer() {
  const overlay = document.getElementById("source-modal");
  if (!overlay) return;
  overlay.hidden = true;
  if (_lastTrigger && typeof _lastTrigger.focus === "function") {
    _lastTrigger.focus();
  }
}
