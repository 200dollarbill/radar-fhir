// A visit is one Encounter (spec D1): created arrived, moved to in-progress,
// finished by the doctor. Functions return new objects; inputs are unchanged.

export function newVisit({ patientId, practitionerRef, orgId, locationId, complaint, now, idValue }) {
  const enc = {
    resourceType: "Encounter",
    identifier: [{ use: "official", system: `http://sys-ids.kemkes.go.id/encounter/${orgId}`, value: idValue }],
    status: "arrived",
    statusHistory: [{ status: "arrived", period: { start: now } }],
    class: { system: "http://terminology.hl7.org/CodeSystem/v3-ActCode", code: "AMB", display: "ambulatory" },
    subject: { reference: `Patient/${patientId}` },
    participant: [{ individual: { reference: practitionerRef } }],
    period: { start: now },
    location: [{ location: { reference: `Location/${locationId}` } }],
    serviceProvider: { reference: `Organization/${orgId}` },
  };
  const text = (complaint ?? "").trim();
  if (text) enc.reasonCode = [{ text }];
  return enc;
}

export function toInProgress(enc, now) {
  return { ...enc, status: "in-progress",
    statusHistory: [...(enc.statusHistory ?? []), { status: "in-progress", period: { start: now } }] };
}

export function toFinished(enc, now) {
  return { ...enc, status: "finished",
    statusHistory: [...(enc.statusHistory ?? []), { status: "finished", period: { start: now, end: now } }],
    period: { ...enc.period, end: now } };
}

const OPEN = new Set(["arrived", "in-progress"]);

export function openVisitOf(bundle, practitionerRef) {
  for (const { resource: e } of bundle?.entry ?? []) {
    if (OPEN.has(e.status) && (e.participant ?? []).some((p) => p.individual?.reference === practitionerRef)) return e;
  }
  return null;
}
