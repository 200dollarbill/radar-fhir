"""Build docs/eval/YYYY-MM-DD-system-test-report.md from campaign run directories.

Every number in a table comes from a results file named in the row's last
column ("<run>/<group>.json:<key>"); derived counts are written to SUMMARY.json
first, so they are traceable too (spec C9).
python -m systest.report data/systest/<run> [more runs] --out docs/eval/..."""
import argparse
import re
from pathlib import Path

from . import results

GROUPS = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"]
NAMES = {"T1": "Fungsional (black box)", "T2": "Keutuhan data", "T3": "Kehilangan paket dan gangguan",
         "T4": "Keamanan", "T5": "Kinerja dan kapasitas", "T6": "Konsistensi", "T7": "Ketersediaan"}
T6_CHECKS = ["broken_references", "orphan_observations", "sessions_missing_references",
             "accounts_missing_record"]


# --- traceability helpers ---
def resolve(data, source):
    """data: {run_id: {group: dict}}; source "R1/T2.json:totals.sessions"."""
    file, _, key = source.partition(":")
    run_id, group = file.split("/")[0], file.split("/")[1].removesuffix(".json")
    node = data[run_id][group]
    for part in re.findall(r"[^.\[\]]+|\[\d+\]", key) if key not in ("", ".") else []:
        node = node[int(part[1:-1])] if part.startswith("[") else node[part]
    return node


def numbers(value):
    if isinstance(value, dict):
        return [x for v in value.values() for x in numbers(v)]
    if isinstance(value, list):
        return [x for v in value for x in numbers(v)]
    return [value]


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "ya" if v else "tidak"
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return str(v)
    return str(v)


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(fmt(c) if not isinstance(c, str) else c for c in r) + " |" for r in rows]
    return "\n".join(out)


# --- per group verdicts ---
def _verdict(group, data):
    """(cases, passed, failed, not_judged, status) for one group result."""
    if data is None:
        return 0, 0, 0, 0, "tidak lengkap"
    if "error" in data:
        return 1, 0, 1, 0, "galat"
    if data.get("not_run"):
        return 0, 0, 0, 1, "tidak dijalankan"
    if group == "T1":
        rows = data["rows"]
        p = sum(1 for r in rows if r["pass"] is True)
        f = sum(1 for r in rows if r["pass"] is False)
        return len(rows), p, f, len(rows) - p - f, None
    if group == "T2":
        ok = [s["chunks_stored"] == s["chunks_sent"] and s["duplicates"] == 0
              and s["round_trip_equal"] == s["chunks_sent"] for s in data["sessions"]]
        return len(ok), sum(ok), len(ok) - sum(ok), 0, None
    if group == "T3":
        scen = list(data.get("grid", [])) + ([data["outage"]] if data.get("outage") else [])
        p = sum(1 for s in scen if s["pass"])
        return len(scen), p, len(scen) - p, 0, None
    if group == "T4":
        s = data["summary"].values()
        return (sum(x["cases"] for x in s), sum(x["passed"] for x in s),
                sum(x["failed"] for x in s), sum(x["not_judged"] for x in s), None)
    if group == "T5":
        n = sum(len(v) for v in data["endpoints"].values())
        return n, 0, 0, n, "deskriptif"
    if group == "T6":
        p = sum(1 for k in T6_CHECKS if data[k] == 0)
        return len(T6_CHECKS), p, len(T6_CHECKS) - p, 0, None
    if group == "T7":
        parts = [v for k, v in data.items() if k in ("local", "hosted")]
        p = sum(1 for v in parts if v.get("pass"))
        return len(parts), p, len(parts) - p, 0, None
    return 0, 0, 0, 0, "tidak dikenal"


def summary_rows(run_dirs):
    rows = []
    for d in map(Path, run_dirs):
        res = results.read(d)
        env = res.get("ENV", {})
        listed = [g for g in str(env.get("groups", "")).split(",") if g]
        present = [g for g in GROUPS if g in res]
        summary = {}
        for g in [g for g in GROUPS if g in listed or g in present]:
            cases, passed, failed, nj, status = _verdict(g, res.get(g))
            status = status or ("lulus" if failed == 0 else "gagal")
            summary[g] = {"cases": cases, "passed": passed, "failed": failed, "not_run": nj,
                          "status": status}
            rows.append({"group": g, "run": d.name, "target": env.get("target"),
                         "size": env.get("size"), **summary[g]})
        results.write(d, "SUMMARY", summary)
    return rows


# --- sections ---
def _src(run, group, key):
    return f"{run}/{group}.json:{key}"


def _t1(run, d):
    rows = [[r["id"], r["role"], r["step"], r["got"], "lulus" if r["pass"] else "gagal",
             _src(run, "T1", f"rows[{i}]")] for i, r in enumerate(d["rows"])]
    notes = "".join(f"\n\nCatatan: {n}" for n in d.get("notes", []))
    return table(["ID", "Peran", "Langkah", "Teramati", "Hasil", "Sumber"], rows) + notes


def _t2(run, d):
    t = d["totals"]
    keys = [("Sesi", "sessions"), ("Potongan terkirim", "chunks_sent"),
            ("Potongan tersimpan", "chunks_stored"), ("Permintaan POST (termasuk kirim ulang)", "posts"),
            ("N_terkirim (sampel)", "samples_sent"), ("N_tersimpan (sampel)", "samples_stored"),
            ("N_unik (sampel)", "samples_unique"), ("K_sampel (%), Persamaan 3.1", "completeness_pct"),
            ("D, Persamaan 3.2", "duplicates"), ("Celah tercatat (E)", "gaps"),
            ("Potongan sama persis pulang-pergi", "round_trip_equal"),
            ("Resource lolos validasi server", "valid")]
    out = table(["Metrik", "Nilai", "Sumber"], [[n, t[k], _src(run, "T2", f"totals.{k}")] for n, k in keys])
    out += f"\n\nJawaban server atas POST: {t['post_statuses']} (201 = baru, 200 = sudah ada, " \
           f"tidak disimpan dua kali). HL7 FHIR Validator: {d['validator_jar']}."
    bad = [s for s in d["sessions"] if not (s["chunks_stored"] == s["chunks_sent"] and s["duplicates"] == 0
                                            and s["round_trip_equal"] == s["chunks_sent"])]
    if bad:
        out += "\n\nSesi yang gagal: " + ", ".join(s["label"] for s in bad)
    return out


def _t3(run, d):
    if d.get("not_run"):
        return d["not_run"]
    rows = []
    for i, g in enumerate(d["grid"]):
        rows.append([g["label"], g["loss"], g["delay_ms"], g["chunks"], g["stored"], g["duplicates"],
                     g["driver"]["retries"], g["driver"]["drain_ms"], g["proxy"]["dropped"],
                     "lulus" if g["pass"] else "gagal", _src(run, "T3", f"grid[{i}]")])
    out = table(["Skenario", "Kehilangan (fraksi)", "Tunda (ms)", "Potongan", "Tersimpan", "Duplikat",
                 "Kirim ulang", "Waktu kuras (ms)", "Dibuang proxy", "Hasil", "Sumber"], rows)
    o = d.get("outage")
    if o:
        out += "\n\nServer dimatikan di tengah perekaman:\n\n" + table(
            ["Mati (s)", "Tersimpan sebelum mati", "Potongan", "Tersimpan", "Duplikat",
             "Pulih setelah server hidup (s)", "Hasil", "Sumber"],
            [[o["down_s"], o["stored_before_outage"], o["chunks"], o["stored"], o["duplicates"],
              o["recovery_s"], "lulus" if o["pass"] else "gagal", _src(run, "T3", "outage")]])
    out += f"\n\nTunnel dimatikan: {d.get('tunnel_outage', '—')}"
    return out


def _t4(run, d):
    rows = [[name, s["cases"], s["passed"], s["failed"], s["not_judged"], _src(run, "T4", f"summary.{name}")]
            for name, s in d["summary"].items()]
    out = table(["Bagian", "Kasus", "Lulus", "Gagal", "Tidak dinilai", "Sumber"], rows)
    if d["failures"]:
        out += "\n\nKegagalan:\n" + "\n".join(
            f"- {f['section']}: {f['case']} {f.get('role', '')} (harapan {f['expected']}, "
            f"teramati {f['got']})" for f in d["failures"])
    nj = [f"- {s}: {r['case']}: {_clean(r.get('reason')) or r['got']}" for s, rows_ in d["sections"].items()
          for r in rows_ if r["pass"] is None]
    if nj:
        out += "\n\nTidak dinilai:\n" + "\n".join(nj)
    return out


def _t5(run, d):
    rows = []
    for name, levels in d["endpoints"].items():
        for i, r in enumerate(levels):
            rows.append([name, r["users"], r["p50_ms"], r["p95_ms"], r["max_ms"], r["rps"], r["requests"],
                         r["errors"], r["throttled"], _src(run, "T5", f"endpoints.{name}[{i}]")])
    out = table(["Endpoint", "Pengguna", "p50 (ms)", "p95 (ms)", "Maks (ms)", "Permintaan/s", "Permintaan",
                 "Galat", "Dibatasi (429)", "Sumber"], rows)
    up = d["endpoints"].get("chunk_upload", [])
    if up:
        out += "\n\nThroughput unggah potongan:\n\n" + table(
            ["Pengguna", "Potongan/s", "Sampel/s", "Sumber"],
            [[r["users"], r["chunks_per_s"], r["samples_per_s"], _src(run, "T5", f"endpoints.chunk_upload[{i}]")]
             for i, r in enumerate(up)])
    out += f"\n\nWaktu CPU Worker: {d['worker_cpu_ms']}. {d['note']}."
    return out


def _t6(run, d):
    names = {"broken_references": "Rujukan yang tidak dapat diselesaikan",
             "orphan_observations": "Observation rekaman tanpa sesi",
             "sessions_missing_references": "Sesi dengan rujukan hilang",
             "accounts_missing_record": "Akun tanpa rekam",
             "assignments_to_inactive_doctors": "Penugasan ke dokter nonaktif (informasi)"}
    out = table(["Pemeriksaan", "Jumlah", "Sumber"], [[n, d[k], _src(run, "T6", k)] for k, n in names.items()])
    out += "\n\nResource di basis data: " + ", ".join(f"{k} {v}" for k, v in d["resources"].items())
    return out


def _t7(run, d):
    if d.get("not_run"):
        return d["not_run"]
    out = []
    if "local" in d:
        l = d["local"]
        out.append("Lokal: selama server mati, API dan halaman: " + ", ".join(
            f"{k} {v}" for k, v in l["while_down"].items()) + ".\n\n" + table(
            ["Metrik", "Nilai", "Sumber"],
            [["Server hidup sampai siap (s)", l["restart_to_ready_s"], _src(run, "T7", "local.restart_to_ready_s")],
             ["Server hidup sampai permintaan berotorisasi pertama (s)", l["restart_to_first_authenticated_s"],
              _src(run, "T7", "local.restart_to_first_authenticated_s")]]))
    if "hosted" in d:
        for what in ("server", "tunnel"):
            h = d["hosted"][what]
            out.append(f"Publik, {what} dimatikan: API {h['api_status_while_down']} "
                       f"({h['message_while_down'][:80]}), halaman {h['page_status_while_down']}.\n\n" + table(
                           ["Metrik", "Nilai", "Sumber"],
                           [["Lama terputus (s)", h["recovery_s"], _src(run, "T7", f"hosted.{what}.recovery_s")]]))
    return "\n\n".join(out)


def _clean(reason):
    """Older raw results name a notes file; the report cites the run guide only."""
    return reason.replace("(docs/RUN-GUIDE.md)", "(docs/RUN-GUIDE.md)") if reason else reason


SECTIONS = {"T1": _t1, "T2": _t2, "T3": _t3, "T4": _t4, "T5": _t5, "T6": _t6, "T7": _t7}


def build(run_dirs, *, title_date=None, findings=None):
    run_dirs = [Path(d) for d in run_dirs]
    summary = summary_rows(run_dirs)
    data = {d.name: results.read(d) for d in run_dirs}
    date = title_date or min(str(v["ENV"].get("started", ""))[:10] for v in data.values())
    md = [f"# Laporan uji sistem PRATA, {date}", "",
          "Dihasilkan oleh `tools/systest/report.py` dari hasil mentah di `data/systest/`. "
          "Jangan disunting tangan; ulangi kampanye lalu bangun ulang. Setiap angka di tabel "
          "menyebut berkas dan kunci asalnya di kolom Sumber.", "", "## Ringkasan", "",
          table(["Kelompok", "Target", "Ukuran", "Status", "Kasus", "Lulus", "Gagal", "Tidak dinilai", "Sumber"],
                [[f"{r['group']} {NAMES[r['group']]}", r["target"], r["size"], r["status"], r["cases"],
                  r["passed"], r["failed"], r["not_run"], f"{r['run']}/SUMMARY.json:{r['group']}"]
                 for r in summary]),
          "", "## Lingkungan", ""]
    for run, res in data.items():
        env = res["ENV"]
        md += [f"Run `{run}`:", "", table(["Kunci", "Nilai", "Sumber"], [
            [k, str(env.get(k)), f"{run}/ENV.json:{k}"] for k in
            ("target", "base_url", "size", "groups", "started", "git", "os", "machine", "cpus",
             "python", "node")]), ""]
    md += ["## Metode", "",
           "- **T1**: daftar periksa `tools/systest/functional_checklist.md`, dijalankan lewat halaman "
           "dengan peramban Chrome.",
           "- **T2**: tiap sesi berisi potongan sinyal simulator yang diketahui (tanpa derau acak), "
           "dikirim dengan pembuatan bersyarat seperti `uploader.js`; sebagian dikirim dua kali dengan "
           "sengaja. K_sampel = N_tersimpan / N_terkirim × 100% (Persamaan 3.1); D = N_tersimpan − "
           "N_unik (Persamaan 3.2); celah dihitung dari nomor slot (isi \"E\"), bukan dari jam. Lulus: "
           "K_sampel 100%, D nol, setiap potongan sama persis, setiap resource lolos validasi server.",
           "- **T3**: modul unggah asli (Chunker, buildObservation, Outbox, Uploader) dijalankan di Node "
           "lewat proxy TCP yang membuang permintaan, menghilangkan jawaban setelah server menyimpan, "
           "dan menambah latensi; proxy menghitung sendiri apa yang dibuangnya.",
           "- **T4**: matriks otorisasi (setiap rute × delapan jenis pemanggil), pemalsuan token, "
           "penguncian masuk, injeksi dan skrip tersimpan, trik jalur dan transport, penyalahgunaan "
           "kunci papan. Jawaban 429 Worker dicatat terpisah sebagai \"throttled\".",
           "- **T5**: beban tertutup (1, 10, 25 pengguna serentak) per endpoint; latensi diukur di klien "
           "(p50, p95 dengan peringkat terdekat); tanpa ambang lulus (spesifikasi C8).",
           "- **T6**: pemeriksaan langsung berkas basis data kampanye (hanya baca).",
           "- **T7**: server atau tunnel dimatikan, lalu dihidupkan; dicatat apa yang terlihat dan "
           "berapa lama sampai pulih.", "",
           "Basis data: setiap run memakai `data/systest/campaign-<run>.db` yang baru; "
           "`data/fhir_server.db` tidak pernah disentuh.", "", "## Hasil", ""]
    for run, res in data.items():
        env = res["ENV"]
        for g in GROUPS:
            if g in res:
                md += [f"### {g} {NAMES[g]} ({env.get('target')}, {env.get('size')}, run `{run}`)", ""]
                md += [f"Galat kelompok: {res[g]['error']}" if "error" in res[g] else SECTIONS[g](run, res[g]), ""]
    md += ["## Temuan", ""]
    found = list(findings or [])
    for run, res in data.items():
        for g in GROUPS:
            if g in res and isinstance(res[g], dict) and res[g].get("pass") is False:
                found.append(f"{g} gagal pada run `{run}`; rincian di bagian Hasil.")
        for r in (res.get("T4", {}).get("sections", {}).get("board", [])):
            if r.get("known_weakness"):
                found.append(f"Kelemahan yang sudah diketahui: {r['case']} ({_clean(r['reason'])}).")
    md += [f"- {f}" for f in dict.fromkeys(found)] or ["- Tidak ada."]
    md += ["", "## Tidak diuji", ""]
    missing = [f"- {r['group']} ({r['target']}, run `{r['run']}`): {r['status']}" for r in summary
               if r["status"] in ("tidak lengkap", "tidak dijalankan", "galat")]
    for run, res in data.items():
        for g in ("T3", "T7"):
            if g in res and res[g].get("not_run"):
                missing.append(f"- {g} ({res['ENV'].get('target')}): {res[g]['not_run']}")
        if "T2" in res and res["T2"].get("validator_jar") == "tidak dijalankan":
            missing.append("- HL7 FHIR Validator (jar) tidak dijalankan: FHIR_VALIDATOR_JAR tidak diatur.")
        if "T5" in res and res["T5"].get("worker_cpu_ms") == "tidak diukur":
            missing.append("- Waktu CPU Worker tidak diukur (perlu `wrangler tail` oleh pemilik).")
    md += list(dict.fromkeys(missing)) or ["- Tidak ada."]
    md += ["", "## Cara mengulang", "", "```bash",
           'make systest ARGS="--target local --groups T2,T3,T4,T5,T6,T7 --size large"',
           'make systest ARGS="--target local --groups T5 --size small"',
           "# hosted: laptop serves a campaign db (FHIR_DB_PATH=data/systest/campaign-<run>.db make server),",
           "# make tunnel; then:",
           'PRATA_ADMIN_PASSWORD=... PRATA_CAMPAIGN_DB=... make systest ARGS="--target hosted --size small"',
           "cd tools && ../.venv/bin/python -m systest.report data/systest/<run> ... --out ../docs/eval/<date>-system-test-report.md",
           "```", ""]
    return "\n".join(md)


def main(argv=None):
    p = argparse.ArgumentParser(prog="systest.report")
    p.add_argument("runs", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--finding", action="append", default=[])
    a = p.parse_args(argv)
    Path(a.out).write_text(build(a.runs, findings=a.finding))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
