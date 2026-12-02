# Admin accounts

## Create the account

You already have one: `admin`, made when the database was seeded. Its password is the
`FHIR_ADMIN_PASSWORD` that was set at seed time. To give someone else admin rights,
create a named admin:

```bash
source .env/prata.env
.venv/bin/python -m fhir_server add-account --role admin --username supervisor1
```

It asks for the password twice and prints `created admin supervisor1`.

## Log in

- On this laptop: <http://127.0.0.1:8000/capture/login.html> (needs `make server`).
- From anywhere: <https://prata.haifa.workers.dev> (needs `make server` and
  `make tunnel` running on the laptop); the address opens the login page.

After login an admin lands on **Ringkasan** (`/capture/admin/`, a placeholder until the
dashboard of project 2). The login lasts one hour and is shared by all tabs.

## What this account can do today

Everything below is on the dashboard (the top bar: **Ringkasan · Pasien · Dokter · Akun ·
Papan · Sesi · Log · Capture · Review**). Nothing is ever deleted: entries are disabled
(*Nonaktifkan*) or retired, so recordings never lose their patient.

- **Ringkasan:** counts of active patients, doctors, accounts, boards, open sessions,
  sessions with recordings and chunks, and the ten latest changes.
- **Pasien:** search by name or NIK; create a patient (name, NIK, sex, birth date,
  optional city, assigned doctors) and, in the same form, their login; edit (*Ubah*);
  disable and enable. The NIK must be 16 digits starting `9900` (synthetic test NIKs; a
  seeded record keeps its NIK while it is not changed). Disabling a patient also
  disables their login; enabling does not re-enable it (do that on **Akun**).
- **Dokter:** the same for doctors (name with title, NIK, sex, optional specialty such as
  `Sp.JP`), with how many active patients each has. A doctor with an open session cannot
  be disabled: end the session first.
- **Akun:** every account; create a doctor or patient login for an existing record;
  reset a password (you type it, the page shows it once, you pass it on); disable and
  enable. Admin accounts: laptop commands only ([README.md](README.md)).
- **Papan:** registered boards with their session; rename; retire (*Pensiunkan*, two
  clicks). A board in use cannot be retired; a retired board's uploads are refused.
  Registering stays on **Capture**: connect the board (or **Pakai papan simulasi**), then
  **Daftarkan papan ini**.
- **Sesi:** open a session (patient, then one of **that patient's assigned, active
  doctors**, a free board, a label); end one (*Akhiri*, two clicks); filter by patient,
  doctor or board; each session shows its recording (number of chunks, first and last
  time). 50 per page, open sessions first.
- **Log:** the audit log, newest first, filtered by user or action, 50 per page.
- **Read and write every record** through the FHIR API (`/fhir-r4/v1/...`).

## Not built yet

> **Placeholder (not implemented yet):** loading RME (medical record) and 12-lead ECG
> data for a patient. Describe here how an admin brings that data in once the doctor's
> integrated view is designed.
