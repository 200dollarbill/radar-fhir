import test from "node:test";
import assert from "node:assert/strict";
import { navItems, userLabel } from "../src/nav.js";

const labels = (p, role) => navItems(p, role).map((i) => i.label + (i.current ? "*" : ""));

test("admin bar: Ringkasan, Sesi, Capture, Review with absolute links", () => {
  assert.deepEqual(labels("/capture/admin/", "admin"), ["Ringkasan*", "Sesi", "Capture", "Review"]);
  assert.deepEqual(navItems("/capture/admin/", "admin").map((i) => i.href),
    ["/capture/admin/", "/capture/sessions.html", "/capture/", "/capture/review.html"]);
});

test("doctor bar: Pasien saya, Sesi, Capture, Review", () => {
  assert.deepEqual(labels("/capture/dokter/", "doctor"), ["Pasien saya*", "Sesi", "Capture", "Review"]);
  assert.equal(navItems("/capture/", "doctor")[0].href, "/capture/dokter/");
});

test("patient bar: Rekam saya only; no login: nothing", () => {
  assert.deepEqual(labels("/capture/pasien/", "patient"), ["Rekam saya*"]);
  assert.deepEqual(navItems("/capture/", undefined), []);
});

test("the current page is marked at the hosted addresses without .html", () => {
  const current = (p) => navItems(p, "admin").filter((i) => i.current).map((i) => i.label);
  assert.deepEqual(current("/capture/sessions"), ["Sesi"]);
  assert.deepEqual(current("/capture/sessions.html"), ["Sesi"]);
  assert.deepEqual(current("/capture/review"), ["Review"]);
  assert.deepEqual(current("/capture/"), ["Capture"]);
  assert.deepEqual(current("/capture/index"), ["Capture"]);
  assert.deepEqual(current("/capture/index.html"), ["Capture"]);
  assert.deepEqual(current("/capture/admin/index.html"), ["Ringkasan"]);
  assert.deepEqual(current("/capture/login.html"), []);
});

test("userLabel names the login, or null", () => {
  assert.equal(userLabel({ username: "admin", role: "admin" }), "admin (admin)");
  assert.equal(userLabel(null), null);
});
