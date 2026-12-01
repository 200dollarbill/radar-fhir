# Roles and App Shell Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One login page, a home per role inside a shared top bar, patient to doctor assignment with whole-history access, login lockout, password rules, an audit log, and account management opened to admins over the internet.

**Architecture:** Server changes in `fhir_server/` (new `audit` and `logins` repositories, auth route, admin routes, authz, CLI), Worker rule change in `hosting/src/worker.js`, and new plain pages in `website/` sharing `src/roles.js` and `src/nav.js`. No framework, no build step.

**Tech Stack:** Python 3.12, FastAPI, SQLite, pytest (`.venv`); plain JavaScript ES modules, `node --test`; Cloudflare Worker.

**Spec:** `docs/design/specs/2026-12-01-roles-and-app-shell-design.md` (decisions D1 to D15), roadmap `docs/design/specs/2026-12-01-system-roadmap-design.md`.

## Global Constraints

- Approach A: plain HTML and JS modules, no framework, no bundler, scripts only from the site (`Content-Security-Policy: default-src 'self'`): no inline scripts or handlers.
- New pages Indonesian; existing pages keep English text (D2).
- New pages under `website/` served at `/capture/...`: `login.html`, `admin/index.html`, `dokter/index.html`, `pasien/index.html` (D1). Links inside new pages and the role nav use absolute paths `/capture/...`.
- Errors from new endpoints are OperationOutcome JSON with `application/fhir+json` (D13).
- Lockout: 5 failures per username within 15 minutes ⇒ 15 minutes refused, only for requests carrying `X-PRATA-Public` (D7). Same 401 body as a wrong password (`rule_number=20007`, "Authentication failed").
- Passwords set through API or CLI: length ≥ 10 and ≠ username (D8).
- Admin accounts: CLI only. Web may create doctor and patient accounts. An admin cannot disable their own account (D10).
- Audit rows never contain a password, hash or token (D9).
- Real database `data/fhir_server.db`: never `seed --reset`; the migration (D14) is idempotent.
- Commit per task; never push without asking.

## Review Focus

1. Search results leaking across doctors: an assigned doctor's `Encounter?subject=` and `Observation?subject=` must return the other doctors' rows for that patient, and an unassigned doctor's must still be filtered (Task 4 test `test_whole_history_search`).
2. Lockout as a username oracle: a locked username, an unknown username and a wrong password must give byte-identical 401 bodies (Task 2 test `test_lockout_same_answer_as_wrong_password`).
3. Stored script: a patient name like `<img src=x onerror=alert(1)>` must render as text on the doctor home (Task 6 test `test_patient_list_renders_text_only` and a grep test that no new module uses `innerHTML`).
4. A token issued before an account was disabled keeps working on the new endpoints: every new route must call `get_principal` (Task 3 test `test_disabled_token_refused_on_account_api`).
5. Old bookmarks: `/capture/sessions.html` opened by a patient must send them to `/capture/pasien/`, not show an empty page (Task 6 test on `allowed`).

---

### Task 1: Audit log and login-failure storage

**Files:**
- Modify: `fhir_server/db.py` (schema)
- Create: `fhir_server/repositories/audit.py`, `fhir_server/repositories/logins.py`
- Test: `tests/test_audit_repo.py`, `tests/test_logins_repo.py`

**Interfaces:**
- Produces:
  - table `audit_log(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, actor_id TEXT, actor TEXT, role TEXT, action TEXT, target TEXT, detail TEXT, public INTEGER)`
  - table `login_failures(username TEXT, at TEXT)` with an index on `username`
  - `audit.record(conn, *, actor_id: str|None, actor: str, role: str, action: str, target: str = "", detail: dict|None = None, public: bool = False) -> None`
  - `audit.list(conn, *, limit: int = 50, before_id: int|None = None, actor: str|None = None, action: str|None = None) -> list[dict]` (newest first)
  - `logins.add_failure(conn, username: str, at: datetime) -> None`; `logins.recent_failures(conn, username: str, since: datetime) -> int`; `logins.clear(conn, username: str) -> None`

- [ ] **Step 1: Write failing tests**: `test_record_and_list_newest_first`, `test_list_filters_actor_and_action`, `test_list_pages_with_before_id`, `test_detail_round_trips_as_dict`, `test_record_rejects_secret_keys` (detail with key `password`, `password_hash` or `token` raises `ValueError`), `test_failures_counted_since`, `test_clear_removes_username_only`, `test_init_is_idempotent_on_existing_db` (run `db.init` twice on a db that has the old schema).
- [ ] **Step 2:** `.venv/bin/python -m pytest tests/test_audit_repo.py tests/test_logins_repo.py -q` → FAIL (module missing).
- [ ] **Step 3:** Add the two `CREATE TABLE IF NOT EXISTS` statements and the index to the schema string; implement both modules (detail stored as JSON text).
- [ ] **Step 4:** Tests pass; `.venv/bin/python -m pytest tests -q` all pass.
- [ ] **Step 5:** Commit `feat(server): audit log and login failure tables`.

### Task 2: Login lockout, password rule, unlock command

**Files:**
- Create: `fhir_server/auth/policy.py`
- Modify: `fhir_server/routes/auth.py`, `fhir_server/cli.py` (`_new_password`, new `unlock-account`)
- Test: `tests/test_login_lockout.py`, `tests/test_password_policy.py`, `tests/test_cli_accounts.py` (extend)

**Interfaces:**
- Consumes: `logins.*`, `audit.record` (Task 1).
- Produces:
  - `policy.check_password(username: str, password: str) -> str|None` (error text in Indonesian or None); constants `MIN_LENGTH = 10`, `MAX_FAILURES = 5`, `WINDOW = timedelta(minutes=15)`
  - `/auth/token` behaviour per D7; audit actions `login`, `login_failed`, `login_locked`
  - CLI `unlock-account --username U` (prints `unlocked U`)

- [ ] **Step 1: Write failing tests**:
  - `test_password_rules`: `"short"`→error, `"aaaaaaaaaa"` with username `"aaaaaaaaaa"`→error, `"cukup-panjang-1"`→None.
  - `test_lockout_after_five_public_failures`: 5 wrong posts with header `X-PRATA-Public: 1`, then the right password → 401.
  - `test_lockout_same_answer_as_wrong_password`: bodies of (locked user, right password), (unknown user), (wrong password) are equal.
  - `test_laptop_login_never_locked`: after 5 public failures, the right password without the header → 200.
  - `test_lockout_expires` (monkeypatch the clock in `policy` by 16 minutes) → 200.
  - `test_success_clears_failures`: 4 failures, success, 4 failures, success → both 200.
  - `test_login_events_audited`: rows `login_failed`, `login_locked`, `login` with `public` set; no row text contains the password.
  - `test_unlock_account_cli`: lock through the API, run `unlock-account`, login → 200.
  - CLI `add-account` and `set-password` refuse a 9 character password with exit code 2 and the rule text.
- [ ] **Step 2:** Run them → FAIL.
- [ ] **Step 3:** Implement `policy.py`; in `token()` count failures only when `X-PRATA-Public` is present, check the lock before verifying the password, clear on success, record audit rows; call `policy.check_password` in `_new_password` and wherever the CLI sets a password; add the `unlock-account` subcommand.
- [ ] **Step 4:** Full server suite passes.
- [ ] **Step 5:** Commit `feat(server): login lockout, password rule, unlock command`.

### Task 3: Account API for admins over the internet

**Files:**
- Modify: `fhir_server/routes/admin.py`, `fhir_server/repositories/accounts.py`, `hosting/src/worker.js`
- Test: `tests/test_admin_accounts_api.py`, `hosting/tests/worker.test.js` (update)

**Interfaces:**
- Consumes: `policy.check_password`, `audit.record`.
- Produces (all under `/fhir-r4/v1/admin`, admin only, OperationOutcome errors):
  - `POST /accounts` body `{username, password, role: "doctor"|"patient", ref?, name?}`; `role="admin"` → 403 "Akun admin hanya dibuat di laptop"; `doctor` without `ref` creates a Practitioner like the CLI (`make_test_practitioner`); `patient` requires `ref` to an existing Patient. 201 `{username, role, ref}`
  - `GET /accounts` → every account (`accounts.list_all`) `[{username, role, ref, active}]`
  - `POST /accounts/{username}/disable`, `POST /accounts/{username}/enable`, `POST /accounts/{username}/password` body `{password}`
  - `GET /audit?limit=&before=&actor=&action=` → `audit.list`
  - Audit actions: `account_create`, `account_disable`, `account_enable`, `account_password` (target = username)
  - Worker: the `ADMIN` block removed; `/fhir-r4/v1/admin/...` forwarded with `X-PRATA-Public: 1` like every API path

- [ ] **Step 1: Write failing tests**: `test_admin_creates_doctor_account_from_public`, `test_web_cannot_create_admin`, `test_doctor_and_patient_get_403`, `test_patient_account_needs_existing_patient`, `test_disable_enable_and_reset`, `test_admin_cannot_disable_self`, `test_weak_password_refused`, `test_duplicate_username_409`, `test_disabled_token_refused_on_account_api`, `test_actions_audited_with_public_flag`, `test_audit_endpoint_admin_only`; Worker: `admin paths are forwarded with X-PRATA-Public` (replace the old 403 test).
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Remove `_laptop_only`; implement the routes; delete the Worker's `ADMIN` rule and its comment.
- [ ] **Step 4:** `.venv/bin/python -m pytest tests -q` and `node --test "hosting/tests/*.test.js"` pass.
- [ ] **Step 5:** Commit `feat(server): account management for admins from the web`.

### Task 4: Assignment and whole-history access

**Files:**
- Modify: `fhir_server/authz.py`, `fhir_server/services/fhir_service.py` (doctor post-filter), `fhir_server/services/sessions.py` (`open_session`), `fhir_server/validation/` (accept `Patient.generalPractitioner` if the strict model or rules reject it), `fhir_server/routes/admin.py`, `fhir_server/cli.py`
- Test: `tests/test_assignment.py`

**Interfaces:**
- Produces:
  - `authz.assigned(conn, practitioner_ref: str, patient_id: str) -> bool` (reads `Patient.generalPractitioner`)
  - Doctor rules: assigned ⇒ read Patient and all its Encounters and Observations; otherwise today's participant rules (D6)
  - `open_session`: a doctor may open for an assigned or participated patient; refused (409, Indonesian text) for an inactive Patient (`active` false), inactive Practitioner, or Device with `status` `inactive` (D15)
  - `POST /fhir-r4/v1/admin/assignments` body `{patient: "Patient/<id>", practitioner: "Practitioner/<id>", assigned: bool}` → updates `generalPractitioner` through the FHIR service (validated, versioned), audit action `assign` / `unassign`
  - Search param for doctors: `Patient?general-practitioner=Practitioner/<id>` matches on the element
  - CLI `migrate-assignments` (prints `added N`, second run prints `added 0`) (D14)

- [ ] **Step 1: Write failing tests**: `test_assigned_doctor_reads_whole_history` (doctor B assigned reads Encounter and Observations of a session run by doctor A), `test_whole_history_search` (subject search returns A's rows for B; unassigned doctor C gets 403 or empty as today), `test_unassign_keeps_participated_access`, `test_assigned_doctor_opens_session`, `test_session_refused_for_inactive_patient_doctor_or_board`, `test_assignment_endpoint_validates_and_audits`, `test_general_practitioner_search`, `test_migrate_assignments_idempotent`.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement. Keep `participates_in_patient` and add the assigned branch to `check`, `filter_search` and the service post-filter for doctors.
- [ ] **Step 4:** Full server suite passes (existing authz tests unchanged).
- [ ] **Step 5:** Commit `feat(server): patient assignment with whole-history access`.

### Task 5: Audit of clinical and session changes

**Files:**
- Modify: `fhir_server/routes/fhir.py` (create, update, delete), `fhir_server/routes/sessions.py` (open, end, board register, test patient)
- Test: `tests/test_audit_writes.py`

**Interfaces:**
- Consumes: `audit.record`.
- Produces: audit actions `create`, `update`, `delete` (target `Type/id`), `session_open`, `session_end`, `board_register`, `patient_create`; actor from the principal (device writes: actor `device:<Device id>`, role `device`). Board chunk uploads are recorded too (one row per Observation create).

- [ ] **Step 1: Write failing tests**: one test per action listed, plus `test_rejected_write_not_audited` (a 400 leaves no row).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement after the successful write only. **Step 4:** Suite passes. **Step 5:** Commit `feat(server): audit writes and sessions`.

### Task 6: Login page, role homes and role-aware top bar

**Files:**
- Create: `website/src/roles.js`, `website/login.html`, `website/login.js`, `website/admin/index.html`, `website/admin/index.js`, `website/dokter/index.html`, `website/dokter/index.js`, `website/pasien/index.html`, `website/pasien/index.js`, `website/src/patient-list.js`
- Modify: `website/src/nav.js`, `website/sessions.js`, `website/app.js`, `website/review.js` (call the guard), `website/tests/pages.test.js`, `hosting/build.mjs` (`REDIRECTS`)
- Test: `website/tests/roles.test.js`, `website/tests/patient-list.test.js`, `website/tests/nav.test.js` (extend), `website/tests/pages.test.js`, `hosting/tests/build.test.js`

**Interfaces:**
- Consumes: `auth.js` (`login`, `saveAuth`, `loadAuth`), the endpoints of Tasks 3 and 4.
- Produces:
  - `roles.homeFor(role: "admin"|"doctor"|"patient") -> string` → `/capture/admin/`, `/capture/dokter/`, `/capture/pasien/`
  - `roles.allowed(role, path: string) -> boolean`: admin all pages; doctor `dokter/`, `sessions.html`, Capture (`/capture/`, `index.html`), `review.html`; patient `pasien/` only
  - `roles.guard({auth, path}) -> {redirect: string}|null`: no login → `/capture/login.html`; not allowed → `homeFor(role)`
  - `nav.navItems(path, role)`: admin `Ringkasan` (admin/), `Sesi` (sessions.html), `Capture`, `Review`; doctor `Pasien saya` (dokter/), `Sesi`, `Capture`, `Review`; patient `Rekam saya` (pasien/). Absolute hrefs. Items of project 2 pages are added by that plan.
  - `patientList.rows(bundle) -> [{name, nik, id}]` and `patientList.render(tbody, rows)` using `textContent` only
  - Hosting `REDIRECTS = "/ /capture/login.html 302\n"`
  - Login page: Indonesian labels, after success `location.replace(homeFor(role))`; error text from the server or "Nama pengguna atau kata sandi salah."
  - Homes: admin and patient show the shell and *Halaman ini sedang dibangun*; doctor lists `Patient?general-practitioner=<own ref>` (name, NIK).

- [ ] **Step 1: Write failing tests**: `homeFor` per role; `allowed` table (including `test_patient_sent_home_from_sessions`); `guard` with no auth, expired auth, wrong role; nav items per role with `aria-current`; `rows` from a Bundle with two patients; `test_patient_list_renders_text_only` (a name containing `<img ...>` stays text in a fake DOM); `test_no_innerhtml_in_new_modules` (grep the new files); pages test covers the four new pages (nav present, guard script loaded, no inline script); build test for the redirect.
- [ ] **Step 2:** `node --test "website/tests/*.test.js"` and `node --test "hosting/tests/*.test.js"` → FAIL.
- [ ] **Step 3:** Implement the modules and pages; existing pages call `guard` before their main code.
- [ ] **Step 4:** `make test` passes; report the counts.
- [ ] **Step 5:** Commit `feat(website): login page, role homes, role-aware top bar`.

### Task 7: Docs and browser walk

**Files:**
- Modify: `docs/HOW-IT-WORKS.md` (§3 roles table, §7 hosted, §8 not built), `docs/accounts/README.md`, `admin.md`, `doctor.md`, `patient.md`, `docs/RUN-GUIDE.md` (login page, unlock, migration), `CLAUDE.md` Status line
- Create: `docs/design/reports/2026-12-01-roles-browser-walk.md`

- [ ] **Step 1:** Run `migrate-assignments` on a copy of `data/fhir_server.db` and check the result; then, with the owner's go-ahead and the server stopped, back up `data/fhir_server.db` and run it on the real database. Record both outputs.
- [ ] **Step 2:** Browser walk on `make server` (Claude in Chrome): each role logs in and lands home; each role opens another role's page and is sent home; logout; 5 wrong passwords through the hosted address then the right one is refused, the laptop login still works, `unlock-account` clears it; Capture records with the simulator end to end. Record pass or fail per line in the report, with the date.
- [ ] **Step 3:** Update the docs to the new rules (accounts from the dashboard come in project 2; for now the API and CLI).
- [ ] **Step 4:** Commit `docs: roles, lockout and assignment`.
