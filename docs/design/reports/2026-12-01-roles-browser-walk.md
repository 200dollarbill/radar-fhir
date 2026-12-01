# Roles and app shell: migration and browser walk

Date: 2026-12-01. Plan: `docs/design/plans/2026-12-01-roles-and-app-shell.md`, Task 7.
Spec: `docs/design/specs/2026-12-01-roles-and-app-shell-design.md`.

## 1. Assignment migration (D14)

| Run | Database | Output |
|---|---|---|
| 1 | copy of `data/fhir_server.db` (scratch) | `added 3` |
| 2 | same copy, again | `added 0` (idempotent) |
| 1b | fresh copy, after the final-review fix that lists pairs | `assigned Patient/P60342657282 Practitioner/N10000000` (*Sesi INSPECT1*), `assigned Patient/P56980644891 Practitioner/N10000000` (*Sesi EVAL-RADAR-1*), `assigned Patient/P10000000001 Practitioner/N10000000` (*Budi Santoso*), `added 3`. *Sesi HELLO001* has no visit with a doctor, so it stays unassigned |
| 3 | `data/fhir_server.db` (real), run by the owner with the server stopped, after a backup (`data/fhir_server.db.bak-2026-12-01`) | checked read-only afterwards: P10000000001, P56980644891 and P60342657282 list `Practitioner/N10000000`; P95320909286 none. Same three pairs as run 1b |

## 2. Local browser walk

Setup: a server on `127.0.0.1:8010` with a freshly seeded scratch database (not the real
one), one `capture-session` visit for the seeded doctor, and `migrate-assignments`
(`added 1`). Browser: Chrome through Claude in Chrome. Lockout lines send the Worker's
`X-PRATA-Public: 1` header from the page with `fetch`, because the local site has no
Worker in front.

| # | Check | Result |
|---|---|---|
| 1 | No login, open `/capture/dokter/` → login page | pass |
| 2 | Doctor logs in → `/capture/dokter/`, lists exactly the one assigned patient (*Sesi W001*, NIK 9900…); the seeded unassigned patient is not listed | pass |
| 3 | Doctor opens `/capture/admin/` and `/capture/pasien/` → sent back to `/capture/dokter/` | pass |
| 4 | Doctor on `/capture/sessions.html`: stays, bar *Pasien saya, Sesi\*, Capture, Review* | pass |
| 5 | **Keluar** → login page, `prata-auth` cleared; then `/capture/review.html` → login page | pass |
| 6 | Patient logs in → `/capture/pasien/` (*Halaman ini sedang dibangun*), bar *Rekam saya* only | pass |
| 7 | Patient opens `/capture/sessions.html` (old bookmark) and `/capture/` → sent to `/capture/pasien/` | pass |
| 8 | Admin logs in → `/capture/admin/`, bar *Ringkasan, Sesi, Capture, Review*; may open `/capture/pasien/` | pass |
| 9 | 5 wrong passwords with the public header, then the right one with the header → 401, same body length (147 bytes) as a wrong password | pass |
| 10 | Right password without the header (laptop) after the lockout → 200 | pass |
| 11 | Lock again, `unlock-account --username patient` → `unlocked patient`; right password with the header → 200 | pass |
| 12 | Wrong password on the login page → *Nama pengguna atau kata sandi salah.* | pass |
| 13 | Admin on Capture: simulated board, **Register this board**, session opened, **Check again**, **Record** 8 s, **Stop** → *✓ Saved: 8 s of W002 (1 chunk) stored on the server*; 808 samples, 1 chunk confirmed, 0 rejected | pass |
| 14 | `GET /fhir-r4/v1/admin/audit` after the walk: `login`, `login_failed`, `login_locked` (public), `board_register`, `session_open`, `create` (the chunk) present; no password in any row | pass |

## 3. Not done here

- **Hosted walk** (`https://prata.haifa.workers.dev`): the owner deployed on
  2026-12-01; the walk itself needs the laptop running `make server` and `make tunnel`. Then repeat lines 1 to 13 on the hosted address,
  with real Worker traffic for 9 to 11.
- The migration on the real database (section 1, run 3).
- Capture as a **doctor** (line 13 used the admin; the doctor path differs only in who
  opens the session, which `tests/test_assignment.py` covers).
