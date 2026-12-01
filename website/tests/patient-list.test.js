// The doctor home's patient table: rows from a FHIR Bundle, rendered as text only.
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { rows, render } from "../src/patient-list.js";

const NIK = "https://fhir.kemkes.go.id/id/nik";
const patient = (id, name, nik) => ({
  resourceType: "Patient", id,
  name: [{ use: "official", text: name }],
  identifier: [{ system: "https://fhir.kemkes.go.id/id/ihs-number", value: "x" }, { system: NIK, value: nik }],
});

test("rows from a Bundle with two patients", () => {
  const bundle = { resourceType: "Bundle", total: 2, entry: [
    { resource: patient("P1", "Budi Santoso", "3175061001900001") },
    { resource: { resourceType: "Patient", id: "P2", name: [{ family: "Putri", given: ["Ana"] }] } },
  ] };
  assert.deepEqual(rows(bundle), [
    { id: "P1", name: "Budi Santoso", nik: "3175061001900001", active: true },
    { id: "P2", name: "Ana Putri", nik: "", active: true },
  ]);
  assert.deepEqual(rows({ resourceType: "Bundle", total: 0 }), []);
  assert.deepEqual(rows(null), []);
});

// Just enough DOM for render(): elements with children and textContent.
function fakeDocument() {
  const made = [];
  const doc = {
    made,
    createElement(tag) {
      const el = {
        tagName: tag.toUpperCase(), children: [], textContent: "", ownerDocument: doc,
        append(...kids) { this.children.push(...kids); },
        replaceChildren(...kids) { this.children = [...kids]; },
        set innerHTML(_) { throw new Error("innerHTML used"); },
      };
      made.push(el);
      return el;
    },
  };
  return doc;
}

test("test_patient_list_renders_text_only", () => {
  const doc = fakeDocument();
  const tbody = doc.createElement("tbody");
  tbody.append("old row");
  const evil = "<img src=x onerror=alert(1)>";
  render(tbody, [{ id: "P1", name: evil, nik: "9900" }, { id: "P2", name: "Ana", nik: "" }]);
  assert.equal(tbody.children.length, 2);
  const [first] = tbody.children;
  assert.equal(first.tagName, "TR");
  assert.deepEqual(first.children.map((td) => td.textContent), [evil, "9900"]);
  assert.deepEqual(tbody.children[1].children.map((td) => td.textContent), ["Ana", "—"]);
  assert.ok(doc.made.every((el) => ["TBODY", "TR", "TD"].includes(el.tagName)));
});

test("test_no_innerhtml_in_new_modules", () => {
  for (const f of ["src/roles.js", "src/patient-list.js", "src/nav.js", "login.js",
    "admin/index.js", "dokter/index.js", "pasien/index.js"]) {
    const src = readFileSync(new URL(`../${f}`, import.meta.url), "utf8");
    assert.doesNotMatch(src, /innerHTML|outerHTML|insertAdjacentHTML|document\.write/, f);
  }
});

test("inactive patients are marked, for the doctor's Tampilkan nonaktif view", () => {
  const bundle = { entry: [{ resource: { id: "P9", active: false, name: [{ text: "Lama" }] } }] };
  assert.deepEqual(rows(bundle), [{ id: "P9", name: "Lama", nik: "", active: false }]);
  const doc = fakeDocument();
  const tbody = doc.createElement("tbody");
  render(tbody, rows(bundle));
  assert.deepEqual(tbody.children[0].children.map((td) => td.textContent), ["Lama (nonaktif)", "—"]);
});

test("the doctor home has the Tampilkan nonaktif toggle", () => {
  const html = readFileSync(new URL("../dokter/index.html", import.meta.url), "utf8");
  assert.match(html, /id="show-inactive" type="checkbox"/);
  assert.match(readFileSync(new URL("../dokter/index.js", import.meta.url), "utf8"), /\["true", "false"\]/);
});
