# Admin Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Seven admin pages (Ringkasan, Pasien, Dokter, Akun, Papan, Sesi, Log) that manage every entry of the system from the browser, disable instead of delete, and leave every change in the audit log.

**Architecture:** A new admin service and router on the server (`fhir_server/services/admin.py`, `fhir_server/routes/admin.py`) that build FHIR resources and run them through the existing FHIR service and validation; plain pages under `website/admin/` whose logic sits in Node-tested view modules under `website/src/admin/`.

**Tech Stack:** as the roles plan: FastAPI, SQLite, pytest; plain JS modules, `node --test`.

**Spec:** `docs/design/specs/2026-12-01-admin-dashboard-design.md` (A1 to A12). Requires the roles plan `docs/design/plans/2026-12-01-roles-and-app-shell.md` to be complete (roles, guard, nav, account API, assignment, audit).

## Global Constraints

- No deletion from the dashboard; disable and retire only (A3).
- NIK: 16 digits starting `9900` on every Patient or Practitioner create by a non-CLI caller and on updates that change the NIK; seeded records keep theirs (A1).
- The server fills the Patient elements SATUSEHAT requires that the form does not ask, like `make_test_patient` (A1).
- Disabling a patient or doctor disables their account; enabling does not re-enable it (A5).
- Disabling a doctor or retiring a board is refused while they have an open session (A4).
- Admin opening a session must pick a doctor from the patient's assigned, active doctors (A12).
- A recording = raw-capture Observations under one session's Encounter (A11).
- Pages: Indonesian, plain forms and tables, `textContent` only, no inline scripts, shared top bar and guard from the roles plan.
- Every action leaves exactly one audit row (A10).
- Commit per task; never push without asking.

## Review Focus

1. Two admins editing the same patient: an update made from a stale form must not silently overwrite (Task 1 test `test_update_with_stale_version_conflicts`, using the resource version as `If-Match` or a `version` field).
2. A NIK with spaces or 15 digits pasted into the form: refused with a readable Indonesian message, not a raw validation dump (Task 1 test `test_nik_rule_messages`).
3. Enabling a patient whose assigned doctor is now disabled: the patient comes back with that doctor still listed but marked inactive, and no session can be opened with them (Task 3 test `test_enable_patient_with_disabled_doctor`).
4. Very long lists (the campaign's large dataset, 100 patients, 500 sessions): pages page or limit, not freeze (Task 5 test `test_rows_paging` and the Sesi page limit of 50 per page).
5. Retiring a board that the Capture page has open: the board's next upload is refused with a clear message (Task 3 test `test_retired_board_upload_refused`).

---

### Task 1: Patient and doctor management on the server

**Files:**
- Create: `fhir_server/services/admin.py`, `fhir_server/validation/nik.py`
- Modify: `fhir_server/routes/admin.py`, `fhir_server/routes/fhir.py` (NIK rule on Patient and Practitioner create and update), `fhir_server/services/sessions.py` (reuse the address fill of `make_test_patient`)
- Test: `tests/test_admin_people.py`, `tests/test_nik_rule.py`

**Interfaces:**
- Produces:
  - `nik.check(resource: dict, previous: dict|None) -> str|None` (Indonesian message or None)
  - `AdminService(conn, settings)` with `create_patient(principal, form) -> dict`, `update_patient(principal, pid, form, version) -> dict`, `set_patient_active(principal, pid, active) -> dict`, `create_doctor(...)`, `update_doctor(...)`, `set_doctor_active(...)`; `form` keys: `name, nik, gender ("male"|"female"), birth_date (YYYY-MM-DD), city?, doctors?: [Practitioner refs], specialty?` (doctor)
  - Routes under `/fhir-r4/v1/admin`: `POST /patients`, `PUT /patients/{id}`, `POST /patients/{id}/active` `{active}`, `POST /doctors`, `PUT /doctors/{id}`, `POST /doctors/{id}/active` `{active}`; responses are the FHIR resource
  - Audit actions `patient_create`, `patient_update`, `patient_disable`, `patient_enable`, `doctor_create`, `doctor_update`, `doctor_disable`, `doctor_enable`

- [ ] **Step 1: Write failing tests**: `test_create_patient_minimal_form_passes_validation`, `test_nik_rule_messages` (`"9900 1234..."`, 15 digits, `3175...` new → refused; seeded patient edit without NIK change → ok), `test_update_with_stale_version_conflicts` (409), `test_disable_patient_disables_account_and_keeps_recordings` (admin still reads its Observations), `test_enable_does_not_enable_account`, `test_disable_doctor_refused_with_open_session`, `test_disable_doctor_disables_account`, `test_each_action_one_audit_row`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Server suite passes. **Step 5:** Commit `feat(server): admin patient and doctor management`.

### Task 2: Summary, boards and sessions on the server

**Files:**
- Modify: `fhir_server/services/admin.py`, `fhir_server/services/sessions.py`, `fhir_server/repositories/boards.py`, `fhir_server/routes/admin.py`, `fhir_server/routes/sessions.py`
- Test: `tests/test_admin_summary.py`, `tests/test_admin_boards_sessions.py`

**Interfaces:**
- Produces:
  - `GET /fhir-r4/v1/admin/summary` → `{patients, doctors, accounts, boards, open_sessions, sessions_with_recordings, chunks, recent_audit: [10 rows]}` (active counts)
  - `POST /api/boards/{serial}/name` `{name}` (Device.deviceName), `POST /api/boards/{serial}/retire` (Device.status `inactive`, refused with an open session), audit `board_rename`, `board_retire`
  - `GET /api/sessions?patient=&doctor=&board=&page=` (50 per page, open first) each with `recording: {chunks, first, last}` (A11)
  - `open_session` by an admin requires `practitioner` among the patient's assigned, active doctors (A12), else 409 with Indonesian text
  - Device writes from a retired board are refused (the board principal resolves to no open session)

- [ ] **Step 1: Write failing tests**: `test_summary_counts_on_seeded_db`, `test_board_rename_and_retire`, `test_retire_refused_with_open_session`, `test_retired_board_upload_refused`, `test_sessions_filter_and_page`, `test_recording_summary`, `test_admin_session_needs_assigned_active_doctor`, audit row per action.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Suite passes. **Step 5:** Commit `feat(server): admin summary, board and session management`.

### Task 3: Cross-entry rules

**Files:** Modify `fhir_server/services/admin.py`, `fhir_server/services/sessions.py`. Test: `tests/test_admin_rules.py`

- [ ] **Step 1: Write failing tests**: `test_enable_patient_with_disabled_doctor` (listed, marked inactive, session refused), `test_disabled_patient_hidden_from_doctor_home_search_but_history_kept` (doctor home search excludes inactive by default; direct read of history still allowed for an assigned doctor), `test_reassign_after_disable`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Suite passes. **Step 5:** Commit `feat(server): admin cross-entry rules`.

### Task 4: View modules for the admin pages

**Files:**
- Create: `website/src/admin/people.js`, `website/src/admin/accounts.js`, `website/src/admin/boards.js`, `website/src/admin/sessions.js`, `website/src/admin/audit.js`, `website/src/admin/table.js`
- Test: `website/tests/admin-*.test.js`

**Interfaces:**
- Produces (pure functions, no DOM except `table.render`):
  - `people.patientRow(resource) -> {id, name, nik, gender, birthDate, doctors: [{ref, name, active}], active}`; `people.patientForm(resource) -> form`; `people.formErrors(form) -> {field: message}` (client-side checks mirroring the server: NIK 16 digits `9900`, date format, name present)
  - `people.doctorRow`, `people.doctorForm` likewise
  - `accounts.row(a) -> {username, role, ref, active}`; `boards.row(b)`; `sessions.row(s)` with `recordingText` ("6 potongan, 10:01 sampai 10:02" or "Belum ada rekaman")
  - `audit.row(r) -> {when, who, what, target}` with Indonesian action names (`patient_create` → "Membuat pasien")
  - `table.render(tbody, rows, columns, {actions})`: `textContent` only; `table.page(rows, n, size=50)`
- [ ] **Step 1: Write failing tests** for each function with the values above, plus `test_rows_paging` and the `innerHTML` grep.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** `node --test "website/tests/*.test.js"` passes. **Step 5:** Commit `feat(website): admin view modules`.

### Task 5: Admin pages

**Files:**
- Create: `website/admin/pasien.html|.js`, `dokter.html|.js`, `akun.html|.js`, `papan.html|.js`, `sesi.html|.js`, `log.html|.js`; Modify `website/admin/index.html|.js` (Ringkasan), `website/src/nav.js` (admin items: Ringkasan, Pasien, Dokter, Akun, Papan, Sesi, Log, Capture, Review), `website/tests/pages.test.js`
- Test: `website/tests/pages.test.js`, `website/tests/nav.test.js`

Page contents follow spec goals 1 to 7: list with search or filter, *Tampilkan nonaktif* checkbox, a form for create and edit (same form, prefilled), action buttons (Nonaktifkan, Aktifkan, Atur ulang kata sandi, Pensiunkan papan, Akhiri sesi), and the server's OperationOutcome text shown under the form. Pasien and Dokter forms have *Buat akun login* (username, password) that calls the account API after the record is created.

- [ ] **Step 1:** Extend pages and nav tests to the seven pages → FAIL. **Step 2:** Build the pages. **Step 3:** `make test` passes. **Step 4:** Commit `feat(website): admin dashboard pages`.

### Task 6: Docs and browser walk

**Files:** Modify `docs/accounts/*.md` (dashboard first, CLI kept for admin accounts and unlock), `docs/RUN-GUIDE.md`, `docs/HOW-IT-WORKS.md`, `CLAUDE.md` Status. Create `docs/design/reports/2026-12-01-admin-browser-walk.md`.

- [ ] **Step 1:** Browser walk locally, then hosted: create a doctor with a login; create a patient with a login and assign the doctor; register a board; open a session (doctor picker shows only the assigned doctor) and record with the simulator; end it; see the recording summary; disable and enable each entry; reset a password and log in with it; read every action in *Log*; log in as the doctor and see the patient on *Pasien saya*. One line per step, pass or fail, in the report.
- [ ] **Step 2:** Update the docs. **Step 3:** Commit `docs: admin dashboard`.
