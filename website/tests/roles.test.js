// Which home each role lands on and which pages it may stay on (spec D3, D4).
import test from "node:test";
import assert from "node:assert/strict";
import { homeFor, allowed, guard, enforceRole, LOGIN } from "../src/roles.js";

const NOW = 1_800_000_000_000;
const auth = (role, expiresAt = NOW + 60_000) => ({ token: "t", username: "u", role, expiresAt });

test("homeFor gives each role its own home", () => {
  assert.equal(homeFor("admin"), "/capture/admin/");
  assert.equal(homeFor("doctor"), "/capture/dokter/");
  assert.equal(homeFor("patient"), "/capture/pasien/");
  assert.equal(homeFor("device"), LOGIN);
  assert.equal(LOGIN, "/capture/login.html");
});

// [path, admin, doctor, patient]
const TABLE = [
  ["/capture/admin/", true, false, false],
  ["/capture/admin/index.html", true, false, false],
  ["/capture/dokter/", true, true, false],
  ["/capture/dokter/index", true, true, false],
  ["/capture/pasien/", true, false, true],
  ["/capture/sessions.html", true, true, false],
  ["/capture/sessions", true, true, false],
  ["/capture/", true, true, false],
  ["/capture/index.html", true, true, false],
  ["/capture/review.html", true, true, false],
  ["/capture/review", true, true, false],
];

test("allowed follows the role table", () => {
  for (const [path, a, d, p] of TABLE) {
    assert.equal(allowed("admin", path), a, `admin ${path}`);
    assert.equal(allowed("doctor", path), d, `doctor ${path}`);
    assert.equal(allowed("patient", path), p, `patient ${path}`);
    assert.equal(allowed("device", path), false, `device ${path}`);
    assert.equal(allowed(undefined, path), false, `no role ${path}`);
  }
});

test("a doctor may not open look-alike paths", () => {
  assert.equal(allowed("doctor", "/capture/dokter-x/"), false);
  assert.equal(allowed("doctor", "/capture/admin/../dokter/"), false);
  assert.equal(allowed("patient", "/capture/pasien/../sessions.html"), false);
});

test("test_patient_sent_home_from_sessions (old bookmark)", () => {
  assert.deepEqual(guard({ auth: auth("patient"), path: "/capture/sessions.html", now: NOW }),
    { redirect: "/capture/pasien/" });
});

test("guard: no login, expired login, wrong role, right role", () => {
  assert.deepEqual(guard({ auth: null, path: "/capture/dokter/", now: NOW }), { redirect: LOGIN });
  assert.deepEqual(guard({ auth: auth("doctor", NOW - 1), path: "/capture/dokter/", now: NOW }),
    { redirect: LOGIN });
  assert.deepEqual(guard({ auth: { role: "doctor" }, path: "/capture/dokter/", now: NOW }),
    { redirect: LOGIN });
  assert.deepEqual(guard({ auth: auth("doctor"), path: "/capture/admin/", now: NOW }),
    { redirect: "/capture/dokter/" });
  assert.deepEqual(guard({ auth: auth("admin"), path: "/capture/pasien/", now: NOW }), null);
  assert.equal(guard({ auth: auth("doctor"), path: "/capture/", now: NOW }), null);
});

test("enforceRole sends the browser away, or returns the login", () => {
  const storage = (auth) => ({ getItem: () => JSON.stringify(auth), setItem() {}, removeItem() {} });
  const loc = (pathname) => ({ pathname, replaced: null, replace(u) { this.replaced = u; } });
  const far = { ...auth("patient"), expiresAt: Date.now() + 60_000 };
  let l = loc("/capture/sessions.html");
  assert.equal(enforceRole(l, storage(far)), null);
  assert.equal(l.replaced, "/capture/pasien/");
  l = loc("/capture/pasien/");
  assert.deepEqual(enforceRole(l, storage(far)), far);
  assert.equal(l.replaced, null);
  l = loc("/capture/");
  assert.equal(enforceRole(l, storage(null)), null);
  assert.equal(l.replaced, LOGIN);
});

test("a doctor may open the patient page, also by its short form (workspace Goal 2)", () => {
  for (const p of ["/capture/dokter/pasien.html", "/capture/dokter/pasien"]) {
    assert.equal(allowed("doctor", p), true, p);
    assert.equal(allowed("patient", p), false, p);
  }
});
