/**
 * validate.js — intake form validation for IP-SAKTI Sahayak
 *
 * Validates form shape only (matching Su-01 Intake & AnswerRequest constraints)
 * with trilingual validation feedback ('en', 'hi', 'te').
 * Backend validates all business and legal rules.
 * Do NOT add legal decision rules here.
 */
import { getStrings } from "./strings.js";

export function validateIntakeForm(fd, lang = "en") {
  const t = getStrings(lang || fd.language || "en");
  const errors = {};

  if (!fd.jurisdiction || !["India", "International"].includes(fd.jurisdiction)) {
    errors.jurisdiction = t.intake_validation_required;
  }

  if (!fd.language) {
    errors.language = t.intake_validation_required;
  }

  const title = (fd.formulation_title || "").trim();
  if (!title || title.length < 2) {
    errors.formulation_title = t.intake_validation_title_min;
  } else if (title.length > 200) {
    errors.formulation_title = t.intake_validation_title_max;
  }

  const ingredients = (fd.ingredients_raw || "")
    .split(/[\n,]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (ingredients.length === 0) {
    errors.ingredients = t.intake_validation_ingredients;
  }

  const desc = (fd.description || "").trim();
  if (!desc) {
    errors.description = t.intake_validation_description_req;
  } else if (desc.length < 20) {
    errors.description = t.intake_validation_description_min;
  } else if (desc.length > 1000) {
    errors.description = t.intake_validation_description_max;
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
