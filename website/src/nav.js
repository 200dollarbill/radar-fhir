// The top bar shared by every page.

import { LOGIN, norm } from "./roles.js";

// Items per role (roles spec D3, admin dashboard goals 1 to 7).
const ITEMS = {
  admin: [
    { href: "/capture/admin/", label: "Ringkasan" },
    { href: "/capture/admin/pasien.html", label: "Pasien" },
    { href: "/capture/admin/dokter.html", label: "Dokter" },
    { href: "/capture/admin/akun.html", label: "Akun" },
    { href: "/capture/admin/papan.html", label: "Papan" },
    { href: "/capture/admin/sesi.html", label: "Sesi" },
    { href: "/capture/admin/log.html", label: "Log" },
    { href: "/capture/", label: "Capture" },
    { href: "/capture/review.html", label: "Review" },
  ],
  doctor: [
    { href: "/capture/dokter/", label: "Pasien saya" },
    { href: "/capture/sessions.html", label: "Sesi" },
    { href: "/capture/", label: "Capture" },
    { href: "/capture/review.html", label: "Review" },
  ],
  patient: [{ href: "/capture/pasien/", label: "Rekam saya" }],
};

export function navItems(path, role) {
  const here = norm(path);
  return (ITEMS[role] ?? []).map(({ href, label }) => ({ href, label, current: norm(href) === here }));
}

export function userLabel(auth) {
  return auth ? `${auth.username} (${auth.role})` : null;
}

// el: the <nav> element. onLogout runs after the stored login is cleared.
export function renderNav(el, { path, auth, onLogout }) {
  const doc = el.ownerDocument;
  el.replaceChildren();
  const brand = doc.createElement("span");
  brand.className = "brand";
  brand.textContent = "PRATA";
  const list = doc.createElement("ul");
  for (const item of navItems(path, auth?.role)) {
    const li = doc.createElement("li");
    const a = doc.createElement("a");
    a.href = item.href;
    a.textContent = item.label;
    if (item.current) a.setAttribute("aria-current", "page");
    li.append(a);
    list.append(li);
  }
  const user = doc.createElement("span");
  user.className = "user";
  const label = userLabel(auth);
  if (label) {
    const who = doc.createElement("span");
    who.textContent = label;
    const out = doc.createElement("button");
    out.type = "button";
    out.className = "link";
    out.textContent = "Keluar";
    out.addEventListener("click", () => onLogout?.());
    user.append(who, " · ", out);
  } else {
    const a = doc.createElement("a");
    a.href = LOGIN;
    a.textContent = "Masuk";
    user.append(a);
  }
  el.append(brand, list, user);
}
