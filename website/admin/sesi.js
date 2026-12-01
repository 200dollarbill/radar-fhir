// Sesi: open sessions with an assigned doctor, end them, filter, page, and
// each session's recording summary (admin dashboard goal 6, A11, A12).
import { $, start, api, json, byRef, say, armed, fillSelect, pager } from "../src/admin/page.js";
import { row, doctorOptions, query } from "../src/admin/sessions.js";
import { render } from "../src/admin/table.js";

const auth = start();
let patients = new Map();
let pracs = new Map();
let filters = {};
let current = 1;
const nameOf = (r) => (r.name ?? [])[0]?.text ?? r.id;

function pickDoctor() {
  const p = patients.get($("s-patient").value);
  const opts = doctorOptions(p, pracs);
  fillSelect($("s-doctor"), opts, opts.length ? undefined : "— belum ada dokter aktif yang ditugaskan —");
  $("s-doctor").disabled = !opts.length;
}

async function loadChoices() {
  const [pb, db, boards] = await Promise.all([
    json(auth, "/fhir-r4/v1/Patient?_count=100&active=true"),
    json(auth, "/fhir-r4/v1/Practitioner?_count=100"),
    json(auth, "/api/boards"),
  ]);
  patients = byRef(pb);
  pracs = byRef(db);
  const patientOpts = [...patients.entries()].map(([value, p]) => ({ value, label: `${nameOf(p)} · ${p.id}` }))
    .sort((a, b) => a.label.localeCompare(b.label));
  fillSelect($("s-patient"), patientOpts, patientOpts.length ? undefined : "— belum ada pasien —");
  pickDoctor();
  const free = boards.filter((b) => !b.retired && !b.session).map((b) => ({ value: b.id, label: b.name ? `${b.name} · ${b.id}` : b.id }));
  fillSelect($("s-board"), free, free.length ? undefined : "— tidak ada papan bebas —");
  fillSelect($("flt-patient"), patientOpts, "Semua pasien");
  fillSelect($("flt-doctor"), [...pracs.entries()].map(([value, d]) => ({ value, label: nameOf(d) })), "Semua dokter");
  fillSelect($("flt-board"), boards.map((b) => ({ value: b.id, label: b.id })), "Semua papan");
  for (const [k, id] of [["patient", "flt-patient"], ["doctor", "flt-doctor"], ["board", "flt-board"]]) {
    $(id).value = filters[k] ?? "";
  }
}

async function loadSessions(n = current) {
  current = n;
  const res = await api(auth, `/api/sessions${query({ ...filters, page: n })}`);
  const total = Number(res.headers.get("X-Total-Count") ?? 0);
  const rows = (await res.json()).map((s) => row(s));
  render($("rows"), rows,
    [{ key: "label" }, { key: "patient" }, { key: "board", cls: "mono" }, { key: "doctor" }, { key: "started" },
      { key: "ended" }, { key: "recordingText" }],
    { actions: (r) => (r.open ? [{ label: "Akhiri", cls: "danger",
      onClick: (btn) => { if (armed(btn, "Akhiri", "Yakin akhiri?")) end(r); } }] : []) });
  $("list-note").textContent = `${total} sesi.`;
  pager("pager", { page: n, pages: Math.max(1, Math.ceil(total / 50)) }, (p) => loadSessions(p).catch(show));
}

function show(err) {
  $("error").textContent = `Data gagal dimuat: ${err.message}`;
}

async function end(r) {
  try {
    await api(auth, `/api/sessions/${encodeURIComponent(r.id)}/end`, { method: "POST" });
    say("form-msg", `Sesi ${r.label} diakhiri.`, true);
    await Promise.all([loadChoices(), loadSessions()]);
  } catch (err) {
    say("form-msg", `Sesi ${r.label} gagal diakhiri: ${err.message}`);
  }
}

if (auth) {
  $("s-patient").addEventListener("change", pickDoctor);
  $("session-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = { patient: $("s-patient").value, practitioner: $("s-doctor").value,
      board: $("s-board").value, label: $("s-label").value };
    try {
      await api(auth, "/api/sessions", { method: "POST", body });
      say("form-msg", `Sesi ${body.label} dibuka di papan ${body.board}. Lanjutkan di halaman Capture.`, true);
      $("s-label").value = "";
      await Promise.all([loadChoices(), loadSessions(1)]);
    } catch (err) {
      say("form-msg", err.message);
    }
  });
  $("filter-form").addEventListener("submit", (e) => {
    e.preventDefault();
    filters = { patient: $("flt-patient").value, doctor: $("flt-doctor").value, board: $("flt-board").value };
    loadSessions(1).catch(show);
  });
  Promise.all([loadChoices(), loadSessions(1)]).catch(show);
}

window.prataLoaded = true;
