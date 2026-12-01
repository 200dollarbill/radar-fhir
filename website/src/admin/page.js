// Wiring shared by the admin pages: guard, top bar, API calls, small DOM helpers.
import { authHeaders, clearAuth } from "../auth.js";
import { renderNav } from "../nav.js";
import { enforceRole, LOGIN } from "../roles.js";
import { apiError } from "../outcome.js";

export const $ = (id) => document.getElementById(id);

// Returns the admin's login, or null when the page is being left.
export function start() {
  const auth = enforceRole(location, localStorage);
  if (!auth) return null;
  renderNav($("topnav"), {
    path: location.pathname, auth,
    onLogout: () => { clearAuth(localStorage); location.replace(LOGIN); },
  });
  return auth;
}

// fetch with the login; a refused answer throws its OperationOutcome text.
export async function api(auth, path, { method = "GET", body } = {}) {
  const res = await fetch(path, {
    method,
    headers: { ...authHeaders(auth), ...(body !== undefined ? { "Content-Type": "application/json" } : {}) },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401) {
    clearAuth(localStorage);
    location.replace(LOGIN);
    throw new Error("Sesi masuk berakhir; silakan masuk lagi.");
  }
  if (!res.ok) throw new Error(await apiError(res));
  return res;
}

export const json = async (auth, path, init) => (await api(auth, path, init)).json();

// Map "Type/id" -> resource for a search Bundle.
export function byRef(bundle) {
  return new Map((bundle?.entry ?? []).map(({ resource: r }) => [`${r.resourceType}/${r.id}`, r]));
}

export function fillSelect(select, options, empty) {
  select.replaceChildren();
  if (empty !== undefined) {
    const o = document.createElement("option");
    o.value = "";
    o.textContent = empty;
    select.append(o);
  }
  for (const { value, label } of options) {
    const o = document.createElement("option");
    o.value = value;
    o.textContent = label;
    select.append(o);
  }
}

export function say(id, text, ok = false) {
  const el = $(id);
  el.textContent = text;
  el.className = ok ? "notice ok" : "error";
}

// Two clicks instead of a blocking confirm() dialog.
export function armed(button, label, confirmLabel) {
  if (button.dataset.armed === "1") return true;
  button.dataset.armed = "1";
  button.textContent = confirmLabel;
  setTimeout(() => { button.dataset.armed = ""; button.textContent = label; }, 4000);
  return false;
}

// Previous / next buttons under a table; onPage(n) loads page n.
export function pager(id, { page, pages }, onPage) {
  const el = $(id);
  el.replaceChildren();
  if (pages <= 1) return;
  const mk = (label, n, disabled) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    b.disabled = disabled;
    b.addEventListener("click", () => onPage(n));
    return b;
  };
  const info = document.createElement("span");
  info.className = "muted";
  info.textContent = ` Halaman ${page} dari ${pages} `;
  el.append(mk("‹ Sebelumnya", page - 1, page <= 1), info, mk("Berikutnya ›", page + 1, page >= pages));
}
