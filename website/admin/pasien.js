// Pasien: list, search, create, edit, disable/enable, assign doctors, and a
// login for the patient (admin dashboard goal 2, A1, A3, A5).
import { $, start, api, json, byRef, say, pager } from "../src/admin/page.js";
import { patientRow, patientForm, formErrors } from "../src/admin/people.js";
import { render, page } from "../src/admin/table.js";

const auth = start();
let pracs = new Map();
let patients = [];
let editing = null; // { id, version, nik }
let current = 1;

function doctorBoxes(selected = []) {
  const box = $("f-doctors");
  box.replaceChildren();
  const active = [...pracs.entries()].filter(([ref, d]) => d.active !== false || selected.includes(ref));
  if (!active.length) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "Belum ada dokter aktif. Buat dokter di halaman Dokter.";
    box.append(p);
  }
  for (const [ref, d] of active) {
    const label = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = ref;
    cb.checked = selected.includes(ref);
    label.append(cb, ` ${(d.name ?? [])[0]?.text ?? ref}${d.active === false ? " (nonaktif)" : ""}`);
    box.append(label);
  }
}

function showPage(n) {
  current = n;
  const rows = patients.map((p) => patientRow(p, pracs));
  const shown = page(rows, n);
  render($("rows"), shown.rows,
    [{ key: "name" }, { key: "nik", cls: "mono" }, { key: "gender" }, { key: "birthDate" }, { key: "doctorText" }, { key: "status" }],
    { actions: (r) => [
      { label: "Ubah", onClick: () => edit(r.id) },
      r.active
        ? { label: "Nonaktifkan", cls: "danger", onClick: () => setActive(r.id, false) }
        : { label: "Aktifkan", onClick: () => setActive(r.id, true) },
    ] });
  pager("pager", shown, showPage);
}

async function load() {
  $("error").textContent = "";
  try {
    const q = $("q").value.trim();
    const params = new URLSearchParams({ _count: "100" });
    if (q) params.set(/^\d+$/.test(q) ? "identifier" : "name", q);
    if (!$("show-inactive").checked) params.set("active", "true");
    const [pb, db] = await Promise.all([
      json(auth, `/fhir-r4/v1/Patient?${params}`),
      json(auth, "/fhir-r4/v1/Practitioner?_count=100"),
    ]);
    pracs = byRef(db);
    patients = (pb.entry ?? []).map((e) => e.resource);
    $("list-note").textContent = pb.total > patients.length
      ? `Menampilkan ${patients.length} dari ${pb.total} pasien; persempit pencarian.`
      : `${pb.total} pasien.`;
    showPage(Math.min(current, Math.max(1, Math.ceil(patients.length / 50))));
    if (!editing) doctorBoxes();
  } catch (err) {
    $("error").textContent = `Daftar pasien gagal dimuat: ${err.message}`;
  }
}

function readForm() {
  return {
    name: $("f-name").value.trim(), nik: $("f-nik").value, gender: $("f-gender").value,
    birth_date: $("f-birth").value, city: $("f-city").value.trim() || undefined,
    doctors: [...$("f-doctors").querySelectorAll("input:checked")].map((c) => c.value),
  };
}

function resetForm() {
  editing = null;
  $("person-form").reset();
  $("h-form").textContent = "Pasien baru";
  $("f-cancel").hidden = true;
  $("login-fields").hidden = false;
  doctorBoxes();
}

async function edit(id) {
  try {
    const res = await api(auth, `/fhir-r4/v1/Patient/${encodeURIComponent(id)}`);
    const doc = await res.json();
    doc.meta = { versionId: (res.headers.get("ETag") ?? "").replace(/\D/g, "") };
    const f = patientForm(doc);
    editing = { id, version: f.version, nik: f.nik };
    $("f-name").value = f.name;
    $("f-nik").value = f.nik;
    $("f-gender").value = f.gender;
    $("f-birth").value = f.birth_date;
    $("f-city").value = f.city;
    doctorBoxes(f.doctors);
    $("h-form").textContent = `Ubah pasien: ${f.name}`;
    $("f-cancel").hidden = false;
    $("login-fields").hidden = true;
    $("form-msg").textContent = "";
    $("person-form").scrollIntoView();
  } catch (err) {
    say("form-msg", `Pasien gagal dibuka: ${err.message}`);
  }
}

async function setActive(id, active) {
  try {
    await api(auth, `/fhir-r4/v1/admin/patients/${encodeURIComponent(id)}/active`, { method: "POST", body: { active } });
    say("form-msg", active ? "Pasien diaktifkan. Akun loginnya tetap nonaktif sampai diaktifkan di halaman Akun."
      : "Pasien dinonaktifkan, beserta akun loginnya. Rekamannya tetap tersimpan.", true);
    await load();
  } catch (err) {
    say("form-msg", err.message);
  }
}

async function submit(e) {
  e.preventDefault();
  const form = readForm();
  const errors = formErrors(form, "patient", editing ? { previousNik: editing.nik } : {});
  if (Object.keys(errors).length) {
    say("form-msg", Object.values(errors).join(" "));
    return;
  }
  try {
    if (editing) {
      await api(auth, `/fhir-r4/v1/admin/patients/${encodeURIComponent(editing.id)}`,
        { method: "PUT", body: { ...form, version: editing.version } });
      say("form-msg", "Perubahan disimpan.", true);
    } else {
      const doc = await json(auth, "/fhir-r4/v1/admin/patients", { method: "POST", body: form });
      let msg = `Pasien ${doc.name[0].text} dibuat.`;
      const username = $("f-username").value.trim();
      if (username) {
        try {
          await api(auth, "/fhir-r4/v1/admin/accounts", { method: "POST", body: {
            username, password: $("f-password").value, role: "patient", ref: `Patient/${doc.id}` } });
          msg += ` Akun login ${username} dibuat.`;
        } catch (err) {
          msg += ` Akun login gagal dibuat: ${err.message} Buat di halaman Akun.`;
        }
      }
      say("form-msg", msg, true);
    }
    resetForm();
    await load();
  } catch (err) {
    say("form-msg", err.message);
  }
}

if (auth) {
  $("search-form").addEventListener("submit", (e) => { e.preventDefault(); current = 1; load(); });
  $("show-inactive").addEventListener("change", () => { current = 1; load(); });
  $("person-form").addEventListener("submit", submit);
  $("f-cancel").addEventListener("click", resetForm);
  load();
}

window.prataLoaded = true;
