import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import * as accounts from "../src/admin/accounts.js";
import * as boards from "../src/admin/boards.js";
import * as sessions from "../src/admin/sessions.js";
import * as audit from "../src/admin/audit.js";
import { render, page } from "../src/admin/table.js";

test("accounts.row", () => {
  assert.deepEqual(accounts.row({ username: "dr_a", role: "doctor", ref: "Practitioner/A", active: true }),
    { username: "dr_a", role: "Dokter", ref: "Practitioner/A", active: true, status: "Aktif", admin: false });
  assert.deepEqual(accounts.row({ username: "admin", role: "admin", ref: null, active: false }),
    { username: "admin", role: "Admin", ref: "—", active: false, status: "Nonaktif", admin: true });
});

test("boards.row", () => {
  assert.deepEqual(boards.row({ id: "SIM-0A1B2C3D", name: null, retired: false, session: null, registered: "x" }),
    { id: "SIM-0A1B2C3D", name: "—", kind: "Simulasi", status: "Bebas", retired: false, busy: false });
  assert.equal(boards.row({ id: "CCBA97030AD4", name: "Poli 1", retired: false, session: { label: "S1" } }).status,
    "Dipakai sesi S1");
  assert.equal(boards.row({ id: "CCBA97030AD4", retired: true, session: null }).status, "Dipensiunkan");
});

test("sessions.recordingText and row", () => {
  const tz = { timeZone: "UTC" };
  assert.equal(sessions.recordingText({ chunks: 0, first: null, last: null }, tz), "Belum ada rekaman");
  assert.equal(sessions.recordingText(undefined, tz), "Belum ada rekaman");
  assert.equal(sessions.recordingText({ chunks: 6, first: "2026-12-01T10:01:00+00:00", last: "2026-12-01T10:02:30+00:00" }, tz),
    "6 potongan, 10:01 sampai 10:02");
  const row = sessions.row({ id: "s1", label: "S1", patient: "Patient/P", patientName: "Ani", board: "B1",
    practitioner: "Practitioner/A", practitionerName: null, started: "2026-12-01T10:00:00+00:00", ended: null,
    recording: { chunks: 1, first: "2026-12-01T10:01:00+00:00", last: "2026-12-01T10:01:00+00:00" } }, tz);
  assert.deepEqual(row, { id: "s1", label: "S1", patient: "Ani", board: "B1", doctor: "Practitioner/A",
    started: "2026-12-01 10:00", ended: "—", open: true, recordingText: "1 potongan, 10:01 sampai 10:01" });
});

test("sessions.doctorOptions: only the patient's assigned, active doctors (A12)", () => {
  const p = { generalPractitioner: [{ reference: "Practitioner/A" }, { reference: "Practitioner/B" }, { reference: "Practitioner/Z" }] };
  const pracs = new Map([["Practitioner/A", { id: "A", name: [{ text: "dr. A" }] }],
    ["Practitioner/B", { id: "B", active: false, name: [{ text: "dr. B" }] }]]);
  assert.deepEqual(sessions.doctorOptions(p, pracs), [{ value: "Practitioner/A", label: "dr. A" }]);
  assert.deepEqual(sessions.doctorOptions({}, pracs), []);
});

test("sessions.query builds the filter string", () => {
  assert.equal(sessions.query({ patient: "Patient/P", doctor: "", board: undefined, page: 2 }), "?patient=Patient%2FP&page=2");
  assert.equal(sessions.query({}), "");
});

test("audit.row in Indonesian", () => {
  const r = audit.row({ id: 1, at: "2026-12-01T10:00:00+00:00", actor: "admin", role: "admin",
    action: "patient_create", target: "Patient/P1", public: true }, { timeZone: "UTC" });
  assert.deepEqual(r, { id: 1, when: "2026-12-01 10:00", who: "admin (admin)", what: "Membuat pasien",
    target: "Patient/P1", source: "internet" });
  assert.equal(audit.row({ action: "something_new", public: false }).what, "something_new");
  assert.equal(audit.row({ action: "login_locked", public: false }).source, "laptop");
  for (const a of ["login", "login_failed", "login_locked", "create", "update", "delete", "account_create",
    "account_disable", "account_enable", "account_password", "assign", "unassign", "board_register", "board_rename",
    "board_retire", "patient_create", "patient_update", "patient_disable", "patient_enable", "doctor_create",
    "doctor_update", "doctor_disable", "doctor_enable", "session_open", "session_end", "device_provision"]) {
    assert.notEqual(audit.ACTIONS[a], undefined, a);
  }
});

function fakeDocument() {
  const doc = {
    made: [],
    createElement(tag) {
      const el = { tagName: tag.toUpperCase(), children: [], textContent: "", ownerDocument: doc, listeners: {},
        className: "", type: "",
        append(...k) { this.children.push(...k); }, replaceChildren(...k) { this.children = [...k]; },
        addEventListener(ev, fn) { this.listeners[ev] = fn; },
        set innerHTML(_) { throw new Error("innerHTML used"); } };
      doc.made.push(el);
      return el;
    },
  };
  return doc;
}

test("table.render: text cells and action buttons", () => {
  const doc = fakeDocument();
  const tbody = doc.createElement("tbody");
  const clicked = [];
  render(tbody, [{ name: "<b>x</b>", nik: "1" }], [{ key: "name" }, { key: "nik", cls: "mono" }], {
    actions: (r) => [{ label: "Nonaktifkan", cls: "danger", onClick: (btn) => clicked.push([r.name, btn.textContent]) }],
  });
  const [tr] = tbody.children;
  assert.deepEqual(tr.children.slice(0, 2).map((td) => td.textContent), ["<b>x</b>", "1"]);
  assert.equal(tr.children[1].className, "mono");
  const btn = tr.children[2].children[0];
  assert.equal(btn.tagName, "BUTTON");
  assert.equal(btn.textContent, "Nonaktifkan");
  assert.equal(btn.type, "button");
  btn.listeners.click();
  assert.deepEqual(clicked, [["<b>x</b>", "Nonaktifkan"]]);
});

test("test_rows_paging", () => {
  const rows = Array.from({ length: 120 }, (_, i) => i);
  assert.deepEqual(page(rows, 1).rows, rows.slice(0, 50));
  assert.deepEqual(page(rows, 3), { rows: rows.slice(100), page: 3, pages: 3 });
  assert.deepEqual(page(rows, 9).page, 3); // clamped
  assert.deepEqual(page([], 1), { rows: [], page: 1, pages: 1 });
  assert.equal(page(rows, 1, 10).pages, 12);
});

test("no innerHTML in the admin modules", () => {
  const dir = new URL("../src/admin/", import.meta.url);
  for (const f of readdirSync(dir)) {
    assert.doesNotMatch(readFileSync(new URL(f, dir), "utf8"), /innerHTML|outerHTML|insertAdjacentHTML|document\.write/, f);
  }
});
