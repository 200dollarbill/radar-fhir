// Doctor home: the patients assigned to this doctor (spec D5, Acceptance 2).
import { renderNav } from "../src/nav.js";
import { enforceRole, LOGIN } from "../src/roles.js";
import { authHeaders, clearAuth } from "../src/auth.js";
import { apiError } from "../src/outcome.js";
import { rows, render } from "../src/patient-list.js";

const $ = (id) => document.getElementById(id);

async function getJson(auth, url) {
  const res = await fetch(url, { headers: authHeaders(auth) });
  if (res.status === 401) { clearAuth(localStorage); location.replace(LOGIN); throw new Error("sudah keluar"); }
  if (!res.ok) throw new Error(await apiError(res));
  return res.json();
}

// Patients with an open visit of this doctor (arrived or in-progress).
async function openPatients(auth) {
  const ids = new Set();
  for (const status of ["arrived", "in-progress"]) {
    const q = new URLSearchParams({ participant: auth.ref ?? "", status, _count: "100" });
    const bundle = await getJson(auth, `/fhir-r4/v1/Encounter?${q}`);
    for (const { resource } of bundle.entry ?? []) ids.add((resource.subject?.reference ?? "").split("/")[1]);
  }
  return ids;
}

// One search box: 16 digits is a NIK, anything else a name (3 letters or more).
function searchParam() {
  const q = $("search").value.trim();
  if (!q) return {};
  if (/^\d{16}$/.test(q)) return { identifier: q };
  if (q.length < 3) return null;
  return { name: q };
}

async function loadPatients(auth) {
  try {
    $("error").textContent = "";
    const extra = searchParam();
    if (extra === null) { $("status").textContent = "Ketik minimal 3 huruf nama, atau 16 digit NIK."; return; }
    // A disabled patient leaves the list by default (server: active=true for
    // doctors) but stays reachable: the toggle adds them back, marked.
    const wanted = $("show-inactive").checked ? ["true", "false"] : ["true"];
    const open = await openPatients(auth);
    const list = [];
    for (const active of wanted) {
      const q = new URLSearchParams({ "general-practitioner": auth.ref ?? "", active, _count: "100", ...extra });
      list.push(...rows(await getJson(auth, `/fhir-r4/v1/Patient?${q}`), open));
    }
    render($("patient-rows"), list);
    $("status").textContent = list.length ? `${list.length} pasien.`
      : extra.name || extra.identifier ? "Tidak ada pasien yang cocok." : "Belum ada pasien yang ditugaskan kepada Anda.";
  } catch (err) {
    $("status").textContent = "";
    if (err.message !== "sudah keluar") $("error").textContent = `Daftar pasien gagal dimuat: ${err.message}`;
  }
}

const auth = enforceRole(location, localStorage);
if (auth) {
  renderNav(document.getElementById("topnav"), {
    path: location.pathname, auth,
    onLogout: () => { clearAuth(localStorage); location.replace(LOGIN); },
  });
  $("show-inactive").addEventListener("change", () => loadPatients(auth));
  $("search-form").addEventListener("submit", (ev) => { ev.preventDefault(); loadPatients(auth); });
  loadPatients(auth);
}

window.prataLoaded = true;
