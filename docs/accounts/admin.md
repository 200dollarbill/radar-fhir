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

- **Register a board** (once per board): on **Capture**, connect the board (or **Use
  simulated board**), then click **Register this board**.
- **Create test patients:** on **Sessions**, *Test patients* → a label such as `S001` →
  **Create test patient**. This makes *Sesi S001* with a synthetic NIK. Only test patients
  are used; no real patient data.
- **Open a session for a doctor:** on **Sessions**, pick the patient, a free board, a
  label and the **doctor**, then **Open session**. This is also how a new doctor gets
  their first patient (see [doctor.md](doctor.md)).
- **End any session**, and see every session, board and patient.
- **Read and write every record** through the FHIR API (`/fhir-r4/v1/...`).
- **Manage doctor and patient accounts** through the admin API, also from the hosted site
  (create, list, disable, enable, reset password), or with the laptop commands in
  [README.md](README.md). Admin accounts: laptop commands only.
- **Assign patients to doctors:** `POST /fhir-r4/v1/admin/assignments` with
  `{"patient": "Patient/<id>", "practitioner": "Practitioner/<id>", "assigned": true}`
  (`false` removes it). An assigned doctor reads the patient's whole history.
- **Read the audit log:** `GET /fhir-r4/v1/admin/audit?limit=50`.

## Not built yet

> **Placeholder (not implemented yet):** the admin dashboard pages (patients, doctors,
> accounts, boards, sessions, audit log) of project 2
> (`docs/design/specs/2026-12-01-admin-dashboard-design.md`). Until then, use the API or
> the laptop commands above.

> **Placeholder (not implemented yet):** loading RME (medical record) and 12-lead ECG
> data for a patient. Describe here how an admin brings that data in once the doctor's
> integrated view is designed.
