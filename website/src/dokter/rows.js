// Entries as rows the pages show (text only), grouped by visit.
import { VITALS, BP_CODE, DATE_FIELD, CORRECTION_URL } from "./entries.js";

const KIND = { Condition: "Diagnosis", Observation: "Tanda vital", MedicationRequest: "Resep",
  CarePlan: "Saran dokter", ClinicalImpression: "Catatan klinis" };
const VER = { confirmed: "pasti", provisional: "sementara" };
const UNIT = { "/min": "/menit", Cel: "°C", "%": "%", cm: "cm", kg: "kg" };

function isError(r) {
  if (r.resourceType === "Condition") return r.verificationStatus?.coding?.[0]?.code === "entered-in-error";
  return r.status === "entered-in-error";
}

function textOf(r) {
  switch (r.resourceType) {
    case "Condition": {
      const c = r.code?.coding?.[0] ?? {};
      const v = VER[r.verificationStatus?.coding?.[0]?.code];
      return `${c.code} ${c.display ?? ""}`.trim() + (v ? ` (${v})` : "");
    }
    case "Observation": {
      const code = r.code?.coding?.[0]?.code;
      if (code === BP_CODE) {
        const [s, d] = (r.component ?? []).map((c) => c.valueQuantity?.value);
        return `Tekanan darah ${s}/${d} mmHg`;
      }
      const v = VITALS.find((x) => x.code === code);
      const q = r.valueQuantity ?? {};
      const unit = UNIT[q.code] ?? q.code ?? "";
      return `${v?.label ?? code} ${q.value}${unit === "%" || unit === "°C" || unit === "/menit" ? "" : " "}${unit}`;
    }
    case "MedicationRequest": {
      const dose = r.dosageInstruction?.[0]?.text;
      return dose ? `${r.medicationCodeableConcept?.text} — ${dose}` : r.medicationCodeableConcept?.text ?? "";
    }
    case "CarePlan": return r.description ?? "";
    case "ClinicalImpression": return r.summary ?? "";
    default: return "";
  }
}

export function entryRow(r) {
  const corr = (r.extension ?? []).find((e) => e.url === CORRECTION_URL);
  return {
    ref: `${r.resourceType}/${r.id}`,
    kind: KIND[r.resourceType] ?? r.resourceType,
    text: textOf(r),
    when: r[DATE_FIELD[r.resourceType]] ?? "",
    error: isError(r),
    correctionOf: corr?.valueReference?.reference ?? null,
  };
}

export function byVisit(encounters, resources) {
  return [...encounters]
    .sort((a, b) => (b.period?.start ?? "").localeCompare(a.period?.start ?? ""))
    .map((encounter) => ({
      encounter,
      entries: resources
        .filter((r) => r.encounter?.reference === `Encounter/${encounter.id}`)
        .map(entryRow)
        .sort((a, b) => a.when.localeCompare(b.when)),
    }));
}
