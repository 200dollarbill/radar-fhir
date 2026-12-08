# Run guide: server, board and website

The server and all data live on your laptop. The hosted site (section *Hosted site*) only
passes requests through to it. Nothing talks to the real SATUSEHAT.
Commands assume you are in the repo root:

```bash
cd "/mnt/Data/yep/Kuliah/Tugas/Semester 7 ntr lagi lulus/PRATA"
```

## The picture

```
K-LC7 radar ──wires──> AtomS3R (G7=I, G8=Q) ──USB──> Chrome: Capture page ──HTTP──> FHIR server ──> data/fhir_server.db
                        firmware, 100 Hz              (asks the board BOARD?)        127.0.0.1:8000   (SQLite file)
                        own ID + key                  Chrome: Sessions page ─────────┘
```

- The **firmware** samples I/Q plus the IMU 100 times a second and prints one JSON line per
  sample. Asked `BOARD?`, it answers with its own ID and key.
- The **Sessions page** is where an admin or doctor decides which patient is recorded with
  which board (a *session*).
- The **Capture page** reads the board over USB, gets that board's open session from the
  server, plots the signal, and while you record posts 10 s chunks as `raw-capture`
  Observations.
- The **server** checks every Observation and stores it in `data/fhir_server.db`.

## The website at a glance

Start at <http://127.0.0.1:8000/capture/login.html>. Every page has the same top bar with
the pages of your role and who is logged in on the right: admin **Ringkasan · Pasien ·
Dokter · Akun · Papan · Sesi · Log · Capture · Review**, doctor **Pasien saya · Sesi · Capture · Review**, patient **Rekam
saya**.

| Page | Who | What it is for |
|---|---|---|
| **Masuk** (login) | everyone | One login for every role, then your own home |
| **Ringkasan** | admin | Counts and the latest changes |
| **Pasien**, **Dokter**, **Akun**, **Papan**, **Log** | admin | Manage patients, doctors, logins and boards; read the audit log (`docs/accounts/admin.md`) |
| **Sesi** (admin) | admin | Open a session with one of the patient's assigned doctors, end it, filter, see each recording |
| **Pasien saya** | doctor | The patients assigned to you |
| **Rekam saya** | patient | Patient home (placeholder until project 4) |
| **Sesi** (Sessions, doctor) | doctor | See your open and ended sessions, open a session (patient + board + label), end one |
| **Capture** | admin, doctor at the bedside with the board | Connect the board, see the raw and processed signal, Record and Stop |
| **Review** | admin, doctor | Load a saved recording file and compare the six display methods side by side |

Keep **Sessions and Capture in two tabs**. Leaving the Capture page drops the USB connection.
The login is shared by all tabs and lasts one hour.

## One-time setup (skip if already done)

```bash
make setup
```

### Keep your secrets in one file

The server needs `FHIR_JWT_SECRET`. It tries to save one to `.env`, but in this repo `.env`
is a **folder** (it holds `notes.env`), so the save fails and you get a new random secret
every restart. That logs everyone out. Fix it once: make a file inside that folder (the
whole folder is gitignored, so it never gets committed):

```bash
cat > .env/prata.env <<'EOF'
export FHIR_JWT_SECRET=pick-any-long-random-string
export FHIR_ADMIN_PASSWORD=pick-an-admin-password
EOF
```

`make server` loads this file for you. For the commands you run by hand below (`seed`,
`set-password`, `curl`), run `source .env/prata.env` first in that terminal.

**`FHIR_ADMIN_PASSWORD` is read only when the database is seeded (Step 1).** Changing it
later, or writing `prata.env` after seeding, does not change the stored password. To make
the admin password match `prata.env` without wiping anything:

```bash
source .env/prata.env
.venv/bin/python -m fhir_server set-password --username admin
```

It reads the new password from `FHIR_ADMIN_PASSWORD` (or another variable with
`--from-env NAME`) and never prints it. The same works for `--username doctor` or `patient`.

## Every session, step by step

### Step 1. Database (first time only)

```bash
source .env/prata.env
.venv/bin/python -m fhir_server seed --reset
```

**`--reset` deletes `data/fhir_server.db` and starts fresh.** Run it only the first time, or when
you really want to throw everything away. The last line it prints is a JSON summary with the
passwords (admin, doctor, patient) and IDs. Copy it into `.env/notes.env` if you want to keep
it. Adding tables later (as the session tables were) needs no reset: the server adds missing
tables when it starts.

### Step 2. Start the server (terminal 1, leave it running)

```bash
make server
```

Check it: open <http://127.0.0.1:8000/fhir-r4/v1/metadata>. You should see JSON.
Stop it with `Ctrl+C`. After pulling new server code, restart it; page changes only need a
browser reload.

### Step 3. Flash the firmware (when the firmware code changed)

The board must run firmware from 2026-11-18 or later, or the Capture page says the board
did not answer `BOARD?`. Close anything holding the port first (Arduino Serial Monitor, the
Capture page).

```bash
make flash              # compiles, then uploads to /dev/ttyACM0
make flash PORT=/dev/ttyACM1   # if the board shows up on another port
```

The board screen shows `Pra-TA radar`, `ONLINE` or `SENDING`, the sample counter,
`I pin: 7  Q pin: 8`, and in small text its **ID** (12 characters, from the chip). The key
is made on first boot and kept through later flashes. A full flash erase makes a new key;
then register the board again (Step 5).

### Step 4. Log in

Open <http://127.0.0.1:8000/capture/login.html> and log in. Each role lands on its own
home (admin *Ringkasan*, doctor *Pasien saya*, patient *Rekam saya*); the top bar shows only
that role's pages. Every page except the login page sends you here when you are not
logged in, so log in before opening Sessions or Capture.

| Account | Password | Can |
|---|---|---|
| `admin` | `FHIR_ADMIN_PASSWORD` at seed time (see the setup note above) | everything: register boards, create test patients, open and end any session, choose the doctor |
| `doctor` | random, printed by `seed` (`doctor_password`), unless `FHIR_DOCTOR_PASSWORD` was set | open sessions for patients assigned to them or whose visits they took part in, end their own sessions |
| `patient` | random, printed by `seed` (`patient_password`), unless `FHIR_PATIENT_PASSWORD` was set | *Rekam saya* only (a placeholder; FHIR API for own records) |

*Nama pengguna atau kata sandi salah* means exactly that, or that the username is locked
out (5 wrong passwords through the hosted site within 15 minutes; the answer is the same
on purpose). Reloading the page does not help. Run `set-password` (setup note above), or
`unlock-account --username <name>`. New passwords need at least 10 characters.

**Once, after updating to the 2026-12-01 code:** stop the server, back up the database,
and assign doctors to the patients of their past visits, so no doctor starts with an empty
*Pasien saya*. It prints one `assigned Patient/... Practitioner/...` line per pair, then
`added N`; check the pairs, because each doctor listed now reads that patient's whole
history (any doctor may open a visit for any patient, so a visit is not proof of care).
Remove a wrong pair with `POST /fhir-r4/v1/admin/assignments` and `"assigned": false`.
It is safe to run again (it then prints `added 0`).

```bash
cp data/fhir_server.db data/fhir_server.db.bak-2026-12-01
.venv/bin/python -m fhir_server migrate-assignments
```

### Step 5. Register the board (admin, once per board)

1. In a **second tab**, open **Capture** from the top bar. Plug the board in, click
   **Sambungkan papan**, pick the AtomS3R port (`/dev/ttyACM0`, often named "USB JTAG/serial
   debug unit").
2. The page asks the board for its ID and shows *Papan AB12CD34EF56 belum terdaftar*.
3. Click **Daftarkan papan ini** (shown only while an admin is logged in).

The panel then says *Papan ... belum punya sesi yang terbuka*. The plots already run, so you can aim
the radar while the session is set up.

### Step 6. Open a session (admin or doctor, once per subject)

As admin, on the dashboard:

1. If the subject is new: **Pasien** → fill in name, a NIK starting `9900`, sex, birth
   date, and tick the doctor under *Dokter yang ditugaskan* → **Simpan**.
2. **Sesi** → *Buka sesi*: pick the patient, then the doctor (only that patient's
   assigned, active doctors are listed), a free board and a label → **Buka sesi**.

As doctor: **Pasien saya** → click the patient → under *Kunjungan* pick a free board and a
label → **Buka sesi**. The session joins your open visit with that patient (or opens one).
The doctor's **Sesi** page lists and ends sessions only.

A board can have only one open session. Labels are 1 to 32 letters, digits or hyphens.

### Step 7. Record (Capture page)

1. Click **Periksa lagi** (or connect the board if it is not). The *Papan* panel turns green:
   *Papan AB12CD34EF56 · Sesi S001 · Sesi S001 · Encounter/...*.
2. Click **Rekam**. The status line reads *● Merekam S001: 12 detik · 1 potongan sudah tersimpan*
   (a chunk is 10 s and is uploaded as soon as it is full).
3. Click **Berhenti merekam**. The line changes to *Menyimpan S001: 1 potongan lagi akan diunggah…*,
   then to **✓ Tersimpan: 13 detik dari S001 (2 potongan) tersimpan di server pada 19.42**. Only then is the
   recording on the server. If the server is down it says *Belum tersimpan … masih disimpan di
   browser ini* and finishes by itself when the server is back. The plots keep running until
   **Putuskan**.

### Step 8. End the session (Sessions page)

Only after the Capture page shows **✓ Tersimpan**: click **Akhiri**, then **Yakin akhiri?**.
The board is free again and can no longer upload into that session. Ended sessions are
listed at the bottom. **The visit stays open**: the doctor finishes it on the patient page
(*Selesaikan kunjungan*), which is refused while a session on it is still open.

### Step 9. Read the movement waveform (Capture, Display panel)

**Movement waveform** turns the last 10 s of I and Q into one trace of skin movement (blue:
pulse band, orange: breathing). It is display processing only, in relative units, not a
measurement. The square on the right is the I/Q plane: a clean arc means the radar sees
movement; a blob or a grid of dots means the signal is too weak or the radar is aimed at
nothing. The grey line under it says which method ran and why. Keep the method on
**hybrid** (the evaluated default) unless you are comparing.

To compare all six methods on a saved recording, open **Review** and pick a file: a
firmware CSV such as `data/rabits_Sep_15_1519.csv`, or the JSON saved in Step 10.

### Step 10. Check what was stored

The patient ID is the part after `·` in the Sessions patient list (`Sesi S001 · P123...`).

```bash
source .env/prata.env
ADM=$(curl -s http://127.0.0.1:8000/auth/token \
  -H 'Content-Type: application/json' \
  -d "{\"username\":\"admin\",\"password\":\"$FHIR_ADMIN_PASSWORD\"}" \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -s -H "Authorization: Bearer $ADM" \
  "http://127.0.0.1:8000/fhir-r4/v1/Observation?subject=Patient/<patient id>&_count=100" \
  > capture.json
```

Each `raw-capture` Observation holds up to 10 s: 8 channels (I, Q, accel x/y/z, gyro x/y/z)
as space-separated numbers in `component[].valueSampledData.data`. An `E` in the data means
a missing sample. Load `capture.json` on the Review page to see it.

## Writing the medical record (doctor)

On **Pasien saya** click a patient. The patient page (`/capture/dokter/pasien.html?id=…`):

1. **Buka kunjungan**, with the chief complaint. Only a doctor assigned to the patient can
   open a visit, and only one visit per doctor and patient can be open.
2. Tab **Kunjungan**: one form each for *Diagnosis* (search the ICD-10 list by code or
   name; *Sementara* or *Pasti*), *Tanda vital*, *Saran dokter* (the patient sees
   it) and *Catatan klinis* (doctors only). **Ubah** edits an entry while the visit is
   open; if someone changed it meanwhile, the page says *Data sudah berubah* and offers
   *Muat ulang*.
3. **Selesaikan kunjungan**, clicked twice. Afterwards the visit's entries are locked.
4. Tab **Riwayat**: finished visits. **Salah input** (twice) strikes an entry through;
   **Koreksi** adds the corrected entry to the same visit. Every version is kept.
5. Tabs *Sesi dan rekaman* (the patient's sessions and recordings), *EKG* and *Tampilan
   terpadu* (placeholders until project 5).

Prescriptions (*Resep*) were removed on 2026-12-02. Stated gaps: the chief complaint is text (no
SNOMED code); the SpO₂ code LOINC 59408-5 is our choice (none in the SATUSEHAT pages); the
ICD-10 list (`fhir_server/data/icd10-prata.json`, 56 codes) is a draft awaiting the
supervisor. After editing it, run `.venv/bin/python -m fhir_server reload-icd10`.

## No board? Use the simulated board

On Capture, **Pakai papan simulasi** behaves like a real board: it has an ID `SIM-xxxxxxxx`
and a key kept in this browser, answers `BOARD?`, and must be registered and given a session
like a real one. A red **SIMULATED** banner shows, and its chunks are marked `SIMULATED`.

## Accounts

Create, list, disable and unlock logins with the laptop commands in
`docs/accounts/README.md`. Admins can also manage doctor and patient accounts through the
admin API, from the hosted site too; admin accounts only on the laptop. Each role has its
own guide there (admin, doctor, patient).

## Hosted site (https://prata.haifa.workers.dev)

The website is also online. Anyone can open it; only your accounts can log in. Data stays
in `data/fhir_server.db` on this laptop. Cloudflare serves the pages; the Worker passes API
calls to the laptop through a tunnel and answers 404 for anything else. How it fits
together: `docs/HOW-IT-WORKS.md`, section 7.

### Before going public (once per database)

Every login that exists can be tried from the internet. Check them first:

```bash
source .env/prata.env
.venv/bin/python -m fhir_server list-accounts
```

Databases seeded before 2026-11-19 have `doctor` and `patient` with the published passwords
`doctor-pw` and `patient-pw`. Give each a new password, or disable it if you do not use it:

```bash
read -rs -p 'New doctor password: ' NEW_PW && export NEW_PW && echo
.venv/bin/python -m fhir_server set-password --username doctor --from-env NEW_PW
unset NEW_PW
.venv/bin/python -m fhir_server disable-account --username patient
```

Use long passwords for every account. The Worker's per-address limit stops fast bursts;
since 2026-12-01 the server also locks a username for 15 minutes after 5 wrong passwords
through the hosted site (laptop logins are never locked; `unlock-account` clears it).

### Day to day

```bash
make server     # terminal 1
make tunnel     # terminal 2: the site is online only while both run
```

After changing anything in `website/` or `hosting/`, run `make deploy`. It rebuilds the
pages and publishes them (about 15 seconds). Server changes only need a restart of
`make server`.

### One-time setup (done on 2026-11-19; repeat only on a new laptop)

1. `make setup` installs Wrangler (Cloudflare's command-line tool) into `hosting/`.
2. Install `cloudflared` without sudo:
   ```bash
   curl -fsSL -o ~/.local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
   chmod +x ~/.local/bin/cloudflared
   ```
3. Log Wrangler in (opens the browser): run `(cd hosting && npx wrangler login)` in a
   terminal.
4. The tunnel `prata-laptop` (ID `595af04e-6869-424e-aee0-bc138bb101d2`) and the Workers
   VPC service `prata-laptop` (ID in `hosting/wrangler.jsonc`) already exist in the
   Cloudflare account. A new laptop only needs the tunnel's token in `.env/prata.env`.
   After step 3, run:
   ```bash
   make tunnel-token
   ```
   It asks Cloudflare for the token with your Wrangler login and writes (or replaces) the
   line `export CLOUDFLARE_TUNNEL_TOKEN=...` in `.env/prata.env`, without showing it. The
   token is a secret: never paste it into a chat, a commit or a document.
5. `make deploy`.

## Troubleshooting

| You see | Why | Do |
|---|---|---|
| *Nama pengguna atau kata sandi salah* | Wrong password, or the username is locked out after 5 wrong tries through the hosted site | `set-password` (setup note), or `unlock-account --username <name>` |
| *Papan tidak menjawab BOARD?* | Old firmware on the board | Flash the current firmware (Step 3) |
| *Papan ... belum terdaftar* and no *Daftarkan papan ini* button | Not logged in as admin | Log in as admin, then **Periksa lagi** |
| *Papan ... belum punya sesi yang terbuka* | No session uses this board | Open one on Sesi (Step 6), then **Periksa lagi** |
| *Papan ... sudah dipensiunkan* | The board was retired on **Papan** | Use another board; a retired board's uploads are refused |
| *Pilih dokter yang ditugaskan…* or *Dokter … tidak ditugaskan* | An admin opened a session without one of the patient's assigned doctors | Assign the doctor on **Pasien** (*Ubah*), then open the session on the admin **Sesi** page |
| *Dokter ini tidak aktif* when the doctor looks active | The doctor's login is still disabled (enabling a doctor does not re-enable their login) | **Akun** → *Aktifkan* that login |
| *NIK harus diawali 9900* | Records made over the web use synthetic NIKs only | Use a 16-digit NIK starting `9900` |
| *Server menolak kunci papan* | The session ended, or the board was registered again | Open a new session; chunks already recorded stay in the browser |
| *N potongan milik sesi lain* | Chunks recorded under an earlier session wait in the browser | Open that session's board again to send them; they upload only while that session is open |
| *Port serial tidak bisa dibuka* | Another program holds the port | Close the Arduino Serial Monitor or any terminal reading `/dev/ttyACM0` |
| Uploads fail with 405 | Page opened from VS Code Live Server (`:5500`) | Use `http://127.0.0.1:8000/capture/` |
| *Memperbarui file lama di cache browser, lalu memuat ulang…* | The browser had an old copy of a page file next to new ones | Nothing: the page re-downloads its files and reloads itself |
| *Halaman ini gagal dimuat (…)* | The automatic repair did not help (tried twice) | Reload with **Ctrl+Shift+R**. If that does not help, restart the server |
| *Sambungkan papan* shows *No port selected* (Chrome's own text) | The port picker was closed without choosing | Click *Sambungkan papan* again and pick the AtomS3R port |
| *Server PRATA sedang mati (laptop mati atau tunnel terputus)* (hosted site) | The laptop is off, or `make server` or `make tunnel` is not running | Start both. Chunks recorded meanwhile wait in the browser and upload by themselves |
| *Login failed: Too many login attempts. Try again in a minute.* | Many logins from one address in a short time (hosted site) | Wait a minute, then log in with the right password |
| 403 *Akun admin hanya dibuat di laptop* | An admin account was requested through the API | Use `add-account --role admin` on the laptop (`docs/accounts/README.md`) |
| A page sends you to the login page or to another page | Not logged in, login expired (one hour), or the page belongs to another role | Log in again; each role stays on its own pages |
| `make tunnel` says *CLOUDFLARE_TUNNEL_TOKEN is not set*, or the tunnel never connects | The token is missing or wrong in `.env/prata.env` | `make tunnel-token`, then `make tunnel` |

## Where things are saved

| What | Where | Notes |
|---|---|---|
| All server data | `data/fhir_server.db` | SQLite, one file, gitignored. `seed --reset` deletes it. Point elsewhere with `--db <path>` before the subcommand or `FHIR_DB_PATH` |
| Recordings | `data/fhir_server.db`, `Observation` rows | No separate CSV or WAV file is written |
| Boards and sessions | `data/fhir_server.db`, tables `boards` and `board_sessions`; each board is also a `Device`, each session an `Encounter` | Only a hash of each board key is stored |
| Chunks not yet uploaded | Chrome's IndexedDB, database `prata-capture`, per page address | Kept if the server is down or the tab closes |
| Login | Chrome `localStorage`, `prata-auth` | Shared by all tabs; gone after one hour or Log out |
| Simulated board's ID and key | Chrome `localStorage`, `prata-virtual-board` | One per browser profile |
| Real board's key | The board's flash (NVS, namespace `prata`) | Survives reflashing the sketch |
| Secrets | `.env/prata.env` (you make it), `.env/notes.env` | Gitignored |
| WiFi and token for the firmware | `firmware/radar_json/config.h` | Gitignored. Only for WiFi heart-rate posting, a placeholder 72 bpm, not a measurement |
| Code | `fhir_server/` (server), `website/` (served at `/capture/`), `firmware/radar_json/` (firmware) | See the folder map in `README.md` |

## Pointing the radar

The K-LC7 is a 24 GHz radar. It only sees **movement** toward or away from its face (the
side with the antenna patches). Face down on a desk it sees a still desk, so you get a
flat line plus noise. To record a person, point the patch side at the chest or neck from
roughly 20 to 50 cm, and keep the board and cables still, because moving cables also show up.

The module has two receivers (I1/Q1 and I2/Q2). Write down which pair goes to G7 and G8.

## Known weakness (for later)

The board hands its key to anything that sends `BOARD?` over the USB port, so any program
on this PC with access to the port could copy it and upload as that board while it has an
open session. The simulated board's key sits in the browser's `localStorage`. The planned
fix is challenge and response, so the key never leaves the board: see
`docs/design/specs/2026-11-18-board-sessions-and-navigation-design.md`.

## Known quirks

- **The login curl needs `-H 'Content-Type: application/json'`.** Without it the server
  answers "Authentication failed".
- **The first few samples can be old.** While nothing reads the USB port, the board keeps a
  small backlog. When you connect, that backlog arrives first, stamped with the current
  time. Recording starts only when you click *Rekam*, which usually skips it.
- **`device_missed` in each chunk's note counts since the board powered on**, not since you
  pressed *Rekam*. A big number mostly means the port sat unread for a while.
- **Search results are not sorted.** Order chunks by the number at the end of their
  identifier (`...-segment-chunk`). The Review page does this for you.
- Unplugging the board resets nothing on the server. Restarting the server keeps all data
  (only `seed --reset` wipes it).
- The terminal card (`capture-session --label S001`) still works for the device client and
  tests. The page no longer takes a pasted card.

## Tests

```bash
make test     # server (plus firmware host tests), website, scraper, view linter
make eval     # rescore the display methods (rewrites docs/eval/)
```
