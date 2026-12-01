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
    { id: "P1", name: "Budi Santoso", nik: "3175061001900001", active: true, open: false },
    { id: "P2", name: "Ana Putri", nik: "", active: true, open: false },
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
  assert.deepEqual(cells(first), [evil, "9900"]);
  assert.deepEqual(cells(tbody.children[1]), ["Ana", "—"]);
  assert.ok(doc.made.every((el) => ["TBODY", "TR", "TD", "A", "SPAN"].includes(el.tagName)));
});

// the text a person sees in each cell (a link's text inside the name cell)
const cells = (tr) => tr.children.map((td) => td.textContent
  || td.children.map((c) => (typeof c === "string" ? c : c.textContent)).join(""));

test("the name links to the patient page; an open visit is marked", () => {
  assert.deepEqual(rows({ entry: [{ resource: { id: "P1", name: [{ text: "Budi" }] } }] }, new Set(["P1"])),
    [{ id: "P1", name: "Budi", nik: "", active: true, open: true }]);
  const doc = fakeDocument();
  const tbody = doc.createElement("tbody");
  render(tbody, [{ id: "P 1&x", name: "<b>Budi</b>", nik: "1", open: true }, { id: "P2", name: "Ana", nik: "2", open: false }]);
  const [link, mark] = tbody.children[0].children[0].children;
  assert.equal(link.tagName, "A");
  assert.equal(link.href, "pasien.html?id=P+1%26x");
  assert.equal(link.textContent, "<b>Budi</b>");
  assert.equal(mark.textContent, " · kunjungan terbuka");
  assert.equal(tbody.children[1].children[0].children.length, 1);
});

test("test_no_innerhtml_in_new_modules", () => {
  for (const f of ["src/roles.js", "src/patient-list.js", "src/nav.js", "login.js",
    "admin/index.js", "dokter/index.js", "pasien/index.js", "dokter/pasien.js",
    "src/dokter/fhir.js", "src/dokter/visit.js", "src/dokter/entries.js", "src/dokter/rows.js",
    "src/dokter/icd10.js"]) {
    const src = readFileSync(new URL(`../${f}`, import.meta.url), "utf8");
    assert.doesNotMatch(src, /innerHTML|outerHTML|insertAdjacentHTML|document\.write/, f);
  }
});

test("inactive patients are marked, for the doctor's Tampilkan nonaktif view", () => {
  const bundle = { entry: [{ resource: { id: "P9", active: false, name: [{ text: "Lama" }] } }] };
  assert.deepEqual(rows(bundle), [{ id: "P9", name: "Lama", nik: "", active: false, open: false }]);
  const doc = fakeDocument();
  const tbody = doc.createElement("tbody");
  render(tbody, rows(bundle));
  assert.deepEqual(cells(tbody.children[0]), ["Lama (nonaktif)", "—"]);
});

test("the doctor home has the Tampilkan nonaktif toggle", () => {
  const html = readFileSync(new URL("../dokter/index.html", import.meta.url), "utf8");
  assert.match(html, /id="show-inactive" type="checkbox"/);
  assert.match(readFileSync(new URL("../dokter/index.js", import.meta.url), "utf8"), /\["true", "false"\]/);
});
