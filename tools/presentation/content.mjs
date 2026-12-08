// Slide text, notes and layout for the sidang proposal deck.
// Every claim and number comes from docs/proposal/proposal.md; the tests check numbers
// and reference numbers against it. Markup: **bold**, _{subscript}.
import { M, S } from './theme.mjs';

export const meta = {
  author: 'Daffa Atharuna Rijadi',
  company: 'Institut Teknologi Sepuluh Nopember',
  title: 'Sidang Proposal Tugas Akhir',
  subject: 'Pengembangan Sistem Pendukung Keputusan Klinis Berbasis Interoperabilitas Data Rekam Medis Elektronik dan Pengukuran Kardiovaskular RADAR',
};

const Y = 1.3;            // top of the content area
const CH = 5.65;          // height of the content area
const RIGHT = 13.333 - M; // right edge

export const slides = [
  // 1
  {
    kind: 'cover',
    titleLines: [
      'PENGEMBANGAN SISTEM PENDUKUNG KEPUTUSAN KLINIS',
      'BERBASIS INTEROPERABILITAS DATA REKAM MEDIS ELEKTRONIK',
      'DAN PENGUKURAN KARDIOVASKULAR RADAR',
    ],
    event: 'SIDANG PROPOSAL TUGAS AKHIR',
    lines: [
      'DAFFA ATHARUNA RIJADI, 5023231024',
      'DOSEN PEMBIMBING:',
      'REZKI EL ARIF, S.T., M.T., PH.D',
      'DR. NORMA HERMAWAN, S.T., M.T., M.SC.',
    ],
    footer: 'INFORMATIKA MEDIKA (D)',
    notes: 'Perkenalan singkat. Penelitian ini adalah cabang keempat dalam pohon penelitian kelompok riset RADAR Teknik Biomedik ITS bersama RSUD Dr. Soetomo. Cabang ini tidak merekam subjek baru, melainkan membangun sistem yang menerima hasil cabang A sampai C dan menyajikannya bersama data pasien lain.',
  },
  // 2
  {
    kind: 'opener', section: 'pendahuluan', title: 'PENDAHULUAN',
    items: ['Latar Belakang', 'Rumusan Masalah', 'Batasan Masalah', 'Tujuan dan Manfaat', 'Kontribusi'],
    lede: 'Mengapa hasil pengukuran JVP dari RADAR perlu disatukan dengan **RME dan EKG**.',
    notes: 'Bagian pertama menjelaskan masalah klinis, masalah data, lalu pertanyaan penelitian dan batasannya.',
  },
  // 3
  {
    kind: 'content', section: 'pendahuluan', headline: 'Kongesti pada gagal jantung sulit dinilai',
    blocks: [
      { type: 'number', x: M, y: Y, w: 3.9, value: '19,8 juta', label: 'kematian kardiovaskular di dunia pada 2022, **32%** dari seluruh kematian [1]' },
      { type: 'number', x: M + 4.25, y: Y, w: 3.9, value: '10,9%', label: 'pasien gagal jantung dirawat ulang dalam 30 hari, **27%** dalam enam bulan [3]' },
      { type: 'number', x: M + 8.5, y: Y, w: 3.9, value: '30,9%', label: 'pasien yang dipulangkan masih menunjukkan **kongesti sisa** [4]' },
      { type: 'panel', x: M, y: 3.75, w: RIGHT - M, h: 3.2, label: 'Cara menilai kongesti saat ini', size: 20, items: [
        '**CVP** diukur lewat kateterisasi vena sentral, umumnya hanya di rumah sakit dengan fasilitas khusus [5], [6]',
        '**JVP** di sisi tempat tidur memakai kartu dan penggaris. Pada 40 pasien, pemeriksaan JVP hanya mencapai sensitivitas **14%** [8]',
        '**RADAR** menangkap pulsasi vena jugularis **tanpa kontak**, masih pada tahap studi kelayakan [6], [10]',
      ] },
    ],
    notes: 'Penyakit kardiovaskular adalah penyebab kematian terbesar di dunia. Gagal jantung membuat beban ini terus kembali ke rumah sakit, dan salah satu pemicunya adalah kongesti sisa saat pasien dipulangkan. Kongesti vena umumnya dinilai dari CVP yang memerlukan kateter. JVP adalah jalan lain karena mencerminkan tekanan atrium kanan, tetapi penilaian visual sulit dan tidak objektif: pada 40 pasien dengan kateterisasi jantung kanan, pemeriksaan JVP hanya mengenali tekanan atrium kanan di atas 10 mmHg dengan sensitivitas 14%. RADAR memungkinkan penilaian JVP secara kuantitatif dan nirkontak, walaupun studinya masih studi kelayakan dengan subjek sedikit.',
  },
  // 4
  {
    kind: 'content', section: 'pendahuluan', headline: 'Hasil JVP butuh konteks, tetapi data tersebar',
    blocks: [
      { type: 'panel', x: M, y: Y, w: 6.6, h: 2.75, label: 'JVP tidak dibaca sendiri', size: 17, items: [
        'JVP tinggi menandai penyakit yang lebih berat, tetapi setelah pencocokan **tidak berhubungan sendiri** dengan kematian [12]',
        'Aturan berat badan saja mendeteksi **35%** perburukan, indeks multiparameter **70%** [14]',
      ] },
      { type: 'number', x: 7.45, y: Y - 0.05, w: 5.45, value: '30', size: 40, label: 'rerata sistem informasi kesehatan per Puskesmas [18]' },
      { type: 'number', x: 7.45, y: Y + 1.4, w: 5.45, value: '11 dari 52', size: 40, label: 'studi CDSS terintegrasi dengan rekam kesehatan elektronik [37]' },
      { type: 'panel', x: M, y: 4.25, w: RIGHT - M, h: 2.7, label: 'Standar yang berlaku', size: 17, items: [
        'Permenkes 24/2022 mewajibkan Fasyankes menyelenggarakan **RME** [16]; variabelnya diatur KMK HK.01.07/Menkes/1423/2022 [21]',
        '**SATUSEHAT** berbasis **FHIR R4** [20]',
        'UU 17/2023 mewajibkan teknologi kesehatan **mengikuti standar**, termasuk keluaran I/Q RADAR [22]',
      ] },
    ],
    notes: 'Sinyal JVP perlu dibaca bersama riwayat penyakit, obat, berat badan, dan laboratorium. Satu studi menemukan JVP tinggi menandai penyakit lebih berat tetapi setelah pencocokan tidak berhubungan sendiri dengan kematian maupun rawat inap. Pada SCALE HF 1, aturan berat badan saja mendeteksi 35% kejadian perburukan, indeks multiparameter 70%. Konteks itu ada di RME, tetapi datanya tersebar: survei pada 2.606 Puskesmas mencatat rerata 30 sistem informasi kesehatan per Puskesmas, dan hanya 11 dari 52 studi CDSS terintegrasi dengan rekam kesehatan elektronik. SATUSEHAT berbasis FHIR R4 dan UU 17 Tahun 2023 mewajibkan teknologi kesehatan mengikuti standar.',
  },
  // 5
  {
    kind: 'content', section: 'pendahuluan', headline: 'Empat pertanyaan penelitian',
    blocks: [
      { type: 'panel', x: M, y: Y, w: 4.55, h: CH, label: 'Rumusan masalah', size: S.small, bullet: false, items: [
        '**1.** Bagaimana merancang alur data dari penerimaan rekaman sampai tampilan bagi dokter?',
        '**2.** Seberapa lengkap data RADAR, EKG, dan RME dapat dipetakan ke FHIR R4 yang kompatibel dengan SATUSEHAT?',
        '**3.** Apakah seluruh sampel yang diterima sistem tersimpan utuh tanpa duplikasi?',
        '**4.** Apakah ketiga sumber tampil lengkap pada satu sumbu waktu, dan seberapa tepat RADAR dan EKG diselaraskan?',
      ] },
      { type: 'panel', x: 5.2, y: Y, w: 3.85, h: 3.35, label: 'Batasan masalah', size: S.small, items: [
        'Platform RADAR CW 24 GHz milik kelompok riset',
        'Perangkat, data subjek, dan pengolahan sinyal dikerjakan cabang A sampai C',
        'Tidak merekam subjek baru; RME **sintetis**',
        'Pendukung keputusan, **bukan diagnosis**',
      ] },
      { type: 'panel', x: 5.2, y: Y + 3.5, w: 3.85, h: CH - 3.5, label: 'Kontribusi', size: S.small, items: [
        'Pola contoh integrasi perangkat baru dengan RME berbasis standar',
        'Bukan kontribusi klinis atau algoritma',
      ] },
      { type: 'panel', x: 9.25, y: Y, w: RIGHT - 9.25, h: CH, label: 'Tujuan dan manfaat', size: S.small, items: [
        'Sistem yang mengintegrasikan **RME, JVP dari RADAR, dan EKG 12 sadapan** secara interoperabel',
        'Sampel tersimpan utuh, dipetakan ke **FHIR R4** yang kompatibel dengan SATUSEHAT',
        'Bagi dokter: bahan pertimbangan klinis **di satu tempat**',
        'Bagi pengembang: contoh menghubungkan perangkat baru dengan RME',
      ] },
    ],
    notes: 'Empat pertanyaan ini menjadi dasar pengujian pada Bab III. Lingkupnya adalah sistem: perancangan RADAR, pengambilan data subjek, dan pengolahan I/Q dikerjakan cabang A sampai C. Menurut rencana kelompok saat ini hanya cabang A yang merekam EKG, sehingga penyelarasan RADAR dan EKG diuji pada pulsa karotis. Kegunaan tampilan bagi dokter tidak dievaluasi, dan keluaran sistem belum divalidasi secara klinis.',
  },
  // 6
  {
    kind: 'opener', section: 'tinjauan', title: 'TINJAUAN PUSTAKA',
    items: ['Penelitian Terkait dan Kesenjangan', 'Rasional dan Diagram Fishbone'],
    lede: 'RADAR dapat menangkap JVP tanpa kontak, tetapi hasilnya **belum sampai ke dokter** bersama data pasien lain.',
    notes: 'Bab II merangkum gagal jantung dan kongesti, JVP lewat RADAR, RME, FHIR, dan CDSS. Di presentasi ini saya fokus pada kesenjangan dan rasional.',
  },
  // 7
  {
    kind: 'content', section: 'tinjauan', headline: 'Belum ditemukan sistem yang menyatukan ketiganya',
    blocks: [
      { type: 'figure', x: M, y: Y, w: 6.5, h: CH, path: 'posisi.png', num: '2.1', caption: 'Posisi penelitian ini terhadap ketiga sumber data' },
      { type: 'panel', x: 7.15, y: Y, w: RIGHT - 7.15, h: 3.45, label: 'Penelitian terkait', size: 17, items: [
        '**RADAR dan JVP:** berhenti pada sinyal dan validasinya [6], [9], [10]',
        '**Perangkat ke FHIR:** ISO/IEEE 11073, sensor nirkabel, perangkat konsumen, data luaran pasien [23], [26], [27], [28]',
        '**EKG di SATUSEHAT:** panduan hanya mencakup EKG [20]',
      ] },
      { type: 'panel', x: 7.15, y: Y + 3.6, w: RIGHT - 7.15, h: CH - 3.6, label: 'Celah', size: 17, bullet: false, items: [
        'Sistem yang menyatukan JVP dari RADAR, RME, dan EKG dalam satu tampilan **tidak ditemukan** dalam penelusuran literatur.',
      ] },
    ],
    notes: 'Penelitian terkait terbagi tiga. Studi RADAR berhenti pada sinyal dan validasinya. Studi integrasi FHIR menangani data perangkat berstandar ISO/IEEE 11073, sensor nirkabel, perangkat konsumen, dan data luaran pasien, tetapi tidak satu pun menangani sinyal I/Q RADAR yang belum memiliki kode standar. Panduan EKG yang kompatibel dengan SATUSEHAT hanya mencakup EKG. Ketiadaan sistem yang menyatukan ketiganya adalah temuan penelusuran, bukan bukti bahwa sistem seperti itu belum pernah dibuat.',
  },
  // 8
  {
    kind: 'content', section: 'tinjauan', headline: 'Akar masalah: data terpisah, format berbeda',
    blocks: [
      { type: 'figure', x: M, y: Y - 0.1, w: RIGHT - M, h: 5.1, path: 'fishbone_v2.png', num: '2.2', caption: 'Diagram fishbone', barH: 0.55 },
      { type: 'note', x: M, y: 6.4, w: RIGHT - M, h: 0.6, italic: false, size: S.small, color: '262626',
        text: '**Rasional:** fokus pada rekayasa sistem dan manajemen data terpadu, bukan perangkat RADAR atau algoritma interpretasi. EKG 12 sadapan menjadi acuan waktu.' },
    ],
    notes: 'Diagram fishbone merangkum akar masalah dari Bab I dan II. Instrumen RADAR dan RME beroperasi dengan format, skema metadata, dan ekosistem yang terpisah, sehingga diperlukan lapisan interoperabilitas berbasis HL7 FHIR untuk menyatukan keduanya. Rekaman EKG 12 sadapan dirancang sebagai titik acuan waktu agar fase mekanis denyut vena dapat dibaca terhadap siklus kelistrikan jantung. Sistem ini bukan penentu diagnosis otomatis.',
  },
  // 9
  {
    kind: 'opener', section: 'metode', title: 'METODE PENELITIAN',
    items: ['Alur Penelitian dan Data', 'Arsitektur dan Peran', 'Pengujian', 'Status, Jadwal, dan Hasil'],
    lede: 'Sistem dibangun **berlapis**, diuji **bertahap**, dan sebagian sudah berjalan.',
    notes: 'Bab III berisi rancangan dan kriteria. Hasil pengujian lengkap akan dilaporkan pada buku tugas akhir.',
  },
  // 10
  {
    kind: 'content', section: 'metode', headline: 'Data dari tiga cabang, sistem dibangun bertahap',
    blocks: [
      { type: 'figure', x: M, y: Y, w: 5.2, h: CH, path: 'alur.png', num: '3.1', caption: 'Alur penelitian' },
      { type: 'panel', x: 5.9, y: Y, w: RIGHT - 5.9, h: 3.45, label: 'Bahan dan sumber data', items: [
        '**Tidak merekam subjek baru:** data cabang A sampai C, dianonimkan sebelum diserahkan',
        'A: RADAR karotis dan EKG. B: karotis kiri dan kanan. C: vena jugularis dan USG mode A',
        'RME **sintetis**; pasien uji dengan NIK berawalan 9900',
      ] },
      { type: 'panel', x: 5.9, y: Y + 3.6, w: RIGHT - 5.9, h: CH - 3.6, label: 'Cara membangun', items: [
        'Spesifikasi tertulis sebelum tiap bagian dibangun',
        'Uji ditulis lebih dulu daripada kode yang diujinya',
      ] },
    ],
    notes: 'Alur dimulai dari pertanyaan penelitian, studi literatur delapan topik, lalu penggalian kebutuhan dari pembimbing, dokter mitra, dan cabang lain. Setiap bagian diberi spesifikasi tertulis, dibangun dalam langkah kecil dengan uji yang ditulis lebih dulu, dan temuan tak terduga dikembalikan ke tahap literatur. Data pengukuran berasal dari cabang A sampai C di bawah satu proposal etik bersama. RME memakai sumber sintetis karena RME nyata memerlukan persetujuan etik tersendiri.',
  },
  // 11
  {
    kind: 'content', section: 'metode', headline: 'Enam lapisan dari papan RADAR sampai dokter',
    blocks: [
      { type: 'figure', x: M, y: Y, w: 5.9, h: CH, path: 'arsitektur.png', num: '3.2', caption: 'Arsitektur sistem' },
      { type: 'panel', x: 6.6, y: Y, w: RIGHT - 6.6, h: CH, label: 'Lapisan sistem', items: [
        '**Akuisisi:** papan AtomS3R dengan modul RADAR, sampel lewat USB',
        '**Penangkapan:** halaman Capture, potongan paling lama 10 detik',
        '**Data:** server FHIR R4, disimpan dalam SQLite',
        '**Akses:** hak tiap peran dan log audit setiap penulisan',
        '**Antarmuka:** beranda tiap peran, ruang kerja dokter, halaman admin',
        '**Hosting:** Cloudflare Worker dan Tunnel; basis data tetap di laptop',
      ] },
    ],
    notes: 'Sistem dirancang berlapis agar tiap lapisan dapat dibangun dan diuji terpisah. Papan RADAR mengirim satu rekaman per sampel lewat USB, halaman Capture mengelompokkan sampel menjadi potongan paling lama 10 detik lalu mengunggahnya, dan server FHIR R4 menyimpan pasien, dokter, kunjungan, perangkat, dan hasil pengukuran sebagai resource standar. Cloudflare Worker melayani halaman secara publik dan meneruskan permintaan ke laptop, sehingga basis data tetap di laptop peneliti.',
  },
  // 12
  {
    kind: 'content', section: 'metode', headline: 'Tiga peran dengan hak akses berbeda',
    blocks: [
      { type: 'figure', x: M, y: Y, w: 5.2, h: CH, path: 'usecase.png', num: '3.3', caption: 'Use case diagram sistem' },
      { type: 'panel', x: 5.9, y: Y, w: RIGHT - 5.9, h: 1.65, label: 'Admin', items: [
        'Mendaftarkan papan, membuat pasien uji, akun, dan penugasan dokter',
      ] },
      { type: 'panel', x: 5.9, y: Y + 1.8, w: RIGHT - 5.9, h: 2.25, label: 'Dokter', items: [
        'Membuka kunjungan dan sesi perekaman',
        'Mencatat diagnosis ICD 10, tanda vital, saran, catatan klinis, lalu menyelesaikan kunjungan',
      ] },
      { type: 'panel', x: 5.9, y: Y + 4.2, w: RIGHT - 5.9, h: CH - 4.2, label: 'Pasien', items: [
        'Membaca datanya sendiri; halaman portal **direncanakan**',
      ] },
    ],
    notes: 'Admin mengelola papan, pasien uji, akun, dan penugasan dokter. Hanya dokter yang ditugaskan yang dapat membuka kunjungan dan membaca seluruh riwayat pasiennya. Dokter mencatat langsung dengan nama dan waktu yang tercatat, dan kesalahan diperbaiki lewat tanda salah input dan koreksi, sesuai hak penginputan dan perbaikan pada Pasal 30 Permenkes 24 Tahun 2022. Daftar ICD 10 lokal masih draf yang menunggu pembimbing. Portal pasien belum dibangun dan bukan bagian inti penelitian.',
  },
  // 13
  {
    kind: 'content', section: 'metode', headline: 'Pengujian dalam lima langkah berjenjang',
    blocks: [
      { type: 'figure', x: M, y: Y, w: 5.5, h: CH, path: 'pengujian.png', num: '3.7', caption: 'Jenjang pengujian perangkat keras dan perangkat lunak' },
      { type: 'panel', x: 6.2, y: Y, w: RIGHT - 6.2, h: 3.15, label: 'Langkah (rancangan, menunggu konfirmasi)', size: 17, bullet: false, gap: 4, items: [
        '**1.** Papan simulator: 500 sesi, 6 potongan per sesi',
        '**2.** Papan nyata di meja uji: 10 sesi, 10 menit',
        '**3.** Lewat alamat publik: 10 sesi, 10 menit',
        '**4.** Gangguan sengaja: kehilangan kiriman, tunda, server mati',
        '**5.** Data cabang A sampai C (**direncanakan**)',
      ] },
      { type: 'panel', x: 6.2, y: Y + 3.3, w: RIGHT - 6.2, h: CH - 3.3, label: 'Metrik', size: 17, bullet: false, gap: 3, items: [
        'K_{sampel} = N_{tersimpan} / N_{terkirim} × 100%   (3.1)',
        'D = N_{tersimpan} − N_{unik}   (3.2)',
        'K_{pemetaan} = V_{terpetakan} / V_{wajib} × 100%   (3.3)',
        'e_{i} = | t_{RADAR,i} − t_{EKG,i} |   (3.4)',
      ] },
    ],
    notes: 'Pengujian berjenjang dari yang murah dan terkendali sampai yang paling realistis; langkah berikutnya dijalankan setelah langkah sebelumnya lolos. Uji otomatis berjalan di bawah semua langkah setiap kali kode berubah. Kelengkapan sampel harus 100% untuk sampel yang diterima halaman Capture, duplikat nol, dan setiap celah tercatat. Target kelengkapan pemetaan 100% untuk variabel wajib yang ada pada sumber data, dan toleransi penyelarasan dua periode sampel sinyal yang lebih lambat, yaitu 20 ms pada 100 Hz. Jumlah sesi dan durasi adalah rancangan yang menunggu konfirmasi, bukan hasil.',
  },
  // 14
  {
    kind: 'content', section: 'metode', headline: 'Sistem inti berjalan, tiga bagian direncanakan',
    blocks: [
      { type: 'table', x: M, y: Y, w: 7.1, colW: [4.2, 2.9], rowH: 0.45, rows: [
        ['Komponen', 'Status'],
        ['Firmware papan RADAR', 'Dibangun dan diuji'],
        ['Halaman Capture dan unggah data', 'Dibangun dan diuji'],
        ['Server FHIR R4 dan validasi', 'Dibangun dan diuji'],
        ['Peran, halaman admin, log audit', 'Dibangun dan diuji'],
        ['Ruang kerja dokter', 'Dibangun dan diuji'],
        ['Hosting Cloudflare', 'Diuji sebagian'],
        ['Penerimaan data cabang A sampai C', '**Direncanakan**'],
        ['Impor RME sintetis', '**Direncanakan**'],
        ['Tampilan terpadu bagi dokter', '**Direncanakan**'],
      ] },
      { type: 'note', x: M, y: 5.95, w: 7.1, h: 0.95, size: S.caption,
        text: 'Status per 8 Desember 2026. Uji awal memakai data simulasi: lokal pada 1 dan 8 Desember, lewat alamat publik pada 8 Desember (uji keutuhan). Bukan bukti fisiologi.' },
      { type: 'number', x: 8.0, y: Y - 0.1, w: 4.9, size: 44, value: '3.000.000', label: 'sampel dalam 500 sesi **lokal**, tersimpan tanpa duplikat' },
      { type: 'number', x: 8.0, y: Y + 1.75, w: 4.9, size: 44, value: '300 dari 300', label: 'potongan tersimpan **lewat alamat publik**, tanpa duplikat' },
      { type: 'number', x: 8.0, y: Y + 3.6, w: 4.9, size: 44, value: '264 dari 265', label: 'kasus matriks hak akses lulus setelah ruang kerja dokter digabung' },
    ],
    notes: 'Server, halaman perekaman, halaman admin, dan ruang kerja dokter sudah dibangun dan diuji. Firmware belum menghitung detak jantung dari RADAR, dan rekaman papan nyata belum ditinjau sebagai sinyal fisiologis. Uji awal lokal dengan data simulasi pada 1 Desember: 3.000.000 sampel dalam 500 sesi tersimpan tanpa duplikat, dan ketika server dihentikan selama 30,5 detik seluruh 20 potongan tersimpan 1,6 detik setelah server siap kembali. Pada 8 Desember, setelah ruang kerja dokter digabung, uji kecil diulang: secara lokal 264 dari 265 kasus matriks hak akses lulus, dan lewat alamat publik 300 dari 300 potongan tersimpan tanpa duplikat. Uji keamanan dan kinerja lewat alamat publik terhenti karena koneksi internet laptop terputus dan perlu diulang. Uji ini tidak menggantikan pengujian pada subbab 3.10.',
  },
  // 15
  {
    kind: 'content', section: 'metode', headline: 'Delapan tahap dalam 16 minggu',
    blocks: [
      { type: 'gantt', x: M, y: Y, w: RIGHT - M, months: 4, weeks: 4, rowH: 0.38, stages: [
        'Studi literatur',
        'Kesepakatan format data dengan cabang',
        'Penerimaan rekaman RADAR dan EKG',
        'Impor RME sintetis',
        'Tampilan terpadu bagi dokter',
        'Pengujian sistem',
        'Analisis hasil',
        'Penulisan buku tugas akhir',
      ] },
      { type: 'panel', x: M, y: 5.3, w: RIGHT - M, h: 1.65, label: 'Hasil yang diharapkan', size: S.small, gap: 3, items: [
        'Sistem web yang menyimpan RADAR, EKG, dan RME sintetis sebagai resource **FHIR R4** dan menampilkannya dalam **satu layar per kunjungan**',
        'Nilai terukur untuk tiap kriteria pada Tabel 3.2, dilaporkan apa adanya termasuk yang tidak terpenuhi',
      ] },
    ],
    notes: 'Penelitian direncanakan satu semester, 16 minggu dalam empat bulan. Tahap yang memerlukan data cabang menyesuaikan waktu penyerahan data dan persetujuan proposal etik kelompok. Bila data cabang belum tersedia, langkah kelima dijalankan dengan berkas contoh dan rekaman publik berformat serupa, dan hasilnya dilaporkan demikian. Hasil tidak menyatakan bahwa tampilan memperbaiki penanganan pasien; keputusan tetap di tangan dokter.',
  },
  // 16
  {
    kind: 'refs',
    notes: 'Daftar pustaka berisi rujukan yang dikutip pada slide. Daftar lengkap ada pada proposal.',
  },
  // 17
  {
    kind: 'closing', word: 'TERIMAKASIH',
    notes: 'Terima kasih. Saya siap menerima pertanyaan dan masukan.',
  },
];

// Only the references cited on the slides, text copied from proposal.md.
export const references = {
  1: 'World Health Organization, "Cardiovascular diseases (CVDs)." Accessed: Oct. 23, 2026. [Online]. Available: https://www.who.int/news-room/fact-sheets/detail/cardiovascular-diseases-(cvds)',
  3: 'Y.-C. Tung et al., "Worse Prognosis in Heart Failure Patients with 30-Day Readmission," Acta Cardiologica Sinica, vol. 32, no. 6, pp. 698–707, Nov. 2016, doi: 10.6515/ACS20151113A.',
  4: 'M. Metra et al., "Pre-discharge and early post-discharge management of patients hospitalized for acute heart failure: A scientific statement by the Heart Failure Association of the ESC," European Journal of Heart Failure, vol. 25, no. 7, pp. 1115–1131, Jul. 2023, doi: 10.1002/ejhf.2888.',
  5: 'W. Mullens et al., "Importance of venous congestion for worsening of renal function in advanced decompensated heart failure," Journal of the American College of Cardiology, vol. 53, no. 7, pp. 589–596, Feb. 2009, doi: 10.1016/j.jacc.2008.05.068.',
  6: 'S. Das, H. Afsharan, G. Dwivedi, C. Arrow, and O. Kavehei, "A feasibility study on non-invasive and non-contact jugular venous pulse measurement using 60 GHz FMCW radar," R. Soc. Open Sci., vol. 12, no. 6, Art. no. 242231, Jun. 2025, doi: 10.1098/rsos.242231.',
  8: 'J. M. Brennan et al., "A comparison by medicine residents of physical examination versus hand-carried ultrasound for estimation of right atrial pressure," The American Journal of Cardiology, vol. 99, no. 11, pp. 1614–1616, Jun. 2007, doi: 10.1016/j.amjcard.2007.01.037.',
  9: 'S. Schellenberger et al., "A dataset of clinically recorded radar vital signs with synchronised reference sensor signals," Scientific Data, vol. 7, p. 291, Sep. 2020, doi: 10.1038/s41597-020-00629-5.',
  10: 'S. Suzuki, M. Hoshiga, K. Kotani, and T. Asao, "Assessment of Non-Contact Measurement Using a Microwave Sensor to Jugular Venous Pulse Monitoring," Journal of Biomedical Science and Engineering, vol. 14, no. 3, pp. 94–102, Mar. 2021, doi: 10.4236/jbise.2021.143010.',
  12: 'P. Meyer et al., "A propensity-matched study of elevated jugular venous pressure and outcomes in chronic heart failure," The American Journal of Cardiology, vol. 103, no. 6, pp. 839–844, Mar. 2009, doi: 10.1016/j.amjcard.2008.11.045.',
  14: 'M. Fudim et al., "Surveillance and Alert-based Multiparameter Monitoring to Reduce Worsening Heart Failure Events: Results From SCALE-HF 1," Journal of Cardiac Failure, vol. 31, no. 4, pp. 661–675, Apr. 2025, doi: 10.1016/j.cardfail.2024.08.050.',
  16: 'Menteri Kesehatan Republik Indonesia, "Peraturan Menteri Kesehatan Nomor 24 Tahun 2022 tentang Rekam Medis," 2022.',
  18: 'D. N. Aisyah, A. H. Setiawan, C. A. Mayadewi, A. F. Lokopessy, Z. Kozlakidis, and L. Manikam, "Understanding Health Information Systems Utilization Across Public Health Centers in Indonesia: Cross-Sectional Study," JMIR Medical Informatics, vol. 13, p. e68613, 2025, doi: 10.2196/68613.',
  20: 'T. A. N. Chaidir and D. H. Hareva, "A SatuSehat Compliant FHIR R4 ECG Implementation Guide: Bridging Clinical and Informatics Domains in Indonesia," International Journal of Informatics, Information System and Computer Engineering, vol. 6, no. 2, pp. 315–330, Dec. 2025, doi: 10.34010/injiiscom.v6i2.18628.',
  21: 'Menteri Kesehatan Republik Indonesia, "Keputusan Menteri Kesehatan Nomor HK.01.07/MENKES/1423/2022 tentang Pedoman Variabel dan Meta Data pada Penyelenggaraan Rekam Medis Elektronik," 2022.',
  22: 'Republik Indonesia, "Undang-Undang Republik Indonesia Nomor 17 Tahun 2023 tentang Kesehatan," 2023.',
  23: 'K. P. Riech, H. Ulrich, J. Ingenerf, and B. Andersen, "Mapping of medical device data from ISO/IEEE 11073-10207 to HL7 FHIR," GMS Medizinische Informatik, Biometrie und Epidemiologie, vol. 17, no. 2, Art. no. Doc08, 2021, doi: 10.3205/mibe000222.',
  26: 'F.-C. Adochiei et al., "HL7 FHIR-Based Open-Source Framework for Real-Time Biomedical Signal Acquisition and IoMT Interoperability," Applied Sciences, vol. 15, no. 23, Art. no. 12803, Dec. 2025, doi: 10.3390/app152312803.',
  27: 'S. Abedian, E. Yesakov, S. Ostrovskiy, and R. Hussein, "Streamlining wearable data integration for EHDS: a case study on advancing healthcare interoperability using Garmin devices and FHIR," Frontiers in Digital Health, vol. 7, p. 1636775, Oct. 2025, doi: 10.3389/fdgth.2025.1636775.',
  28: 'D. B. Wesley et al., "A novel application of SMART on FHIR architecture for interoperable and scalable integration of patient-reported outcome data with electronic health records," Journal of the American Medical Informatics Association, vol. 28, no. 10, pp. 2220–2225, 2021, doi: 10.1093/jamia/ocab110.',
  37: 'F. Hak, T. Guimarães, and M. Santos, "Towards effective clinical decision support systems: A systematic review," PLOS ONE, vol. 17, no. 8, p. e0272846, Aug. 2022, doi: 10.1371/journal.pone.0272846.',
};
