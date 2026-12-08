# PRATA system roadmap: roles, admin, doctor, patient, data

Date: 2026-12-01. Status: brainstormed with the owner; projects 1 and 2 have full specs,
3 and 4 are outlines, 5 is a note. Each project gets its own spec, plan and build.

## Why

The owner's final plan for the website: **a working role login, a system for each role,
and an admin dashboard for managing the entries.** The thesis goal stays the integrated
doctor view (RME, RADAR JVP, 12 lead ECG in one view, the project brief), and this roadmap is the
application around it. The senior thesis (Naulia Sahya Althafah, *Sistem Informasi Rawat
Jalan* (SIRJ), `docs/reference/seniors/`) is the main inspiration: separate staff and patient
areas, an admin that manages users and records, a doctor who reads and writes the medical
record, a patient who reads their own, layered security and an audit log.

## What the owner decided (2026-12-01)

| # | Decision |
|---|---|
| R1 | Three roles log in on one login page and land on their own home: admin dashboard, doctor home, patient home |
| R2 | The admin dashboard manages the entries **including accounts** (create, reset, disable). This replaces the 2026-11-19 rule that account management is laptop only |
| R3 | The doctor's home is *Pasien saya*: their assigned patients. The admin assigns patients to doctors |
| R4 | The doctor reads and writes the patient's data and RME, and makes and reads recording sessions. RME data also arrives by import (synthetic); both end up as the same FHIR records |
| R5 | The patient only reads: prescriptions, the doctor's advice and notes for them, and the history of past visits. No appointment booking: "schedule" means past visits only |
| R6 | Order: 1 roles and app shell, 2 admin dashboard, 3 doctor workspace, 4 patient portal, 5 data intake and integrated view |
| R7 | Build approach A: keep the current plain HTML and JavaScript modules with no build step and no framework ("keep it simple, no flashy stuff") |

Proposals accepted in conversation (owner did not object): disable instead of delete; an
audit log of every change; patients do not see raw waveforms, ECG traces or diagnosis
codes; prescriptions as MedicationRequest; advice for the patient kept separate from the
doctor's clinical notes.

## Approaches considered (how the website is built)

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| A | More plain pages and small tested modules, same as `website/` today, served by FastAPI and copied by the Worker | No new tools, tests and hosting unchanged, Capture untouched; more hand-written DOM code | **Chosen** (R7) |
| B | Single page app (Preact or Vue with Vite) | Faster forms; adds a build step to server and Worker, a bundle for the CSP, and two front-end styles beside Capture | Rejected |
| C | Server-rendered templates (FastAPI with Jinja) | Simple forms; breaks the split where the Worker serves pages and the laptop only data, every page view crosses the tunnel | Rejected |

## The projects

| # | Project | Spec | Depends on |
|---|---|---|---|
| 1 | Roles and app shell | `2026-12-01-roles-and-app-shell-design.md` (full) | today's server |
| 2 | Admin dashboard | `2026-12-01-admin-dashboard-design.md` (full) | 1 |
| 3 | Doctor workspace | outline below | 1, 2 (patients and assignment exist) |
| 4 | Patient portal | outline below | 3 (it shows what the doctor writes) |
| 5 | Data intake and integrated view | note below | 3, and the open questions O3, O4 |

### SIRJ to PRATA

| SIRJ | PRATA |
|---|---|
| Frontend staff (admin, dokter) and frontend pasien | `website/admin/`, `website/dokter/`, `website/pasien/` plus the existing Capture and Review |
| Admin manages patients, doctors, departments, appointments, encounters, screenings, records, users | Admin manages patients, doctors, accounts, boards, sessions, audit log (no departments, no appointments) |
| Health kiosk via Device API with API key and HMAC | Radar board via board key; challenge and response is the planned hardening (later, not in 1 to 4) |
| Doctor fills *rekam medis* per encounter | Doctor writes visit notes, diagnosis, vital signs, prescriptions, advice (project 3) |
| Patient sees appointments, screenings, records | Patient sees prescriptions, advice, past visits (project 4) |
| MySQL plus MongoDB hybrid | One SQLite store of FHIR resources (no change; hybrid database is not our question) |
| JWT, RBAC, bcrypt, rate limit 10 per minute, AES at rest, audit log | JWT, RBAC, PBKDF2, Worker rate limit, plus account lockout, password rules and audit log (project 1); no encryption at rest (data stays on the laptop) |
| Black box, integration, FHIR, security, consistency, benchmark tests | Pytest and Node tests per task, a browser walk per role, the Bab III test groups |

## Outline: project 3, doctor workspace

- *Pasien saya*: patients assigned to the doctor (R3), plus patients they already have
  Encounters with; search by name or NIK.
- Patient page with tabs: *Ringkasan RME*, *Sesi dan rekaman*, *EKG* (placeholder until
  project 5), *Tampilan terpadu* (placeholder until project 5). Buttons *Buka sesi* (opens a
  board session for this patient and links to Capture) and *Tulis RME*.
- RME writing, one form each, every write validated by the server:
  visit (Encounter with the complaint as text), diagnosis (Condition, one ICD 10 code,
  SATUSEHAT Condition rules), vital signs (Observation with the LOINC and UCUM table of
  `satusehat-terminology.md`), prescription (MedicationRequest), advice for the patient
  (CarePlan or a patient-visible note; decide in that spec).
- Server: add Condition, MedicationRequest and the advice resource to `SUPPORTED_TYPES` with
  validation rules; doctors may create and update them only for their patients.
- Open for its brainstorm: ICD 10 and medication code lists (a small local subset or free
  text with display only; SATUSEHAT uses KFA for medication), whether a visit must exist
  before a diagnosis, editing versus amending entries.

## Outline: project 4, patient portal

**Amended 2026-12-02:** prescriptions are removed from the system (spec
`2026-12-02-remove-resep-and-indonesian-ui-design.md`). Read "prescriptions" and
"MedicationRequest" below as struck out.

- *Rekam saya*: active prescriptions, advice and notes for the patient, past visits (date,
  doctor, location, status) and past measurement sessions (date only).
- Read-only; the server's patient rules extend to MedicationRequest and the advice
  resource, never Condition, raw Observations or ECG.
- Indonesian, plain wording, readable on a phone.

## Note: project 5, data intake and integrated view

Blocked on answers that sit in the proposal: where the 12 lead ECG data comes from (O3),
which synthetic RME source (O4), the file format branches A to C deliver, and the time
alignment tolerance. The patient page of project 3 reserves the tab for it. Brainstorm it
once O3 and O4 are answered.

## Anti-goals for all five

- Any screen that reads as a diagnosis, prediction or risk score.
- Real patient data entered through the web: identities stay synthetic (NIK prefix 9900).
- Breaking Capture, Review or a recording in progress.
- A second front-end stack or a build step.
