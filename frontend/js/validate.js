/**
 * validate.js — intake form validation for A-01 skeleton
 *
 * Validates form shape only (matching Su-01 Intake & AnswerRequest constraints).
 * Backend validates all business and legal rules.
 * Do NOT add legal decision rules here.
 */

export function validateIntakeForm(fd) {
  const errors = {};

  if (!fd.jurisdiction || !["India", "International"].includes(fd.jurisdiction)) {
    errors.jurisdiction = "Please select a jurisdiction (India or International).";
  }

  if (!fd.language) {
    errors.language = "Please select a preferred language.";
  }

  const title = (fd.formulation_title || "").trim();
  if (!title || title.length < 2) {
    errors.formulation_title = "Please provide a formulation title (at least 2 characters).";
  } else if (title.length > 200) {
    errors.formulation_title = `Title is too long (${title.length}/200 characters).`;
  }

  const ingredients = (fd.ingredients_raw || "")
    .split(/[\n,]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (ingredients.length === 0) {
    errors.ingredients = "Please list at least one ingredient.";
  }

  const desc = (fd.description || "").trim();
  if (!desc) {
    errors.description = "Please provide a specific IP or regulatory question.";
  } else if (desc.length < 20) {
    errors.description = "Please provide at least 20 characters.";
  } else if (desc.length > 1000) {
    errors.description = `Too long (${desc.length}/1000 characters). Please shorten it.`;
  }

  return { valid: Object.keys(errors).length === 0, errors };
}

/**
 * Returns human-readable descriptions of classification facts that are still
 * unresolved ("unspecified" / "unknown"). Used to gate live /api/v1/classify
 * calls while the backend Intake schema coerces omitted booleans to false.
 */
export function getUnresolvedClassificationFacts(intakePayload, rawFacts = {}) {
  const unresolved = [];
  if (!intakePayload?.intended_use || intakePayload.intended_use === "unspecified") {
    unresolved.push("Primary intended use is unspecified.");
  }
  const factLabels = {
    external_application_only: "External topical application only",
    claims_disease_treatment: "Therapeutic or disease-treatment claims",
    claims_disease_cure: "Disease prevention or cure claims",
    has_novel_ingredient: "Novel, synthetic, or non-classical ingredients",
    standardized_fraction: "Purified standardized fraction (>= 4 markers)",
    is_proprietary_branded: "Explicitly branded proprietary ASU formula",
  };
  for (const [key, label] of Object.entries(factLabels)) {
    if (typeof intakePayload?.[key] !== "boolean" || rawFacts[key] === "unknown") {
      unresolved.push(`${label} is unknown / not specified.`);
    }
  }
  return unresolved;
}
