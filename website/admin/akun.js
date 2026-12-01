// Akun: every account; create doctor and patient logins; reset a password;
// disable and enable (admin dashboard goal 4, A6). Admin accounts: laptop only.
import { $, start, api, json, say, fillSelect } from "../src/admin/page.js";
import { row } from "../src/admin/accounts.js";
import { render } from "../src/admin/table.js";

const auth = start();
let records = { doctor: [], patient: [] };
let resetting = null;

async function load() {
  $("error").textContent = "";
  try {
    const [list, db, pb] = await Promise.all([
      json(auth, "/fhir-r4/v1/admin/accounts"),
      json(auth, "/fhir-r4/v1/Practitioner?_count=100"),
      json(auth, "/fhir-r4/v1/Patient?_count=100&active=true"),
    ]);
    const nameOf = (r) => (r.name ?? [])[0]?.text ?? r.id;
    records = {
      doctor: (db.entry ?? []).map((e) => e.resource).filter((r) => r.active !== false)
        .map((r) => ({ value: `Practitioner/${r.id}`, label: nameOf(r) })),
      patient: (pb.entry ?? []).map((e) => ({ value: `Patient/${e.resource.id}`, label: nameOf(e.resource) })),
    };
    fillRefs();
    render($("rows"), list.map(row),
      [{ key: "username" }, { key: "role" }, { key: "ref", cls: "mono" }, { key: "status" }],
      { actions: (r) => (r.admin ? [] : [
        { label: "Atur ulang kata sandi", onClick: () => openReset(r.username) },
        r.active
          ? { label: "Nonaktifkan", cls: "danger", onClick: () => setActive(r.username, false) }
          : { label: "Aktifkan", onClick: () => setActive(r.username, true) },
      ]) });
  } catch (err) {
    $("error").textContent = `Daftar akun gagal dimuat: ${err.message}`;
  }
}

function fillRefs() {
  const role = $("a-role").value;
  fillSelect($("a-ref"), records[role], role === "doctor" ? "— pilih dokter —" : "— pilih pasien —");
}

function openReset(username) {
  resetting = username;
  $("reset-user").textContent = username;
  $("reset-password").value = "";
  $("reset-panel").hidden = false;
  $("reset-msg").textContent = "";
  $("reset-password").focus();
}

async function setActive(username, active) {
  try {
    await api(auth, `/fhir-r4/v1/admin/accounts/${encodeURIComponent(username)}/${active ? "enable" : "disable"}`,
      { method: "POST" });
    say("form-msg", `Akun ${username} ${active ? "diaktifkan" : "dinonaktifkan"}.`, true);
    await load();
  } catch (err) {
    say("form-msg", err.message);
  }
}

$("a-role").addEventListener("change", fillRefs);
$("reset-cancel").addEventListener("click", () => { $("reset-panel").hidden = true; resetting = null; });
$("reset-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const password = $("reset-password").value;
  try {
    await api(auth, `/fhir-r4/v1/admin/accounts/${encodeURIComponent(resetting)}/password`,
      { method: "POST", body: { password } });
    // A6: shown once, so the admin can pass it on; not kept anywhere.
    say("reset-msg", `Kata sandi baru untuk ${resetting}: ${password} (sampaikan ke pengguna; tidak ditampilkan lagi).`, true);
    $("reset-panel").hidden = true;
    $("reset-password").value = "";
    resetting = null;
  } catch (err) {
    say("reset-msg", err.message);
  }
});
$("account-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = { username: $("a-username").value.trim(), password: $("a-password").value,
    role: $("a-role").value, ref: $("a-ref").value };
  try {
    await api(auth, "/fhir-r4/v1/admin/accounts", { method: "POST", body });
    say("form-msg", `Akun ${body.username} dibuat.`, true);
    $("account-form").reset();
    await load();
  } catch (err) {
    say("form-msg", err.message);
  }
});

if (auth) load();

window.prataLoaded = true;
