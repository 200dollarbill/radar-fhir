# T1 functional checklist (black box, through the pages)

Run with browser automation against a campaign server (local) and the hosted address.
Record each line as pass or fail in `data/systest/<run>/T1.json`
(`{"rows": [{"id", "role", "step", "expected", "got", "pass"}], "target"}`), with a
screenshot path for every failure. Accounts: `admin`, one dataset doctor (assigned to
patient P), one dataset patient (P), all from the run's dataset.

| ID | Role | Step | Expected |
|---|---|---|---|
| F01 | none | open `/capture/dokter/` | sent to the login page |
| F02 | none | log in with a wrong password | *Nama pengguna atau kata sandi salah.*, stays on login |
| F03 | admin | log in | lands on Ringkasan; bar Ringkasan, Pasien, Dokter, Akun, Papan, Sesi, Log, Capture, Review |
| F04 | admin | Ringkasan | seven counts shown; latest changes listed |
| F05 | admin | Dokter → create a doctor with a login | doctor listed; message names the login |
| F06 | admin | Dokter → NIK `3175 0000` | Indonesian NIK message; nothing created |
| F07 | admin | Pasien → create a patient with a login, assigned to F05's doctor | patient listed with that doctor |
| F08 | admin | Pasien → *Ubah* that patient, change city | *Perubahan disimpan.* |
| F09 | admin | Pasien → search by NIK | only that patient listed |
| F10 | admin | Akun → reset F05's password | new password shown once; panel closes |
| F11 | admin | Capture → simulated board → *Register this board* | board registered (no open session message) |
| F12 | admin | Papan → rename the board | new name listed |
| F13 | admin | Sesi → pick F07's patient | doctor picker lists only F05's doctor |
| F14 | admin | Sesi → open a session | session listed, *Belum ada rekaman* |
| F15 | admin | Capture → Record about 8 s, Stop | *✓ Saved* with 1 chunk or more |
| F16 | admin | Sesi | the session shows its chunk count and times |
| F17 | admin | Papan → retire while the session is open | refused, names the session |
| F18 | admin | Dokter → disable F05's doctor while the session is open | refused, names the session |
| F19 | admin | Sesi → *Akhiri* twice | session ended |
| F20 | admin | Pasien → disable F07's patient, then enable | disabled hidden, shown with *Tampilkan nonaktif*; enable says the login stays off |
| F21 | admin | Akun | F07's patient login *Nonaktif* |
| F22 | admin | Log | rows for the actions above, actor admin |
| F23 | admin | *Keluar* | back on the login page |
| F24 | doctor | log in with F10's password | lands on Pasien saya; F07's patient listed; bar Pasien saya, Sesi, Capture, Review |
| F25 | doctor | open `/capture/admin/` | sent back to Pasien saya |
| F26 | doctor | Pasien saya → *Tampilkan pasien nonaktif* | inactive patients shown marked *(nonaktif)* (none if all active) |
| F27 | doctor | Sesi (sessions.html) | own sessions listed |
| F28 | patient | log in (dataset patient P) | lands on Rekam saya; bar Rekam saya only |
| F29 | patient | open `/capture/sessions.html` | sent back to Rekam saya |
| F30 | patient | *Keluar*, then open `/capture/review.html` | login page |
