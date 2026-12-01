// Dokter: list, create, edit, disable/enable, a login for the doctor, and
// how many patients each has (admin dashboard goal 3, A2 to A5).
import { $, start, api, json, say, pager } from "../src/admin/page.js";
import { doctorRow, doctorForm, formErrors } from "../src/admin/people.js";
import { render, page } from "../src/admin/table.js";

const auth = start();
let doctors = [];
let counts = new Map();
let editing = null;
let current = 1;

function showPage(n) {
  current = n;
  const rows = doctors
    .filter((d) => $("show-inactive").checked || d.active !== false)
    .map((d) => doctorRow(d, counts.get(`Practitioner/${d.id}`) ?? 0));
  const shown = page(rows, n);
  render($("rows"), shown.rows,
    [{ key: "name" }, { key: "specialty" }, { key: "nik", cls: "mono" }, { key: "gender" }, { key: "patients" }, { key: "status" }],
    { actions: (r) => [
      { label: "Ubah", onClick: () => edit(r.id) },
      r.active
        ? { label: "Nonaktifkan", cls: "danger", onClick: () => setActive(r.id, false) }
        : { label: "Aktifkan", onClick: () => setActive(r.id, true) },
    ] });
  $("list-note").textContent = `${rows.length} dokter.`;
  pager("pager", shown, showPage);
}

async function load() {
  $("error").textContent = "";
  try {
    const [db, pb] = await Promise.all([
      json(auth, "/fhir-r4/v1/Practitioner?_count=100"),
      json(auth, "/fhir-r4/v1/Patient?_count=100&active=true"),
    ]);
    doctors = (db.entry ?? []).map((e) => e.resource);
    counts = new Map();
    for (const { resource: p } of pb.entry ?? []) {
      for (const g of p.generalPractitioner ?? []) counts.set(g.reference, (counts.get(g.reference) ?? 0) + 1);
    }
    showPage(current);
  } catch (err) {
    $("error").textContent = `Daftar dokter gagal dimuat: ${err.message}`;
  }
}

function readForm() {
  return { name: $("f-name").value.trim(), nik: $("f-nik").value, gender: $("f-gender").value,
    specialty: $("f-specialty").value.trim() || undefined };
}

function resetForm() {
  editing = null;
  $("person-form").reset();
  $("h-form").textContent = "Dokter baru";
  $("f-cancel").hidden = true;
  $("login-fields").hidden = false;
}

async function edit(id) {
  try {
    const res = await api(auth, `/fhir-r4/v1/Practitioner/${encodeURIComponent(id)}`);
    const doc = await res.json();
    doc.meta = { versionId: (res.headers.get("ETag") ?? "").replace(/\D/g, "") };
    const f = doctorForm(doc);
    editing = { id, version: f.version, nik: f.nik };
    $("f-name").value = f.name;
    $("f-nik").value = f.nik;
    $("f-gender").value = f.gender;
    $("f-specialty").value = f.specialty;
    $("h-form").textContent = `Ubah dokter: ${f.name}`;
    $("f-cancel").hidden = false;
    $("login-fields").hidden = true;
    $("form-msg").textContent = "";
    $("person-form").scrollIntoView();
  } catch (err) {
    say("form-msg", `Dokter gagal dibuka: ${err.message}`);
  }
}

async function setActive(id, active) {
  try {
    await api(auth, `/fhir-r4/v1/admin/doctors/${encodeURIComponent(id)}/active`, { method: "POST", body: { active } });
    say("form-msg", active ? "Dokter diaktifkan. Akun loginnya tetap nonaktif sampai diaktifkan di halaman Akun."
      : "Dokter dinonaktifkan, beserta akun loginnya.", true);
    await load();
  } catch (err) {
    say("form-msg", err.message);
  }
}

async function submit(e) {
  e.preventDefault();
  const form = readForm();
  const errors = formErrors(form, "doctor", editing ? { previousNik: editing.nik } : {});
  if (Object.keys(errors).length) {
    say("form-msg", Object.values(errors).join(" "));
    return;
  }
  try {
    if (editing) {
      await api(auth, `/fhir-r4/v1/admin/doctors/${encodeURIComponent(editing.id)}`,
        { method: "PUT", body: { ...form, version: editing.version } });
      say("form-msg", "Perubahan disimpan.", true);
    } else {
      const doc = await json(auth, "/fhir-r4/v1/admin/doctors", { method: "POST", body: form });
      let msg = `Dokter ${doc.name[0].text} dibuat.`;
      const username = $("f-username").value.trim();
      if (username) {
        try {
          await api(auth, "/fhir-r4/v1/admin/accounts", { method: "POST", body: {
            username, password: $("f-password").value, role: "doctor", ref: `Practitioner/${doc.id}` } });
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
  $("show-inactive").addEventListener("change", () => showPage(1));
  $("person-form").addEventListener("submit", submit);
  $("f-cancel").addEventListener("click", resetForm);
  load();
}

window.prataLoaded = true;
