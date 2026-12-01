// The doctor's entries as FHIR resources (spec D3 to D7, D11, D12). Each
// builder takes the form's values and ctx = { patientRef, encounterRef,
// practitionerRef, now }. Inputs are never changed.

export const CORRECTION_URL = "https://prata.haifa.workers.dev/fhir/StructureDefinition/correction-of";
const VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status";
const UCUM = "http://unitsofmeasure.org";
const LOINC = "http://loinc.org";
const SEP = " · ";

// form field -> LOINC code, display, UCUM code (D4; SpO2 59408-5 is our choice)
export const VITALS = [
  { field: "hr", code: "8867-4", display: "Heart rate", unit: "/min", label: "Denyut nadi" },
  { field: "rr", code: "9279-1", display: "Respiratory rate", unit: "/min", label: "Laju napas" },
  { field: "temp", code: "8310-5", display: "Body temperature", unit: "Cel", label: "Suhu tubuh" },
  { field: "spo2", code: "59408-5", display: "Oxygen saturation in Arterial blood by Pulse oximetry", unit: "%", label: "SpO₂" },
  { field: "height", code: "8302-2", display: "Body height", unit: "cm", label: "Tinggi badan" },
  { field: "weight", code: "29463-7", display: "Body weight", unit: "kg", label: "Berat badan" },
];
const BP = { code: "85354-9", display: "Blood pressure panel with all children optional",
  sys: { code: "8480-6", display: "Systolic blood pressure" }, dia: { code: "8462-4", display: "Diastolic blood pressure" } };

const on = (ctx) => ({ subject: { reference: ctx.patientRef }, encounter: { reference: ctx.encounterRef } });
const filled = (v) => typeof v === "string" ? v.trim() !== "" : v != null;
const coding = (system, code, display) => ({ coding: [display ? { system, code, display } : { system, code }] });

function number(value, label) {
  const n = Number(String(value).trim().replace(",", "."));
  if (!Number.isFinite(n) || n <= 0) throw new Error(`${label} harus angka di atas 0`);
  return n;
}

const quantity = (value, unit) => ({ value, unit, system: UCUM, code: unit });

export function condition({ code, display, verification }, ctx) {
  return {
    resourceType: "Condition",
    clinicalStatus: coding("http://terminology.hl7.org/CodeSystem/condition-clinical", "active"),
    verificationStatus: coding(VER, verification),
    category: [coding("http://terminology.hl7.org/CodeSystem/condition-category", "encounter-diagnosis")],
    code: coding("http://hl7.org/fhir/sid/icd-10", code, display),
    ...on(ctx),
    recorder: { reference: ctx.practitionerRef },
    recordedDate: ctx.now,
  };
}

function vitalBase(ctx, code, display) {
  return {
    resourceType: "Observation", status: "final",
    category: [coding("http://terminology.hl7.org/CodeSystem/observation-category", "vital-signs")],
    code: coding(LOINC, code, display),
    ...on(ctx),
    performer: [{ reference: ctx.practitionerRef }],
    effectiveDateTime: ctx.now,
  };
}

export function vitals(form, ctx) {
  const out = [];
  for (const v of VITALS) {
    if (!filled(form[v.field])) continue;
    out.push({ ...vitalBase(ctx, v.code, v.display), valueQuantity: quantity(number(form[v.field], v.label), v.unit) });
  }
  if (filled(form.sys) && filled(form.dia)) {
    out.push({ ...vitalBase(ctx, BP.code, BP.display), component: [
      { code: coding(LOINC, BP.sys.code, BP.sys.display), valueQuantity: quantity(number(form.sys, "Sistolik"), "mm[Hg]") },
      { code: coding(LOINC, BP.dia.code, BP.dia.display), valueQuantity: quantity(number(form.dia, "Diastolik"), "mm[Hg]") },
    ] });
  }
  return out;
}

export function prescription({ name, dose, frequency, duration }, ctx) {
  const parts = [dose, frequency, duration].map((p) => (p ?? "").trim()).filter(Boolean);
  return {
    resourceType: "MedicationRequest", status: "active", intent: "order",
    medicationCodeableConcept: { text: (name ?? "").trim() },
    ...on(ctx),
    authoredOn: ctx.now,
    requester: { reference: ctx.practitionerRef },
    dosageInstruction: [{ text: parts.join(SEP) }],
  };
}

export function advice({ text }, ctx) {
  return { resourceType: "CarePlan", status: "active", intent: "plan", description: (text ?? "").trim(),
    ...on(ctx), created: ctx.now, author: { reference: ctx.practitionerRef } };
}

export function note({ text }, ctx) {
  return { resourceType: "ClinicalImpression", status: "completed", summary: (text ?? "").trim(),
    ...on(ctx), date: ctx.now, assessor: { reference: ctx.practitionerRef } };
}

export function markError(resource) {
  if (resource.resourceType === "Condition") {
    const { clinicalStatus, ...rest } = resource;
    return { ...rest, verificationStatus: coding(VER, "entered-in-error") };
  }
  return { ...resource, status: "entered-in-error" };
}

export function asCorrection(resource, originalRef) {
  const { id, meta, ...rest } = resource;
  return { ...rest, extension: [{ url: CORRECTION_URL, valueReference: { reference: originalRef } }] };
}

const DATE = { Condition: "recordedDate", Observation: "effectiveDateTime", MedicationRequest: "authoredOn",
  CarePlan: "created", ClinicalImpression: "date" };

// Ubah: the fresh resource from the form, keeping what identifies the old one
export function edited(old, fresh) {
  const out = { ...fresh, id: old.id };
  if (old.identifier) out.identifier = old.identifier;
  if (old.extension) out.extension = old.extension;
  const key = DATE[old.resourceType];
  if (key && old[key]) out[key] = old[key];
  return out;
}

const code0 = (r) => r.code?.coding?.[0]?.code;

export function formOf(r) {
  switch (r.resourceType) {
    case "Condition":
      return { code: code0(r), display: r.code.coding[0].display ?? "", verification: r.verificationStatus?.coding?.[0]?.code ?? "" };
    case "Observation": {
      if (code0(r) === BP.code) {
        const val = (c) => String(r.component.find((x) => x.code.coding[0].code === c).valueQuantity.value);
        return { sys: val(BP.sys.code), dia: val(BP.dia.code) };
      }
      const v = VITALS.find((x) => x.code === code0(r));
      return { [v.field]: String(r.valueQuantity.value) };
    }
    case "MedicationRequest": {
      const [dose = "", frequency = "", duration = ""] = (r.dosageInstruction?.[0]?.text ?? "").split(SEP);
      return { name: r.medicationCodeableConcept?.text ?? "", dose, frequency, duration };
    }
    case "CarePlan": return { text: r.description ?? "" };
    case "ClinicalImpression": return { text: r.summary ?? "" };
    default: throw new Error(`Jenis entri tidak dikenal: ${r.resourceType}`);
  }
}

export const DATE_FIELD = DATE;
export const BP_CODE = BP.code;
