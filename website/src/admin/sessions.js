// Sessions on the admin Sesi page (spec goal 6, A11, A12).
import { when, clock } from "./time.js";

export function recordingText(rec, opts) {
  if (!rec || !rec.chunks) return "Belum ada rekaman";
  return `${rec.chunks} potongan, ${clock(rec.first, opts)} sampai ${clock(rec.last, opts)}`;
}

export function row(s, opts) {
  return {
    id: s.id, label: s.label, patient: s.patientName ?? s.patient, board: s.board,
    doctor: s.practitionerName ?? s.practitioner, started: when(s.started, opts),
    ended: s.ended ? when(s.ended, opts) : "—", open: !s.ended, recordingText: recordingText(s.recording, opts),
  };
}

// A12: the doctor picker lists only the patient's assigned, active doctors.
export function doctorOptions(patient, pracs) {
  return (patient?.generalPractitioner ?? [])
    .map((g) => [g.reference, pracs.get(g.reference)])
    .filter(([, d]) => d && d.active !== false)
    .map(([value, d]) => ({ value, label: (d.name ?? [])[0]?.text ?? value }));
}

export function query({ patient, doctor, board, page } = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries({ patient, doctor, board })) if (v) q.set(k, v);
  if (page && page > 1) q.set("page", String(page));
  const s = q.toString();
  return s ? `?${s}` : "";
}
