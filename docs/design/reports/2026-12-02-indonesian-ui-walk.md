# Resep removed and simple-Indonesian UI: local browser walk

Date: 2026-12-02. Spec: `docs/design/specs/2026-12-02-remove-resep-and-indonesian-ui-design.md`.
Plan: `docs/design/plans/2026-12-02-remove-resep-and-indonesian-ui.md`, Task 8.

## Setup

Scratch database (never `data/fhir_server.db`): `fhir_server --db <scratch>/walk.db seed --reset`,
then `serve --port 8011`. The seeded patient *Budi Santoso* was assigned to the seeded doctor
through `POST /fhir-r4/v1/admin/assignments`. Browser: Chrome (automated). Forms
were filled by setting fields and submitting through the page's own handler (`requestSubmit`).

The plan said to walk on a copy of the real database. A seeded scratch database was used
instead, as in the earlier walks: the real accounts' passwords are not known to the tester, and
the scratch database keeps real data out of the walk.

## Steps

| # | Step | Result | Evidence |
|---|---|---|---|
| 1 | Login with a wrong password | pass | *Gagal masuk: nama pengguna atau kata sandi salah.* |
| 2 | Doctor login → *Pasien saya* | pass | all text Indonesian |
| 3 | Capture, *Pakai papan simulasi* as doctor | pass | *Papan SIM-… belum terdaftar. Papan harus didaftarkan oleh admin…*; banner *SIMULASI*; method list ends *hybrid (bawaan)* |
| 4 | Admin login → *Ringkasan*; Capture → *Daftarkan papan ini* | pass | *Sebagai admin, Anda bisa mendaftarkannya di sini.* then *…belum punya sesi yang terbuka. Buka sesi di halaman Sesi, lalu klik Periksa lagi.* |
| 5 | Sessions page (admin): open session W001 | pass (after fix A) | *Sesi W001 dibuka di papan SIM-…*; table heads Pasien, Papan, Dokter, Mulai; board kind *Simulasi*, *Kosong* |
| 6 | Capture: *Rekam*, 6 s, *Berhenti merekam* | pass (after fix A) | *● Merekam W001: 6 detik · 0 potongan sudah tersimpan.* → *✓ Tersimpan: 6 detik dari W001 (1 potongan) tersimpan di server pada …*; status line *Sampel 601 \| Potongan tersimpan 1 …*; *hybrid memakai arctangent … (busur 104°).* |
| 7 | Review with a 15 s synthetic CSV | pass (after fix B) | *uji.csv: 1500 sampel, 15,0 detik pada 100 Hz, 0 hilang.*; six method lines in Indonesian |
| 8 | Doctor patient page | pass (after fix C) | no *Resep* form; diagnosis, vital signs, advice and note saved; row *I10 Hipertensi esensial (primer) (pasti)* |
| 9 | *Selesaikan kunjungan* twice while W001 open | pass (refused) | *Masih ada sesi terbuka (W001); akhiri sesi dulu* |
| 10 | Sessions page: *Akhiri*, *Yakin akhiri?*; finish the visit; *Riwayat*: *Salah input* on the diagnosis | pass | ended row with Indonesian dates; *Tidak ada kunjungan terbuka.*; row *… (salah input)* |
| 11 | API: `GET /fhir-r4/v1/MedicationRequest/x`; `POST Patient` without NIK; wrong password | pass | *Jenis resource tidak didukung: MedicationRequest* (404, `not-found`); *NIK wajib diisi: 16 angka diawali 9900. (RuleNumber: 20004)*; *Nama pengguna atau kata sandi salah (RuleNumber: 20007)* |
| — | Console errors on the patient page after the fixes | none | `read_console_messages` (errors only) |

## Found and fixed during the walk

- **A. English dates and times.** The Sessions page showed *Dec 2, 2026, 4:34 PM* and the
  Capture saved line showed *04:34 PM*: both used the browser's locale. Now `id-ID` in
  `src/sessions-view.js` and `app.js`. New test: every `toLocale…String` call in the website
  names `"id-ID"` (`website/tests/indonesian.test.js`); `fmtTime` test checks *18 Nov 2026*
  and no AM/PM.
- **B. Decimal point.** Review showed *15.0 detik*; now *15,0 detik*.
- **C. English diagnosis names.** Entry rows showed the ICD-10 `display` (*Essential (primary)
  hypertension*) while the picker showed the Indonesian designation. `entryRow` and `byVisit`
  now take an optional code → Indonesian name map; the patient page passes the loaded
  ValueSet's names. The first version passed the map through `entryRow` only, and
  `byVisit`'s `.map(entryRow)` handed the array index as the map (*names?.get is not a
  function*, rows empty); caught in the browser, reproduced by a test
  (*byVisit rows a diagnosis…*), fixed.

## Not covered

- The hosted site (Worker messages are covered by `hosting/tests`).
- A real board (the simulated board takes the same page path).
- FastAPI's own errors for mistyped API paths (`{"detail":"Not Found"}`) stay English; no
  page reaches them.
