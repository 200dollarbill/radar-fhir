// Doctor workspace view modules (spec D25): resources the pages post, rows they
// show, ICD-10 search. The JSON fixtures are the contract with the server's
// tests (tests/test_dokter_fixtures.py posts each one).
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { FHIR, request, versionOf } from "../src/dokter/fhir.js";
import { newVisit, toInProgress, toFinished, openVisitOf } from "../src/dokter/visit.js";
import { condition, vitals, advice, note, markError, asCorrection,
  formOf, edited, CORRECTION_URL } from "../src/dokter/entries.js";
import { entryRow, byVisit } from "../src/dokter/rows.js";
import { concepts, search } from "../src/dokter/icd10.js";

const fixture = (name) => JSON.parse(readFileSync(new URL(`./fixtures/dokter/${name}.json`, import.meta.url)));
const NOW = "2026-11-30T03:00:00+00:00";
const CTX = { patientRef: "Patient/{patient}", encounterRef: "Encounter/{encounter}",
  practitionerRef: "Practitioner/{practitioner}", now: NOW };

// --- fixtures: the builders' output, byte for byte -------------------------
test("fixture: arrived visit", () => {
  assert.deepEqual(newVisit({ patientId: "{patient}", practitionerRef: "Practitioner/{practitioner}",
    orgId: "{org}", locationId: "{location}", complaint: "Berdebar", now: NOW, idValue: "visit-fixture" }),
  fixture("encounter-arrived"));
});
test("fixture: diagnosis", () => {
  assert.deepEqual(condition({ code: "I10", display: "Essential (primary) hypertension", verification: "confirmed" }, CTX),
    fixture("condition"));
});
test("fixture: heart rate", () => assert.deepEqual(vitals({ hr: "72" }, CTX), [fixture("vitals-hr")]));
test("fixture: blood pressure", () => assert.deepEqual(vitals({ sys: "120", dia: "80" }, CTX), [fixture("vitals-bp")]));
test("fixture: advice", () => assert.deepEqual(advice({ text: "Kurangi garam." }, CTX), fixture("careplan")));
test("fixture: note", () => assert.deepEqual(note({ text: "Berdebar sejak seminggu." }, CTX), fixture("clinical-impression")));
test("fixture: correction", () => {
  assert.deepEqual(asCorrection(advice({ text: "Kurangi garam dan gula." }, CTX), "CarePlan/{original}"),
    fixture("correction"));
});

test("no prescription builder or row (Resep removed 2026-12-02)", async () => {
  const entries = await import("../src/dokter/entries.js");
  assert.equal("prescription" in entries, false);
  for (const f of ["entries.js", "rows.js"]) {
    assert.doesNotMatch(readFileSync(new URL(`../src/dokter/${f}`, import.meta.url), "utf8"), /MedicationRequest/);
  }
});

// --- visit ------------------------------------------------------------------
test("visit moves arrived -> in-progress -> finished, keeping history", () => {
  const v = newVisit({ patientId: "P1", practitionerRef: "Practitioner/N1", orgId: "1", locationId: "L",
    complaint: "  Nyeri dada ", now: NOW, idValue: "v" });
  assert.equal(v.reasonCode[0].text, "Nyeri dada");
  const p = toInProgress(v, "2026-11-30T03:01:00+00:00");
  assert.equal(p.status, "in-progress");
  assert.deepEqual(p.statusHistory.map((h) => h.status), ["arrived", "in-progress"]);
  assert.equal(v.status, "arrived", "input is not changed");
  const f = toFinished(p, "2026-11-30T03:30:00+00:00");
  assert.deepEqual(f.statusHistory.map((h) => h.status), ["arrived", "in-progress", "finished"]);
  assert.equal(f.statusHistory[2].period.end, "2026-11-30T03:30:00+00:00");
  assert.equal(f.period.end, "2026-11-30T03:30:00+00:00");
  assert.equal(newVisit({ patientId: "P1", practitionerRef: "x", orgId: "1", locationId: "L", complaint: " ", now: NOW, idValue: "v" }).reasonCode, undefined);
});

test("openVisitOf: arrived and in-progress count, finished and other doctors do not", () => {
  const enc = (id, status, prac) => ({ resource: { resourceType: "Encounter", id, status,
    participant: [{ individual: { reference: prac } }] } });
  const me = "Practitioner/N1";
  assert.equal(openVisitOf({ entry: [enc("a", "finished", me), enc("b", "arrived", me)] }, me).id, "b");
  assert.equal(openVisitOf({ entry: [enc("c", "in-progress", me)] }, me).id, "c");
  assert.equal(openVisitOf({ entry: [enc("d", "in-progress", "Practitioner/N2")] }, me), null);
  assert.equal(openVisitOf({ resourceType: "Bundle", total: 0 }, me), null);
});

// --- entries ----------------------------------------------------------------
test("vitals: only filled measures; blood pressure needs both", () => {
  assert.equal(vitals({ hr: "72", rr: "", temp: " " }, CTX).length, 1);
  assert.equal(vitals({ sys: "120" }, CTX).length, 0);
  const all = vitals({ hr: "72", rr: "18", temp: "36.6", spo2: "98", height: "170", weight: "65.5", sys: "120", dia: "80" }, CTX);
  assert.deepEqual(all.map((o) => o.code.coding[0].code),
    ["8867-4", "9279-1", "8310-5", "59408-5", "8302-2", "29463-7", "85354-9"]);
  assert.equal(all[2].valueQuantity.value, 36.6);
  assert.equal(all[2].valueQuantity.code, "Cel");
  assert.throws(() => vitals({ weight: "enam puluh" }, CTX), /angka/);
  assert.throws(() => vitals({ weight: "0" }, CTX), /angka/);
});

test("formOf for each kind", () => {
  assert.deepEqual(formOf(condition({ code: "I48", display: "AF", verification: "provisional" }, CTX)),
    { code: "I48", display: "AF", verification: "provisional" });
  assert.deepEqual(formOf(vitals({ weight: "70" }, CTX)[0]), { weight: "70" });
  assert.deepEqual(formOf(vitals({ sys: "120", dia: "80" }, CTX)[0]), { sys: "120", dia: "80" });
  assert.deepEqual(formOf(advice({ text: "a" }, CTX)), { text: "a" });
  assert.deepEqual(formOf(note({ text: "b" }, CTX)), { text: "b" });
});

test("edited keeps id, identifier and the original time", () => {
  const old = { ...condition({ code: "I10", display: "x", verification: "provisional" }, CTX), id: "c1",
    identifier: [{ system: "s", value: "c1" }] };
  const fresh = condition({ code: "I10", display: "x", verification: "confirmed" }, { ...CTX, now: "2026-11-30T04:00:00+00:00" });
  const out = edited(old, fresh);
  assert.equal(out.id, "c1");
  assert.deepEqual(out.identifier, old.identifier);
  assert.equal(out.recordedDate, NOW);
  assert.equal(out.verificationStatus.coding[0].code, "confirmed");
});

test("markError on each kind; Condition drops clinicalStatus", () => {
  const c = markError(condition({ code: "I10", display: "x", verification: "confirmed" }, CTX));
  assert.equal(c.verificationStatus.coding[0].code, "entered-in-error");
  assert.equal("clinicalStatus" in c, false);
  for (const r of [vitals({ hr: "70" }, CTX)[0], advice({ text: "a" }, CTX), note({ text: "a" }, CTX)]) {
    assert.equal(markError(r).status, "entered-in-error");
    assert.notEqual(r.status, "entered-in-error", "input is not changed");
  }
});

test("asCorrection drops id and meta and names the original once", () => {
  const out = asCorrection({ ...advice({ text: "a" }, CTX), id: "x", meta: { versionId: "1" } }, "CarePlan/o");
  assert.equal(out.id, undefined);
  assert.equal(out.meta, undefined);
  assert.deepEqual(out.extension, [{ url: CORRECTION_URL, valueReference: { reference: "CarePlan/o" } }]);
});

// --- rows -------------------------------------------------------------------
test("entryRow shows the Indonesian ICD-10 name when given one", () => {
  const c = { ...condition({ code: "I10", display: "Essential (primary) hypertension", verification: "confirmed" }, CTX), id: "c" };
  assert.equal(entryRow(c, new Map([["I10", "Hipertensi esensial (primer)"]])).text, "I10 Hipertensi esensial (primer) (pasti)");
  assert.equal(entryRow(c).text, "I10 Essential (primary) hypertension (pasti)");
});

test("entryRow for each kind", () => {
  assert.deepEqual(entryRow({ ...condition({ code: "I10", display: "Essential (primary) hypertension", verification: "confirmed" }, CTX), id: "c" }),
    { ref: "Condition/c", kind: "Diagnosis", text: "I10 Essential (primary) hypertension (pasti)", when: NOW, error: false, correctionOf: null });
  assert.equal(entryRow(vitals({ sys: "120", dia: "80" }, CTX)[0]).text, "Tekanan darah 120/80 mmHg");
  assert.equal(entryRow(vitals({ weight: "70" }, CTX)[0]).text, "Berat badan 70 kg");
  assert.equal(entryRow(advice({ text: "Kurangi garam." }, CTX)).kind, "Saran dokter");
  assert.equal(entryRow(note({ text: "x" }, CTX)).kind, "Catatan klinis");
  assert.equal(entryRow(markError(advice({ text: "a" }, CTX))).error, true);
  assert.equal(entryRow(asCorrection(advice({ text: "a" }, CTX), "CarePlan/o")).correctionOf, "CarePlan/o");
});

test("byVisit rows a diagnosis, with Indonesian names when given", () => {
  const enc = { resourceType: "Encounter", id: "e1", period: { start: NOW } };
  const c = { ...condition({ code: "I10", display: "Essential (primary) hypertension", verification: "confirmed" },
    { ...CTX, encounterRef: "Encounter/e1" }), id: "c" };
  assert.equal(byVisit([enc], [c])[0].entries[0].text, "I10 Essential (primary) hypertension (pasti)");
  assert.equal(byVisit([enc], [c], new Map([["I10", "Hipertensi esensial (primer)"]]))[0].entries[0].text,
    "I10 Hipertensi esensial (primer) (pasti)");
});

test("byVisit: newest visit first, entries oldest first, only that visit's", () => {
  const enc = (id, start) => ({ resourceType: "Encounter", id, period: { start } });
  const at = (text, when, encId) => ({ ...advice({ text }, { ...CTX, now: when, encounterRef: `Encounter/${encId}` }), id: text });
  const out = byVisit([enc("e1", "2026-11-01T00:00:00+00:00"), enc("e2", "2026-11-20T00:00:00+00:00")],
    [at("b", "2026-11-20T02:00:00+00:00", "e2"), at("a", "2026-11-20T01:00:00+00:00", "e2"), at("z", "2026-11-01T01:00:00+00:00", "e1")]);
  assert.deepEqual(out.map((v) => v.encounter.id), ["e2", "e1"]);
  assert.deepEqual(out[0].entries.map((r) => r.text), ["a", "b"]);
  assert.deepEqual(out[1].entries.map((r) => r.text), ["z"]);
});

// --- ICD-10 -----------------------------------------------------------------
const VS = { resourceType: "ValueSet", compose: { include: [{ system: "http://hl7.org/fhir/sid/icd-10", concept: [
  { code: "I10", display: "Essential (primary) hypertension", designation: [{ language: "id", value: "Hipertensi esensial (primer)" }] },
  { code: "I11.9", display: "Hypertensive heart disease without (congestive) heart failure", designation: [{ language: "id", value: "Penyakit jantung hipertensi tanpa gagal jantung" }] },
  ...Array.from({ length: 25 }, (_, i) => ({ code: `Z${i}`, display: `x${i}`, designation: [{ language: "id", value: `y${i}` }] })),
] }] } };

test("ICD-10 concepts and search", () => {
  const list = concepts(VS);
  assert.deepEqual(list[0], { code: "I10", display: "Essential (primary) hypertension", label: "Hipertensi esensial (primer)" });
  assert.deepEqual(search(list, " i10 ").map((c) => c.code), ["I10"]);
  assert.deepEqual(search(list, "i1").map((c) => c.code), ["I10", "I11.9"]);
  assert.deepEqual(search(list, "JANTUNG").map((c) => c.code), ["I11.9"]);
  assert.deepEqual(search(list, "heart failure").map((c) => c.code), ["I11.9"]);
  assert.equal(search(list, "").length, 20);
  assert.deepEqual(concepts(null), []);
});

// --- fhir request -----------------------------------------------------------
test("request sends If-Match and JSON, reads the version, throws the server text", async () => {
  const calls = [];
  const fake = (body, status = 200, etag = 'W/"3"') => async (url, init) => {
    calls.push({ url, init });
    return { ok: status < 400, status, headers: { get: (h) => (h === "ETag" ? etag : null) },
      json: async () => body, text: async () => JSON.stringify(body) };
  };
  const auth = { token: "t" };
  const out = await request(auth, "PUT", "/CarePlan/1", { a: 1 }, { version: 2, fetchFn: fake({ id: "1" }) });
  assert.equal(calls[0].url, `${FHIR}/CarePlan/1`);
  assert.equal(calls[0].init.headers["If-Match"], 'W/"2"');
  assert.equal(calls[0].init.headers["Content-Type"], "application/fhir+json");
  assert.equal(calls[0].init.body, '{"a":1}');
  assert.deepEqual(out, { status: 200, body: { id: "1" }, version: 3 });
  const oo = { resourceType: "OperationOutcome", issue: [{ code: "conflict", details: { text: "Data sudah berubah" } }] };
  await assert.rejects(request(auth, "PUT", "/x", {}, { fetchFn: fake(oo, 409) }),
    (e) => e.message === "Data sudah berubah" && e.status === 409 && e.code === "conflict");
  assert.equal(versionOf('W/"12"'), 12);
  assert.equal(versionOf(null), null);
});
