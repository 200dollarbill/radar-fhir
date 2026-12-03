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
WARNS = []


class Fig:
    def __init__(self, h):
        self.h = h
        self.fig = plt.figure(figsize=(WID / 10, h / 10))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, WID)
        self.ax.set_ylim(h, 0)          # y counts from the top
        self.ax.axis("off")
        self.shapes = []

    def _shape(self, x0, y0, x1, y1):
        self.shapes.append((x0, y0, x1, y1))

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
        self._shape(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="white", ec="black",
                                    lw=LW, ls=DASH if dashed else "-", zorder=2))
        if ha == "center":
            self.text(x, y, s, fs, bold, maxw=w - 0.8)
        else:
            self.text(x - w / 2 + 1, y, s, fs, bold, ha="left", maxw=w - 1.6)

    def bar(self, x, y, w, h, s, fs=FS, rot=0):
        self._shape(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc="black", ec="black",
                                    lw=LW, zorder=2))
        self.text(x, y, s, fs, True, color="white", rot=rot,
                  maxw=(h if rot else w) - 0.8)

    def diamond(self, x, y, w, h, s, dashed=False):
        self._shape(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        self.ax.add_patch(Polygon([(x, y - h / 2), (x + w / 2, y), (x, y + h / 2),
                                   (x - w / 2, y)], closed=True, fc="white", ec="black",
                                  lw=LW, ls=DASH if dashed else "-", zorder=2))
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
                WARNS.append(f"WARN {name}: {t.get_text()[:30]!r} width {w:.1f} > {maxw:.1f}")
            if min(x0, x1) < 0 or max(x0, x1) > WID or min(y0, y1) < 0 or max(y0, y1) > self.h:
                WARNS.append(f"WARN {name}: {t.get_text()[:30]!r} outside canvas")
        for x0, y0, x1, y1 in self.shapes:
            if x0 < -0.01 or x1 > WID + 0.01 or y0 < -0.01 or y1 > self.h + 0.01:
                WARNS.append(f"WARN {name}: shape ({x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f}) outside canvas")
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


def stick(f, x, ytop, name):
    """Actor: head top at ytop, arms at ytop + 3.1, name below the feet."""
    f.ax.add_patch(Circle((x, ytop + 1.1), 1.1, fc="white", ec="black", lw=LW, zorder=2))
    f.line([(x, ytop + 2.2), (x, ytop + 4.6)], z=2)
    f.line([(x - 1.8, ytop + 3.1), (x + 1.8, ytop + 3.1)], z=2)
    f.line([(x, ytop + 4.6), (x - 1.5, ytop + 6.4)], z=2)
    f.line([(x, ytop + 4.6), (x + 1.5, ytop + 6.4)], z=2)
    f.text(x, ytop + 7.7, name, maxw=12)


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

# ---------------------------------------------------------------- alur (3.1)
GAP_A = 2.6
nodes = [("box", 4.2, "Pertanyaan penelitian", 24),
         ("box", 6, "Studi literatur\n(rantai argumen L1 sampai L8)", 34),
         ("box", 6, "Kebutuhan\n(pembimbing, dokter, tim)", 34),
         ("box", 6, "Spesifikasi rancangan\ntertulis", 34),
         ("box", 6, "Pembangunan bertahap\n(uji ditulis lebih dulu)", 34),
         ("dia", 8, "Uji\nlolos?", 22),
         ("box", 6, "Pengujian sistem (lima langkah,\nsimulator sampai data cabang)", 34),
         ("box", 4.2, "Evaluasi dan laporan", 24)]
X = 31.5
pos, y = [], 1.0
for kind, h, t, w in nodes:
    pos.append((y, y + h))
    y += h + GAP_A
f = Fig(pos[-1][1] + 1.0)
for (kind, h, t, w), (y0, y1) in zip(nodes, pos):
    if kind == "box":
        f.box(X, (y0 + y1) / 2, w, h, t)
    else:
        f.diamond(X, (y0 + y1) / 2, w, h, t)
for k in range(len(nodes) - 1):
    f.arrow((X, pos[k][1]), (X, pos[k + 1][0]), "ya" if k == 5 else None, off=(2, 0))
yd = sum(pos[5]) / 2
yb = sum(pos[4]) / 2
f.poly([(X + 11, yd), (56, yd), (56, yb), (X + 17, yb)])
f.text(49.5, yd - 1.3, "tidak", italic=True)
yp, yl = sum(pos[6]) / 2, sum(pos[1]) / 2
f.poly([(X - 17, yp), (8, yp), (8, yl), (X - 17, yl)])
f.text(4.8, (yp + yl) / 2, "temuan baru", italic=True, rot=90, maxw=40)
f.save("alur")

# ---------------------------------------------------------------- arsitektur (3.4.1)
RHT, PIT = 7.0, 9.8
BX0, BX1, BARW = 4.5, 62.0, 11.5
BARC = BX0 + BARW / 2
rows = ["Akuisisi", "Penangkapan\n(peramban)", "Antarmuka\nkerja\n(peramban)", "Hosting",
        "Akses\n(laptop)", "Data\n(laptop)"]
cells = [
    [(27.25, 20.5, "Sensor RADAR\nCW 24 GHz", 0), (50.75, 20.5, "Papan RADAR\n(AtomS3R)", 0)],
    [(27.25, 20.5, "Halaman Capture\n(potongan 10 detik)", 0),
     (50.75, 20.5, "Salinan sementara\nsampai server konfirmasi", 0)],
    [(21.1, 8.2, "Beranda\ntiap peran", 0), (29.95, 8.2, "Halaman\ndokter", 0),
     (38.8, 8.2, "Halaman\nadmin", 0), (47.65, 8.2, "Tampilan\nterpadu", 1),
     (56.5, 8.2, "Portal\npasien", 1)],
    [(27.25, 20.5, "Cloudflare Worker\n(halaman dan API)", 0),
     (50.75, 20.5, "Tunnel ke laptop", 0)],
    [(27.25, 20.5, "Hak akses\ntiap peran", 0), (50.75, 20.5, "Log audit\nsetiap penulisan", 0)],
    [(22, 10, "Server\nFHIR R4", 0), (33.3, 10, "Basis data\ndi laptop", 0),
     (44.6, 10, "Data cabang\nA sampai C", 1), (55.9, 10, "Impor RME\nsintetis", 1)],
]
f = Fig(1 + 5 * PIT + RHT + 4.5)
tops = [1 + i * PIT for i in range(6)]
for top, title, cs in zip(tops, rows, cells):
    f.ax.add_patch(Rectangle((BX0, top), BX1 - BX0, RHT, fc="white", ec="black", lw=LW, zorder=1))
    f.bar(BARC, top + RHT / 2, BARW, RHT, title)
    for cx, w, t, d in cs:
        f.box(cx, top + RHT / 2, w, 5.0, t, dashed=bool(d))
mid = [t + RHT / 2 for t in tops]
f.arrow((37.5, mid[0]), (40.5, mid[0]), "I/Q", off=(0, -1.5))
f.arrow((BARC, tops[0] + RHT), (BARC, tops[1]), "USB", off=(1.5, 0), ha="left")
f.arrow((BARC, tops[2] + RHT), (BARC, tops[3]), "HTTPS", off=(1.5, 0), ha="left")
f.poly([(BX0, mid[1]), (2.6, mid[1]), (2.6, mid[3]), (BX0, mid[3])])
f.text(1.1, (mid[1] + mid[3]) / 2, "HTTPS", italic=True, rot=90, maxw=14)
f.arrow((BARC, tops[3] + RHT), (BARC, tops[4]), "tunnel", off=(1.5, 0), ha="left")
f.arrow((BARC, tops[4] + RHT), (BARC, tops[5]))
f.legend(BX0, tops[5] + RHT + 2.6)
f.save("arsitektur")

# ---------------------------------------------------------------- usecase (3.4.2)
RH, RG, PAD, GG = 4.0, 0.6, 0.7, 0.8
groups = [
    ("Admin", "Admin", [("Daftarkan papan RADAR", 0), ("Buat pasien uji, akun dokter\ndan akun pasien", 0),
                        ("Tugaskan dokter ke pasien", 0), ("Buka dan tutup sesi", 0),
                        ("Baca log audit", 0), ("Tinjau seluruh rekaman", 0)]),
    ("Dokter", "Dokter", [("Buka kunjungan\n(pasien yang ditugaskan)", 0), ("Buka dan tutup sesi", 0),
                          ("Pratinjau dan rekam\n(halaman Capture)", 0),
                          ("Catat diagnosis, tanda vital,\nsaran, catatan klinis", 0),
                          ("Perbaiki lewat salah input\natau koreksi", 0), ("Selesaikan kunjungan", 0),
                          ("Tinjau rekaman\n(halaman Review)", 0),
                          ("Lihat tampilan terpadu", 1)]),
    ("Papan\nRADAR", "Papan RADAR", [("Kirim potongan sinyal ke\nsesi yang terbuka", 0)]),
    ("Pasien", "Pasien", [("Baca data sendiri di server", 0), ("Portal pasien", 1)]),
]


def gheight(fns):
    nrow = (len(fns) + 1) // 2
    return max(nrow * RH + (nrow - 1) * RG + 2 * PAD, 9.6)


FB = 5.0 + sum(gheight(g[2]) + GG for g in groups) - GG + 0.5
f = Fig(FB + 5.6)
f.ax.add_patch(Rectangle((13, 1), 49.5, FB - 1, fc="white", ec="black", lw=LW, zorder=0))
f.bar(37.75, 2.7, 49.5, 3.4, "Sistem PRATA")
y = 5.0
for bar_t, actor_t, fns in groups:
    nrow = (len(fns) + 1) // 2
    gh = gheight(fns)
    f.ax.add_patch(Rectangle((14, y), 47.5, gh, fc="white", ec="black", lw=LW, zorder=1))
    f.bar(16.25, y + gh / 2, 4.5, gh, bar_t, rot=90)
    top0 = y + (gh - (nrow * RH + (nrow - 1) * RG)) / 2
    for k, (t, d) in enumerate(fns):
        r, c = divmod(k, 2)
        f.box(29.75 + c * 21, top0 + r * (RH + RG) + RH / 2, 20, RH, t, dashed=bool(d))
    arm = y + gh / 2 - 1.0
    stick(f, 6.5, arm - 3.1, actor_t)
    f.line([(8.3, arm), (14, arm)])
    y += gh + GG
f.text(14, FB + 3.0, "Akun admin hanya dibuat dan diubah dari laptop,\ndi luar sistem web.",
       ha="left", maxw=33)
f.line([(40, FB + 2.3), (46, FB + 2.3)]); f.text(47.5, FB + 2.3, "sudah dibangun", ha="left")
f.line([(40, FB + 4.6), (46, FB + 4.6)], dashed=True); f.text(47.5, FB + 4.6, "direncanakan", ha="left")
f.save("usecase")


# ---------------------------------------------------------------- sequence helpers
LINE = 1.33      # height of one 8 pt text line in units


class Seq:
    def __init__(self, names, xs, hw=11.0, dashed=()):
        self.f = Fig(80)
        self.xs = xs
        self.y = 5.8
        for i, (n, x) in enumerate(zip(names, xs)):
            if i in dashed:
                self.f.box(x, 3.2, hw, 5.2, n, dashed=True, bold=True)
            else:
                self.f.bar(x, 3.2, hw, 5.2, n)
            self.f.line([(x, 5.8), (x, 70)], dashed=True, lw=0.6, z=0)
        self.lifelines = list(self.f.ax.lines)

    def lane(self, s):
        self.y += 0.8
        self.f.bar(WID / 2, self.y + 1.5, 61, 3, s)
        self.y += 3.6

    def msg(self, a, b, label, dashed=False):
        n = label.count("\n") + 1
        self.y += 0.4 + LINE * n + 0.45
        y = self.y
        x1, x2 = self.xs[a], self.xs[b]
        self.f.arrow((x1, y), (x2, y), dashed=dashed)
        self.f.text((x1 + x2) / 2, y - 0.4, label, italic=True, va="bottom", bg=True,
                    maxw=abs(x2 - x1) + 1.5)
        self.y += 0.4

    def own(self, a, label, left=False, dashed=False):
        n = label.count("\n") + 1
        h = max(LINE * n, 1.8)
        self.y += 0.3 + h / 2
        y, x = self.y, self.xs[a]
        d = -2.6 if left else 2.6
        self.f.line([(x, y - 0.8), (x + d, y - 0.8), (x + d, y + 0.8)], dashed=dashed)
        self.f.arrow((x + d, y + 0.8), (x, y + 0.8), dashed=dashed)
        self.f.text(x + d + (-0.8 if left else 0.8), y, label, italic=True,
                    ha="right" if left else "left", bg=True, maxw=22)
        self.y += h / 2 + 0.2

    def save(self, name, legend=False):
        end = self.y + 0.6
        if legend:
            self.y += 3.4
            self.f.legend(1.5, self.y)
            self.y += 0.8
        h = self.y + 1.2
        assert h <= self.f.h, (name, h)
        for ln in self.lifelines:
            ln.set_ydata([5.8, end if legend else h])
        self.f.h = h
        self.f.fig.set_size_inches(WID / 10, h / 10)
        self.f.ax.set_ylim(h, 0)
        self.f.save(name)


# ---------------------------------------------------------------- seq_sesi (3.4.4)
s = Seq(["Dokter atau\nadmin", "Sessions atau\nhalaman pasien", "Halaman\nCapture", "Papan\nRADAR",
         "Server\nFHIR R4"], [6.5, 18.9, 31.3, 43.7, 56.1])
s.msg(0, 1, "buka sesi:\npasien dan papan")
s.msg(1, 4, "buat sesi (admin menyebut\ndokter yang ditugaskan)")
s.own(4, "gabung ke kunjungan terbuka\natau buka Encounter baru", left=True)
s.msg(2, 3, "tanya identitas\n(BOARD?)")
s.msg(3, 2, "ID chip dan kunci")
s.msg(2, 4, "minta sesi milik papan\n(kunci papan)")
s.msg(4, 2, "sesi dan Encounter")
s.msg(3, 2, "sampel 100 per detik:\npratinjau, lalu Rekam")
s.own(2, "simpan tiap\npotongan 10 detik")
s.msg(2, 4, "kirim Observation\n(bersyarat)")
s.own(4, "cek peran, sesi,\nvalidasi, simpan", left=True)
s.msg(4, 2, "201 Created")
s.own(2, "hapus salinan\ndi peramban")
s.msg(0, 1, "akhiri sesi\n(halaman Sessions)")
s.msg(1, 4, "akhiri sesi di server;\nEncounter tetap terbuka")
s.save("seq_sesi")

# ---------------------------------------------------------------- seq_dokter (3.4.4)
s = Seq(["Dokter", "Halaman\npasien", "Tampilan\nterpadu", "Server\nFHIR R4"],
        [7, 23, 40, 56], hw=12.4, dashed=(2,))
s.lane("Kunjungan dokter (sudah dibangun)")
s.msg(0, 1, "buka halaman pasien;\ncatat, perbaiki, selesaikan")
s.msg(1, 3, "simpan diagnosis, tanda vital,\nsaran, catatan klinis")
s.msg(1, 3, "tandai salah input atau koreksi")
s.msg(1, 3, "selesaikan kunjungan")
s.own(3, "periksa: tidak ada\nsesi terbuka", left=True)
s.own(3, "tulis daftar diagnosis pada Encounter;\nkunjungan terkunci", left=True)
s.msg(3, 1, "kunjungan selesai")
s.lane("Tampilan terpadu (direncanakan)")
s.msg(0, 2, "pilih pasien dan kunjungan", dashed=True)
s.msg(2, 3, "ambil RME sintetis,\nRADAR, dan EKG", dashed=True)
s.msg(3, 2, "resource FHIR", dashed=True)
s.own(2, "selaraskan pada\nsatu sumbu waktu", dashed=True)
s.msg(2, 0, "tampilkan dalam satu layar", dashed=True)
s.own(0, "dokter menimbang\ndan memutuskan", dashed=True)
s.save("seq_dokter", legend=True)

# ---------------------------------------------------------------- protokol (3.5, 3.6)
X = 31.5
f = Fig(64.5)
f.bar(X, 2.8, 61, 3.6, "Tim cabang A sampai C (protokol etik bersama)")
f.box(X, 8.9, 40, 5, "Persetujuan etik bersama,\nrekrutmen dan persetujuan subjek")
f.line([(X, 11.4), (X, 13.4)])
f.line([(11.5, 13.4), (51.5, 13.4)])
for cx, t in [(11.5, "Cabang A\nRADAR dan EKG"), (X, "Cabang B\nRADAR"),
              (51.5, "Cabang C\nRADAR dan USG mode A")]:
    f.box(cx, 18.0, 18.5, 5.2, t)
    f.arrow((cx, 13.4), (cx, 15.4))
    f.line([(cx, 20.6), (cx, 22.6)])
f.line([(11.5, 22.6), (51.5, 22.6)])
f.arrow((X, 22.6), (X, 24.6))
f.box(X, 26.9, 44, 4.6, "Anonimkan data dan serahkan berkas")
f.line([(X, 29.2), (X, 30.8)])
f.bar(X, 32.6, 61, 3.6, "Sistem ini (direncanakan)")
f.arrow((X, 34.4), (X, 36.2), dashed=True)
f.box(X, 38.8, 40, 5.2, "Terima berkas, periksa kelengkapan\nsampel dan penanda waktu", dashed=True)
f.arrow((X, 41.4), (X, 43.6), dashed=True)
f.diamond(X, 47.3, 20, 7.4, "Lengkap?", dashed=True)
f.box(54, 47.3, 15, 5.2, "Kembalikan ke\ntim cabang", dashed=True)
f.arrow((X + 10, 47.3), (46.5, 47.3), "tidak", dashed=True, off=(0, -1.4))
f.line([(X, 51.0), (X, 53.0)], dashed=True)
f.text(X + 2.2, 52.0, "ya", italic=True)
f.line([(16, 53.0), (47, 53.0)], dashed=True)
f.box(16, 57.6, 30, 5.2, "Cabang A: selaraskan RADAR dengan EKG;\nbila tidak selaras, kembalikan ke tim cabang", dashed=True)
f.box(47, 57.6, 29, 5.2, "Cabang B dan C: tampilkan\ntanpa acuan EKG", dashed=True)
f.arrow((16, 53.0), (16, 55.0), dashed=True)
f.arrow((47, 53.0), (47, 55.0), dashed=True)
f.legend(1.5, 62.4, solid="dikerjakan tim cabang", dashed="direncanakan pada sistem ini", gap=28)
f.save("protokol")

# ---------------------------------------------------------------- pengujian (3.10)
steps = [
    ("Langkah\n1", "Simulator dengan pasien uji sintetis",
     "Keutuhan, peran dan hak akses, kunci kunjungan, log audit, penguncian masuk", 0),
    ("Langkah\n2", "Papan nyata di meja uji (USB)",
     "Keutuhan dan sampel hilang di papan; isi sinyal tidak dinilai", 0),
    ("Langkah\n3", "Alamat publik (Worker dan tunnel ke laptop)",
     "Keutuhan, akses tiap peran, batas masuk Worker, waktu proses", 0),
    ("Langkah\n4", "Gangguan sengaja",
     "Kehilangan kiriman, tunda, server mati, tunnel putus, masukan tidak sah", 0),
    ("Langkah\n5", "Data cabang A sampai C (direncanakan)",
     "Impor, pemetaan FHIR, penyelarasan EKG (cabang A), tampilan terpadu", 1),
]
SH, SG = 6.6, 2.8
f = Fig(1 + 5 * (SH + SG) + SH + 6.0)
for i, (b, t, d, dash) in enumerate(steps):
    top = 1 + i * (SH + SG)
    f.ax.add_patch(Rectangle((1, top), 61, SH, fc="white", ec="black", lw=LW,
                             ls=DASH if dash else "-", zorder=1))
    f.bar(7, top + SH / 2, 12, SH, b)
    f.text(14, top + 2.1, t, bold=True, ha="left", maxw=47)
    f.text(14, top + 4.6, d, ha="left", maxw=47)
    if i < 4:
        f.arrow((7, top + SH), (7, top + SH + SG))
        f.text(9, top + SH + SG / 2, "lolos", italic=True, ha="left", maxw=8)
top = 1 + 5 * (SH + SG)
f.ax.add_patch(Rectangle((1, top), 61, SH, fc="white", ec="black", lw=LW, zorder=1))
f.bar(7, top + SH / 2, 12, SH, "Dasar")
f.text(14, top + 2.1, "Uji otomatis di bawah semua langkah", bold=True, ha="left", maxw=47)
f.text(14, top + 4.6, "Server, halaman web, hosting, dan logika firmware, setiap kode berubah",
       ha="left", maxw=47)
yl = top + SH + 2.3
f.text(1.5, yl, "Langkah berikutnya dijalankan bila langkah sebelumnya lolos; bila tidak, perbaiki lalu ulangi.",
       ha="left", maxw=61)
f.line([(1.5, yl + 2.3), (7.5, yl + 2.3)], dashed=True)
f.text(9, yl + 2.3, "masih direncanakan", ha="left")
f.save("pengujian")

if WARNS:
    print("\n".join(WARNS))
    sys.exit(1)
print("ok")
