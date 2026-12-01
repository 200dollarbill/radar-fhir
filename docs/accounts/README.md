# Accounts

Anyone can open the PRATA site, but only accounts you create can log in. There is no
sign-up page. Since 2026-12-01 (roadmap R2) there are two ways to manage accounts:

- **On the laptop, with commands** (below). The only way to create or change an
  **admin** account.
- **On the admin dashboard** (the usual way), also from the hosted site, for **doctor
  and patient** accounts: **Dokter** and **Pasien** create the record and its login in one
  form; **Akun** lists every account, creates logins for existing records, resets
  passwords, disables and enables. An admin cannot disable their own account, and admin
  accounts never appear as editable there (*Akun admin hanya dibuat di laptop*). The
  pages use the admin API (`/fhir-r4/v1/admin/...`), which scripts can call too.

Everyone logs in on `/capture/login.html` and lands on their role's home.

| Role | For | Linked to | Guide |
|---|---|---|---|
| admin | you, and anyone who manages boards, test patients and sessions | nothing | [admin.md](admin.md) |
| doctor | a doctor who opens sessions and reads their patients' recordings | a Practitioner record, made for them | [doctor.md](doctor.md) |
| patient | a person reading their own records | an existing Patient record | [patient.md](patient.md) |

What each role may see and do: `docs/HOW-IT-WORKS.md`, section 3.

## The commands (laptop)

Needed for admin accounts, for clearing a lockout, and when the dashboard is not at hand.

Run them from the repo root, in a terminal where you have loaded your secrets file
(`source .env/prata.env`). They work on `data/fhir_server.db` and can run while the
server is running.

```bash
# create an account (the password is asked twice and never shown)
.venv/bin/python -m fhir_server add-account --role doctor --username dr_ana --name "dr. Ana Putri"
.venv/bin/python -m fhir_server add-account --role admin --username supervisor1
.venv/bin/python -m fhir_server add-account --role patient --username budi --ref Patient/P10000000001

# see every account
.venv/bin/python -m fhir_server list-accounts

# stop an account from logging in
.venv/bin/python -m fhir_server disable-account --username dr_ana

# clear a login lockout (5 wrong passwords through the hosted site)
.venv/bin/python -m fhir_server unlock-account --username dr_ana

# once, after updating to 2026-12-01: assign doctors to the patients of their past visits
.venv/bin/python -m fhir_server migrate-assignments
```

`list-accounts` prints one line per account, tab-separated:

```
username	role	ref	active
admin	admin	-	yes
doctor	doctor	Practitioner/N10000000	yes
```

## Rules

- **Usernames** are 3 to 32 letters, digits, dots, underscores or hyphens
  (`^[A-Za-z0-9._-]{3,32}$`). A username is never reused, even after the account is
  disabled.
- **Passwords** need at least 10 characters and must differ from the username (the same
  rule for the CLI and the API). They are typed twice at a hidden prompt. For scripts, put the password in an
  environment variable and pass its name: `--from-env NEW_PW`. Never put a password on
  the command line itself, where it would stay in the shell history.
- **Nothing is half-done.** A wrong username, a missing `--name` or `--ref`, a Patient
  that does not exist, a too-short password, or two different passwords at the prompt
  write nothing.
- **Lockout.** 5 wrong passwords for one username within 15 minutes through the hosted
  site lock that username out of the hosted site for 15 minutes. Laptop logins are never
  locked. `unlock-account` clears it at once.
- **Every change is logged** in the audit log (`docs/HOW-IT-WORKS.md` §3), never with the
  password.
- **Disabling is immediate.** The person's next request is refused, even if they are
  logged in (their one-hour login token stops working at once).
- **Changing a password:** `set-password --username <name>` reads the new password from
  `FHIR_ADMIN_PASSWORD`, or from another variable with `--from-env NAME`
  (`docs/RUN-GUIDE.md`, setup note).

Exit codes, for scripts: `0` done, `1` the account already exists or the Patient was not
found, `2` the command was used wrongly.
