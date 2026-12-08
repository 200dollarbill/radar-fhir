# How PRATA works

This explains the whole program from the radar to the database: what each part does,
how a recording travels, who may see what, and what happens when something breaks. It
describes the code as of 2026-11-19. To *run* things, use `README.md` and
`docs/RUN-GUIDE.md`.

Words used below:
- **FHIR**: the medical data format the server speaks. Every record is a JSON
  "resource" with a type (Patient, Observation, ...).
- **SATUSEHAT**: Indonesia's national health data platform. PRATA copies its rules and
  identifier systems but never connects to it.
- **Encounter**: FHIR's word for a visit. Here, one recording session.
- **Observation**: one measured result. Here, 10 seconds of raw radar signal.

## 1. The pieces

| Piece | Folder | What it does |
|---|---|---|
| Board firmware | `firmware/radar_json/` | Runs on the M5Stack AtomS3R. Samples the radar's I and Q channels and the motion sensor 100 times a second and writes one JSON line per sample over USB |
| Website | `website/` | Three pages served at `/capture/`: **Sessions** (log in, plan who is recorded with which board), **Capture** (read the board, show the signal, record), **Review** (compare display methods on a saved file) |
| Worker | `hosting/` | Only when hosted. A small Cloudflare program at `https://prata.haifa.workers.dev` that serves the pages and passes API calls on to the laptop |
| Tunnel | `cloudflared` (`make tunnel`) | Only when hosted. A connection the laptop opens out to Cloudflare, so the Worker can reach the server without opening any port on the laptop |
| Server | `fhir_server/` | Checks who is asking, checks every record against the rules, and stores it. Listens on `127.0.0.1:8000` |
| Database | `data/fhir_server.db` | One SQLite file on the laptop. Everything the server stores is here |

## 2. One recording, end to end

```mermaid
sequenceDiagram
    participant B as Board (AtomS3R)
    participant C as Capture page (Chrome)
    participant W as Worker (hosted only)
    participant S as Server (laptop)
    participant D as data/fhir_server.db
    B->>C: JSON line per sample, 100 per second (USB, Web Serial)
    C->>B: BOARD?
    B->>C: BOARD {"id": "...", "key": "..."}
    C->>W: POST /api/board/session (Bearer: board key)
    W->>S: same request, through the tunnel
    S->>C: the open session: patient, Encounter, label
    Note over C: preview: movement waveform and I/Q plane (display only)
    Note over C: Record: every 10 s becomes one chunk, kept in the outbox first
    C->>W: POST /fhir-r4/v1/Observation (one chunk, Bearer: board key)
    W->>S: same request
    S->>S: who is it? may it write here? is the Observation valid?
    S->>D: store the Observation
    S->>C: 201 Created, so the chunk leaves the outbox
```

Step by step:

1. **The board samples.** A timer reads I (pin G7), Q (pin G8) and the motion sensor 100
   times a second and prints each sample as one JSON line over USB
   (`firmware/radar_json/radar_json.ino`, `firmware/radar_json/sampling.h`).
2. **The Capture page reads the board** through Chrome's Web Serial
   (`website/src/serial.js`). It sends `BOARD?`. The board answers with its chip ID and a
   key it made on first boot (`firmware/radar_json/board.h`, `website/src/board.js`).
3. **The page asks which session the board belongs to.** It posts the ID to
   `/api/board/session`, with the board's key as the password. The server answers with the
   patient, the Encounter and the label of the board's open session, or says there is none
   (`fhir_server/services/sessions.py`, `board_session`).
4. **The preview runs.** The page turns the last 10 s of I and Q into a movement
   waveform and draws the I/Q plane (`website/src/dsp/pipeline.js`, method `hybrid` by
   default). This is display processing only. It is not a measurement.
5. **Record.** Samples are grouped into chunks of 1000 samples (10 s) per channel
   (`website/src/chunker.js`). Each chunk becomes one FHIR Observation with code
   `raw-capture`, holding 8 channels as space-separated numbers
   (`website/src/observation.js`).
6. **The outbox keeps every chunk until the server confirms it.** Chunks are stored in the
   browser's IndexedDB first (`website/src/outbox.js`). The uploader sends them one by one
   with the board key as the login (`website/src/uploader.js`). If the server cannot be
   reached, or answers 5xx, 408 or 429, it waits 1, 2, 4, 8, 16, then 30 seconds between
   tries and keeps the chunk. Closing the tab does not lose it.
7. **Hosted only: the Worker passes the request on** (`hosting/src/worker.js`). It
   forwards the method, path, query, headers and body unchanged to the laptop through the
   tunnel, drops cookies, marks the request as coming from the internet
   (`X-PRATA-Public: 1`), and passes the answer back. It checks the address after
   undoing percent-encoding, the same way the server reads it, so `%2F` tricks do not
   get past its rules.
8. **The server checks and stores.** It works out who is asking
   (`fhir_server/routes/deps.py`): a board key may only write into its own open session.
   It checks the Observation against the rules (`fhir_server/validation/`) and stores it
   in `data/fhir_server.db` (`fhir_server/repositories/resources.py`). A rejected
   Observation writes nothing and comes back as an error message (OperationOutcome).
9. **Stop.** The page waits until the outbox is empty, then shows
   **✓ Tersimpan: … tersimpan di server** (`website/src/recstate.js`).

## 3. Logging in and roles

Everyone logs in on one page, `/capture/login.html` (the hosted address `/` opens it).
The page posts the username and password to `/auth/token` (`fhir_server/routes/auth.py`).
The server checks the password against its stored hash (PBKDF2,
`fhir_server/auth/passwords.py`) and returns a signed login token (a JWT,
`fhir_server/auth/jwt.py`). The token:

- lasts **one hour** (`FHIR_JWT_TTL`, default 3600 s);
- carries the account ID, the role (admin, doctor or patient) and the linked record
  (`Practitioner/...` for a doctor, `Patient/...` for a patient);
- is kept in the browser's `localStorage` as `prata-auth`, so every tab shares it.

After login each role lands on its own home: admin `/capture/admin/` (*Ringkasan*),
doctor `/capture/dokter/` (*Pasien saya*, the patients assigned to them), patient
`/capture/pasien/` (*Rekam saya*). Every page first runs `website/src/roles.js`: no
login sends you to the login page, another role's page sends you to your own home. That
check is only convenience; the server decides every access. The admin home leads to the
dashboard (**Pasien, Dokter, Akun, Papan, Sesi, Log**, `website/admin/`, logic in
`website/src/admin/`); the patient home says *Halaman ini sedang dibangun* until
project 4.

**Admin dashboard rules** (`fhir_server/services/admin.py`): nothing is deleted. Disabling
sets `Patient.active` or `Practitioner.active` to false (and disables the linked login;
enabling does not re-enable it), retiring a board sets `Device.status` to inactive. A
doctor or board in an open session cannot be disabled or retired. Records made over the
web need a synthetic NIK (16 digits starting `9900`); seeded records keep theirs. An edit
sends the version it started from and is refused if someone saved in between. An admin
opening a session must name one of the patient's assigned, active doctors. A doctor's
patient list hides disabled patients, but their history stays readable.

Every later request sends the token. The server also checks that the account is still
active, so a disabled account is refused on its next request.

**Assignment.** A patient is assigned to one or more doctors through
`Patient.generalPractitioner` (admin: `POST /fhir-r4/v1/admin/assignments`). An assigned
doctor reads the patient's **whole history**, including visits with other doctors. An
unassigned doctor reads only the Encounters they took part in and their Observations.

Who may do what (`fhir_server/authz.py`, `fhir_server/services/sessions.py`):

| | admin | doctor | patient | board (its key) |
|---|---|---|---|---|
| Register boards, create test patients | yes | no | no | no |
| Open and end sessions | any session, for any doctor | for patients assigned to them or whose visits they took part in; ends only their own | no | no |
| Read patients | all | assigned patients and patients in their own Encounters | only their own | no |
| Read Encounters and Observations | all | everything of an assigned patient; otherwise only their own Encounters and those Encounters' Observations | only their own | no |
| Write Observations | yes | no | no | only into its open session |
| Delete anything | yes | no | no | no |
| Manage doctor and patient accounts, assignments, read the audit log | yes, also from the hosted site | no | no | no |
| Create or change admin accounts | laptop CLI only | no | no | no |

No session opens for an inactive patient (`Patient.active` false), an inactive doctor
(`Practitioner.active` false) or a retired board (`Device.status` inactive).

**Login protection.** After 5 wrong passwords for one username within 15 minutes
**through the hosted site**, that username is refused for 15 minutes, with the same answer
as a wrong password. Logins on the laptop are never locked, so nobody on the internet can
lock you out of your own machine; `unlock-account --username U` clears a lockout. New
passwords (API or CLI) need at least 10 characters and must differ from the username.

**Audit log.** The table `audit_log` records logins (success, failure, locked), every
create, update and delete through the FHIR API, account and assignment changes, board
registration, test patients, and session open and end: time, who, role, action, target,
and whether it came through the hosted site. It never holds a password or token. Admins
read it at `GET /fhir-r4/v1/admin/audit` (newest first; `limit`, `before`, `actor`,
`action`).

## 4. Boards and sessions

- **Board identity.** The board ID is its chip's factory address (12 hex characters).
  The key is 64 random hex characters the board made on first boot and keeps in its flash
  memory. The simulated board on the Capture page has an ID `SIM-xxxxxxxx` and keeps its
  key in the browser.
- **Registering** (admin, once per board) stores only a hash of the key
  (`fhir_server/repositories/boards.py`) and creates a FHIR Device for the board.
- **Test patients** are made by an admin on the Sessions page: *Sesi S001* with a
  synthetic NIK starting `9900`. No real patient data is used.
- **A session** ties one board to one patient and one doctor under a label. Opening it
  joins the doctor's open visit (Encounter) with that patient, or opens one. While it is
  open, the board's key may write Observations into it. Ending it frees the board; the
  visit stays open until the doctor finishes it.

## 4a. Visits and the medical record (doctor workspace)

- **A visit** is one Encounter (`arrived`, then `in-progress`, then `finished`). Only a
  doctor assigned to the patient (`Patient.generalPractitioner`) opens one, and only one per
  doctor and patient is open at a time. Entries: diagnosis (Condition, one code from
  `ValueSet/prata-icd10`), vital signs (Observation, LOINC and UCUM), advice (CarePlan, patient-visible), clinical note
  (ClinicalImpression, doctors only). Rules: `fhir_server/validation/rules_*.py`.
- **The lock** (`fhir_server/services/visits.py`): entries are written and edited only
  while the visit is `in-progress`. After finish only two writes pass: marking an entry
  `entered-in-error` (*salah input*) and a new entry carrying the extension
  `…/StructureDefinition/correction-of` that points at the entry it corrects. Finishing
  writes `Encounter.diagnosis` from the valid diagnoses and is refused while a board
  session on the visit is open.
- **History**: every version of every resource is kept (`resource_history`), readable at
  `GET /fhir-r4/v1/{type}/{id}/_history`. An edit sent with `If-Match: W/"n"` is refused
  (409) when the stored version has moved on.
- **Who reads what**: an assigned doctor reads the patient's whole record; a doctor who is
  no longer assigned reads only visits they took part in; the patient reads their own
  advice, never diagnoses or clinical notes, and never *salah input*.

## 5. What is stored

Everything is in `data/fhir_server.db`:

| Table | Holds |
|---|---|
| `resources` | Every FHIR resource as JSON: Organization and Location (the clinic, from seeding), Practitioner (doctors), Patient, Device (boards), Encounter (visits), Observation (recorded chunks and vital signs), Condition, CarePlan, ClinicalImpression (the medical record; one old MedicationRequest row remains from before prescriptions were removed on 2026-12-02, unreachable), ValueSet (the ICD-10 list) |
| `accounts` | Logins: username, password hash, role, linked record, active or not |
| `boards`, `board_sessions` | Registered boards (key hash only) and their sessions |
| `resource_history` | Every version of every resource (doctor workspace D13) |
| `device_tokens`, `conditional_keys` | Older device tokens (Python device client, tests) and duplicate-create protection |

Nothing is written to CSV or WAV. To get a recording out, search its Observations
(`docs/RUN-GUIDE.md`, Step 10) and load the result on the Review page.

## 6. When something fails

| What happens | What you see | What the system does |
|---|---|---|
| The laptop server is stopped, or the tunnel is down (hosted) | The Worker answers 503 *PRATA server is offline (laptop off or tunnel down).* The Capture page shows *Server unreachable, retrying.* | Chunks wait in the browser's outbox and upload when the server is back. Each chunk has a fixed identifier, so a chunk sent twice is stored once |
| Too many logins from one address (hosted) | *Login failed: Too many login attempts. Try again in a minute.* | The Worker answers 429 without asking the laptop. Cloudflare counts approximately, so a slow guesser may never hit it (see `docs/design/specs/2026-11-19-tidy-up-and-cloudflare-hosting-design.md`, live check results) |
| Someone calls the account API from the web | 403 *Account management is only available on the PRATA laptop.* | Refused twice: by the Worker, and by the server for any request the Worker marked as public (`fhir_server/routes/admin.py`). Accounts are managed only with the laptop commands |
| An address that is neither a page nor an API call (hosted) | 404 *Not found.* | The Worker answers itself; the laptop never sees it |
| The server rejects a record | The server's own message, for example a missing field | Nothing is written. The page shows the message |
| The login expires (after one hour) | The Sessions page shows the login form again | Recording keeps uploading: the board key, not your login, sends the chunks |

## 7. Local and hosted

The same pages and the same server run in both cases. Hosting adds the Worker and the
tunnel in front.

```mermaid
flowchart LR
    subgraph Laptop
        S[Server<br/>127.0.0.1:8000] --- D[(data/fhir_server.db)]
        T[cloudflared<br/>make tunnel] --> S
    end
    subgraph Cloudflare
        W[Worker prata<br/>pages + forwarding] --> T
    end
    L[Chrome on the laptop<br/>http://127.0.0.1:8000/capture/] --> S
    R[Chrome anywhere<br/>https://prata.haifa.workers.dev] --> W
    Board[AtomS3R board] -- USB --> L
    Board -- USB --> R
```

- **Local:** `make server`, open `http://127.0.0.1:8000/capture/`. Only this laptop can
  reach it.
- **Hosted:** `make server` **and** `make tunnel` on the laptop. Anyone can open the
  address; only accounts you create can log in. Since 2026-12-01 admins may manage
  doctor and patient accounts from here too; the Worker marks every forwarded request
  `X-PRATA-Public: 1`, which the server uses for the login lockout and the audit log. The board is still plugged into the
  computer whose Chrome has the Capture page open. The pages are copied to Cloudflare by
  `make deploy` (needed only when pages or the Worker change). The data never leaves the
  laptop's database.

## 8. Not built yet

- **The doctor's integrated view:** RME, RADAR JVP and 12-lead ECG together in one view,
  the thesis goal. The website architecture for it is not designed yet. See the
  placeholder in `docs/accounts/doctor.md`.
- **The patient's own-record page** (project 4). `/capture/pasien/` is a placeholder; the
  server already lets a patient read their own records through the API.
- **ECG input.** Nothing reads 12-lead ECG data yet.
- **Radar-derived measurements.** The firmware's heart-rate values (WiFi path) are
  placeholders, and the movement waveform is display processing only.
- **Board key protection.** The board hands its key to anything that sends `BOARD?`.
  The planned fix is challenge and response
  (`docs/design/specs/2026-11-18-board-sessions-and-navigation-design.md`).
