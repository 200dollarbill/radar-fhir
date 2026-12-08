# Permintaan format data rekaman RADAR dan EKG

Untuk: tim cabang A sampai C. Dari: cabang sistem informasi (PRATA). Tanggal: 8 Desember 2026.

Sistem PRATA akan menerima berkas rekaman cabang, memeriksa kelengkapannya, menyimpannya
dalam format FHIR, dan menampilkan RADAR, EKG, dan data pasien pada satu sumbu waktu.
Supaya penerimaan bisa dibangun, mohon isi jawaban di bawah ini. Jawaban singkat cukup.
Bila belum tahu, tulis "belum tahu".

## 1. Berkas

1. Format berkas apa yang dipakai: CSV, MAT (MATLAB), EDF, WFDB, atau lainnya?
2. Apakah RADAR dan EKG ada dalam satu berkas, atau dua berkas terpisah per rekaman?
3. Nama kolom (atau nama variabel) dan satuannya. Contoh baris pertama sampai baris kelima
   sangat membantu.
4. Kira kira berapa lama satu rekaman, dan berapa ukuran berkasnya?

## 2. Sinyal RADAR

1. Frekuensi sampling (Hz).
2. Kanal I dan Q: kolom mana yang I dan mana yang Q?
3. Satuan nilai: volt, atau angka ADC mentah? Bila angka ADC, berapa bit dan berapa tegangan
   acuannya?
4. Perangkat dan versi firmware yang merekam. Apakah sama dengan papan AtomS3R di PRATA?
5. Posisi pengukuran: karotis kiri, karotis kanan, atau vena jugularis, dan posisi tubuh
   subjek (misalnya sudut berbaring).

## 3. EKG (cabang A)

1. Alat EKG yang dipakai.
2. Jumlah sadapan: 12 sadapan, atau lebih sedikit? Sebutkan nama sadapannya (I, II, V1, ...).
3. Frekuensi sampling (Hz) dan satuan (mV atau µV).
4. Apakah alat sudah memfilter sinyal? Bila ya, filter apa.

## 4. Waktu dan penanda sinkronisasi (paling penting)

1. Waktu mulai rekaman dicatat sampai satuan apa (detik atau milidetik), dan dari jam mana
   (laptop, alat EKG, papan)?
2. Apakah RADAR dan EKG memakai jam yang sama?
3. Apakah ada penanda bersama yang tercatat di RADAR dan EKG sekaligus, misalnya ketukan atau
   tombol? Kami mohon **sedikitnya tiga penanda per rekaman (awal, tengah, akhir)**: satu
   dipakai untuk menyelaraskan, sisanya untuk mengukur galat penyelarasan.
4. Bagaimana penanda itu tercatat di berkas (kolom tersendiri, atau lonjakan pada sinyal)?

## 5. Data hilang dan nilai acuan

1. Bila ada sampel yang hilang, bagaimana tercatat di berkas (baris kosong, NaN, atau
   langsung loncat)?
2. Cabang C: nilai acuan USG mode A dicatat dalam bentuk apa (angka per rekaman, per waktu)?

## 6. Anonimisasi

Berkas yang diserahkan tidak boleh berisi nama, NIK, tanggal lahir, nomor rekam medis, atau
foto. Mohon konfirmasi bahwa berkas hanya memakai kode subjek (misalnya `A-001`). Usia,
jenis kelamin, dan kelompok diagnosis boleh disertakan bila protokol etik mengizinkan.

## 7. Contoh

Mohon kirim satu berkas contoh (rekaman uji tanpa subjek pun cukup) bersama jawaban ini.
