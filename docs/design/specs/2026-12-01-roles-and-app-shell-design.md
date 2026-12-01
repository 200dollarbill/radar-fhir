# Project 1: roles and app shell

Date: 2026-12-01. Status: design for the owner's review. Roadmap:
`2026-12-01-system-roadmap-design.md` (decisions R1 to R7 there bind this spec).

## Intent

Every user logs in on one page and lands on the home for their role, inside one shared
shell. The server becomes safe enough for account management from the internet (R2),
because project 2 puts it on the admin dashboard. Doctors get an explicit patient list
through assignment (R3). Nothing about recording changes.

## Goals

1. One login page; after login an admin lands on the admin home, a doctor on the doctor
   home, a patient on the patient home. Logging out returns to the login page.
2. A shared shell (top bar) whose links depend on the role, used by the new pages and by
   the existing Sessions, Capture and Review pages.
3. Pages check the role: opening a page of another role sends the user to their own home;
   no login sends them to the login page. The server still decides every access (the page
   check is only convenience).
4. Patient assignment: a patient can be assigned to one or more doctors; an assigned doctor
   can read the patient and open sessions for them, as a participant can today.
5. Login hardening: account lockout on the server, password rules, an audit log of logins
   and of every change made through the API.
6. Account management allowed from the internet for admins (R2), for doctor and patient
   accounts.

## Non-goals

- The dashboard pages themselves (project 2), the doctor's patient page and RME forms
  (project 3), the patient portal content (project 4). Project 1 delivers each home as a
  page with the shell and a short placeholder (*Halaman ini sedang dibangun*), except that
  the doctor home already lists assigned patients (it proves R3 end to end).
- Changing Capture, Review, the recording path, the board key or the Worker's forwarding.
- Self sign-up, email, password reset by the user, two-factor login.

## Anti-goals

- A route that lets a non-admin manage accounts, or lets anyone create an admin account
  from the internet.
- A login that reveals whether a username exists.
- Breaking a recording in progress or the hosted site.

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | New pages live in `website/` next to the existing ones and are served under the existing `/capture/` prefix: `login.html`, `admin/index.html`, `dokter/index.html`, `pasien/index.html`. The Worker redirect for `/` changes to `/capture/login.html` | Keeps FastAPI's mount and the Worker build unchanged. Renaming the prefix is a separate tidy-up (builder's call: not now) |
| D2 | New pages are in Indonesian. Existing pages keep their English text for now | Doctors and examiners read Indonesian; translating Capture is not needed for this project |
| D3 | Shell: `website/src/nav.js` gains role-aware items. Admin: Ringkasan, Pasien, Dokter, Akun, Papan, Sesi, Log, Capture, Review. Doctor: Pasien saya, Sesi, Capture, Review. Patient: Rekam saya. Items whose pages do not exist yet are left out until their project lands | One top bar everywhere (existing convention) |
| D4 | A small module (e.g. `website/src/roles.js`) holds the rules: `homeFor(role)`, `allowed(role, page)`; each page calls one guard at load. Login keeps the existing `website/src/auth.js` and its storage key `prata-auth` | Pure functions, Node-testable like the rest |
| D5 | Assignment uses FHIR `Patient.generalPractitioner` (0..*, Reference to Practitioner) | Native R4 element; no new table. If the server's strict Patient model rejects the element today, extend the model and rules |
| D6 | An **assigned** doctor reads the patient's **whole history**: the Patient, all of the patient's Encounters and Observations (and, from project 3, every RME entry), including those made with other doctors, and may open sessions for the patient. An unassigned doctor keeps today's rule: only Encounters they took part in and their Observations. Unassigning removes whole-history access but not access to Encounters the doctor took part in | Owner, 2026-12-01: the integrated view needs the full history |
| D7 | Lockout: after 5 failed logins for one username within 15 minutes, that username is refused for 15 minutes **for logins that come through the Worker** (`X-PRATA-Public`), with the same 401 answer as a wrong password. Logins made on the laptop are not locked out, so an attacker cannot lock the admin out of their own machine. A CLI command `unlock-account --username U` clears a lockout. Counted on the server (SQLite). The Worker's per-address limit stays | Closes the 2026-11-19 gap (slow guessing) without a denial of service on the only admin (decided after the builder check) |
| D8 | Passwords set through the API: at least 10 characters, not equal to the username. The laptop CLI applies the same rule | Simple, testable |
| D9 | Audit log: a SQLite table `audit_log` (time, actor account, actor role, action, target, short detail, whether it came through the Worker). Written for login success, login failure, lockout, every create, update and delete through the FHIR and admin APIs, account changes, assignment changes, session open and end. Never stores passwords or tokens. Readable only by admins (`GET /fhir-r4/v1/admin/audit`, newest first, paged) | SIRJ has one; R2 makes the admin login powerful, so changes must be traceable. FHIR AuditEvent was considered and not used: not in the SATUSEHAT corpus and heavier than needed |
| D10 | Account API (admin only, internet allowed): create doctor or patient account (linked to an existing Practitioner or Patient, or creating one as the CLI does), list, disable, enable, reset password (admin sets a new one). Admin accounts can be created only on the laptop CLI. An admin cannot disable their own account | R2, with the anti-goal on admin creation |
| D11 | The `X-PRATA-Public` check in `routes/admin.py` and the Worker's admin block (`hosting/src/worker.js`, the `ADMIN` rule) are removed for the routes above; the Worker keeps forwarding them with `X-PRATA-Public: 1` so the audit log records the source | R2 replaces the 2026-11-19 rule; this is the recorded ruling |
| D12 | A disabled account's existing token stops working on its next request (already true). A password reset does not end existing tokens; they expire within one hour | Existing behaviour; acceptable for the prototype, stated as a limit |
| D14 | One-time migration (a CLI command, run once on `data/fhir_server.db`, idempotent): every doctor who took part in a patient's Encounter is added to that patient's `generalPractitioner`. Seeded records keep their existing NIKs | No doctor starts with an empty home (drafting decision) |
| D15 | No session can be opened for a disabled patient, by or for a disabled doctor, or on a retired board | Disable means out of use (drafting decision) |
| D13 | `GET /fhir-r4/v1/admin/...` and other new JSON endpoints answer errors as OperationOutcome like the rest of the server | Existing convention |

## What the builder decides

File names inside `website/` beyond D1, the exact endpoint paths for accounts and
assignment (keep them under `/fhir-r4/v1/admin/` or `/api/`, matching existing routes), page
styling (reuse `site.css`), the lockout table layout, paging size for the audit log,
whether assignment is set through the account or patient endpoints, and test file layout.

## Testing

- Server (pytest): lockout (5 failures through the Worker then refused, same answer, unlock
  after the window or by the CLI, success resets the count, laptop logins never locked),
  whole-history read for an assigned doctor and participant-only read for others, the
  migration (idempotent), password rule, account API by role (admin ok, doctor and
  patient 403, admin cannot create admin, cannot disable self), from-internet header now
  allowed and logged, audit rows for each listed action and none containing a password,
  assignment read and session rules (assigned doctor ok, other doctor 403, participant
  still ok after unassignment).
- Website (Node): `homeFor`, `allowed`, role nav items, redirect decisions.
- Hosting (Node): `/` redirect to the login page; admin routes forwarded with the public
  header.
- Browser walk (local, then hosted): log in as each role, land on the right home, try
  another role's page and get sent home, log out, five wrong passwords then the right one
  is refused, a recording on Capture still works.
- `make test` green; counts reported.

## Acceptance

1. Each role lands on its home after login and cannot stay on another role's page.
2. The doctor home lists exactly the doctor's assigned patients.
3. Lockout, password rules and audit log behave as in Testing.
4. Account management works from the hosted address for an admin and is refused for
   everyone else; admin accounts cannot be created from the web.
5. Capture records a session end to end as before.
6. `docs/HOW-IT-WORKS.md` §3 and `docs/accounts/` updated to the new rules.
