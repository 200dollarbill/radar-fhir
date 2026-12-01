# Project 2: admin dashboard

Date: 2026-12-01. Status: design for the owner's review. Roadmap:
`2026-12-01-system-roadmap-design.md`. Builds on project 1
(`2026-12-01-roles-and-app-shell-design.md`: shell, guard, account API, assignment, audit log).

## Intent

The admin manages every entry of the system from the browser, the way SIRJ's admin does:
patients, doctors, accounts, boards, sessions, and can see what changed. It is the place
where a test patient is created, given a doctor and a login, before the doctor and the
patient ever log in.

## Goals

1. **Ringkasan** (`admin/index.html`): counts of active patients, doctors, accounts, boards,
   open sessions, recordings; the ten most recent audit entries.
2. **Pasien**: list with search by name or NIK; create; edit; disable and enable; assign
   and unassign doctors; create a patient login from the same page.
3. **Dokter**: list; create; edit; disable and enable; create a doctor login from the same
   page; see how many patients each has.
4. **Akun**: list all accounts with role, linked record and status; create a doctor or
   patient account; reset password; disable and enable.
5. **Papan**: list boards with their session; register (as today); rename; retire.
6. **Sesi**: list sessions (open first, then ended), filter by patient, doctor or board;
   open a session (doctor picked from the patient's assigned doctors, A12); end a session;
   show each session's recording summary (A11).
7. **Log**: the audit log, newest first, filter by actor or action, paged.

## Non-goals

- Deleting anything (disable or retire only, so recordings never lose their patient).
- Editing or deleting recordings, ECG or RME entries (project 3 is where clinical data is
  written).
- Charts, exports, bulk import, real patient data.

## Anti-goals

- An entry that can be created in a state the FHIR server would reject (every form goes
  through the server's validation and shows its OperationOutcome message).
- A disabled patient or doctor whose recordings disappear from the doctor's or admin's view.
- Retiring a board or disabling a doctor in the middle of an open session without ending
  the session first.

## Decisions

| # | Decision | Why |
|---|---|---|
| A1 | Patient form fields: name, NIK, gender, birth date, address city (optional), assigned doctors. The server completes what SATUSEHAT validation requires and the form does not ask (fixed synthetic address with administrative codes, `multipleBirthBoolean: false`), the way `make_test_patient` does today. NIK must be 16 digits starting `9900`: the server enforces it on every Patient and Practitioner **create** by a non-CLI caller, and on updates that **change** the NIK. Seeded records keep their NIKs and stay editable | Ethics: no real identities through the web; the form must never produce an entry the server rejects (decided after the builder check) |
| A2 | Doctor form fields: name (with title), NIK (same synthetic rule), gender, optional specialty text | Matches the Practitioner the CLI creates |
| A3 | Disable maps to FHIR: `Patient.active = false`, `Practitioner.active = false`, the account's `active = 0`, `Device.status = inactive` for a retired board. Lists hide disabled entries unless *Tampilkan nonaktif* is ticked | Disable instead of delete (roadmap) |
| A4 | Disabling a doctor or retiring a board is refused while they have an open session; the message says which session to end first | Anti-goal 3 |
| A5 | Disabling a patient or a doctor also disables their account, if any; enabling does not re-enable it automatically | Fewer surprises; account state stays explicit |
| A6 | Reset password: the admin types the new password (rule D8 of project 1) and tells the user; the page shows it once | No email in scope |
| A7 | Pages are plain HTML forms and tables with the shared shell; view logic (rows, filters, form to FHIR resource, error text) lives in small Node-tested modules, page scripts only wire them | Approach A |
| A8 | Lists use the FHIR search API where it exists (`Patient?name=`, `Patient?identifier=`) and the admin endpoints of project 1 for accounts and audit; a summary endpoint returns the counts in one call | Fewer calls over the tunnel |
| A9 | Sessions page: the current `sessions.html` stays for doctors until project 3 moves *Buka sesi* to the patient page; the admin's *Sesi* page reuses its logic (`website/src/sessions-view.js`) | No duplicate session logic |
| A11 | A **recording** is the set of raw-capture Observations stored under one session's Encounter. *Ringkasan* counts sessions with at least one recording and the total chunks; *Sesi* shows per session the chunk count and the first and last chunk time. Loading a recording from the server into Review is left for later | Defines the term; Review stays untouched (drafting decision) |
| A12 | When the admin opens a session, the form has a doctor picker limited to the patient's assigned doctors; the request is refused if the doctor is not assigned or is disabled | R3, and no silent "first Practitioner" default (drafting decision) |
| A10 | Every change made from the dashboard appears in the audit log (project 1 D9) | Traceability |

## What the builder decides

Page file names under `website/admin/`, endpoint paths for the summary and board rename and
retire (under the existing admin or sessions routers), table columns beyond those named,
paging size, the exact Indonesian wording of labels and messages, whether forms are inline
or on separate pages.

## Testing

- Server (pytest): synthetic NIK rule on create and update; disable and enable for each
  entry type and the effects in A3 to A5; refusals in A4; summary counts against a seeded
  database; board rename and retire; every dashboard action leaves one audit row.
- Website (Node): each view module (row building, filters, form to resource, resource to
  form, error messages).
- Browser walk (local, then hosted): create a doctor with a login, create a patient with a
  login, assign them, register a board, open and end a session, disable and enable each,
  reset a password and log in with it, read the actions back in *Log*; then log in as that
  doctor and see the patient on *Pasien saya*.
- `make test` green; counts reported.

## Acceptance

1. Every goal 1 to 7 works in the browser walk, locally and on the hosted address.
2. No dashboard action deletes data; disabled entries keep their recordings visible to the
   admin.
3. Every action shows up in the audit log with the right actor.
4. `docs/accounts/` rewritten around the dashboard (the laptop CLI stays documented for
   admin accounts).
