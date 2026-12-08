// Patient page (doctor workspace Goals 2, 3): the visit, its entries, past
// visits, sessions. Wiring only: resources are built in src/dokter/*.js and the
// server decides every rule (lock, authorization, validation).
import { renderNav } from "../src/nav.js";
import { enforceRole, LOGIN } from "../src/roles.js";
import { clearAuth } from "../src/auth.js";
import { request } from "../src/dokter/fhir.js";
import { newVisit, toInProgress, toFinished, openVisitOf } from "../src/dokter/visit.js";
import { condition, vitals, advice, note, markError, asCorrection, formOf, edited } from "../src/dokter/entries.js";
import { entryRow, byVisit } from "../src/dokter/rows.js";
import { concepts, search } from "../src/dokter/icd10.js";

const $ = (id) => document.getElementById(id);
const NIK = "https://fhir.kemkes.go.id/id/nik";
const TABS = ["kunjungan", "riwayat", "sesi", "ekg", "terpadu"];
const ENTRY_TYPES = ["Condition", "CarePlan", "ClinicalImpression"];
const FORM_OF_TYPE = { Condition: "form-diagnosis", Observation: "form-vital",
  CarePlan: "form-saran", ClinicalImpression: "form-catatan" };

const auth = enforceRole(location, localStorage);
const patientId = new URLSearchParams(location.search).get("id") ?? "";
const patientRef = `Patient/${patientId}`;
const state = { encounters: [], resources: [], open: null, icd: [], chosen: null,
  editing: null, correcting: null, finishArmed: 0, errorArmed: "" };

const nowIso = () => new Date().toISOString().replace(/\.\d+Z$/, "+00:00");
const when = (iso) => (iso ? new Date(iso).toLocaleString("id-ID", { dateStyle: "medium", timeStyle: "short" }) : "—");
const fhir = (method, path, body, opts) => request(auth, method, path, body, opts);
// Entry rows name diagnoses in Indonesian once the ICD-10 list has loaded
const icdNames = () => new Map(state.icd.map((c) => [c.code, c.label]));
const rowOf = (r) => entryRow(r, icdNames());

function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

function emptyRow(text, span) {
  const tr = el("tr");
  const td = el("td", text, "muted");
  td.colSpan = span;
  tr.append(td);
  return tr;
}

function button(text, onClick, cls) {
  const b = el("button", text, cls);
  b.type = "button";
  b.addEventListener("click", onClick);
  return b;
}

// A failed call: the server's text; a stale edit also offers a reload (D14).
function showError(target, err) {
  if (err.status === 401) { clearAuth(localStorage); location.replace(LOGIN); return; }
  target.replaceChildren(el("span", err.message));
  if (err.code === "conflict") target.append(" ", button("Muat ulang", () => reload()));
}

async function all(path) {
  return (await fhir("GET", path)).body.entry?.map((e) => e.resource) ?? [];
}

// --- loading -----------------------------------------------------------------
async function loadHeader() {
  const p = (await fhir("GET", `/Patient/${encodeURIComponent(patientId)}`)).body;
  const n = p.name?.[0];
  $("patient-name").textContent = (n?.text ?? [...(n?.given ?? []), n?.family].filter(Boolean).join(" ")) || patientId;
  document.title = `${$("patient-name").textContent} · PRATA`;
  const nik = (p.identifier ?? []).find((i) => i.system === NIK)?.value ?? "—";
  const sex = { male: "laki-laki", female: "perempuan" }[p.gender] ?? p.gender ?? "—";
  const age = p.birthDate ? Math.floor((Date.now() - new Date(p.birthDate)) / 31557600000) : null;
  $("patient-meta").textContent = `NIK ${nik} · ${sex}${age != null ? ` · ${age} tahun` : ""}${p.active === false ? " · nonaktif" : ""}`;
  const names = [];
  for (const gp of p.generalPractitioner ?? []) {
    try {
      const d = (await fhir("GET", `/${gp.reference}`)).body;
      names.push(d.name?.[0]?.text ?? gp.reference);
    } catch { names.push(gp.reference); }
  }
  $("patient-doctors").textContent = `Dokter yang ditugaskan: ${names.join(", ") || "—"}`;
}

async function loadClinical() {
  const q = `subject=${encodeURIComponent(patientRef)}&_count=100`;
  state.encounters = await all(`/Encounter?${q}`);
  state.open = openVisitOf({ entry: state.encounters.map((resource) => ({ resource })) }, auth.ref);
  const lists = await Promise.all([
    ...ENTRY_TYPES.map((t) => all(`/${t}?${q}`)),
    all(`/Observation?${q}&category=vital-signs`),
  ]);
  // vital signs a doctor wrote (the firmware's placeholder heart rate has no performer)
  state.resources = lists.flat().filter((r) => r.resourceType !== "Observation" || r.performer?.length);
}

async function loadSessions() {
  const res = await fetch(`/api/sessions?patient=${encodeURIComponent(patientRef)}`,
    { headers: { Authorization: `Bearer ${auth.token}` } });
  const rows = res.ok ? await res.json() : [];
  const tbody = $("session-rows");
  tbody.replaceChildren();
  for (const s of rows) {
    const tr = el("tr");
    const rec = s.recording ?? { chunks: 0 };
    for (const t of [s.label, s.board, when(s.started), s.ended ? when(s.ended) : "berjalan",
      String(rec.chunks), rec.chunks ? `${when(rec.first)} – ${when(rec.last)}` : "—"]) tr.append(el("td", t));
    tbody.append(tr);
  }
  $("session-empty").hidden = rows.length > 0;
}

async function loadBoards() {
  const res = await fetch("/api/boards", { headers: { Authorization: `Bearer ${auth.token}` } });
  const boards = res.ok ? await res.json() : [];
  const free = boards.filter((b) => !b.session && !b.retired);
  const sel = $("board-select");
  sel.replaceChildren(...free.map((b) => { const o = el("option", b.name || b.id); o.value = b.id; return o; }));
  if (!free.length) sel.append(el("option", "Tidak ada papan bebas"));
  $("btn-open-session").disabled = !free.length;
}

async function reload() {
  try {
    $("error").textContent = "";
    await loadClinical();
    if (state.open?.status === "arrived") {
      // review I-2: Buka kunjungan stopped half way (arrived, never moved on);
      // finish the step so the doctor is not stuck
      const cur = await fhir("GET", `/Encounter/${state.open.id}`);
      await fhir("PUT", `/Encounter/${state.open.id}`, toInProgress(cur.body, nowIso()), { version: cur.version });
      await loadClinical();
    }
    render();
    await Promise.all([loadSessions(), loadBoards()]);
  } catch (err) { showError($("error"), err); }
}

// --- rendering -----------------------------------------------------------------
function entryRowEl(r, actions) {
  const row = rowOf(r);
  const tr = el("tr", null, row.error ? "salah-input" : "");
  tr.append(el("td", row.kind), el("td", row.text + (row.error ? " (salah input)" : "")
    + (row.correctionOf ? " (koreksi)" : "")), el("td", when(row.when)));
  const td = el("td");
  for (const a of actions) td.append(a(r), " ");
  tr.append(td);
  return tr;
}

function render() {
  const open = state.open;
  $("visit-status").textContent = open
    ? `Kunjungan terbuka sejak ${when(open.period?.start)}${open.reasonCode?.[0]?.text ? ` · keluhan: ${open.reasonCode[0].text}` : ""}`
    : "Tidak ada kunjungan terbuka.";
  $("open-visit-form").hidden = !!open;
  $("btn-finish-visit").hidden = !open;
  $("session-form").hidden = false;
  $("no-visit").hidden = !!open || !!state.correcting;
  $("entry-forms").hidden = !open && !state.correcting;

  const tbody = $("visit-entries");
  tbody.replaceChildren();
  if (open) {
    for (const v of byVisit([open], state.resources, icdNames())) {
      for (const row of v.entries) {
        const r = state.resources.find((x) => `${x.resourceType}/${x.id}` === row.ref);
        tbody.append(entryRowEl(r, rowOf(r).error ? [] : [(res) => button("Ubah", () => startEdit(res))]));
      }
    }
    if (!tbody.children.length) tbody.append(emptyRow("Belum ada entri.", 4));
  }
  renderHistory();
}

function renderHistory() {
  const finished = state.encounters.filter((e) => e.status === "finished");
  const box = $("history");
  box.replaceChildren();
  for (const v of byVisit(finished, state.resources, icdNames())) {
    const sec = el("section", null, "visit");
    const e = v.encounter;
    sec.append(el("h3", `${when(e.period?.start)} – ${when(e.period?.end)}`));
    if (e.reasonCode?.[0]?.text) sec.append(el("p", `Keluhan: ${e.reasonCode[0].text}`, "muted"));
    const mine = (e.participant ?? []).some((p) => p.individual?.reference === auth.ref);
    const table = el("table");
    const tb = el("tbody");
    for (const row of v.entries) {
      const r = state.resources.find((x) => `${x.resourceType}/${x.id}` === row.ref);
      // a salah input row keeps Koreksi: mark the wrong entry, then add the right one
      const fix = (res) => button("Koreksi", () => startCorrection(res));
      tb.append(entryRowEl(r, !mine ? [] : row.error ? [fix] : [(res) => errorButton(res), fix]));
    }
    if (!v.entries.length) tb.append(emptyRow("Tidak ada entri.", 4));
    table.append(tb);
    const wrap = el("div", null, "table-wrap");
    wrap.append(table);
    sec.append(wrap);
    box.append(sec);
  }
  $("history-empty").hidden = finished.length > 0;
}

// Salah input needs a second click (Q3: visible, never silent).
function errorButton(r) {
  const key = `${r.resourceType}/${r.id}`;
  const b = button(state.errorArmed === key ? "Yakin? Klik lagi" : "Salah input", async () => {
    if (state.errorArmed !== key) { state.errorArmed = key; renderHistory(); return; }
    state.errorArmed = "";
    try {
      const cur = await fhir("GET", `/${key}`);
      await fhir("PUT", `/${key}`, markError(cur.body), { version: cur.version });
      await reload();
    } catch (err) { showError($("error"), err); }
  });
  return b;
}

// --- forms -------------------------------------------------------------------
function ctx() {
  const encounterRef = state.correcting ? state.correcting.encounter.reference : `Encounter/${state.open?.id}`;
  return { patientRef, encounterRef, practitionerRef: auth.ref, now: nowIso() };
}

function formValues(formId) {
  return Object.fromEntries(new FormData($(formId)).entries());
}

function fillForm(formId, values) {
  const form = $(formId);
  form.reset();
  for (const [k, v] of Object.entries(values)) if (form.elements[k]) form.elements[k].value = v;
}

function clearModes() {
  state.editing = null;
  state.correcting = null;
  state.chosen = null;
  $("icd-chosen").textContent = "—";
  $("edit-banner").hidden = true;
  $("correction-banner").hidden = true;
}

async function startEdit(r) {
  try {
    const cur = await fhir("GET", `/${r.resourceType}/${r.id}`);
    clearModes();
    state.editing = { resource: cur.body, version: cur.version };
    loadIntoForm(cur.body);
    $("edit-text").textContent = `Mengubah: ${rowOf(cur.body).kind} — ${rowOf(cur.body).text}`;
    $("edit-banner").hidden = false;
    $(FORM_OF_TYPE[r.resourceType]).scrollIntoView({ behavior: "smooth" });
  } catch (err) { showError($("error"), err); }
}

function startCorrection(r) {
  clearModes();
  state.correcting = r;
  loadIntoForm(r);
  $("correction-text").textContent = `Koreksi untuk: ${rowOf(r).kind} — ${rowOf(r).text}. Isi formulir lalu simpan.`;
  $("correction-banner").hidden = false;
  location.hash = "#kunjungan";
  render();
  $(FORM_OF_TYPE[r.resourceType]).scrollIntoView({ behavior: "smooth" });
}

function loadIntoForm(r) {
  const values = formOf(r);
  if (r.resourceType === "Condition") {
    state.chosen = { code: values.code, display: values.display };
    $("icd-chosen").textContent = `${values.code} ${state.icd.find((c) => c.code === values.code)?.label ?? values.display}`;
    $("verification").value = values.verification;
  } else {
    fillForm(FORM_OF_TYPE[r.resourceType], values);
  }
}

async function save(kind, build, msgId) {
  const msg = $(msgId);
  msg.textContent = "";
  try {
    const built = build(ctx());
    const list = Array.isArray(built) ? built : [built];
    if (!list.length) throw new Error("Isi paling tidak satu nilai.");
    if (state.editing) {
      if (list.length !== 1) throw new Error("Ubah satu nilai pada satu waktu.");
      const old = state.editing.resource;
      await fhir("PUT", `/${old.resourceType}/${old.id}`, edited(old, list[0]), { version: state.editing.version });
    } else {
      for (const r of list) {
        const body = state.correcting ? asCorrection(r, `${state.correcting.resourceType}/${state.correcting.id}`) : r;
        await fhir("POST", `/${body.resourceType}`, body);
      }
    }
    clearModes();
    $(FORM_OF_TYPE[list[0].resourceType]).reset();
    await reload();
  } catch (err) { showError(msg, err); }
}

function wireForms() {
  $("icd-search").addEventListener("input", renderIcd);
  $("form-diagnosis").addEventListener("submit", (ev) => {
    ev.preventDefault();
    if (!state.chosen) { $("msg-diagnosis").textContent = "Pilih kode ICD-10 dari daftar."; return; }
    save("diagnosis", (c) => condition({ ...state.chosen, verification: $("verification").value }, c), "msg-diagnosis");
  });
  $("form-vital").addEventListener("submit", (ev) => {
    ev.preventDefault();
    save("vital", (c) => vitals(formValues("form-vital"), c), "msg-vital");
  });
  $("form-saran").addEventListener("submit", (ev) => {
    ev.preventDefault();
    save("saran", (c) => advice(formValues("form-saran"), c), "msg-saran");
  });
  $("form-catatan").addEventListener("submit", (ev) => {
    ev.preventDefault();
    save("catatan", (c) => note(formValues("form-catatan"), c), "msg-catatan");
  });
  $("btn-cancel-edit").addEventListener("click", () => { clearModes(); render(); });
  $("btn-cancel-correction").addEventListener("click", () => { clearModes(); render(); });
}

function renderIcd() {
  const ul = $("icd-results");
  ul.replaceChildren();
  for (const c of search(state.icd, $("icd-search").value, 8)) {
    const li = el("li");
    li.append(button(`${c.code} — ${c.label}`, () => {
      state.chosen = { code: c.code, display: c.display };
      $("icd-chosen").textContent = `${c.code} ${c.label}`;
    }, "link"));
    ul.append(li);
  }
}

// --- visit and session -----------------------------------------------------------
async function openVisit(ev) {
  ev.preventDefault();
  $("visit-msg").textContent = "";
  try {
    const [org] = await all("/Organization?_count=1");
    const [loc] = await all("/Location?_count=1");
    const t = nowIso();
    const made = await fhir("POST", "/Encounter", newVisit({ patientId, practitionerRef: auth.ref, orgId: org.id,
      locationId: loc.id, complaint: $("complaint").value, now: t, idValue: `visit-${crypto.randomUUID().slice(0, 8)}` }));
    await fhir("PUT", `/Encounter/${made.body.id}`, toInProgress(made.body, nowIso()), { version: made.version });
    $("complaint").value = "";
    await reload();
  } catch (err) { showError($("visit-msg"), err); }
}

async function finishVisit() {
  const open = state.open;
  if (!open) return;
  if (Date.now() - state.finishArmed > 5000) {
    state.finishArmed = Date.now();
    const hasDiagnosis = state.resources.some((r) => r.resourceType === "Condition"
      && r.encounter?.reference === `Encounter/${open.id}` && !rowOf(r).error);
    $("visit-msg").textContent = (hasDiagnosis ? "" : "Kunjungan ini belum punya diagnosis. ")
      + "Klik Selesaikan kunjungan sekali lagi dalam 5 detik. Setelah selesai, entri tidak bisa diubah.";
    return;
  }
  state.finishArmed = 0;
  try {
    const cur = await fhir("GET", `/Encounter/${open.id}`);
    await fhir("PUT", `/Encounter/${open.id}`, toFinished(cur.body, nowIso()), { version: cur.version });
    $("visit-msg").textContent = "Kunjungan selesai.";
    await reload();
  } catch (err) { showError($("visit-msg"), err); }
}

async function openSession(ev) {
  ev.preventDefault();
  const msg = $("session-msg");
  msg.textContent = "";
  try {
    const res = await fetch("/api/sessions", { method: "POST",
      headers: { Authorization: `Bearer ${auth.token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ board: $("board-select").value, patient: patientRef, label: $("session-label").value }) });
    if (!res.ok) {
      const oo = await res.json().catch(() => ({}));
      throw Object.assign(new Error(oo.issue?.[0]?.details?.text ?? `HTTP ${res.status}`), { status: res.status });
    }
    const s = await res.json();
    msg.replaceChildren(`Sesi ${s.label} dibuka di papan ${s.board}, ikut kunjungan ini. `,
      Object.assign(el("a", "Buka halaman Capture"), { href: "/capture/" }));
    await reload();
  } catch (err) { showError(msg, err); }
}

// --- tabs ----------------------------------------------------------------------
function showTab() {
  const want = TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "kunjungan";
  for (const t of TABS) $(`tab-${t}`).hidden = t !== want;
  for (const a of document.querySelectorAll(".tabs a")) {
    if (a.getAttribute("href") === `#${want}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
}

if (auth) {
  renderNav(document.getElementById("topnav"), {
    path: "/capture/dokter/", auth,
    onLogout: () => { clearAuth(localStorage); location.replace(LOGIN); },
  });
  window.addEventListener("hashchange", showTab);
  showTab();
  wireForms();
  $("open-visit-form").addEventListener("submit", openVisit);
  $("btn-finish-visit").addEventListener("click", finishVisit);
  $("session-form").addEventListener("submit", openSession);
  if (!patientId) {
    $("error").textContent = "Pasien tidak disebut di alamat (…/pasien.html?id=…).";
  } else {
    loadHeader().catch((err) => showError($("error"), err));
    fhir("GET", "/ValueSet/prata-icd10").then((r) => { state.icd = concepts(r.body); renderIcd(); render(); renderHistory(); })
      .catch((err) => showError($("msg-diagnosis"), err));
    reload();
  }
}

window.prataLoaded = true;
