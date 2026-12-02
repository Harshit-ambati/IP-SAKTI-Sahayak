/**
 * source-filter.js — Shared filtering for sources and passages (Task A-03)
 *
 * Applies jurisdiction, topic, and keyword search consistently across both
 * SourceRecord[] and EvidencePassage[] using source_id linkage.
 */

export function filterSourcesAndPassages(sources, passages, { jurisdiction = "ALL", topic = "ALL", query = "" } = {}) {
  const q = (query || "").trim().toLowerCase();
  const sourceById = new Map((sources || []).map((s) => [s.source_id, s]));
  const passagesBySourceId = new Map();
  for (const p of (passages || [])) {
    if (!passagesBySourceId.has(p.source_id)) passagesBySourceId.set(p.source_id, []);
    passagesBySourceId.get(p.source_id).push(p);
  }

  const filteredSources = (sources || []).filter((src) => {
    if (topic !== "ALL" && src.topic !== topic) return false;
    if (jurisdiction !== "ALL") {
      const linked = passagesBySourceId.get(src.source_id) || [];
      if (!linked.some((p) => p.jurisdiction === jurisdiction)) return false;
    }
    if (q) {
      const hay = `${src.source_id} ${src.title} ${src.authority} ${src.topic}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const filteredPassages = (passages || []).filter((p) => {
    if (jurisdiction !== "ALL" && p.jurisdiction !== jurisdiction) return false;
    const parent = sourceById.get(p.source_id);
    if (topic !== "ALL" && parent?.topic !== topic) return false;
    if (q) {
      const hay = `${p.passage_id} ${p.source_id} ${p.document_title} ${p.locator} ${parent?.topic || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  return { filteredSources, filteredPassages };
}

/**
 * Extract the matched EvidencePassage from an H-02 POST /api/v1/provisions/lookup
 * AnswerResult response ({ status: "answered", evidence: [...] }).
 */
export function extractProvisionLookupPassage(res) {
  if (!res) return null;
  if (res.status === "answered" && Array.isArray(res.evidence) && res.evidence.length > 0) {
    const first = res.evidence[0];
    if (first && first.passage_id) return first;
  }
  if (res.passage_id) return res;
  return null;
}
