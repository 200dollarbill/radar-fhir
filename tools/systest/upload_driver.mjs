// T3 driver: the shipped capture path (simulator lines -> parseLine -> Chunker
// -> buildObservation -> Outbox -> Uploader) run in Node against a base URL.
// One HTTP connection per request (agent: false), so the fault proxy decides
// each request's fate on its own.
// node upload_driver.mjs --base URL --chunks N --card JSON [--samples 1000] [--interval-ms 0] [--timeout-s 600]
import http from "node:http";
import https from "node:https";
import { formatLine } from "../../website/src/simulator.js";
import { parseLine } from "../../website/src/jsonlines.js";
import { Chunker } from "../../website/src/chunker.js";
import { buildObservation, identifierValue } from "../../website/src/observation.js";
import { Outbox, MemoryStore, sessionKey } from "../../website/src/outbox.js";
import { Uploader } from "../../website/src/uploader.js";

const arg = (name, dflt) => {
  const i = process.argv.indexOf(`--${name}`);
  return i > 0 ? process.argv[i + 1] : dflt;
};
const base = arg("base");
const chunks = Number(arg("chunks", "6"));
const samples = Number(arg("samples", "1000"));
const intervalMs = Number(arg("interval-ms", "0"));
const timeoutS = Number(arg("timeout-s", "600"));
const card = JSON.parse(arg("card"));

function fetchFn(url, { method, headers, body }) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const lib = u.protocol === "https:" ? https : http;
    const req = lib.request(u, { method, headers, agent: false }, (res) => {
      const parts = [];
      res.on("data", (d) => parts.push(d));
      res.on("end", () => {
        const text = Buffer.concat(parts).toString();
        resolve({ status: res.statusCode, ok: res.statusCode < 300, text: async () => text });
      });
      res.on("error", reject);
    });
    req.setTimeout(20000, () => req.destroy(new Error("timeout")));
    req.on("error", reject);
    req.end(body);
  });
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const outbox = new Outbox(new MemoryStore());
let retries = 0;
let rejected = 0;
const uploader = new Uploader({
  outbox, fetchFn, card, baseUrl: `${base}/fhir-r4/v1`,
  onStatus: (s) => { if (s.state === "retry") retries++; },
});
const captureId = `t3-${Math.random().toString(16).slice(2, 8)}`;
let queued = 0;
const chunker = new Chunker({
  chunkSize: samples,
  onChunk: (chunk) => {
    outbox.add({ identifier: identifierValue(captureId, chunk), sessionKey: sessionKey(card),
      observation: buildObservation(chunk, card, { captureId, source: "systest" }) });
    queued++;
  },
});
const start = Date.now();
uploader.start();
for (let k = 0; k < chunks; k++) {
  for (let i = 0; i < samples; i++) {
    const idx = k * samples + i;
    const t = idx / 100;
    const phase = 0.8 * Math.sin(2 * Math.PI * 0.25 * t) + 0.15 * Math.sin(2 * Math.PI * 1.2 * t);
    const parsed = parseLine(formatLine(idx, 100, { I: 1.65 + 0.4 * Math.cos(phase + 0.6), Q: 1.65 + 0.4 * Math.sin(phase + 0.6) }));
    chunker.addSample(parsed.sample);
  }
  if (intervalMs) await sleep(intervalMs);
}
chunker.flush();
const queuedAt = Date.now();
while (Date.now() - start < timeoutS * 1000) {
  const c = await outbox.counts(sessionKey(card));
  rejected = c.rejected;
  if (c.pending === 0) break;
  await sleep(50);
}
uploader.stop();
const c = await outbox.counts(sessionKey(card));
console.log(JSON.stringify({
  sent: queued, confirmed: uploader.confirmed, retries, rejected: c.rejected, pending: c.pending,
  drain_ms: Date.now() - start, after_last_queue_ms: Date.now() - queuedAt,
  last_rejected: uploader.lastRejectedReason, capture: captureId,
}));
process.exit(0);
