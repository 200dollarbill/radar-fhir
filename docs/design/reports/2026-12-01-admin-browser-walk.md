# Admin dashboard: browser walk

Date: 2026-12-01. Plan: `docs/design/plans/2026-12-01-admin-dashboard.md`, Task 6.
Spec: `docs/design/specs/2026-12-01-admin-dashboard-design.md`.

Setup: a server on `127.0.0.1:8010` with a freshly seeded scratch database (not the real
one), Chrome (automated), logged in as `admin`. Forms were filled by setting
field values and submitting through each page's own handler; buttons were clicked.

## Local walk

| # | Step | Result |
|---|---|---|
| 1 | **Ringkasan** after login: 1 patient, 1 doctor, 3 accounts, 0 boards, 0 open sessions, 0 recordings; latest change *Masuk* by admin | pass |
| 2 | **Dokter**: create *dr. Rina Walk* (NIK 9900…, Sp.JP) with login `dr_rina` → *Dokter … dibuat. Akun login dr_rina dibuat.*; listed with specialty and 0 patients | pass |
| 3 | **Dokter**: NIK `3175 0000` → *NIK hanya boleh berisi angka: 16 angka tanpa spasi atau tanda baca.* (nothing created) | pass |
| 4 | **Pasien**: create *Sari Walk* with login `sari`, doctor *dr. Rina Walk* ticked → created; row shows the doctor | pass |
| 5 | **Pasien**: *Ubah* Sari (form prefilled, doctor ticked), city → Bandung → *Perubahan disimpan.*; stored `address[0].city` is Bandung | pass |
| 6 | **Capture**: simulated board, **Register this board** | pass |
| 7 | **Sesi**: the doctor picker lists only *dr. Rina Walk* for Sari, and *belum ada dokter aktif yang ditugaskan* for the unassigned seeded patient (A12) | pass |
| 8 | **Sesi**: open W101 → *Sesi W101 dibuka…*; row shows *Belum ada rekaman* | pass |
| 9 | **Capture**: Record 8 s, Stop → *✓ Saved: 8 s of W101 (1 chunk)* | pass |
| 10 | **Sesi**: W101 shows *1 potongan, 12:57 sampai 12:57* (A11) | pass |
| 11 | **Papan**: *Pensiunkan* twice while W101 is open → *Papan … masih dipakai sesi W101; akhiri sesi itu dulu.* (A4) | pass |
| 12 | **Dokter**: *Nonaktifkan* dr. Rina while W101 is open → *Dokter ini masih punya sesi terbuka (W101, …); akhiri sesi itu dulu.* (A4) | pass |
| 13 | **Papan**: rename to *Papan Walk 1* | pass |
| 14 | **Sesi**: *Akhiri* twice → *Sesi W101 diakhiri.*, end time shown | pass |
| 15 | **Papan**: retire → *Papan … dipensiunkan; unggahan darinya kini ditolak.*; hidden until *Tampilkan yang dipensiunkan* is ticked, then status *Dipensiunkan* | pass |
| 16 | **Pasien**: disable Sari → message names the login; Sari hidden from the list; shown as *Nonaktif* with *Tampilkan nonaktif*; *Aktifkan* → *Akun loginnya tetap nonaktif…* | pass |
| 17 | **Dokter**: disable then enable dr. Rina, same messages | pass |
| 18 | **Akun**: `dr_rina` and `sari` listed *Nonaktif* after steps 16 and 17 (A5); admin row has no buttons | pass |
| 19 | **Akun**: *Aktifkan* `dr_rina`; *Atur ulang kata sandi* with a new password; the page shows it once and closes the panel | pass |
| 20 | Login as `dr_rina` with the old password → *Nama pengguna atau kata sandi salah.*; with the new one → **Pasien saya** lists *Sari Walk* | pass |
| 21 | **Log** as admin: one row per action above, actor `admin` (logins under their own user, the chunk under `device:…`); filter *Memensiunkan papan* → 1 row | pass |

The browser tool would not return page text that held a board ID or a password (its own
privacy filter), so steps 11 and 15 were read from screenshots and step 19 from the
account list afterwards.

## Not done here

- **Hosted walk** (`https://prata.haifa.workers.dev`): needs `make deploy` of this branch
  and the laptop running `make server` and `make tunnel`. Deploying publishes, so it
  waits for the owner.
- Very long lists (Review Focus 4) are covered by `test_sessions_filter_and_page` and
  `test_rows_paging`, not by a walk with 100 patients; the test campaign (project after
  this) loads that dataset.
