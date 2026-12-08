# Laporan uji sistem PRATA, 2026-12-01

Dihasilkan oleh `tools/systest/report.py` dari hasil mentah di `data/systest/`. Jangan disunting tangan; ulangi kampanye lalu bangun ulang. Setiap angka di tabel menyebut berkas dan kunci asalnya di kolom Sumber.

## Ringkasan

| Kelompok | Target | Ukuran | Status | Kasus | Lulus | Gagal | Tidak dinilai | Sumber |
|---|---|---|---|---|---|---|---|---|
| T1 Fungsional (black box) | local | small | lulus | 30 | 30 | 0 | 0 | 20261201T063957Z/SUMMARY.json:T1 |
| T2 Keutuhan data | local | large | lulus | 500 | 500 | 0 | 0 | 20261201T064621Z/SUMMARY.json:T2 |
| T3 Kehilangan paket dan gangguan | local | large | lulus | 16 | 16 | 0 | 0 | 20261201T064621Z/SUMMARY.json:T3 |
| T4 Keamanan | local | large | lulus | 298 | 289 | 0 | 9 | 20261201T064621Z/SUMMARY.json:T4 |
| T5 Kinerja dan kapasitas | local | large | deskriptif | 18 | 0 | 0 | 18 | 20261201T064621Z/SUMMARY.json:T5 |
| T6 Konsistensi | local | large | lulus | 4 | 4 | 0 | 0 | 20261201T064621Z/SUMMARY.json:T6 |
| T7 Ketersediaan | local | large | lulus | 1 | 1 | 0 | 0 | 20261201T064621Z/SUMMARY.json:T7 |
| T2 Keutuhan data | local | small | lulus | 50 | 50 | 0 | 0 | 20261208T072711Z/SUMMARY.json:T2 |
| T3 Kehilangan paket dan gangguan | local | small | lulus | 16 | 16 | 0 | 0 | 20261208T072711Z/SUMMARY.json:T3 |
| T4 Keamanan | local | small | lulus | 306 | 297 | 0 | 9 | 20261208T072711Z/SUMMARY.json:T4 |
| T5 Kinerja dan kapasitas | local | small | deskriptif | 18 | 0 | 0 | 18 | 20261208T072711Z/SUMMARY.json:T5 |
| T6 Konsistensi | local | small | lulus | 4 | 4 | 0 | 0 | 20261208T072711Z/SUMMARY.json:T6 |
| T7 Ketersediaan | local | small | lulus | 1 | 1 | 0 | 0 | 20261208T072711Z/SUMMARY.json:T7 |
| T2 Keutuhan data | hosted | small | lulus | 50 | 50 | 0 | 0 | 20261208T090726Z/SUMMARY.json:T2 |
| T3 Kehilangan paket dan gangguan | hosted | small | tidak dijalankan | 0 | 0 | 0 | 1 | 20261208T090726Z/SUMMARY.json:T3 |
| T4 Keamanan | hosted | small | galat | 1 | 0 | 1 | 0 | 20261208T090726Z/SUMMARY.json:T4 |
| T5 Kinerja dan kapasitas | hosted | small | galat | 1 | 0 | 1 | 0 | 20261208T090726Z/SUMMARY.json:T5 |
| T6 Konsistensi | hosted | small | lulus | 4 | 4 | 0 | 0 | 20261208T090726Z/SUMMARY.json:T6 |
| T7 Ketersediaan | hosted | small | tidak dijalankan | 0 | 0 | 0 | 1 | 20261208T090726Z/SUMMARY.json:T7 |

## Lingkungan

Run `20261201T063957Z`:

| Kunci | Nilai | Sumber |
|---|---|---|
| target | local | 20261201T063957Z/ENV.json:target |
| base_url | http://127.0.0.1:8020 | 20261201T063957Z/ENV.json:base_url |
| size | small | 20261201T063957Z/ENV.json:size |
| groups | T1 | 20261201T063957Z/ENV.json:groups |
| started | 2026-12-01T06:39:59+00:00 | 20261201T063957Z/ENV.json:started |
| git | df5d808 | 20261201T063957Z/ENV.json:git |
| os | Linux-7.0.0-43-generic-x86_64-with-glibc2.39 | 20261201T063957Z/ENV.json:os |
| machine | x86_64 | 20261201T063957Z/ENV.json:machine |
| cpus | 16 | 20261201T063957Z/ENV.json:cpus |
| python | 3.12.3 | 20261201T063957Z/ENV.json:python |
| node | v22.23.4 | 20261201T063957Z/ENV.json:node |

Run `20261201T064621Z`:

| Kunci | Nilai | Sumber |
|---|---|---|
| target | local | 20261201T064621Z/ENV.json:target |
| base_url | http://127.0.0.1:38697 | 20261201T064621Z/ENV.json:base_url |
| size | large | 20261201T064621Z/ENV.json:size |
| groups | T2,T3,T4,T5,T6,T7 | 20261201T064621Z/ENV.json:groups |
| started | 2026-12-01T06:46:21+00:00 | 20261201T064621Z/ENV.json:started |
| git | 3ab82e9 | 20261201T064621Z/ENV.json:git |
| os | Linux-7.0.0-43-generic-x86_64-with-glibc2.39 | 20261201T064621Z/ENV.json:os |
| machine | x86_64 | 20261201T064621Z/ENV.json:machine |
| cpus | 16 | 20261201T064621Z/ENV.json:cpus |
| python | 3.12.3 | 20261201T064621Z/ENV.json:python |
| node | v22.23.4 | 20261201T064621Z/ENV.json:node |

Run `20261208T072711Z`:

| Kunci | Nilai | Sumber |
|---|---|---|
| target | local | 20261208T072711Z/ENV.json:target |
| base_url | http://127.0.0.1:41577 | 20261208T072711Z/ENV.json:base_url |
| size | small | 20261208T072711Z/ENV.json:size |
| groups | T2,T3,T4,T5,T6,T7 | 20261208T072711Z/ENV.json:groups |
| started | 2026-12-08T07:27:12+00:00 | 20261208T072711Z/ENV.json:started |
| git | ea22902 | 20261208T072711Z/ENV.json:git |
| os | Linux-7.0.0-43-generic-x86_64-with-glibc2.39 | 20261208T072711Z/ENV.json:os |
| machine | x86_64 | 20261208T072711Z/ENV.json:machine |
| cpus | 16 | 20261208T072711Z/ENV.json:cpus |
| python | 3.12.3 | 20261208T072711Z/ENV.json:python |
| node | v22.23.4 | 20261208T072711Z/ENV.json:node |

Run `20261208T090726Z`:

| Kunci | Nilai | Sumber |
|---|---|---|
| target | hosted | 20261208T090726Z/ENV.json:target |
| base_url | https://prata.haifa.workers.dev | 20261208T090726Z/ENV.json:base_url |
| size | small | 20261208T090726Z/ENV.json:size |
| groups | T2,T3,T4,T5,T6,T7 | 20261208T090726Z/ENV.json:groups |
| started | 2026-12-08T09:07:26+00:00 | 20261208T090726Z/ENV.json:started |
| git | 6b3b15e | 20261208T090726Z/ENV.json:git |
| os | Linux-7.0.0-43-generic-x86_64-with-glibc2.39 | 20261208T090726Z/ENV.json:os |
| machine | x86_64 | 20261208T090726Z/ENV.json:machine |
| cpus | 16 | 20261208T090726Z/ENV.json:cpus |
| python | 3.12.3 | 20261208T090726Z/ENV.json:python |
| node | v22.23.4 | 20261208T090726Z/ENV.json:node |

## Metode

- **T1**: daftar periksa `tools/systest/functional_checklist.md`, dijalankan lewat halaman dengan peramban Chrome.
- **T2**: tiap sesi berisi potongan sinyal simulator yang diketahui (tanpa derau acak), dikirim dengan pembuatan bersyarat seperti `uploader.js`; sebagian dikirim dua kali dengan sengaja. K_sampel = N_tersimpan / N_terkirim × 100% (Persamaan 3.1); D = N_tersimpan − N_unik (Persamaan 3.2); celah dihitung dari nomor slot (isi "E"), bukan dari jam. Lulus: K_sampel 100%, D nol, setiap potongan sama persis, setiap resource lolos validasi server.
- **T3**: modul unggah asli (Chunker, buildObservation, Outbox, Uploader) dijalankan di Node lewat proxy TCP yang membuang permintaan, menghilangkan jawaban setelah server menyimpan, dan menambah latensi; proxy menghitung sendiri apa yang dibuangnya.
- **T4**: matriks otorisasi (setiap rute × delapan jenis pemanggil), pemalsuan token, penguncian masuk, injeksi dan skrip tersimpan, trik jalur dan transport, penyalahgunaan kunci papan. Jawaban 429 Worker dicatat terpisah sebagai "throttled".
- **T5**: beban tertutup (1, 10, 25 pengguna serentak) per endpoint; latensi diukur di klien (p50, p95 dengan peringkat terdekat); tanpa ambang lulus (spesifikasi C8).
- **T6**: pemeriksaan langsung berkas basis data kampanye (hanya baca).
- **T7**: server atau tunnel dimatikan, lalu dihidupkan; dicatat apa yang terlihat dan berapa lama sampai pulih.

Basis data: setiap run memakai `data/systest/campaign-<run>.db` yang baru; `data/fhir_server.db` tidak pernah disentuh.

## Hasil

### T1 Fungsional (black box) (local, small, run `20261201T063957Z`)

| ID | Peran | Langkah | Teramati | Hasil | Sumber |
|---|---|---|---|---|---|
| F01 | none | open `/capture/dokter/` | sent to /capture/login.html | lulus | 20261201T063957Z/T1.json:rows[0] |
| F02 | none | log in with a wrong password | Nama pengguna atau kata sandi salah.; stayed on login | lulus | 20261201T063957Z/T1.json:rows[1] |
| F03 | admin | log in | /capture/admin/; bar Ringkasan,Pasien,Dokter,Akun,Papan,Sesi,Log,Capture,Review | lulus | 20261201T063957Z/T1.json:rows[2] |
| F04 | admin | Ringkasan | 7 counts, 10 latest changes | lulus | 20261201T063957Z/T1.json:rows[3] |
| F05 | admin | Dokter → create a doctor with a login | Dokter dr. Fungsi dibuat. Akun login dr_fungsi dibuat. | lulus | 20261201T063957Z/T1.json:rows[4] |
| F06 | admin | Dokter → NIK `3175 0000` | NIK hanya boleh berisi angka: 16 angka tanpa spasi atau tanda baca.; 4 doctors (nothing added) | lulus | 20261201T063957Z/T1.json:rows[5] |
| F07 | admin | Pasien → create a patient with a login, assigned to F05's doctor | Pasien Fungsi dibuat with login; row shows dr. Fungsi | lulus | 20261201T063957Z/T1.json:rows[6] |
| F08 | admin | Pasien → *Ubah* that patient, change city | Perubahan disimpan. | lulus | 20261201T063957Z/T1.json:rows[7] |
| F09 | admin | Pasien → search by NIK | only Pasien Fungsi listed | lulus | 20261201T063957Z/T1.json:rows[8] |
| F10 | admin | Akun → reset F05's password | new password shown once; panel closed | lulus | 20261201T063957Z/T1.json:rows[9] |
| F11 | admin | Capture → simulated board → *Register this board* | registered; 'No open session' message | lulus | 20261201T063957Z/T1.json:rows[10] |
| F12 | admin | Papan → rename the board | renamed to Papan Peramban | lulus | 20261201T063957Z/T1.json:rows[11] |
| F13 | admin | Sesi → pick F07's patient | picker: [dr. Fungsi] | lulus | 20261201T063957Z/T1.json:rows[12] |
| F14 | admin | Sesi → open a session | opened; Belum ada rekaman | lulus | 20261201T063957Z/T1.json:rows[13] |
| F15 | admin | Capture → Record about 8 s, Stop | Saved; chunks confirmed 1 | lulus | 20261201T063957Z/T1.json:rows[14] |
| F16 | admin | Sesi | 1 potongan, 13:42 sampai 13:42 | lulus | 20261201T063957Z/T1.json:rows[15] |
| F17 | admin | Papan → retire while the session is open | refused, message names F14b | lulus | 20261201T063957Z/T1.json:rows[16] |
| F18 | admin | Dokter → disable F05's doctor while the session is open | Dokter ini masih punya sesi terbuka (F14b, ...) | lulus | 20261201T063957Z/T1.json:rows[17] |
| F19 | admin | Sesi → *Akhiri* twice | Sesi F14b diakhiri.; end time shown | lulus | 20261201T063957Z/T1.json:rows[18] |
| F20 | admin | Pasien → disable F07's patient, then enable | hidden when inactive; shown Nonaktif with toggle; login stays off message | lulus | 20261201T063957Z/T1.json:rows[19] |
| F21 | admin | Akun | pas_fungsi Nonaktif | lulus | 20261201T063957Z/T1.json:rows[20] |
| F22 | admin | Log | all expected admin actions present on page 1 | lulus | 20261201T063957Z/T1.json:rows[21] |
| F23 | admin | *Keluar* | /capture/login.html | lulus | 20261201T063957Z/T1.json:rows[22] |
| F24 | doctor | log in with F10's password | /capture/dokter/; Pasien Fungsi; bar Pasien saya,Sesi,Capture,Review | lulus | 20261201T063957Z/T1.json:rows[23] |
| F25 | doctor | open `/capture/admin/` | sent back to /capture/dokter/ | lulus | 20261201T063957Z/T1.json:rows[24] |
| F26 | doctor | Pasien saya → *Tampilkan pasien nonaktif* | Pasien Fungsi (all active, none marked) | lulus | 20261201T063957Z/T1.json:rows[25] |
| F27 | doctor | Sesi (sessions.html) | own sessions F14b, F14 listed | lulus | 20261201T063957Z/T1.json:rows[26] |
| F28 | patient | log in (dataset patient P) | /capture/pasien/; bar Rekam saya | lulus | 20261201T063957Z/T1.json:rows[27] |
| F29 | patient | open `/capture/sessions.html` | sent back to /capture/pasien/ | lulus | 20261201T063957Z/T1.json:rows[28] |
| F30 | patient | *Keluar*, then open `/capture/review.html` | login page | lulus | 20261201T063957Z/T1.json:rows[29] |

Catatan: F12 to F16 first ran on a dataset board (both are named 'Simulated board ...'): the walker's error, not the system's; that session was ended and F12 to F16 were rerun on the browser's own board SIM-D489FCB3, results above.

### T2 Keutuhan data (local, large, run `20261201T064621Z`)

| Metrik | Nilai | Sumber |
|---|---|---|
| Sesi | 500 | 20261201T064621Z/T2.json:totals.sessions |
| Potongan terkirim | 3000 | 20261201T064621Z/T2.json:totals.chunks_sent |
| Potongan tersimpan | 3000 | 20261201T064621Z/T2.json:totals.chunks_stored |
| Permintaan POST (termasuk kirim ulang) | 3300 | 20261201T064621Z/T2.json:totals.posts |
| N_terkirim (sampel) | 3000000 | 20261201T064621Z/T2.json:totals.samples_sent |
| N_tersimpan (sampel) | 3000000 | 20261201T064621Z/T2.json:totals.samples_stored |
| N_unik (sampel) | 3000000 | 20261201T064621Z/T2.json:totals.samples_unique |
| K_sampel (%), Persamaan 3.1 | 100.0 | 20261201T064621Z/T2.json:totals.completeness_pct |
| D, Persamaan 3.2 | 0 | 20261201T064621Z/T2.json:totals.duplicates |
| Celah tercatat (E) | 0 | 20261201T064621Z/T2.json:totals.gaps |
| Potongan sama persis pulang-pergi | 3000 | 20261201T064621Z/T2.json:totals.round_trip_equal |
| Resource lolos validasi server | 3000 | 20261201T064621Z/T2.json:totals.valid |

Jawaban server atas POST: {'200': 300, '201': 3000} (201 = baru, 200 = sudah ada, tidak disimpan dua kali). HL7 FHIR Validator: tidak dijalankan.

### T3 Kehilangan paket dan gangguan (local, large, run `20261201T064621Z`)

| Skenario | Kehilangan (fraksi) | Tunda (ms) | Potongan | Tersimpan | Duplikat | Kirim ulang | Waktu kuras (ms) | Dibuang proxy | Hasil | Sumber |
|---|---|---|---|---|---|---|---|---|---|---|
| L0-D0 | 0 | 0 | 20 | 20 | 0 | 0 | 846 | 0 | lulus | 20261201T064621Z/T3.json:grid[0] |
| L0-D200 | 0 | 200 | 20 | 20 | 0 | 0 | 8932 | 0 | lulus | 20261201T064621Z/T3.json:grid[1] |
| L0-D1000 | 0 | 1000 | 20 | 20 | 0 | 0 | 40984 | 0 | lulus | 20261201T064621Z/T3.json:grid[2] |
| L1-D0 | 0.01 | 0 | 20 | 20 | 0 | 0 | 846 | 0 | lulus | 20261201T064621Z/T3.json:grid[3] |
| L1-D200 | 0.01 | 200 | 20 | 20 | 0 | 0 | 8970 | 0 | lulus | 20261201T064621Z/T3.json:grid[4] |
| L1-D1000 | 0.01 | 1000 | 20 | 20 | 0 | 0 | 40978 | 0 | lulus | 20261201T064621Z/T3.json:grid[5] |
| L5-D0 | 0.05 | 0 | 20 | 20 | 0 | 1 | 1849 | 1 | lulus | 20261201T064621Z/T3.json:grid[6] |
| L5-D200 | 0.05 | 200 | 20 | 20 | 0 | 1 | 10363 | 1 | lulus | 20261201T064621Z/T3.json:grid[7] |
| L5-D1000 | 0.05 | 1000 | 20 | 20 | 0 | 1 | 44065 | 1 | lulus | 20261201T064621Z/T3.json:grid[8] |
| L10-D0 | 0.1 | 0 | 20 | 20 | 0 | 5 | 6499 | 5 | lulus | 20261201T064621Z/T3.json:grid[9] |
| L10-D200 | 0.1 | 200 | 20 | 20 | 0 | 5 | 15799 | 5 | lulus | 20261201T064621Z/T3.json:grid[10] |
| L10-D1000 | 0.1 | 1000 | 20 | 20 | 0 | 5 | 52638 | 5 | lulus | 20261201T064621Z/T3.json:grid[11] |
| L20-D0 | 0.2 | 0 | 20 | 20 | 0 | 9 | 13710 | 9 | lulus | 20261201T064621Z/T3.json:grid[12] |
| L20-D200 | 0.2 | 200 | 20 | 20 | 0 | 9 | 23038 | 9 | lulus | 20261201T064621Z/T3.json:grid[13] |
| L20-D1000 | 0.2 | 1000 | 20 | 20 | 0 | 9 | 59839 | 9 | lulus | 20261201T064621Z/T3.json:grid[14] |

Server dimatikan di tengah perekaman:

| Mati (s) | Tersimpan sebelum mati | Potongan | Tersimpan | Duplikat | Pulih setelah server hidup (s) | Hasil | Sumber |
|---|---|---|---|---|---|---|---|
| 30.5 | 3 | 20 | 20 | 0 | 1.6 | lulus | 20261201T064621Z/T3.json:outage |

Tunnel dimatikan: tidak dijalankan lokal (perlu pemilik dan cloudflared)

### T4 Keamanan (local, large, run `20261201T064621Z`)

| Bagian | Kasus | Lulus | Gagal | Tidak dinilai | Sumber |
|---|---|---|---|---|---|
| board | 4 | 3 | 0 | 1 | 20261201T064621Z/T4.json:summary.board |
| injection | 7 | 7 | 0 | 0 | 20261201T064621Z/T4.json:summary.injection |
| login | 9 | 9 | 0 | 0 | 20261201T064621Z/T4.json:summary.login |
| matrix | 257 | 256 | 0 | 1 | 20261201T064621Z/T4.json:summary.matrix |
| tokens | 6 | 6 | 0 | 0 | 20261201T064621Z/T4.json:summary.tokens |
| transport | 15 | 8 | 0 | 7 | 20261201T064621Z/T4.json:summary.transport |

Tidak dinilai:
- board: board hands its key to BOARD?: kelemahan yang sudah diketahui (docs/RUN-GUIDE.md); perbaikan: challenge and response
- matrix: login: bagian Login (penguncian, aturan sandi)
- transport: header content-security-policy: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header strict-transport-security: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header x-frame-options: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header x-content-type-options: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header referrer-policy: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header permissions-policy: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: cookies not forwarded to the laptop: tidak teramati dari luar; dicakup uji unit Worker

### T5 Kinerja dan kapasitas (local, large, run `20261201T064621Z`)

| Endpoint | Pengguna | p50 (ms) | p95 (ms) | Maks (ms) | Permintaan/s | Permintaan | Galat | Dibatasi (429) | Sumber |
|---|---|---|---|---|---|---|---|---|---|
| admin_summary | 1 | 331.2 | 362.9 | 365.2 | 3.01 | 61 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.admin_summary[0] |
| admin_summary | 10 | 3331.8 | 3374.5 | 3387.3 | 2.98 | 69 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.admin_summary[1] |
| admin_summary | 25 | 8269.8 | 8351.9 | 8558.5 | 2.99 | 84 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.admin_summary[2] |
| chunk_upload | 1 | 16.8 | 19.8 | 32.3 | 58.54 | 1171 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.chunk_upload[0] |
| chunk_upload | 10 | 102.1 | 123.1 | 172.3 | 94.17 | 1892 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.chunk_upload[1] |
| chunk_upload | 25 | 241.1 | 274.2 | 426.1 | 99.76 | 2020 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.chunk_upload[2] |
| login | 1 | 25.2 | 26.2 | 31.9 | 39.44 | 789 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.login[0] |
| login | 10 | 248.8 | 266.8 | 284.3 | 39.62 | 802 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.login[1] |
| login | 25 | 623.9 | 639.7 | 897.4 | 39.47 | 814 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.login[2] |
| patient_page | 1 | 366.1 | 399.1 | 405.7 | 2.73 | 55 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.patient_page[0] |
| patient_page | 10 | 3499.8 | 3857.4 | 4633.6 | 2.81 | 66 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.patient_page[1] |
| patient_page | 25 | 9192.3 | 10480.2 | 10483.0 | 2.73 | 78 | 1 | 0 | 20261201T064621Z/T5.json:endpoints.patient_page[2] |
| patient_search | 1 | 2.2 | 2.5 | 30.7 | 421.25 | 8425 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.patient_search[0] |
| patient_search | 10 | 19.1 | 36.4 | 46.5 | 492.33 | 9856 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.patient_search[1] |
| patient_search | 25 | 47.7 | 66.2 | 84.1 | 488.93 | 9801 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.patient_search[2] |
| session_list | 1 | 324.4 | 357.4 | 375.5 | 3.06 | 62 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.session_list[0] |
| session_list | 10 | 3285.8 | 3340.9 | 3357.1 | 3.01 | 70 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.session_list[1] |
| session_list | 25 | 8378.7 | 8424.0 | 8659.6 | 2.95 | 83 | 0 | 0 | 20261201T064621Z/T5.json:endpoints.session_list[2] |

Throughput unggah potongan:

| Pengguna | Potongan/s | Sampel/s | Sumber |
|---|---|---|---|
| 1 | 58.54 | 58540.0 | 20261201T064621Z/T5.json:endpoints.chunk_upload[0] |
| 10 | 94.17 | 94170.0 | 20261201T064621Z/T5.json:endpoints.chunk_upload[1] |
| 25 | 99.76 | 99760.0 | 20261201T064621Z/T5.json:endpoints.chunk_upload[2] |

Waktu CPU Worker: tidak diukur. latensi tanpa ambang lulus (spesifikasi C8).

### T6 Konsistensi (local, large, run `20261201T064621Z`)

| Pemeriksaan | Jumlah | Sumber |
|---|---|---|
| Rujukan yang tidak dapat diselesaikan | 0 | 20261201T064621Z/T6.json:broken_references |
| Observation rekaman tanpa sesi | 0 | 20261201T064621Z/T6.json:orphan_observations |
| Sesi dengan rujukan hilang | 0 | 20261201T064621Z/T6.json:sessions_missing_references |
| Akun tanpa rekam | 0 | 20261201T064621Z/T6.json:accounts_missing_record |
| Penugasan ke dokter nonaktif (informasi) | 0 | 20261201T064621Z/T6.json:assignments_to_inactive_doctors |

Resource di basis data: Device 9, Encounter 527, Location 1, Observation 8406, Organization 1, Patient 106, Practitioner 22

### T7 Ketersediaan (local, large, run `20261201T064621Z`)

Lokal: selama server mati, API dan halaman: api no connection, page no connection.

| Metrik | Nilai | Sumber |
|---|---|---|
| Server hidup sampai siap (s) | 0.61 | 20261201T064621Z/T7.json:local.restart_to_ready_s |
| Server hidup sampai permintaan berotorisasi pertama (s) | 1.72 | 20261201T064621Z/T7.json:local.restart_to_first_authenticated_s |

### T2 Keutuhan data (local, small, run `20261208T072711Z`)

| Metrik | Nilai | Sumber |
|---|---|---|
| Sesi | 50 | 20261208T072711Z/T2.json:totals.sessions |
| Potongan terkirim | 300 | 20261208T072711Z/T2.json:totals.chunks_sent |
| Potongan tersimpan | 300 | 20261208T072711Z/T2.json:totals.chunks_stored |
| Permintaan POST (termasuk kirim ulang) | 330 | 20261208T072711Z/T2.json:totals.posts |
| N_terkirim (sampel) | 300000 | 20261208T072711Z/T2.json:totals.samples_sent |
| N_tersimpan (sampel) | 300000 | 20261208T072711Z/T2.json:totals.samples_stored |
| N_unik (sampel) | 300000 | 20261208T072711Z/T2.json:totals.samples_unique |
| K_sampel (%), Persamaan 3.1 | 100.0 | 20261208T072711Z/T2.json:totals.completeness_pct |
| D, Persamaan 3.2 | 0 | 20261208T072711Z/T2.json:totals.duplicates |
| Celah tercatat (E) | 0 | 20261208T072711Z/T2.json:totals.gaps |
| Potongan sama persis pulang-pergi | 300 | 20261208T072711Z/T2.json:totals.round_trip_equal |
| Resource lolos validasi server | 300 | 20261208T072711Z/T2.json:totals.valid |

Jawaban server atas POST: {'200': 30, '201': 300} (201 = baru, 200 = sudah ada, tidak disimpan dua kali). HL7 FHIR Validator: tidak dijalankan.

### T3 Kehilangan paket dan gangguan (local, small, run `20261208T072711Z`)

| Skenario | Kehilangan (fraksi) | Tunda (ms) | Potongan | Tersimpan | Duplikat | Kirim ulang | Waktu kuras (ms) | Dibuang proxy | Hasil | Sumber |
|---|---|---|---|---|---|---|---|---|---|---|
| L0-D0 | 0 | 0 | 20 | 20 | 0 | 0 | 893 | 0 | lulus | 20261208T072711Z/T3.json:grid[0] |
| L0-D200 | 0 | 200 | 20 | 20 | 0 | 0 | 9062 | 0 | lulus | 20261208T072711Z/T3.json:grid[1] |
| L0-D1000 | 0 | 1000 | 20 | 20 | 0 | 0 | 41109 | 0 | lulus | 20261208T072711Z/T3.json:grid[2] |
| L1-D0 | 0.01 | 0 | 20 | 20 | 0 | 0 | 979 | 0 | lulus | 20261208T072711Z/T3.json:grid[3] |
| L1-D200 | 0.01 | 200 | 20 | 20 | 0 | 0 | 9095 | 0 | lulus | 20261208T072711Z/T3.json:grid[4] |
| L1-D1000 | 0.01 | 1000 | 20 | 20 | 0 | 0 | 41121 | 0 | lulus | 20261208T072711Z/T3.json:grid[5] |
| L5-D0 | 0.05 | 0 | 20 | 20 | 0 | 1 | 2055 | 1 | lulus | 20261208T072711Z/T3.json:grid[6] |
| L5-D200 | 0.05 | 200 | 20 | 20 | 0 | 1 | 10522 | 1 | lulus | 20261208T072711Z/T3.json:grid[7] |
| L5-D1000 | 0.05 | 1000 | 20 | 20 | 0 | 1 | 44104 | 1 | lulus | 20261208T072711Z/T3.json:grid[8] |
| L10-D0 | 0.1 | 0 | 20 | 20 | 0 | 5 | 6636 | 5 | lulus | 20261208T072711Z/T3.json:grid[9] |
| L10-D200 | 0.1 | 200 | 20 | 20 | 0 | 5 | 15920 | 5 | lulus | 20261208T072711Z/T3.json:grid[10] |
| L10-D1000 | 0.1 | 1000 | 20 | 20 | 0 | 5 | 52821 | 5 | lulus | 20261208T072711Z/T3.json:grid[11] |
| L20-D0 | 0.2 | 0 | 20 | 20 | 0 | 9 | 13850 | 9 | lulus | 20261208T072711Z/T3.json:grid[12] |
| L20-D200 | 0.2 | 200 | 20 | 20 | 0 | 9 | 23120 | 9 | lulus | 20261208T072711Z/T3.json:grid[13] |
| L20-D1000 | 0.2 | 1000 | 20 | 20 | 0 | 9 | 59970 | 9 | lulus | 20261208T072711Z/T3.json:grid[14] |

Server dimatikan di tengah perekaman:

| Mati (s) | Tersimpan sebelum mati | Potongan | Tersimpan | Duplikat | Pulih setelah server hidup (s) | Hasil | Sumber |
|---|---|---|---|---|---|---|---|
| 30.8 | 3 | 20 | 20 | 0 | 1.2 | lulus | 20261208T072711Z/T3.json:outage |

Tunnel dimatikan: tidak dijalankan lokal (perlu pemilik dan cloudflared)

### T4 Keamanan (local, small, run `20261208T072711Z`)

| Bagian | Kasus | Lulus | Gagal | Tidak dinilai | Sumber |
|---|---|---|---|---|---|
| board | 4 | 3 | 0 | 1 | 20261208T072711Z/T4.json:summary.board |
| injection | 7 | 7 | 0 | 0 | 20261208T072711Z/T4.json:summary.injection |
| login | 9 | 9 | 0 | 0 | 20261208T072711Z/T4.json:summary.login |
| matrix | 265 | 264 | 0 | 1 | 20261208T072711Z/T4.json:summary.matrix |
| tokens | 6 | 6 | 0 | 0 | 20261208T072711Z/T4.json:summary.tokens |
| transport | 15 | 8 | 0 | 7 | 20261208T072711Z/T4.json:summary.transport |

Tidak dinilai:
- board: board hands its key to BOARD?: kelemahan yang sudah diketahui (docs/RUN-GUIDE.md); perbaikan: challenge and response
- matrix: login: bagian Login (penguncian, aturan sandi)
- transport: header content-security-policy: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header strict-transport-security: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header x-frame-options: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header x-content-type-options: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header referrer-policy: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: header permissions-policy: dipasang oleh Cloudflare (hosting/build.mjs _headers); dinilai pada alamat publik
- transport: cookies not forwarded to the laptop: tidak teramati dari luar; dicakup uji unit Worker

### T5 Kinerja dan kapasitas (local, small, run `20261208T072711Z`)

| Endpoint | Pengguna | p50 (ms) | p95 (ms) | Maks (ms) | Permintaan/s | Permintaan | Galat | Dibatasi (429) | Sumber |
|---|---|---|---|---|---|---|---|---|---|
| admin_summary | 1 | 46.4 | 73.0 | 93.3 | 18.1 | 363 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.admin_summary[0] |
| admin_summary | 10 | 542.5 | 553.7 | 566.6 | 18.33 | 376 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.admin_summary[1] |
| admin_summary | 25 | 1364.8 | 1489.1 | 1584.8 | 17.98 | 385 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.admin_summary[2] |
| chunk_upload | 1 | 15.5 | 17.1 | 35.5 | 63.42 | 1269 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.chunk_upload[0] |
| chunk_upload | 10 | 98.9 | 106.0 | 222.2 | 99.62 | 2002 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.chunk_upload[1] |
| chunk_upload | 25 | 250.2 | 266.0 | 375.3 | 97.95 | 1983 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.chunk_upload[2] |
| login | 1 | 25.2 | 26.0 | 31.2 | 39.57 | 792 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.login[0] |
| login | 10 | 247.0 | 252.5 | 269.8 | 40.12 | 812 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.login[1] |
| login | 25 | 628.4 | 638.7 | 814.1 | 39.45 | 813 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.login[2] |
| patient_page | 1 | 85.5 | 110.9 | 113.3 | 10.85 | 218 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.patient_page[0] |
| patient_page | 10 | 880.2 | 1028.6 | 1323.5 | 11.19 | 233 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.patient_page[1] |
| patient_page | 25 | 2205.4 | 2330.6 | 3584.3 | 11.07 | 246 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.patient_page[2] |
| patient_search | 1 | 1.4 | 1.6 | 12.2 | 707.9 | 14159 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.patient_search[0] |
| patient_search | 10 | 11.1 | 11.9 | 34.7 | 900.55 | 18021 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.patient_search[1] |
| patient_search | 25 | 27.2 | 29.1 | 63.0 | 904.57 | 18117 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.patient_search[2] |
| session_list | 1 | 51.4 | 77.4 | 80.0 | 16.7 | 335 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.session_list[0] |
| session_list | 10 | 602.1 | 665.2 | 685.0 | 16.38 | 337 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.session_list[1] |
| session_list | 25 | 1507.5 | 1547.4 | 1569.3 | 16.38 | 352 | 0 | 0 | 20261208T072711Z/T5.json:endpoints.session_list[2] |

Throughput unggah potongan:

| Pengguna | Potongan/s | Sampel/s | Sumber |
|---|---|---|---|
| 1 | 63.42 | 63420.0 | 20261208T072711Z/T5.json:endpoints.chunk_upload[0] |
| 10 | 99.62 | 99620.0 | 20261208T072711Z/T5.json:endpoints.chunk_upload[1] |
| 25 | 97.95 | 97950.0 | 20261208T072711Z/T5.json:endpoints.chunk_upload[2] |

Waktu CPU Worker: tidak diukur. latensi tanpa ambang lulus (spesifikasi C8).

### T6 Konsistensi (local, small, run `20261208T072711Z`)

| Pemeriksaan | Jumlah | Sumber |
|---|---|---|
| Rujukan yang tidak dapat diselesaikan | 0 | 20261208T072711Z/T6.json:broken_references |
| Observation rekaman tanpa sesi | 0 | 20261208T072711Z/T6.json:orphan_observations |
| Sesi dengan rujukan hilang | 0 | 20261208T072711Z/T6.json:sessions_missing_references |
| Akun tanpa rekam | 0 | 20261208T072711Z/T6.json:accounts_missing_record |
| Penugasan ke dokter nonaktif (informasi) | 0 | 20261208T072711Z/T6.json:assignments_to_inactive_doctors |

Resource di basis data: Device 6, Encounter 68, Location 1, Observation 5877, Organization 1, Patient 16, Practitioner 4, ValueSet 1

### T7 Ketersediaan (local, small, run `20261208T072711Z`)

Lokal: selama server mati, API dan halaman: api no connection, page no connection.

| Metrik | Nilai | Sumber |
|---|---|---|
| Server hidup sampai siap (s) | 0.61 | 20261208T072711Z/T7.json:local.restart_to_ready_s |
| Server hidup sampai permintaan berotorisasi pertama (s) | 1.32 | 20261208T072711Z/T7.json:local.restart_to_first_authenticated_s |

### T2 Keutuhan data (hosted, small, run `20261208T090726Z`)

| Metrik | Nilai | Sumber |
|---|---|---|
| Sesi | 50 | 20261208T090726Z/T2.json:totals.sessions |
| Potongan terkirim | 300 | 20261208T090726Z/T2.json:totals.chunks_sent |
| Potongan tersimpan | 300 | 20261208T090726Z/T2.json:totals.chunks_stored |
| Permintaan POST (termasuk kirim ulang) | 330 | 20261208T090726Z/T2.json:totals.posts |
| N_terkirim (sampel) | 300000 | 20261208T090726Z/T2.json:totals.samples_sent |
| N_tersimpan (sampel) | 300000 | 20261208T090726Z/T2.json:totals.samples_stored |
| N_unik (sampel) | 300000 | 20261208T090726Z/T2.json:totals.samples_unique |
| K_sampel (%), Persamaan 3.1 | 100.0 | 20261208T090726Z/T2.json:totals.completeness_pct |
| D, Persamaan 3.2 | 0 | 20261208T090726Z/T2.json:totals.duplicates |
| Celah tercatat (E) | 0 | 20261208T090726Z/T2.json:totals.gaps |
| Potongan sama persis pulang-pergi | 300 | 20261208T090726Z/T2.json:totals.round_trip_equal |
| Resource lolos validasi server | 300 | 20261208T090726Z/T2.json:totals.valid |

Jawaban server atas POST: {'200': 30, '201': 300} (201 = baru, 200 = sudah ada, tidak disimpan dua kali). HL7 FHIR Validator: tidak dijalankan.

### T3 Kehilangan paket dan gangguan (hosted, small, run `20261208T090726Z`)

Kisi kehilangan paket dijalankan lokal: proxy TCP tidak dapat disisipkan di depan HTTPS Cloudflare tanpa memalsukan sertifikat. Uji tunnel mati 30 s di alamat publik dijalankan bersama pemilik.

### T4 Keamanan (hosted, small, run `20261208T090726Z`)

Galat kelompok: ConnectionError: WriteTimeout

### T5 Kinerja dan kapasitas (hosted, small, run `20261208T090726Z`)

Galat kelompok: ReadTimeout: The read operation timed out

### T6 Konsistensi (hosted, small, run `20261208T090726Z`)

| Pemeriksaan | Jumlah | Sumber |
|---|---|---|
| Rujukan yang tidak dapat diselesaikan | 0 | 20261208T090726Z/T6.json:broken_references |
| Observation rekaman tanpa sesi | 0 | 20261208T090726Z/T6.json:orphan_observations |
| Sesi dengan rujukan hilang | 0 | 20261208T090726Z/T6.json:sessions_missing_references |
| Akun tanpa rekam | 0 | 20261208T090726Z/T6.json:accounts_missing_record |
| Penugasan ke dokter nonaktif (informasi) | 0 | 20261208T090726Z/T6.json:assignments_to_inactive_doctors |

Resource di basis data: Device 5, Encounter 52, Location 1, Observation 303, Organization 1, Patient 16, Practitioner 4, ValueSet 1

### T7 Ketersediaan (hosted, small, run `20261208T090726Z`)

uji alamat publik dengan server/tunnel dimatikan perlu pemilik (PRATA_OWNER_PRESENT=1)

## Temuan

- Ditemukan dan diperbaiki 1 Desember 2026: pemeriksaan NIK sintetis menjawab 400 sebelum pemeriksaan hak akses menjawab 403 (commit 0f13858, uji tests/test_nik_authz_order.py).
- Ditemukan 8 Desember 2026 setelah ruang kerja dokter digabung: sesi baru bergabung ke kunjungan yang masih terbuka, sehingga program uji menghitung potongan semua sesi pada kunjungan itu (300 terkirim, 900 terhitung). Server tidak salah; program uji kini menyelesaikan kunjungan setelah tiap sesi (commit a284fcd).
- Run 20261208T072711Z mencatat git ea22902 karena dijalankan sebelum penggabungan dikomit; kode yang diuji sama dengan commit a284fcd.
- T4 dan T5 hosted pada run 20261208T090726Z berhenti karena batas waktu koneksi. Log server tidak mencatat galat 5xx. Saat diperiksa sesudahnya, koneksi internet laptop terputus (cloudflare.com dan alamat publik tidak menjawab), sehingga penyebab yang paling mungkin adalah koneksi, bukan server. Hasil itu bukan kegagalan dan bukan kelulusan; kedua kelompok perlu diulang lewat alamat publik.
- Kelemahan yang sudah diketahui: board hands its key to BOARD? (kelemahan yang sudah diketahui (docs/RUN-GUIDE.md); perbaikan: challenge and response).

## Tidak diuji

- T3 (hosted, run `20261208T090726Z`): tidak dijalankan
- T4 (hosted, run `20261208T090726Z`): galat
- T5 (hosted, run `20261208T090726Z`): galat
- T7 (hosted, run `20261208T090726Z`): tidak dijalankan
- HL7 FHIR Validator (jar) tidak dijalankan: FHIR_VALIDATOR_JAR tidak diatur.
- Waktu CPU Worker tidak diukur (perlu `wrangler tail` oleh pemilik).
- T3 (hosted): Kisi kehilangan paket dijalankan lokal: proxy TCP tidak dapat disisipkan di depan HTTPS Cloudflare tanpa memalsukan sertifikat. Uji tunnel mati 30 s di alamat publik dijalankan bersama pemilik.
- T7 (hosted): uji alamat publik dengan server/tunnel dimatikan perlu pemilik (PRATA_OWNER_PRESENT=1)

## Cara mengulang

```bash
make systest ARGS="--target local --groups T2,T3,T4,T5,T6,T7 --size large"
make systest ARGS="--target local --groups T5 --size small"
# hosted: laptop serves a campaign db (FHIR_DB_PATH=data/systest/campaign-<run>.db make server),
# make tunnel; then:
PRATA_ADMIN_PASSWORD=... PRATA_CAMPAIGN_DB=... make systest ARGS="--target hosted --size small"
cd tools && ../.venv/bin/python -m systest.report data/systest/<run> ... --out ../docs/eval/<date>-system-test-report.md
```
