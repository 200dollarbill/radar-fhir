// Patients and doctors on the admin pages: table rows, edit forms and the
// form checks the server also makes (admin dashboard spec A1, A2).

const NIK = "https://fhir.kemkes.go.id/id/nik";
const DATE = /^\d{4}-\d{2}-\d{2}$/;

export const genderText = (g) => ({ male: "Laki-laki", female: "Perempuan" })[g] ?? "—";
const nameOf = (r) => (r?.name ?? [])[0]?.text ?? "";
const nikOf = (r) => (r?.identifier ?? []).find((i) => i.system === NIK)?.value ?? "";
const version = (r) => Number(r?.meta?.versionId ?? 0) || undefined;
const statusText = (active) => (active ? "Aktif" : "Nonaktif");

// Same wording as fhir_server/validation/nik.py.
export function nikProblem(nik) {
  if (!nik) return "NIK wajib diisi: 16 angka diawali 9900.";
  if (!/^\d+$/.test(nik)) return "NIK hanya boleh berisi angka: 16 angka tanpa spasi atau tanda baca.";
  if (nik.length !== 16) return `NIK harus 16 angka; yang diisi ${nik.length} angka.`;
  if (!nik.startsWith("9900")) return "NIK harus diawali 9900 (NIK sintetis untuk uji coba; NIK asli tidak boleh dipakai).";
  return null;
}

// pracs: Map of "Practitioner/<id>" to the Practitioner resource.
export function patientRow(p, pracs = new Map()) {
  const doctors = (p.generalPractitioner ?? []).map(({ reference: ref }) => {
    const d = pracs.get(ref);
    return { ref, name: d ? nameOf(d) || ref : ref, active: d ? d.active !== false : true };
  });
  const active = p.active !== false;
  return {
    id: p.id, name: nameOf(p), nik: nikOf(p), gender: genderText(p.gender), birthDate: p.birthDate ?? "",
    doctors, doctorText: doctors.map((d) => d.name + (d.active ? "" : " (nonaktif)")).join(", "),
    active, status: statusText(active),
  };
}

export function patientForm(p) {
  return {
    name: nameOf(p), nik: nikOf(p), gender: p.gender ?? "", birth_date: p.birthDate ?? "",
    city: (p.address ?? [])[0]?.city ?? "", doctors: (p.generalPractitioner ?? []).map((g) => g.reference),
    version: version(p),
  };
}

export function doctorRow(d, patients = 0) {
  const active = d.active !== false;
  return {
    id: d.id, name: nameOf(d), specialty: (d.name ?? [])[0]?.suffix?.[0] ?? "", nik: nikOf(d),
    gender: genderText(d.gender), patients, active, status: statusText(active),
  };
}

export function doctorForm(d) {
  return { name: nameOf(d), nik: nikOf(d), gender: d.gender ?? "", specialty: (d.name ?? [])[0]?.suffix?.[0] ?? "",
    version: version(d) };
}

// kind: "patient" | "doctor". previousNik: the stored NIK when editing (an
// unchanged NIK passes, so seeded records stay editable).
export function formErrors(form, kind, { previousNik } = {}) {
  const out = {};
  if (!String(form.name ?? "").trim()) out.name = "Nama wajib diisi.";
  if (!(previousNik !== undefined && form.nik === previousNik)) {
    const nik = nikProblem(form.nik ?? "");
    if (nik) out.nik = nik;
  }
  if (!["male", "female"].includes(form.gender)) out.gender = "Pilih jenis kelamin.";
  if (kind === "patient" && !DATE.test(form.birth_date ?? "")) {
    out.birth_date = "Tanggal lahir wajib, dengan format TTTT-BB-HH.";
  }
  return out;
}
