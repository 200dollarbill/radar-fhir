# Doctor accounts

## Create the account

```bash
source .env/prata.env
.venv/bin/python -m fhir_server add-account --role doctor --username dr_ana --name "dr. Ana Putri"
```

It asks for the password twice and prints
`created doctor dr_ana (Practitioner/...)`. The command also creates the doctor's
**Practitioner** record (the FHIR record for a health worker), named as `--name` and with
a synthetic NIK starting `9900`, and links the login to it.

The seeded database already has one doctor login, `doctor`, linked to `Practitioner/N10000000`. Its
password is random, printed once in the JSON line `seed` ends with (`doctor_password`).
Databases seeded before 2026-11-19 used a published default instead: change it or disable
the login before the site goes online (`docs/RUN-GUIDE.md`, *Before going public*).

## Before the first login: give the doctor a patient

A new doctor has no patients yet. An admin **assigns** a patient to them
(`POST /fhir-r4/v1/admin/assignments`, see [admin.md](admin.md)). The doctor then sees
the patient on *Pasien saya*, reads the patient's whole history (also visits with other
doctors) and can open sessions for them.

Opening a session with this doctor in the **Doctor** field also works: a doctor always
reads the visits they took part in, even without assignment.

## Log in

- On this laptop: <http://127.0.0.1:8000/capture/login.html>.
- From anywhere: <https://prata.haifa.workers.dev> (the laptop must be running
  `make server` and `make tunnel`).

After login a doctor lands on **Pasien saya** (`/capture/dokter/`): the patients
assigned to them, with name and NIK.

## What this account can do today

- **See their assigned patients** on **Pasien saya**.
- **Open sessions** on **Sesi** for patients assigned to them or whose visits they took
  part in, and **end their own** sessions.
- **Record** on **Capture** with a board that has an open session.
- **Read**, through the FHIR API, everything of an assigned patient (all Encounters and
  Observations, also other doctors'); for other patients only their own Encounters and
  those sessions' Observations. The Review page shows a saved
  recording file.
- A doctor cannot register boards, create test patients, delete anything or manage
  accounts.

## Not built yet

> **Placeholder (not implemented yet):** the doctor's integrated patient view: the
> patient's RME (medical record), RADAR JVP and 12-lead ECG shown together in one view.
> This is the thesis goal; its design has not started. Describe here how a doctor opens
> a patient and reads the view.

> **Placeholder (not implemented yet):** a patient page with past visits and recordings
> (project 3). *Pasien saya* lists the patients; their history still needs the FHIR API
> (`docs/RUN-GUIDE.md`, Step 10).
