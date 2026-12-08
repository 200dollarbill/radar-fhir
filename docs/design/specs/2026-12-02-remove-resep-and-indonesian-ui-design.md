# Remove *Resep* and make the site simple Indonesian

Date: 2026-12-02. Status: approved by the owner in brainstorming, spec awaiting review.

Two changes, decided by the owner:

1. **Remove D5 (*Resep*, prescription)** from the doctor workspace, page and server.
   Reason (owner): it is not used now and will not be used later.
2. **One language for users.** Every text a user can see becomes simple Indonesian.
   Technical terms stay English.

## Part 1: remove *Resep*

### Decisions

| # | Decision |
|---|---|
| R1 | The server stops supporting the `MedicationRequest` type. Create, read, search, update and history all answer like any other unsupported type, with an Indonesian message (Part 2). |
| R2 | The one existing MedicationRequest in `data/fhir_server.db` stays in the table, untouched. No page or API call reaches it. Nothing is deleted or migrated. |
| R3 | The doctor page loses the *Resep* form and *Resep* rows in *Entri kunjungan ini* and *Riwayat*. |
| R4 | Patients lose read and search rights on MedicationRequest. Project 4 (patient portal) shows advice (CarePlan) but no prescriptions. |
| R5 | Doctor-workspace spec decision D5 is marked removed (2026-12-02), not deleted, so the thesis record stays honest. D18 now reads: patients see advice, never diagnoses or the clinical note. |

### Where it changes

| Piece | Change |
|---|---|
| `fhir_server/authz.py` | Drop MedicationRequest from `ENTRY_TYPES`, `AUTHOR_FIELD`, `_PATIENT_READABLE`, `_PATIENT_SEARCHABLE` |
| `fhir_server/ids.py` | Drop it from the supported type set |
| `fhir_server/services/fhir_service.py` | Drop the MedicationRequest validation branch and its search parameters |
| `fhir_server/validation/parse.py` | Drop the model import and mapping |
| `fhir_server/validation/rules_medication_request.py` | Delete |
| `website/dokter/pasien.html`, `pasien.js` | Remove the *Resep* form, `form-resep`, the type from `ENTRY_TYPES` |
| `website/src/dokter/entries.js`, `rows.js` | Remove the builder, date field, reader and the "Resep" label |
| `website/tests/fixtures/dokter/medication-request.json` | Delete; update `pages.test.js`, `dokter-modules.test.js`, `tests/test_dokter_fixtures.py` |
| `tests/` | Remove MedicationRequest cases from `test_authz_clinical.py`, `test_visits.py`, `test_ids.py`, `test_rules_clinical.py`, `clinical_helpers.py`; add a test that a MedicationRequest create is refused |
| Docs | Amend `2026-12-01-doctor-workspace-design.md` (D5, D18), `2026-12-01-system-roadmap-design.md` (project 4), `RUN-GUIDE.md`, `HOW-IT-WORKS.md`, the project brief status line |

## Part 2: simple Indonesian for users

### Scope

Changes (everything a user can see):

- Pages still in English: Capture (`website/index.html`, `app.js`), Review
  (`review.html`, `review.js`), Sessions (`sessions.html`, `sessions.js`), and the
  shared modules they show text from (`src/card.js`, `recstate.js`, `board.js`,
  `recording.js`, `observation.js`, `auth.js`, `nav.js`, `dsp/describe.js`,
  `guard.js`, `login.js`).
- Leftover English on the admin and doctor pages (for example the unassigned-doctor
  message noted in handover 3).
- Every server message a page can show: `OperationOutcome` `details.text` and other
  error text in `fhir_server/` (about 180 strings: `authz.py`, `validation/*`,
  `services/*`, `routes/*`, `auth/jwt.py`, `config.py`).

Stays English: code and identifiers, API paths, FHIR element names, developer log lines,
firmware serial lines (`READY`, `BOARD?`), CLI output, docs, specs and handovers.

### Style

- Short sentences, everyday words, address the user as *Anda*.
- Say what went wrong and, where it helps, what to do: *"Sesi ini sudah selesai. Buka sesi
  baru."*
- Same word for the same thing on every page.

### Glossary

Technical terms stay English. Interface words use the terms the admin and doctor pages
already use.

| English | Use |
|---|---|
| Capture, Review (page names) | Capture, Review (unchanged) |
| I/Q, waveform, pulse band, method, `hybrid` and other method names | unchanged |
| Hz, mV, JSON, CSV, Bundle, token, ICD-10, SpO₂, NIK | unchanged |
| board | papan |
| session | sesi |
| patient / doctor | pasien / dokter |
| record (verb) / recording | rekam / rekaman |
| simulated board | papan simulasi |
| connect / disconnect | sambungkan / putuskan |
| log in / log out | masuk / keluar |
| username / password | nama pengguna / kata sandi |
| not found | tidak ditemukan |
| not allowed | tidak diizinkan |

Examples: "Movement waveform (relative units)" → "Waveform gerakan (satuan relatif)";
"Raw I and Q, last 10 s" → "I dan Q mentah, 10 detik terakhir"; "Body must be valid
JSON" → "Isi permintaan bukan JSON yang benar."

### SATUSEHAT shape

Only the human sentence changes. `issue.severity`, `issue.code`, `expression` and the
`(RuleNumber: N)` suffix stay exactly as they are. SATUSEHAT's own messages are English,
so our sentences no longer match theirs word for word. This is deliberate: the
interoperability shape is the code, rule number and path, and the sentence is for the
person using our site. Recorded here as ruling L1.

### Message format with values

Messages that carry a value keep the value as it is: `f"{resource_type}/{id_} tidak
ditemukan"`, `f"Format tanggal salah: {value}"`.

## Testing

TDD order:

1. A failing test: creating a MedicationRequest is refused with the unsupported-type
   outcome. Then make it pass by removing the type.
2. Translate module by module. Update each test that compares English text in the same
   commit as the translation.
3. A grep check over `website/` (HTML text nodes, user strings in JS) and server
   `details_text` for English words that are not in the glossary's keep list; review the
   hits by hand.
4. `make test` passes (pytest, website Node, hosting Node, scrape, linter).
5. Local browser walk: Capture with the simulated board (connect, preview, record, stop),
   Review with a sample CSV, Sessions, the doctor patient page (no *Resep*, entries and
   *Riwayat* still work), an admin error, a login error. Note any English left. Report in
   `docs/design/reports/2026-12-02-indonesian-ui-walk.md`.

## Risks

- **Hosting tests and the device client** may match English server text. Check
  `hosting/tests` and `device_client/` and update them with the server.
- **The system test campaign** (`feat/system-test-campaign`) may assert English messages
  or create prescriptions. When `master` is merged into it, fix the harness, not the server.
- **Old prescription in the real database:** unreachable by design (R2). If a later project
  needs it, the row is still there.
