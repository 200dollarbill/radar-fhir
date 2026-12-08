# Doctor workspace: local browser walk

Date: 2026-12-01. Spec: `docs/design/specs/2026-12-01-doctor-workspace-design.md`.
Plan: `docs/design/plans/2026-12-01-doctor-workspace.md`, Task 9.

## Setup

Scratch database (never `data/fhir_server.db`): `fhir_server --db <scratch>/walk.db seed --reset`,
then `serve --port 8011`. The seeded patient *Budi Santoso* (`Patient/P10000000001`) was
assigned to the seeded doctor through `POST /fhir-r4/v1/admin/assignments`, and one
simulated board (`SIM-0A1B2C3D`) was registered. Browser: Chrome (automated),
logged in as the seeded doctor. Forms were filled by clicks or by setting the fields and
submitting the form through the page's own handler (`requestSubmit`); results were read from
the page and checked against the server.

## Steps

| # | Step | Result | Evidence |
|---|---|---|---|
| 0 | *Pasien saya* lists the assigned patient; the name links to the patient page | pass (after fix A) | page text; first attempt bounced to *Pasien saya* |
| 1 | *Buka kunjungan* with complaint *Berdebar sejak seminggu* | pass | status line *Kunjungan terbuka sejak … · keluhan: Berdebar sejak seminggu*; header names *drg. Contoh, Sp.JP* (after fix B) |
| 2 | Diagnosis by searching *hipertensi esensial*, pick I10, *Pasti* | pass | row *I10 Essential (primary) hypertension (pasti)* |
| 2 | Vital signs: heart rate 88, blood pressure 150/95, weight *72,5* (decimal comma) | pass | three rows: *Denyut nadi 88/menit*, *Tekanan darah 150/95 mmHg*, *Berat badan 72.5 kg* |
| 2 | Prescription, advice, clinical note | pass | rows *Amlodipin 5 mg tablet — 1 tablet · sekali sehari · 30 hari*, *Kurangi garam.*, the note |
| 3 | *Ubah* on the advice, save | pass | one row, new text; `_history` later shows the versions |
| 3b | Stale edit: *Ubah*, the same CarePlan changed by another client (200), then save | pass | *Data sudah berubah, muat ulang lalu ulangi* with a *Muat ulang* button |
| 4 | *Buka sesi* on the patient page (board SIM-0A1B2C3D, label W001) | pass | *Sesi W001 … ikut kunjungan ini*; the session's Encounter is the one open visit; *Sesi dan rekaman* lists W001 *berjalan* |
| 4b | *Selesaikan kunjungan* twice while W001 is open | pass (refused) | *Masih ada sesi terbuka (W001); akhiri sesi dulu* |
| 4c | End W001 (`POST /api/sessions/{id}/end`, 200), visit still open; *Selesaikan kunjungan* twice | pass | *Kunjungan selesai.*; *Tidak ada kunjungan terbuka.* |
| 5 | *Riwayat*: *Salah input* on the prescription (two clicks) | pass | row class `salah-input`, `text-decoration: line-through`, text ends *(salah input)* |
| 5b | *Koreksi* on that struck-through row, change to *Amlodipin 10 mg tablet*, save | pass (after fix C) | new row *Amlodipin 10 mg tablet … (koreksi)* in the same finished visit |
| 6 | `_history` of the advice | pass | 3 versions: *Diubah dari tab lain.*, *Kurangi garam dan gula; kontrol dua minggu lagi.*, *Kurangi garam.* |
| 6b | Patient account (`patient`) | pass | `MedicationRequest`: only *Amlodipin 10 mg tablet* (the salah input one hidden); `CarePlan`: the advice; `Condition` and `ClinicalImpression`: 403 |
| 6c | `Encounter.diagnosis` after finish | pass | one entry, the I10 Condition, rank 1 |
| 7 | A second doctor (`dr_lain`, not assigned) opens the patient page | pass (refused) | page error *Doctor has no participated encounter for this patient*; `POST Encounter` gives 403 *Anda tidak ditugaskan untuk pasien ini* |
| 8 | Patient page at 390 px (same-origin iframe; the window manager refused a resize) | pass | document `scrollWidth` 371 ≤ 386; no element wider than the frame outside table scrollers; tabs wrap |
| — | Console errors during the walk | none | `read_console_messages` (errors only) |

## Found and fixed during the walk

- **A. Doctors could not open the patient page.** `website/src/roles.js` lists allowed
  paths exactly; `/capture/dokter/pasien` was missing. Test added in
  `website/tests/roles.test.js` (red, then green).
- **B. Doctors' reads of Practitioner, Organization, Location and Device were refused.**
  Task 4 applied the visit check to every resource type. Now only clinical types. Test
  `tests/test_authz_clinical.py::test_doctor_reads_master_data` (red, then green).
- **C. A *salah input* row had no *Koreksi*,** so the natural order (mark the wrong entry,
  then add the right one) was impossible. `website/dokter/pasien.js` now keeps *Koreksi*
  on struck-through rows. Re-walked (step 5b).

## Noted, not fixed

- Step 7's page message is the older English text of the Patient read rule (*Doctor has
  no participated encounter for this patient*); the visit refusal is in Indonesian.

## Tests

`make test` after the walk: pytest 462 passed; website Node tests 244 passed; hosting Node
tests 22 passed; scrape tests 34 passed; view linter 0 problems.

Not done: the hosted walk (needs the owner's deploy).
