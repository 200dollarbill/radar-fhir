// Log: the audit log, newest first, filtered and paged (admin dashboard goal 7).
import { $, start, json, fillSelect } from "../src/admin/page.js";
import { row, ACTIONS } from "../src/admin/audit.js";
import { render } from "../src/admin/table.js";

const auth = start();
const SIZE = 50;
let pages = [null]; // before-id of each page; page 1 starts at the newest
let at = 0;

async function load() {
  $("error").textContent = "";
  try {
    const q = new URLSearchParams({ limit: String(SIZE) });
    if (pages[at] !== null) q.set("before", String(pages[at]));
    const actor = $("flt-actor").value.trim();
    if (actor) q.set("actor", actor);
    if ($("flt-action").value) q.set("action", $("flt-action").value);
    const rows = await json(auth, `/fhir-r4/v1/admin/audit?${q}`);
    render($("rows"), rows.map((r) => row(r)),
      [{ key: "when" }, { key: "who" }, { key: "what" }, { key: "target", cls: "mono" }, { key: "source" }]);
    pages[at + 1] = rows.length ? rows[rows.length - 1].id : null;
    $("older").disabled = rows.length < SIZE;
    $("newer").disabled = at === 0;
    $("list-note").textContent = rows.length ? `Halaman ${at + 1}.` : "Tidak ada catatan.";
  } catch (err) {
    $("error").textContent = `Log gagal dimuat: ${err.message}`;
  }
}

if (auth) {
  fillSelect($("flt-action"), Object.entries(ACTIONS).map(([value, label]) => ({ value, label })), "Semua tindakan");
  $("filter-form").addEventListener("submit", (e) => { e.preventDefault(); pages = [null]; at = 0; load(); });
  $("older").addEventListener("click", () => { at += 1; load(); });
  $("newer").addEventListener("click", () => { at = Math.max(0, at - 1); load(); });
  load();
}

window.prataLoaded = true;
