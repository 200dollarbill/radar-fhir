"""Fishbone of the research problem (fishbone_v2), black and white.

Same layout and items as docs/proposal/figures/fishbone.jpg, with the claims that were
corrected in docs/proposal/notes/klaim_bab3_bab4.md (kolom koreksi). Layout parameters follow
docs/proposal/notes/fishbone-styling.md.

Usage: python3 tools/proposal/fishbone.py OUT_DIR
Writes fishbone_v2.svg and fishbone_v2.png (rendered by headless Chrome).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from xml.sax.saxutils import escape

W, X0, FS, LH, GAP, LBL = 480, 30, 12.5, 16, 7, 46
HEAD_W = 620
WRAP = int((W - 100) / (FS * 0.53))
FONT = "Arial, 'Liberation Sans', Helvetica, sans-serif"

TITLE = ("Pengembangan Sistem Pendukung Keputusan Klinis Berbasis Interoperabilitas "
         "Data Rekam Medis Elektronik dan Pengukuran Kardiovaskular RADAR")
PROBLEMS = [
    "Hasil observasi JVP adalah pertimbangan penting untuk menilai penyakit kardiovaskular.",
    "Modalitas RADAR memungkinkan observasi JVP secara kuantitatif dan dapat menjadi sumber "
    "data observasi yang bernilai.",
    "Data RME dan alat kesehatan lain memakai standar serta format yang berbeda, sehingga data "
    "RADAR tidak dapat langsung diubah formatnya menjadi satu rekaman klinis pasien.",
    "Penggabungan format tersebut memerlukan platform interoperabilitas yang menampilkan data "
    "RADAR, RME, dan EKG 12 sadapan dalam satu tampilan, dengan interoperabilitas dalam sistem "
    "kesehatan rumah sakit.",
    "Ragam sistem informasi kesehatan yang digunakan Fasyankes di Indonesia menyulitkan "
    "integrasi data dan pemanfaatan data secara efektif untuk menangani pasien.",
    "Dibutuhkan solusi berupa sistem pendukung keputusan klinis yang mengintegrasikan data "
    "RME, RADAR, dan EKG secara interoperabel.",
]

# (title, items). Items marked CHANGED differ from fishbone.jpg; see klaim_bab3_bab4.md.
TOP = [
    ("1. Penilaian JVP/CVP konvensional terbatas", [
        "Das 2025 [6]: CVP akurat butuh kateterisasi vena sentral (baku emas), invasif "
        "sehingga tidak praktis untuk penggunaan rutin",                              # CHANGED year
        "Das 2025 [6]: penilaian visual JVP sulit pada leher tebal atau pendek dan "
        "bergantung posisi pasien",                                                   # CHANGED year
        "Brennan 2007 [8]: pemeriksaan JVP oleh residen hanya mengenali tekanan atrium kanan "
        "tinggi dengan sensitivitas 14%, USG genggam 82% (40 pasien, 4 residen)",                          # CHANGED
        "Kenny 2025 [7]: gelombang JVP mencerminkan tekanan atrium kanan (puncak a, c, v; "
        "lembah x, y), perlu diselaraskan dengan EKG agar fase siklus jantung terbaca",
        "Suzuki 2021 [10]: denyut vena bertekanan rendah mudah tertekan oleh sensor "
        "mekanis konvensional",
        "Mullens 2009 [5]: kenaikan CVP menjadi determinan utama perburukan fungsi ginjal "
        "(kardiorenal)",
    ]),
    ("2. Satu parameter tidak cukup, butuh konteks klinis", [
        "Meyer 2009 [12]: JVP tinggi penanda beban penyakit; setelah propensity "
        "matching bukan prediktor mandiri",                                           # CHANGED author
        "Kasai 2023 [13]: JVP tinggi saat pulang terkait kematian semua sebab atau rawat "
        "inap karena perburukan gagal jantung dalam 1 tahun (246 pasien)",           # CHANGED outcome
        "Fudim 2025 [14]: aturan berat badan mendeteksi 35% perburukan vs multiparameter "
        "70% (SCALE HF 1, 329 pasien)",
        "Stevenson 2023 [32]: berat badan dan keluhan sering baru berubah sesaat sebelum "
        "dekompensasi, bahkan kadang tidak; tekanan pengisian naik bertahap sekitar tiga "
        "sampai empat pekan sebelumnya",
        "Núñez 2022 [31]: kenaikan tekanan intravaskular sistemik (JVP/CVP) mendahului "
        "edema jaringan",
        "Weiner 2022 [15]: CDSS dengan konteks pasien dari RME membuat rencana perawatan "
        "lebih kontekstual (aOR 2,67), tanpa hasil pasien yang lebih baik (aOR 0,96)",  # CHANGED
    ]),
    ("3. Beban gagal jantung tinggi, risiko rawat ulang", [
        "WHO [1]: 19,8 juta kematian CVD (2022), sekitar 32% kematian global",
        "Muharram 2024 [2]: kematian CVD Indonesia 292 ribu (1990) menjadi 659 ribu "
        "(2019); DALYs terburuk kedua di ASEAN",
        "Tung 2016 [3]: rawat ulang 30 hari 10,9% dan 6 bulan 27%; mortalitas 6 bulan "
        "27,66% pada yang rawat ulang vs 10,36%",
        "Metra 2023 [4]: mortalitas naik lebih dari 6 kali di bulan pertama pascapulang",
        "Metra 2023 [4]: kongesti sisa 30,9% saat pulang, sering subklinis sehingga luput "
        "dari pemeriksaan fisik",
        "Køber 2026 [33]: pedoman ESC menyebut evaluasi kongesti dengan beberapa parameter "
        "(klinis, biomarker, pencitraan) dan menilai kongesti sisa sebelum pulang",
    ]),
]
BOTTOM = [
    ("4. Data RADAR: modalitas baru, belum standar", [
        "Schellenberger 2020 [9]: CW 24 GHz Six Port; dataset 30 sukarelawan sehat, "
        "tersinkron EKG dan impedansi kardiografi",
        "Suzuki 2021 [10]: 24 GHz, hanya 8 sukarelawan sehat; bentuk gelombang JVP berubah "
        "mengikuti kemiringan tubuh",
        "Das 2025 [6]: FMCW 60 GHz, studi kelayakan awal dengan sampel sangat kecil",  # CHANGED
        "Shi 2018 [34]: perubahan diameter pembuluh dari RADAR berhubungan linear dengan "
        "sinyal kecepatan aliran dari USG (3 orang)",
        "Yen 2022 [11]: rentan derau gerakan; mutu sinyal perlu dievaluasi sebelum dipakai "
        "sebagai data klinis (SVM 93,2 sampai 100%)",
        "Riech 2021 [23]: struktur data perangkat (ISO/IEEE 11073) berbeda dari model RME; "
        "pemetaan dapat kehilangan makna meski formatnya sah",                        # CHANGED
    ]),
    ("5. Data RME terfragmentasi dan format berbeda", [
        "Aisyah 2025 [18]: 2.606 dari 10.260 Puskesmas, rerata 30 sistem informasi "
        "per Puskesmas",                                                              # CHANGED
        "Aisyah 2025 [18]: tenaga kesehatan input ke hingga 6 sistem; 49% sistem menuntut "
        "entri data berlebihan; 29% tanpa analisis otomatis",                         # CHANGED
        "Savandha 2026 [24]: keterikatan vendor dan format data SIMRS tidak standar di "
        "12 RSUD (240 responden); perlu pendampingan teknis dan standar vendor",      # CHANGED
        "Kamil 2020 [30]: satu bangsal; catatan kertas tanpa nama dan tanda tangan "
        "pemberi layanan, verifikasi terlambat",                        # CHANGED
        "Purnama 2026 [17]: data tersebar di sistem independen; akses pasien perlu kendali",
        "Regulasi [16][21][22]: RME wajib, interoperabilitas SATUSEHAT, variabel standar, "
        "hak akses pasien (konteks)",
    ]),
    ("6. CDSS terdahulu terisolasi", [
        "Papadopoulos 2022 [36]: dari 1.731 makalah, 15 evaluasi luaran klinis, hanya 2 "
        "terintegrasi EHR dan 3 pakai standar HL7",
        "Hak 2022 [37]: 27 dari 52 studi CDSS (51,92%) berdiri sendiri, hanya 11 (21,15%) "
        "terintegrasi rekam kesehatan elektronik",
        "Susanto 2023 [38]: tinjauan CDSS pembelajaran mesin lintas bidang klinis; 23 dari "
        "32 studi menguji sistem bantuan yang usulannya perlu dikonfirmasi klinisi",
        "Morgan 2022 [41]: CDS Hooks menaikkan pemakaian aplikasi 130% (70 dokter)",
        "Isabelle 2025 [40]: CDSS berbasis standar akurasi 96 sampai 100%, alarm palsu "
        "0 sampai 11,1%",
    ]),
]


def wrap(t, n):
    return textwrap.wrap(t, n, break_long_words=False, break_on_hyphens=False)


def block(items):
    """Lines per item, and the height of the whole block."""
    out = [wrap(t, WRAP) for t in items]
    return out, sum(len(x) * LH + GAP for x in out)


def build():
    top_blocks = [block(it) for _, it in TOP]
    bot_blocks = [block(it) for _, it in BOTTOM]
    pad = 14
    top_h = LBL + pad + max(b[1] for b in top_blocks) + 20
    bot_h = LBL + pad + max(b[1] for b in bot_blocks) + 20
    # head
    title_lines = wrap(TITLE, 50)
    band_h = len(title_lines) * 22 + 28
    pts = [wrap(p, 74) for p in PROBLEMS]
    head_body = 20 + sum(len(p) * 17 + 7 for p in pts) + 8
    head_h = band_h + head_body
    spine_y = max(top_h, head_h / 2 + 10) + 10      # 10 px margin above the top labels
    height = int(spine_y + max(bot_h, head_h / 2 + 10)) + 10
    width = X0 + 3 * W + 30 + HEAD_W + 30
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
         f'<rect x="0" y="0" width="{width}" height="{height}" fill="#fff"/>']
    hx = X0 + 3 * W + 30
    sy = spine_y

    def text(x, y, s, size, bold=False, anchor="start", fill="#000"):
        o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
                 f'{" font-weight=\"bold\"" if bold else ""}>{escape(s)}</text>')

    def label(x, y, s):
        o.append(f'<rect x="{x}" y="{y}" width="420" height="{LBL}" fill="#000"/>')
        text(x + 210, y + LBL / 2 + 5, s, 14.5, True, "middle", "#fff")

    def items(x, y, blocks):
        for lines in blocks:
            for i, ln in enumerate(lines):
                text(x + (0 if i == 0 else 10), y + 12, ("• " if i == 0 else "") + ln, FS)
                y += LH
            y += GAP

    # spine and bones
    o.append(f'<line x1="{X0}" y1="{sy}" x2="{hx}" y2="{sy}" stroke="#000" stroke-width="4"/>')
    for c in range(3):
        x0 = X0 + c * W
        tx, ty = x0 + 402, sy - top_h + LBL
        o.append(f'<line x1="{tx}" y1="{ty}" x2="{x0 + W}" y2="{sy}" stroke="#000" stroke-width="2.5"/>')
        bx, by = x0 + 402, sy + bot_h - LBL
        o.append(f'<line x1="{bx}" y1="{by}" x2="{x0 + W}" y2="{sy}" stroke="#000" stroke-width="2.5"/>')
        label(x0, sy - top_h, TOP[c][0])
        items(x0 + 5, sy - top_h + LBL + pad, top_blocks[c][0])
        label(x0, sy + bot_h - LBL, BOTTOM[c][0])
        items(x0 + 5, sy + 14, bot_blocks[c][0])
    # head
    hy = sy - head_h / 2
    o.append(f'<rect x="{hx}" y="{hy}" width="{HEAD_W}" height="{head_h}" fill="#fff" '
             f'stroke="#000" stroke-width="3"/>')
    o.append(f'<rect x="{hx}" y="{hy}" width="{HEAD_W}" height="{band_h}" fill="#000"/>')
    for i, ln in enumerate(title_lines):
        text(hx + HEAD_W / 2, hy + 30 + i * 22, ln, 17, True, "middle", "#fff")
    y = hy + band_h + 20
    for n, lines in enumerate(pts, 1):
        for i, ln in enumerate(lines):
            if i == 0:
                text(hx + 24, y + 11, f"{n}.", 13.5)
            text(hx + 46, y + 11, ln, 13.5)
            y += 17
        y += 7
    o.append("</svg>")
    return "\n".join(o), width, height


def render_png(svg_path, png_path, width, height, scale=2):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise SystemExit("no headless Chrome found to render the PNG")
    with tempfile.TemporaryDirectory() as td:
        html = os.path.join(td, "p.html")
        with open(html, "w") as f:
            f.write(f'<html><body style="margin:0;background:#fff"><img src="file://{svg_path}" '
                    f'style="display:block" width="{width}" height="{height}"></body></html>')
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
                        "--hide-scrollbars", f"--force-device-scale-factor={scale}",
                        f"--window-size={width},{height}", f"--screenshot={png_path}",
                        f"--user-data-dir={td}/prof", "file://" + html],
                       check=True, capture_output=True, timeout=120)


if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    svg, w, h = build()
    sp = os.path.join(out, "fishbone_v2.svg")
    with open(sp, "w") as f:
        f.write(svg)
    render_png(sp, os.path.join(out, "fishbone_v2.png"), w, h)
    print("ok", w, h)
