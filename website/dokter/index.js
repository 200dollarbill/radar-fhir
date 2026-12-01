// Doctor home: the patients assigned to this doctor (spec D5, Acceptance 2).
import { renderNav } from "../src/nav.js";
import { enforceRole, LOGIN } from "../src/roles.js";
import { authHeaders, clearAuth } from "../src/auth.js";
import { apiError } from "../src/outcome.js";
import { rows, render } from "../src/patient-list.js";

const $ = (id) => document.getElementById(id);

async function loadPatients(auth) {
  try {
    const q = new URLSearchParams({ "general-practitioner": auth.ref ?? "", _count: "100" });
    const res = await fetch(`/fhir-r4/v1/Patient?${q}`, { headers: authHeaders(auth) });
    if (res.status === 401) { clearAuth(localStorage); location.replace(LOGIN); return; }
    if (!res.ok) throw new Error(await apiError(res));
    const list = rows(await res.json());
    render($("patient-rows"), list);
    $("status").textContent = list.length ? `${list.length} pasien.` : "Belum ada pasien yang ditugaskan kepada Anda.";
  } catch (err) {
    $("status").textContent = "";
    $("error").textContent = `Daftar pasien gagal dimuat: ${err.message}`;
  }
}

const auth = enforceRole(location, localStorage);
if (auth) {
  renderNav(document.getElementById("topnav"), {
    path: location.pathname, auth,
    onLogout: () => { clearAuth(localStorage); location.replace(LOGIN); },
  });
  loadPatients(auth);
}

window.prataLoaded = true;
