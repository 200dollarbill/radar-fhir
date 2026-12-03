"""Black and white proposal figures with Indonesian labels.

Style: docs/proposal/notes/fishbone-styling.md (black and white only, square corners,
Arial then Liberation Sans, black label bars with white bold text). Every figure is 6.3 in
(16 cm) wide, so point sizes here are the printed sizes at the A4 text column.

Usage: python3 tools/proposal/figures.py OUT_DIR
Writes NAME.svg (text stays text) and NAME.png (300 dpi) for eight figures.
The fishbone is drawn by fishbone.py.
"""
import logging
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
plt.rcParams["font.family"] = ["Arial", "Liberation Sans"]
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["svg.hashsalt"] = "prata"

FS = 8          # printed size in pt at 16 cm
LW = 1.0
DASH = (0, (4, 3))
WID = 63        # canvas width in units; 10 units = 1 in, so 63 units = 6.3 in = 16 cm
CHECKS = []


class Fig:
    def __init__(self, h):
        self.h = h
        self.fig = plt.figure(figsize=(WID / 10, h / 10))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, WID)
        self.ax.set_ylim(h, 0)          # y counts from the top
        self.ax.axis("off")

    # ---- text with an overflow check against a given width
    def text(self, x, y, s, fs=FS, bold=False, italic=False, color="black", ha="center",
             va="center", rot=0, maxw=None, bg=False, z=5):
        kw = dict(bbox=dict(fc="white", ec="none", pad=0.4)) if bg else {}
        t = self.ax.text(x, y, s, ha=ha, va=va, fontsize=fs, color=color, rotation=rot,
                         fontweight="bold" if bold else "normal",
                         fontstyle="italic" if italic else "normal", zorder=z,
                         linespacing=1.2, **kw)
        if maxw:
            CHECKS.append((t, maxw))
        return t

    def box(self, x, y, w, h, s, dashed=False, fs=FS, bold=False, ha="center"):
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="white", ec="black",
                                    lw=LW, ls=DASH if dashed else "-", zorder=2))
        if ha == "center":
            self.text(x, y, s, fs, bold, maxw=w - 0.8)
        else:
            self.text(x - w / 2 + 1, y, s, fs, bold, ha="left", maxw=w - 1.6)

    def bar(self, x, y, w, h, s, fs=FS, rot=0):
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="black", ec="black",
                                    lw=LW, zorder=2))
        self.text(x, y, s, fs, True, color="white", rot=rot,
                  maxw=(h if rot else w) - 0.8)

    def diamond(self, x, y, w, h, s):
        self.ax.add_patch(Polygon([(x, y - h / 2), (x + w / 2, y), (x, y + h / 2),
                                   (x - w / 2, y)], closed=True, fc="white", ec="black",
                                  lw=LW, zorder=2))
        self.text(x, y, s, maxw=w * 0.62)

    def line(self, pts, dashed=False, lw=LW, z=1):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color="black", lw=lw, ls=DASH if dashed else "-",
                     solid_capstyle="butt", zorder=z)

    def arrow(self, p, q, label=None, dashed=False, off=(0, -1.0), ha="center", va="center",
              maxw=None):
        self.ax.annotate("", xy=q, xytext=p, zorder=3,
                         arrowprops=dict(arrowstyle="-|>", color="black", lw=LW,
                                         ls=DASH if dashed else "-", mutation_scale=8,
                                         shrinkA=0, shrinkB=0))
        if label:
            self.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], label,
                      italic=True, ha=ha, va=va, bg=True, maxw=maxw)

    def poly(self, pts, dashed=False):
        self.line(pts[:-1], dashed)
        self.arrow(pts[-2], pts[-1], dashed=dashed)

    def legend(self, x, y, solid="sudah dibangun", dashed="direncanakan", gap=30):
        self.line([(x, y), (x + 6, y)])
        self.text(x + 7.5, y, solid, ha="left")
        self.line([(x + gap, y), (x + gap + 6, y)], dashed=True)
        self.text(x + gap + 7.5, y, dashed, ha="left")

    def save(self, name):
        self.fig.canvas.draw()
        inv = self.ax.transData.inverted()
        for t, maxw in CHECKS:
            if t.figure is not self.fig:
                continue
            bb = t.get_window_extent()
            (x0, y0), (x1, y1) = inv.transform([(bb.x0, bb.y0), (bb.x1, bb.y1)])
            w = abs(y1 - y0) if t.get_rotation() else abs(x1 - x0)
            if w > maxw:
                print(f"WARN {name}: '{t.get_text()[:30]!r}' width {w:.1f} > {maxw:.1f}")
            if min(x0, x1) < 0 or max(x0, x1) > WID or min(y0, y1) < 0 or max(y0, y1) > self.h:
                print(f"WARN {name}: '{t.get_text()[:30]!r}' outside canvas")
        self.fig.savefig(os.path.join(OUT, name + ".png"), dpi=300, facecolor="white")
        p = os.path.join(OUT, name + ".svg")
        self.fig.savefig(p, format="svg", facecolor="white",
                         metadata={"Date": None, "Creator": "figures.py"})
        s = open(p, encoding="utf-8").read()
        s = re.sub(r"font:[^;\"]*?(\d+(?:\.\d+)?px)[^;\"]*?;",
                   lambda m: f"font: {m.group(1)} Arial, 'Liberation Sans', sans-serif;", s)
        s = re.sub(r"font-family:[^;\"]*", "font-family: Arial, 'Liberation Sans', sans-serif", s)
        open(p, "w", encoding="utf-8").write(s)
        plt.close(self.fig)


def stick(f, x, y, name):
    """Actor: head top at y, name below the feet."""
    f.ax.add_patch(Circle((x, y + 1.3), 1.3, fc="white", ec="black", lw=LW, zorder=2))
    f.line([(x, y + 2.6), (x, y + 5.6)], z=2)
    f.line([(x - 2, y + 3.8), (x + 2, y + 3.8)], z=2)
    f.line([(x, y + 5.6), (x - 1.6, y + 8)], z=2)
    f.line([(x, y + 5.6), (x + 1.6, y + 8)], z=2)
    f.text(x, y + 9.4, name, maxw=12)


# ---------------------------------------------------------------- posisi
f = Fig(46)
for cx, cy in [(23, 19), (39, 19), (31, 31)]:
    f.ax.add_patch(Circle((cx, cy), 13, fc="none", ec="black", lw=LW))
f.text(16.5, 17, "Pengukuran\nRADAR\n(cabang A\nsampai C)", maxw=14)
f.text(45.5, 17, "Rekam medis\n(RME)", maxw=14)
f.text(31, 38.5, "EKG", maxw=12)
f.ax.add_patch(Circle((31, 23), 1.2, fc="black", ec="black", zorder=4))
f.line([(31, 23), (45.5, 38.5)], z=3)
f.text(46.5, 39, "Penelitian ini", ha="left", maxw=15)
f.text(31.5, 3, "FHIR R4 (kompatibel SATUSEHAT) sebagai format bersama", italic=True, maxw=60)
f.save("posisi")

# ---------------------------------------------------------------- alur
f = Fig(85)
X, BW, BH = 28, 36, 7
f.box(X, 5, 24, 5, "Pertanyaan penelitian")
f.box(X, 15, BW, BH, "Studi literatur\n(rantai argumen L1 sampai L8)")
f.box(X, 25, BW, BH, "Kebutuhan\n(pembimbing, dokter, tim)")
f.box(X, 35, BW, BH, "Spesifikasi rancangan\ntertulis")
f.box(X, 45, BW, BH, "Pembangunan bertahap\n(uji ditulis lebih dulu)")
f.diamond(X, 58, 24, 10, "Uji\nlolos?")
f.box(X, 71, BW, BH, "Pengujian sistem\n(data cabang A sampai C)")
f.box(X, 81, 24, 5, "Evaluasi dan laporan")
for a, b in [(7.5, 11.5), (18.5, 21.5), (28.5, 31.5), (38.5, 41.5)]:
    f.arrow((X, a), (X, b))
f.arrow((X, 48.5), (X, 53))
f.arrow((X, 63), (X, 67.5), "ya", off=(2, 0))
f.arrow((X, 74.5), (X, 78.5))
f.poly([(X + 12, 58), (54, 58), (54, 45), (X + BW / 2, 45)])
f.text(47.5, 56, "tidak", italic=True)
f.poly([(X - BW / 2, 71), (5, 71), (5, 15), (X - BW / 2, 15)], dashed=True)
f.text(2.6, 43, "temuan baru", italic=True, rot=90, maxw=20)
f.save("alur")

# ---------------------------------------------------------------- arsitektur
f = Fig(86)
rows = [("Akuisisi", None), ("Penangkapan\n(peramban)", None), ("Antarmuka\nkerja", None),
        ("Hosting", None), ("Akses\n(laptop)", None), ("Data\n(laptop)", None)]
cells = [
    [(25.7, 21, "Sensor radar\nCW 24 GHz", 0), (50.7, 21, "Papan radar\n(AtomS3R)", 0)],
    [(25.7, 21, "Halaman Capture\n(potongan 10 detik)", 0),
     (50.7, 21, "Salinan sementara\nsampai server konfirmasi", 0)],
    [(19.5, 8.6, "Beranda\ntiap peran", 0), (28.85, 8.6, "Halaman\ndokter", 0),
     (38.2, 8.6, "Halaman\nadmin", 0), (47.55, 8.6, "Tampilan\nterpadu", 1),
     (56.9, 8.6, "Portal\npasien", 1)],
    [(25.7, 21, "Cloudflare Worker\n(halaman publik)", 0),
     (50.7, 21, "Tunnel ke laptop\n(meneruskan API)", 0)],
    [(25.7, 21, "Hak akses\ntiap peran", 0), (50.7, 21, "Log audit\nsetiap penulisan", 0)],
    [(20.5, 10.6, "Server\nFHIR R4", 0), (32.3, 10.6, "Basis data\ndi laptop", 0),
     (44.1, 10.6, "Data cabang\nA sampai C", 1), (55.9, 10.6, "Impor RME\nsintetis", 1)],
]
for i, ((title, _), cs) in enumerate(zip(rows, cells)):
    top = 1 + i * 13.5
    f.ax.add_patch(Rectangle((1, top), 61, 9, fc="white", ec="black", lw=LW, zorder=1))
    f.bar(7.5, top + 4.5, 13, 9, title)
    for cx, w, t, d in cs:
        f.box(cx, top + 4.5, w, 6.4, t, dashed=bool(d))
f.arrow((36.2 + 0.0, 4.5 + 0), (40.2, 4.5), "I/Q", off=(0, -1.7))
for i, lab in [(0, "USB"), (1, "peramban"), (2, "HTTPS"), (3, "tunnel"), (4, "")]:
    y0 = 1 + i * 13.5 + 9
    f.arrow((7.5, y0), (7.5, y0 + 4.5))
    if lab:
        f.text(9, y0 + 2.25, lab, italic=True, ha="left", maxw=12)
f.legend(1, 83.5)
f.save("arsitektur")

# ---------------------------------------------------------------- usecase
RH, RG, PAD = 4.8, 0.8, 1.0
groups = [
    ("Admin", "Admin", [("Daftarkan papan radar", 0), ("Buat pasien uji, akun dokter\ndan akun pasien", 0),
                        ("Tugaskan dokter ke pasien", 0), ("Buka dan tutup sesi", 0),
                        ("Baca log audit", 0), ("Tinjau seluruh rekaman", 0)], 7.5),
    ("Dokter", "Dokter", [("Buka kunjungan\n(pasien yang ditugaskan)", 0), ("Buka dan tutup sesi", 0),
                          ("Pratinjau dan rekam\n(halaman Capture)", 0),
                          ("Catat diagnosis, tanda vital,\nsaran, catatan klinis", 0),
                          ("Perbaiki lewat salah input\natau koreksi", 0), ("Selesaikan kunjungan", 0),
                          ("Tinjau rekaman\n(halaman Review)", 0),
                          ("Lihat tampilan terpadu", 1)], None),
    ("Papan\nradar", "Papan radar", [("Kirim potongan sinyal ke\nsesi yang terbuka", 0)], None),
    ("Pasien", "Pasien", [("Baca data sendiri di server", 0), ("Portal pasien", 1)], None),
]
def gheight(fns):
    nrow = (len(fns) + 1) // 2
    return max(nrow * RH + (nrow - 1) * RG + 2 * PAD, 11.6)


FB = 6.8 + sum(gheight(g[2]) + 1.2 for g in groups) - 0.2      # frame bottom
f = Fig(FB + 9)
f.ax.add_patch(Rectangle((13, 1), 49.5, FB - 1, fc="white", ec="black", lw=LW, zorder=0))
f.bar(37.75, 3.2, 49.5, 4.4, "Sistem PRATA")
y = 6.8
for bar_t, actor_t, fns, _ in groups:
    nrow = (len(fns) + 1) // 2
    gh = gheight(fns)
    f.ax.add_patch(Rectangle((14, y), 47.5, gh, fc="white", ec="black", lw=LW, zorder=1))
    f.bar(16.25, y + gh / 2, 4.5, gh, bar_t, rot=90)
    top0 = y + (gh - (nrow * RH + (nrow - 1) * RG)) / 2
    for k, (t, d) in enumerate(fns):
        r, c = divmod(k, 2)
        if len(fns) == 1 or (len(fns) % 2 == 1 and k == len(fns) - 1 and False):
            c = 0
        cx = 29.75 + c * 21
        cy = top0 + r * (RH + RG) + RH / 2
        f.box(cx, cy, 20, RH, t, dashed=bool(d))
    mid = y + gh / 2
    stick(f, 6.5, mid - 5.3, actor_t)
    f.line([(10.5, mid), (14, mid)])
    y += gh + 1.2
f.text(14, FB + 4, "Akun admin hanya dibuat dan diubah dari laptop,\ndi luar sistem web.",
       ha="left", maxw=33)
f.line([(40, FB + 3.2), (46, FB + 3.2)]); f.text(47.5, FB + 3.2, "sudah dibangun", ha="left")
f.line([(40, FB + 6), (46, FB + 6)], dashed=True); f.text(47.5, FB + 6, "direncanakan", ha="left")
f.save("usecase")


# ---------------------------------------------------------------- sequence helpers
class Seq:
    def __init__(self, h, names, xs, hw=11.4, dashed=()):
        self.f = Fig(h)
        self.xs = xs
        self.y = 8.5
        self.bottom = h - 1
        for i, (n, x) in enumerate(zip(names, xs)):
            if i in dashed:
                self.f.box(x, 3.6, hw, 6, n, dashed=True, bold=True)
            else:
                self.f.bar(x, 3.6, hw, 6, n)
            self.f.line([(x, 6.6), (x, self.bottom)], dashed=True, lw=0.6, z=0)
        self.lifelines = list(self.f.ax.lines)

    def gap(self, n=1.2):
        self.y += n

    def lane(self, s):
        self.y += 1.0
        self.f.bar(WID / 2, self.y + 1.5, 61, 3, s)
        self.y += 5.0

    def msg(self, a, b, label, dashed=False):
        n = label.count("\n") + 1
        self.y += 0.9 + 1.2 * n
        y = self.y
        x1, x2 = self.xs[a], self.xs[b]
        self.f.arrow((x1, y), (x2, y), dashed=dashed)
        self.f.text((x1 + x2) / 2, y - 0.5, label, italic=True, va="bottom", bg=True,
                    maxw=abs(x2 - x1) + 1.5)
        self.y += 1.2

    def own(self, a, label, left=False, dashed=False):
        n = label.count("\n") + 1
        self.y += 0.4 + 1.2 * n
        y, x = self.y, self.xs[a]
        d = -2.6 if left else 2.6
        self.f.line([(x, y - 0.6), (x + d, y - 0.6), (x + d, y + 1.0)], dashed=dashed)
        self.f.arrow((x + d, y + 1.0), (x, y + 1.0), dashed=dashed)
        lx = x + d + (-0.8 if left else 0.8)
        self.f.text(lx, y + 0.2, label, italic=True, ha="right" if left else "left",
                    bg=True, maxw=22)
        self.y += 1.8

    def save(self, name):
        h = self.y + 1.5
        assert h <= self.f.h, (name, h)
        for ln in self.lifelines:
            ln.set_ydata([6.6, h])
        self.f.h = h
        self.f.fig.set_size_inches(WID / 10, h / 10)
        self.f.ax.set_ylim(h, 0)
        self.f.save(name)


# ---------------------------------------------------------------- seq_sesi
s = Seq(83, ["Dokter atau\nadmin", "Halaman\nSessions", "Halaman\nCapture", "Papan\nradar",
             "Server\nFHIR R4"], [6.5, 19.2, 31.9, 44.6, 57.3])
s.msg(0, 1, "buka sesi:\npasien dan papan")
s.msg(1, 4, "buat sesi (admin menyebut\ndokter yang ditugaskan)")
s.own(4, "gabung ke kunjungan terbuka\natau buka Encounter baru", left=True)
s.msg(2, 3, "BOARD?")
s.msg(3, 2, "ID chip dan kunci")
s.msg(2, 4, "minta sesi milik papan\n(kunci papan)")
s.msg(4, 2, "sesi dan Encounter")
s.own(2, "pratinjau,\nlalu Rekam")
s.msg(3, 2, "100 sampel\nper detik")
s.own(2, "simpan di\nperamban")
s.msg(2, 4, "kirim Observation\n(bersyarat)")
s.own(4, "cek peran, sesi,\nvalidasi, simpan", left=True)
s.msg(4, 2, "201 Created")
s.own(2, "hapus salinan\ndi peramban")
s.msg(0, 1, "akhiri sesi")
s.msg(1, 4, "akhiri sesi")
s.own(4, "Encounter tetap\nterbuka", left=True)
s.save("seq_sesi")

# ---------------------------------------------------------------- seq_dokter
s = Seq(80, ["Dokter", "Halaman\npasien", "Tampilan\nterpadu", "Server\nFHIR R4"],
        [7, 22, 40, 56], hw=12.4, dashed=(2,))
s.lane("Kunjungan dokter (sudah dibangun)")
s.msg(0, 1, "buka halaman pasien")
s.msg(1, 3, "simpan diagnosis, tanda vital,\nsaran, catatan klinis")
s.msg(1, 3, "tandai salah input atau koreksi")
s.msg(1, 3, "selesaikan kunjungan")
s.own(3, "tolak bila masih ada\nsesi terbuka", left=True)
s.own(3, "tulis daftar diagnosis pada Encounter;\nkunjungan terkunci", left=True)
s.msg(3, 1, "kunjungan selesai")
s.lane("Tampilan terpadu (direncanakan)")
s.msg(0, 2, "pilih pasien dan kunjungan", dashed=True)
s.msg(2, 3, "ambil RME sintetis,\nradar, dan EKG", dashed=True)
s.msg(3, 2, "resource FHIR", dashed=True)
s.own(2, "selaraskan pada\nsatu sumbu waktu", dashed=True)
s.msg(2, 0, "tampilkan dalam satu layar", dashed=True)
s.own(0, "dokter menimbang\ndan memutuskan", dashed=True)
s.save("seq_dokter")

# ---------------------------------------------------------------- protokol
f = Fig(86)
X = 31.5
f.bar(X, 3, 61, 4, "Tim cabang A sampai C (protokol etik bersama)")
f.box(X, 11.5, 40, 7, "Persetujuan etik bersama,\nrekrutmen dan persetujuan subjek")
for cx, t in [(11.5, "Cabang A\nradar dan EKG"), (X, "Cabang B\nradar"),
              (51.5, "Cabang C\nradar dan USG mode A")]:
    f.box(cx, 24, 18.5, 7, t)
f.box(X, 36, 44, 6, "Anonimkan data dan serahkan berkas")
f.arrow((X, 15), (X, 17.5))
f.line([(X, 17.5), (X, 19)]); f.line([(11.5, 19), (51.5, 19)])
for cx in (11.5, X, 51.5):
    f.arrow((cx, 19), (cx, 20.5))
    f.line([(cx, 27.5), (cx, 31)])
f.line([(11.5, 31), (51.5, 31)])
f.arrow((X, 31), (X, 33))
f.bar(X, 44.5, 61, 4, "Sistem ini (direncanakan)")
f.box(X, 53, 40, 7, "Terima berkas, periksa kelengkapan\nsampel dan penanda waktu", dashed=True)
f.line([(X, 39), (X, 42.5)])
f.arrow((X, 46.5), (X, 49.5))
f.diamond(X, 65, 20, 9, "Lengkap?")
f.arrow((X, 56.5), (X, 60.5))
f.box(54, 65, 15, 7, "Kembalikan ke\ntim cabang", dashed=True)
f.arrow((X + 10, 65), (54 - 7.5, 65), "tidak", off=(0, -1.4))
f.arrow((X, 69.5), (X, 73), "ya", off=(2.2, 0))
f.line([(16, 73), (48, 73)])
f.box(16, 80, 28, 8, "Cabang A: selaraskan radar\ndengan EKG; bila tidak selaras,\nkembalikan ke tim cabang", dashed=True)
f.box(48, 80, 26, 8, "Cabang B dan C:\ntampilkan tanpa acuan EKG\n(belum ada EKG)", dashed=True)
f.arrow((16, 73), (16, 76))
f.arrow((48, 73), (48, 76))
f.save("protokol")

# ---------------------------------------------------------------- pengujian
f = Fig(83)
steps = [
    ("Langkah\n1", "Simulator dengan pasien uji sintetis",
     "Keutuhan data, peran dan hak akses, kunci kunjungan,\nlog audit, penguncian masuk", 0),
    ("Langkah\n2", "Papan nyata di meja uji (USB)",
     "Keutuhan data dan hitungan sampel yang hilang di papan;\nisi sinyal tidak dinilai sebagai fisiologi", 0),
    ("Langkah\n3", "Alamat publik (Worker dan tunnel ke laptop)",
     "Keutuhan data, akses tiap peran, batas masuk Worker,\nwaktu proses", 0),
    ("Langkah\n4", "Gangguan sengaja",
     "Kehilangan kiriman, tunda, server dihentikan, tunnel putus,\nmasukan tidak sah", 0),
    ("Langkah\n5", "Data cabang A sampai C (direncanakan)",
     "Impor, pemetaan ke FHIR, penyelarasan EKG pada cabang A,\ntampilan terpadu", 1),
]
for i, (b, t, d, dash) in enumerate(steps):
    top = 1 + i * 14.0
    f.ax.add_patch(Rectangle((1, top), 61, 10, fc="white", ec="black", lw=LW,
                             ls=DASH if dash else "-", zorder=1))
    f.bar(7, top + 5, 12, 10, b)
    f.text(15, top + 2.8, t, bold=True, ha="left", maxw=46)
    f.text(15, top + 6.1, d, ha="left", maxw=46)
    if i < 4:
        f.arrow((7, top + 10), (7, top + 14))
        f.text(9, top + 12, "lolos", italic=True, ha="left", maxw=8)
top = 1 + 5 * 14.0 - 2
f.ax.add_patch(Rectangle((1, top), 61, 9, fc="white", ec="black", lw=LW, zorder=1))
f.bar(7, top + 4.5, 12, 9, "Dasar")
f.text(15, top + 2.4, "Uji otomatis di bawah semua langkah", bold=True, ha="left", maxw=46)
f.text(15, top + 6.4, "server, halaman web, hosting, dan logika firmware; dijalankan\nsetiap kode berubah",
       ha="left", maxw=46)
f.text(1.5, 81, "Langkah berikutnya dijalankan bila langkah sebelumnya lolos; bila tidak, perbaiki lalu ulangi.",
       ha="left", maxw=61)
f.save("pengujian")
print("ok")
