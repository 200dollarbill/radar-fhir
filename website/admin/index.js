// Ringkasan: counts and the latest changes (admin dashboard goal 1).
import { $, start, json } from "../src/admin/page.js";
import { row as auditRow } from "../src/admin/audit.js";
import { render } from "../src/admin/table.js";

const TILES = [
  ["patients", "Pasien aktif"], ["doctors", "Dokter aktif"], ["accounts", "Akun aktif"], ["boards", "Papan"],
  ["open_sessions", "Sesi terbuka"], ["sessions_with_recordings", "Sesi berekaman"], ["chunks", "Potongan rekaman"],
];

async function load(auth) {
  try {
    const s = await json(auth, "/fhir-r4/v1/admin/summary");
    $("tiles").replaceChildren(...TILES.map(([key, label]) => {
      const div = document.createElement("div");
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = label;
      dd.textContent = String(s[key] ?? 0);
      div.append(dt, dd);
      return div;
    }));
    render($("recent-rows"), s.recent_audit.map((r) => auditRow(r)),
      [{ key: "when" }, { key: "who" }, { key: "what" }, { key: "target", cls: "mono" }, { key: "source" }]);
  } catch (err) {
    $("error").textContent = `Ringkasan gagal dimuat: ${err.message}`;
  }
}

const auth = start();
if (auth) load(auth);

window.prataLoaded = true;
