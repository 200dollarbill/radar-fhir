// Who may stay on which page, and where each role lands (spec D3, D4).
// Convenience only: the server decides every access.
import { loadAuth } from "./auth.js";

export const LOGIN = "/capture/login.html";

const HOME = { admin: "/capture/admin/", doctor: "/capture/dokter/", patient: "/capture/pasien/" };

// Pages each role may open, as normalized paths (see norm). Admin: all.
const PAGES = {
  doctor: ["/capture/dokter/", "/capture/dokter/pasien", "/capture/sessions", "/capture/", "/capture/review"],
  patient: ["/capture/pasien/"],
};

// Cloudflare serves x.html at /x and a folder's index.html at /folder/, so
// "/capture/review.html", "/capture/review" and "/capture/admin/index.html"
// compare equal to their short forms.
export function norm(path) {
  return String(path).replace(/index(\.html)?$/, "").replace(/\.html$/, "");
}

export function homeFor(role) {
  return HOME[role] ?? LOGIN;
}

export function allowed(role, path) {
  if (!(role in HOME)) return false;
  const p = norm(path);
  if (p.includes("..")) return false;
  if (role === "admin") return true;
  return PAGES[role].includes(p);
}

// null when the page may show; else where to send the browser.
export function guard({ auth, path, now = Date.now() }) {
  if (!auth || typeof auth.token !== "string" || !(auth.expiresAt > now)) return { redirect: LOGIN };
  if (!allowed(auth.role, path)) return { redirect: homeFor(auth.role) };
  return null;
}

// Called first by every page except login: leaves the page if this login may
// not stay, else returns the login.
export function enforceRole(loc, storage) {
  const auth = loadAuth(storage);
  const decision = guard({ auth, path: loc.pathname });
  if (decision) {
    loc.replace(decision.redirect);
    return null;
  }
  return auth;
}
