import test from "node:test";
import assert from "node:assert/strict";
import { navItems, userLabel } from "../src/nav.js";

const labels = (p, role) => navItems(p, role).map((i) => i.label + (i.current ? "*" : ""));

test("admin bar: the dashboard pages, Capture and Review, absolute links", () => {
  assert.deepEqual(labels("/capture/admin/", "admin"),
    ["Ringkasan*", "Pasien", "Dokter", "Akun", "Papan", "Sesi", "Log", "Capture", "Review"]);
  assert.deepEqual(navItems("/capture/admin/", "admin").map((i) => i.href), [
    "/capture/admin/", "/capture/admin/pasien.html", "/capture/admin/dokter.html", "/capture/admin/akun.html",
    "/capture/admin/papan.html", "/capture/admin/sesi.html", "/capture/admin/log.html", "/capture/",
    "/capture/review.html"]);
  assert.deepEqual(labels("/capture/admin/sesi", "admin").filter((l) => l.endsWith("*")), ["Sesi*"]);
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
  const doctorCurrent = (p) => navItems(p, "doctor").filter((i) => i.current).map((i) => i.label);
  assert.deepEqual(doctorCurrent("/capture/sessions"), ["Sesi"]);
  assert.deepEqual(doctorCurrent("/capture/sessions.html"), ["Sesi"]);
  assert.deepEqual(current("/capture/admin/pasien"), ["Pasien"]);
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
