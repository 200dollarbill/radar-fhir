// Static checks of the three pages: navigation must work without JavaScript, and a
// page whose script fails to load must say so instead of looking alive but dead.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const PAGES = [
  { file: "index.html", script: "app.js", current: "./" },
  { file: "sessions.html", script: "sessions.js", current: "sessions.html" },
  { file: "review.html", script: "review.js", current: "review.html" },
];
const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), "utf8");

for (const p of PAGES) {
  test(`${p.file}: the top bar links are in the HTML, current page marked`, () => {
    const html = read(p.file);
    const nav = html.match(/<nav[^>]*id="topnav"[^>]*>([\s\S]*?)<\/nav>/);
    assert.ok(nav, "nav#topnav present");
    for (const href of ["sessions.html", "./", "review.html"]) {
      assert.ok(nav[1].includes(`href="${href}"`), `link to ${href}`);
    }
    assert.match(nav[1], new RegExp(`href="${p.current.replace(".", "\\.")}" aria-current="page"`));
  });

  test(`${p.file}: a failed script load is repaired, else reported`, () => {
    const html = read(p.file);
    assert.match(html, /id="load-error"[^>]*hidden/);
    const guard = html.indexOf('<script src="guard.js"></script>');
    const moduleTag = html.indexOf(`<script type="module" src="${p.script}">`);
    assert.ok(guard > 0 && moduleTag > guard, "guard.js before the module script");
    assert.doesNotMatch(html, /addEventListener\("error"/, "no inline copy of the guard");
    assert.match(read(p.script), /window\.prataLoaded = true;\s*$/);
  });
}

test("guard.js re-fetches the page's files past the cache, reloads, and gives up after two tries", () => {
  const g = read("guard.js");
  assert.match(g, /getEntriesByType\("resource"\)/);
  assert.match(g, /cache: "reload"/);
  assert.match(g, /location\.reload\(\)/);
  assert.match(g, /MAX_TRIES = 2/);
  assert.match(g, /Ctrl\+Shift\+R/);
});

// Pages added for roles (spec D1, D2): Indonesian, the shared bar, scripts only from files.
const NEW_PAGES = [
  { file: "login.html", script: "login.js" },
  { file: "admin/index.html", script: "admin/index.js" },
  { file: "dokter/index.html", script: "dokter/index.js" },
  { file: "dokter/pasien.html", script: "dokter/pasien.js" },
  { file: "pasien/index.html", script: "pasien/index.js" },
  ...["pasien", "dokter", "akun", "papan", "sesi", "log"].map((n) =>
    ({ file: `admin/${n}.html`, script: `admin/${n}.js` })),
];

for (const p of NEW_PAGES) {
  test(`${p.file}: Indonesian page with the shared bar, guard and no inline script`, () => {
    const html = read(p.file);
    assert.match(html, /<html lang="id">/);
    assert.match(html, /<nav[^>]*class="top"[^>]*id="topnav"/);
    assert.match(html, /<link rel="stylesheet" href="\/capture\/site\.css">/);
    assert.match(html, /id="load-error"[^>]*hidden/);
    const guard = html.indexOf('<script src="/capture/guard.js"></script>');
    const name = p.script.split("/").pop();
    const moduleTag = html.indexOf(`<script type="module" src="${name}">`);
    assert.ok(guard > 0 && moduleTag > guard, "guard.js before the module script");
    const scripts = html.match(/<script\b[^>]*>/g);
    assert.equal(scripts.length, 2, "only the two script files");
    assert.ok(scripts.every((t) => /\ssrc="/.test(t)), "no inline script");
    assert.doesNotMatch(html, /\son[a-z]+=/i, "no inline handlers");
    const js = read(p.script);
    assert.match(js, /window\.prataLoaded = true;\s*$/);
    if (p.file.startsWith("admin/")) assert.match(js, /= start\(\);/, "admin page guard (page.js) called");
    else if (p.file !== "login.html") assert.match(js, /enforceRole\(/, "role guard called");
  });
}

test("existing pages call the role guard before their own code", () => {
  for (const f of ["app.js", "sessions.js", "review.js"]) {
    assert.match(read(f), /enforceRole\(/, f);
  }
});

test("the admin page helper runs the role guard", () => {
  assert.match(read("src/admin/page.js"), /enforceRole\(location, localStorage\)/);
});

test("dokter/pasien.html: five tabs, the forms, the visit buttons", () => {
  const html = read("dokter/pasien.html");
  for (const tab of ["kunjungan", "riwayat", "sesi", "ekg", "terpadu"]) {
    assert.match(html, new RegExp(`href="#${tab}"`), `tab ${tab}`);
    assert.match(html, new RegExp(`id="tab-${tab}"`), `panel ${tab}`);
  }
  for (const id of ["form-diagnosis", "form-vital", "form-saran", "form-catatan",
    "btn-open-visit", "btn-finish-visit", "btn-open-session", "icd-search", "icd-results"]) {
    assert.match(html, new RegExp(`id="${id}"`), id);
  }
});

test("dokter/pasien.html: no Resep (removed 2026-12-02)", () => {
  const html = read("dokter/pasien.html");
  assert.doesNotMatch(html, /form-resep/);
  assert.doesNotMatch(html, />Resep</);
  assert.doesNotMatch(read("dokter/pasien.js"), /MedicationRequest|prescription/);
});

test("doctors open sessions from the patient page, not from Sessions (D23)", () => {
  assert.match(read("sessions.html"), /id="new-panel"/);
  assert.match(read("sessions.js"), /\$\("new-panel"\)\.hidden = a\.role !== "admin";/);
  assert.match(read("sessions.html"), /halaman pasien/);
});
