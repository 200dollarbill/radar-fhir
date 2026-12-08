# Project 3: doctor workspace

Date: 2026-12-01. Status: design for the owner's review. Roadmap:
`2026-12-01-system-roadmap-design.md` (outline, project 3). Builds on project 1
(`2026-12-01-roles-and-app-shell-design.md`: shell, assignment, audit log) and project 2
(`2026-12-01-admin-dashboard-design.md`: patients, doctors, boards, sessions).
Brainstorm answers Q1 to Q5 and Sections 1 to 3 approved by the owner on 2026-12-01
(`docs/handover/2026-12-01-handover-2.md` §2 and this session).

## Intent

The doctor writes the *rekam medis* (medical record) of a visit in the browser: complaint,
diagnosis, vital signs, prescription, advice and a clinical note, all on one visit together
with any radar session recorded during it. Every entry is a FHIR resource checked by the
server against the SATUSEHAT rules we can trace. The patient page is the place project 5
later fills with the integrated view. Nothing here interprets data: the doctor decides.

## Goals

1. *Pasien saya* (`website/dokter/index.html`): the doctor's assigned patients, search by name
   or NIK, *Tampilkan nonaktif*, a marker on patients with an open visit; a row opens the
   patient page.
2. Patient page (`website/dokter/pasien.html?id=…`): header (name, NIK, sex, age, assigned
   doctors); buttons *Buka kunjungan* (asks the complaint), *Selesaikan kunjungan* (two
   clicks), *Buka sesi* (free board, joins the visit, link to Capture).
3. Tabs, the active one kept in the address hash:
   - *Kunjungan*: the open visit, one form each for diagnosis (ICD-10 search), vital signs,
     prescription, advice, clinical note; entries listed with *Ubah* (edit).
   - *Riwayat*: past visits newest first, read-only, with *Salah input* and *Koreksi* per
     entry.
   - *Sesi dan rekaman*: the patient's sessions with their recording summary (project 2 A11).
   - *EKG* and *Tampilan terpadu*: placeholders for project 5.
4. Server: the four new resource types, their rules, the ICD-10 value set, authorization
   with the care link closed, the open-visit lock, the finish step, version history, audit.
5. Phone-readable pages.

## Non-goals

- KFA medicine codes (prescriptions are free text; stated gap).
- SNOMED-coded chief complaint (SATUSEHAT codes it as a `chief-complaint` Condition in SNOMED
  CT, which is not in our corpus; we keep it as `Encounter.reasonCode.text`; stated gap).
- Clinical range checks, flags, risk scores or any interpretation.
- The ECG tab, the integrated view, the patient portal (projects 4 and 5).
- Deleting entries (*salah input* replaces delete).
- Changes to Capture and Review.

## Anti-goals

- A form that can produce an entry the server rejects (forms are built from the same rules;
  the server's OperationOutcome message is shown when it still refuses).
- A doctor writing for a patient not assigned to them.
- A finished visit changed silently: after finish, only *salah input* and corrections, both
  visible and audited.

## Decisions

### Data model (Section 1)

| # | Decision | Why |
|---|---|---|
| D1 | A visit is one `Encounter`, class `AMB`, created `arrived` and moved to `in-progress` by the page (the existing Encounter rules stay), `finished` when the doctor ends it. The doctor is `participant`; the complaint is `reasonCode[0].text` | Q2; SATUSEHAT rawat jalan step 2 and 27 |
| D2 | At most one open (`arrived` or `in-progress`) visit per doctor per patient | Q2; one place for the visit's entries |
| D3 | Diagnosis = `Condition`: `category` `encounter-diagnosis`, exactly one coding in `http://hl7.org/fhir/sid/icd-10` from `ValueSet/prata-icd10`, `verificationStatus` `provisional` or `confirmed`, `clinicalStatus` `active`, `subject`, `encounter`, `recorder` = the doctor, `recordedDate`, identifier system `http://sys-ids.kemkes.go.id/condition/{org}`. Two diagnoses are two Conditions | Q1; `satusehat-condition.md`, `fhir-condition.md` |
| D4 | Vital signs = `Observation`, category `vital-signs`, one per measure: 8867-4 heart rate (`/min`), 9279-1 respiratory rate (`/min`), 8310-5 body temperature (`Cel`), 8302-2 body height (`cm`), 29463-7 body weight (`kg`), blood pressure as the 85354-9 panel with components 8480-6 and 8462-4 (`mm[Hg]`), SpO₂ 59408-5 (`%`). Each code has one fixed UCUM code, system `http://unitsofmeasure.org`, `unit` and `code` stored separately; value > 0. SpO₂ 59408-5 is **our choice**: no SpO₂ code is in the SATUSEHAT corpus | `satusehat-terminology.md`; the project brief findings (panel, SpO₂) |
| D5 | **Removed 2026-12-02** (owner: not used now and will not be used later; spec `2026-12-02-remove-resep-and-indonesian-ui-design.md`). The server no longer supports `MedicationRequest`; the one stored row is kept, unreachable. Original decision: Prescription = `MedicationRequest`, `status` `active`, `intent` `order`, `medicationCodeableConcept.text` (name), `dosageInstruction[0].text` (dose, frequency, duration as entered, each also kept in its own field of the form), `subject`, `encounter`, `requester` = the doctor, `authoredOn`. No KFA code: stated gap | Q1 |
| D6 | Advice (*Saran dokter*) = `CarePlan`, `status` `active`, `intent` `plan`, `description` text, `subject`, `encounter`, `author` = the doctor. Patient-visible | Rawat jalan steps 8 and 9 |
| D7 | Clinical note = `ClinicalImpression`, `status` `completed`, `summary` text, `subject`, `encounter`, `assessor` = the doctor. Doctor-only | Rawat jalan step 6 |
| D8 | On finish the server writes `Encounter.diagnosis` from the visit's Conditions that are not `entered-in-error`, rank by creation order | Rawat jalan step 27; `fhir-condition.md` (role and rank live on the Encounter) |
| D9 | The ICD-10 list lives once on the server: `fhir_server/data/icd10-prata.json` (about 50 codes, cardiology and common outpatient, WHO ICD-10 2010 codes and English displays, an Indonesian label each) loaded as `ValueSet/prata-icd10`. Codes outside it are refused. **The owner and the supervisor confirm the list** before it is final | Q1 |

### Entry lifecycle (Q3)

| # | Decision | Why |
|---|---|---|
| D10 | Entries on an `in-progress` visit can be created and edited (PUT) by the visit's doctor | Q3 |
| D11 | Once the visit is `finished` (or for entries of a finished visit), only two writes are allowed: an update whose only change is the status to `entered-in-error` (*salah input*; for Condition `verificationStatus` `entered-in-error` and no `clinicalStatus`, con-5), and a new **correction** entry on the same visit | Q3; `fhir-condition.md` con-5 |
| D12 | A correction carries one local extension, the same on all five types: `url` `https://prata.haifa.workers.dev/fhir/StructureDefinition/correction-of`, `valueReference` to the corrected entry. The target must exist, be the same resource type, the same patient and the same visit. R4's per-type fields (`priorPrescription`, `replaces`, `previous`) are not used | Owner, Section 3a: one rule for all types; Condition and Observation have no native field |
| D13 | Every version of every resource is kept (`resource_history` table) and readable at `GET /fhir-r4/v1/{type}/{id}/_history` under the same read rules as the resource. Every create and update of a clinical resource writes an audit row (project 1 D9) | Q3 |
| D14 | An edit carries the version the page loaded as `If-Match: W/"n"` (the server already returns that `ETag` on read); a mismatch is refused (409 `conflict`). The header stays optional on the generic API so existing callers keep working; the pages always send it | Two tabs; same pattern as the admin stale-edit check |

### Authorization (Q4)

| # | Decision | Why |
|---|---|---|
| D15 | A doctor creates a visit only when the patient is assigned to them (`Patient.generalPractitioner`), their account and Practitioner are active, and the visit names them as participant. **Closes the project 1 care-link finding** | Q4 |
| D16 | Entries (D3 to D7) are written only by the visit's participant doctor, who must still be assigned and active; the author field (`recorder`, `performer`, `requester`, `author`, `assessor`) must be that doctor | Q4 |
| D17 | Read: an assigned doctor reads all of the patient's resources; a doctor who is no longer assigned (or never was, for old data) reads only visits they took part in and every resource whose `encounter` is one of those visits (today's Observation rule, generalised) | Q4: past participants keep read access |
| D18 | **Amended 2026-12-02:** patients read their own `CarePlan` (advice) only; prescriptions removed with D5. Original: Patients read their own `MedicationRequest` and `CarePlan`, not `entered-in-error` ones. Patients do **not** read `Condition` or `ClinicalImpression`. The patient's existing Observation read is unchanged here; project 4 sets the patient's final rules | **Ruling**: Section 3a said patients read diagnoses; the approved roadmap (project 4 outline) says "never Condition". Recorded verbatim: roadmap "the server's patient rules extend to MedicationRequest and the advice resource, never Condition, raw Observations or ECG". The roadmap is the earlier explicit owner decision, so it wins. **Owner confirmed at spec review (2026-12-01):** "patients shouldnt see the diagnoses only the reccomended planning for them"; the prescription is read as part of that plan |
| D19 | Admins keep full access (unchanged); devices unchanged | — |

### Visit lock, finish and sessions

| # | Decision | Why |
|---|---|---|
| D20 | A doctor creating an entry whose `encounter` is not `in-progress`, other than a correction (D11), is refused (409 `business-rule`). Device raw-capture Observations keep their existing rules (their session keeps the visit open, D21) | Q3 |
| D21 | Finishing a visit is refused while a board session on it is open (message names the session) | A recording would lose its visit mid-stream |
| D22 | `open_session` joins the doctor's open visit for that patient and opens a new one only when there is none. The admin's session form (A12) does the same for the doctor it names. `end_session` **no longer finishes the visit** | Q2; behaviour change from today |
| D23 | The doctor *Sesi* page stays for listing and ending sessions; opening a session moves to the patient page | Project 2 A9 |

### Search

| # | Decision | Why |
|---|---|---|
| D24 | `Condition`, `MedicationRequest`, `CarePlan`, `ClinicalImpression`: `subject`, `patient`, `encounter`, `_count`. `Encounter`: existing parameters plus `status`. `ValueSet`: read by id | Riwayat, Kunjungan and the open-visit marker need these |

### Approach (Q5)

| # | Decision | Why |
|---|---|---|
| D25 | Pages write FHIR directly: small Node-tested JS view modules build each resource from its form and post to the generic `/fhir` API; page scripts only wire them. The server adds the types, rules, authorization, the lock and the finish step | Q5; project 2 A7 |
| D26 | New rule files beside the existing ones: `rules_condition.py`, `rules_medication_request.py`, `rules_careplan.py`, `rules_clinical_impression.py`, vital signs added to `rules_observation.py`, the lock and correction checks in one shared module | One file per purpose |

## Errors

Every refusal is an OperationOutcome; the page shows its Indonesian message.

| Case | Status | Example message |
|---|---|---|
| Missing wajib element, wrong unit, code outside the ICD-10 list, two codes, bad identifier system | 400 | names the field |
| Bad correction target (missing, other type, other patient, other visit) | 400 | names `correction-of` |
| Not assigned, inactive, not the visit's doctor, wrong author, patient reading a Condition | 403 | *Anda tidak ditugaskan untuk pasien ini* |
| Second open visit, entry on a non-open visit, finish with an open session | 409 `business-rule` | *Kunjungan sudah selesai; gunakan Salah input atau Koreksi* |
| Stale edit | 409 `conflict` | *Data sudah berubah, muat ulang lalu ulangi* |

## Existing data

- `resource_history` is created at startup if missing; each existing resource's current
  version becomes its first history row.
- `ValueSet/prata-icd10` is loaded at startup if missing (never overwritten on start; a
  CLI command reloads it after the list changes).
- Old session visits stay as they are; none has clinical entries.
- No reset, no change to `migrate-assignments`. The owner backs up `data/fhir_server.db`
  before the first start of the new server.

## What the builder decides

Page file names beyond `dokter/pasien.html`, module boundaries inside `website/src/dokter/`,
the shared lock module's name, the exact Indonesian wording, form layout, table columns
beyond those named, the history table's columns, how the reload CLI command is named.

## Testing

- Server (pytest, TDD): rules for each new type and each vital sign; the ICD-10 value set
  (in list, outside, two codes); the authorization matrix (assigned, past participant,
  unassigned, inactive doctor, patient, admin) for read, search, create, update; the lock
  (D20), finish refused with an open session (D21), `Encounter.diagnosis` written on finish
  (D8); *salah input* and corrections (D11, D12); one open visit (D2); stale edit (D14);
  `_history` (D13); session joins the open visit and ending it leaves the visit open (D22);
  an audit row per clinical write.
- Website (Node): each view module (form to resource, resource to row, entries per visit,
  error text); each built resource passes the server rules (shared fixtures).
- Browser walk (browser automation, local), report in `docs/design/reports/`: doctor opens a
  visit; adds a diagnosis, vital signs, a prescription, advice and a note; edits one; opens
  a session from the patient page (joins the visit), ends it; finishes the visit; in
  *Riwayat* marks one entry *salah input* and adds a correction; the patient account reads
  only what D18 allows; an unassigned doctor is refused; once at phone width.
- `make test` green; counts reported.

## Acceptance

1. Goals 1 to 5 work in the local browser walk; hosted walk after the owner deploys.
2. No doctor can create a visit or entry for an unassigned patient (care link closed).
3. A finished visit changes only through *salah input* and corrections, and every version
   is readable in `_history` and in the audit log.
4. Stated gaps (KFA, SNOMED complaint, SpO₂ code choice, ICD-10 subset) are written in the
   spec and carried to the thesis.
