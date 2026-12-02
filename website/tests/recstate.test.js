import test from "node:test";
import assert from "node:assert/strict";
import { recordingSummary } from "../src/recstate.js";

const base = { label: "S001", fs: 100, samples: 1325, saved: 2, pending: 0, rejected: 0,
  uploader: "idle", reason: null, savedAt: "19:42" };

test("nothing to say before the first recording", () => {
  assert.equal(recordingSummary({ ...base, phase: "idle" }), null);
});

test("while recording: label, duration and chunks saved so far", () => {
  assert.deepEqual(recordingSummary({ ...base, phase: "recording", samples: 1200, saved: 1, pending: 0 }),
    { kind: "rec", text: "● Merekam S001: 12 detik · 1 potongan sudah tersimpan." });
});

test("after stop, chunks still uploading: saving", () => {
  assert.deepEqual(recordingSummary({ ...base, phase: "stopped", saved: 1, pending: 1, uploader: "sending" }),
    { kind: "busy", text: "Menyimpan S001: 1 potongan lagi akan diunggah…" });
});

test("after stop, all uploaded: saved, with duration, chunks and time", () => {
  assert.deepEqual(recordingSummary({ ...base, phase: "stopped" }),
    { kind: "ok", text: "✓ Tersimpan: 13 detik dari S001 (2 potongan) tersimpan di server pada 19:42." });
});

test("server unreachable: not saved yet, kept in the browser", () => {
  const r = recordingSummary({ ...base, phase: "stopped", pending: 2, saved: 0, uploader: "retry" });
  assert.equal(r.kind, "warn");
  assert.match(r.text, /^Belum tersimpan: server tidak bisa dihubungi, mencoba lagi\. 2 potongan masih disimpan di browser ini\.$/);
});

test("board key refused: not saved, kept in the browser", () => {
  const r = recordingSummary({ ...base, phase: "stopped", pending: 1, saved: 1, uploader: "auth" });
  assert.equal(r.kind, "warn");
  assert.match(r.text, /^Tidak tersimpan: server menolak kunci papan \(sesi sudah selesai\?\)\. 1 potongan masih disimpan di browser ini\.$/);
});

test("rejected chunks are reported even when nothing is pending", () => {
  const r = recordingSummary({ ...base, phase: "stopped", rejected: 1, reason: "Encounter belum in-progress" });
  assert.equal(r.kind, "warn");
  assert.equal(r.text, "Tersimpan dengan masalah: 2 potongan tersimpan, 1 ditolak server (Encounter belum in-progress).");
});

test("a stop with no samples says nothing was recorded", () => {
  assert.deepEqual(recordingSummary({ ...base, phase: "stopped", samples: 0, saved: 0 }),
    { kind: "warn", text: "Tidak ada yang terekam: tidak ada sampel yang masuk selama merekam." });
});
