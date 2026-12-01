import test from "node:test";
import assert from "node:assert/strict";
import { patientRow, patientForm, doctorRow, doctorForm, formErrors, nikProblem, genderText } from "../src/admin/people.js";

const NIK = "https://fhir.kemkes.go.id/id/nik";
const prac = (id, name, active = true) => ({ resourceType: "Practitioner", id, active, name: [{ text: name, suffix: ["Sp.JP"] }],
  identifier: [{ system: NIK, value: "9900000000000001" }], gender: "male", meta: { versionId: "3" } });
const patient = {
  resourceType: "Patient", id: "P1", active: false, gender: "female", birthDate: "1991-03-04",
  name: [{ text: "Ani Lestari" }], identifier: [{ system: "x", value: "y" }, { system: NIK, value: "9900123456789012" }],
  address: [{ city: "Bandung" }], generalPractitioner: [{ reference: "Practitioner/A" }, { reference: "Practitioner/B" }],
  meta: { versionId: "2" },
};
const pracs = new Map([["Practitioner/A", prac("A", "dr. A")], ["Practitioner/B", prac("B", "dr. B", false)]]);

test("patientRow names doctors and marks inactive ones", () => {
  assert.deepEqual(patientRow(patient, pracs), {
    id: "P1", name: "Ani Lestari", nik: "9900123456789012", gender: "Perempuan", birthDate: "1991-03-04",
    doctors: [{ ref: "Practitioner/A", name: "dr. A", active: true }, { ref: "Practitioner/B", name: "dr. B", active: false }],
    doctorText: "dr. A, dr. B (nonaktif)", active: false, status: "Nonaktif",
  });
  const unknown = patientRow({ id: "P2", generalPractitioner: [{ reference: "Practitioner/Z" }] }, new Map());
  assert.equal(unknown.doctorText, "Practitioner/Z");
  assert.equal(unknown.active, true);
  assert.equal(unknown.nik, "");
});

test("patientForm prefills the edit form, with the version", () => {
  assert.deepEqual(patientForm(patient), {
    name: "Ani Lestari", nik: "9900123456789012", gender: "female", birth_date: "1991-03-04",
    city: "Bandung", doctors: ["Practitioner/A", "Practitioner/B"], version: 2,
  });
});

test("doctorRow and doctorForm", () => {
  assert.deepEqual(doctorRow(prac("A", "dr. A"), 4), {
    id: "A", name: "dr. A", specialty: "Sp.JP", nik: "9900000000000001", gender: "Laki-laki",
    patients: 4, active: true, status: "Aktif",
  });
  assert.deepEqual(doctorForm(prac("A", "dr. A")), {
    name: "dr. A", nik: "9900000000000001", gender: "male", specialty: "Sp.JP", version: 3,
  });
});

test("nikProblem mirrors the server rule", () => {
  assert.match(nikProblem(""), /wajib/);
  assert.match(nikProblem("9900 1234 5678 9012"), /angka/);
  assert.match(nikProblem("990012345678901"), /16 angka; yang diisi 15/);
  assert.match(nikProblem("3175061001900001"), /9900/);
  assert.equal(nikProblem("9900123456789012"), null);
});

test("formErrors per field, patient and doctor", () => {
  assert.deepEqual(formErrors({ name: " ", nik: "123", gender: "x", birth_date: "04-03-1991" }, "patient"), {
    name: "Nama wajib diisi.",
    nik: "NIK harus 16 angka; yang diisi 3 angka.",
    gender: "Pilih jenis kelamin.",
    birth_date: "Tanggal lahir wajib, dengan format TTTT-BB-HH.",
  });
  assert.deepEqual(formErrors({ name: "Ani", nik: "9900123456789012", gender: "female", birth_date: "1991-03-04" }, "patient"), {});
  assert.deepEqual(formErrors({ name: "dr. A", nik: "9900123456789012", gender: "male" }, "doctor"), {});
  // an unchanged seeded NIK passes on edit
  assert.deepEqual(formErrors({ name: "Budi", nik: "3175061001900001", gender: "male", birth_date: "1990-02-14" },
    "patient", { previousNik: "3175061001900001" }), {});
});

test("genderText", () => {
  assert.equal(genderText("male"), "Laki-laki");
  assert.equal(genderText("female"), "Perempuan");
  assert.equal(genderText(undefined), "—");
});
