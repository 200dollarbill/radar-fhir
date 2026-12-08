import test from "node:test";
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import worker from "../src/worker.js";

const COPY = {
  400: "Alamat tidak valid.",
  404: "Tidak ditemukan.",
  429: "Terlalu banyak percobaan masuk. Coba lagi dalam satu menit.",
  503: "Server PRATA sedang mati (laptop mati atau tunnel terputus).",
};

// Stand-ins for the Worker's bindings; they record what they receive.
function laptop(respond = () => new Response("{}", { status: 200, headers: { "Content-Type": "application/fhir+json" } })) {
  return { requests: [], async fetch(req) { this.requests.push(req); return respond(req); } };
}
function limiter(ok = true) {
  return { keys: [], async limit({ key }) { this.keys.push(key); return { success: ok }; } };
}
function env({ lap = laptop(), lim = limiter() } = {}) {
  return { LAPTOP: lap, LOGIN_LIMIT: lim };
}
const call = (req, e) => worker.fetch(req, e, {});
const login = (headers = {}) => new Request("https://prata.example.workers.dev/auth/token", {
  method: "POST", headers: { "Content-Type": "application/json", ...headers },
  body: JSON.stringify({ username: "u", password: "p" }),
});

async function assertOutcome(res, status, code) {
  assert.equal(res.status, status);
  assert.equal(res.headers.get("Content-Type"), "application/fhir+json");
  const body = await res.json();
  assert.equal(body.resourceType, "OperationOutcome");
  assert.equal(body.issue[0].severity, "error");
  assert.equal(body.issue[0].code, code);
  assert.equal(body.issue[0].details.text, COPY[status]);
}

// Spec D11 (2026-12-01): admins manage accounts from the web; the server
// decides who may, and the public header tells its audit log the source.
test("admin paths are forwarded with X-PRATA-Public", async () => {
  for (const path of ["/fhir-r4/v1/admin/accounts", "/fhir-r4/v1/admin/audit?limit=5",
    "/fhir-r4/v1/admin%2Faccounts"]) {
    const e = env();
    const res = await call(new Request(`https://x.dev${path}`, {
      method: "POST", body: "{}", headers: { "X-PRATA-Public": "0" } }), e);
    assert.equal(res.status, 200, path);
    assert.equal(e.LAPTOP.requests.length, 1, path);
    const fwd = e.LAPTOP.requests[0];
    assert.equal(fwd.headers.get("X-PRATA-Public"), "1", path);
    assert.equal(new URL(fwd.url).pathname + new URL(fwd.url).search,
      path.replace("https://x.dev", ""), path);
  }
});

test("login under the limit is forwarded, keyed by client IP", async () => {
  const e = env();
  const res = await call(login({ "CF-Connecting-IP": "203.0.113.7" }), e);
  assert.equal(res.status, 200);
  assert.deepEqual(e.LOGIN_LIMIT.keys, ["203.0.113.7"]);
  assert.equal(e.LAPTOP.requests.length, 1);
  assert.equal(e.LAPTOP.requests[0].method, "POST");
});

test("login over the limit gets 429", async () => {
  const e = env({ lim: limiter(false) });
  const res = await call(login({ "CF-Connecting-IP": "203.0.113.7" }), e);
  assert.equal(res.headers.get("Retry-After"), "60");
  await assertOutcome(res, 429, "throttled");
  assert.equal(e.LAPTOP.requests.length, 0);
});

test('login without CF-Connecting-IP is limited as "unknown"', async () => {
  const e = env();
  await call(login(), e);
  assert.deepEqual(e.LOGIN_LIMIT.keys, ["unknown"]);
});

test("only POST /auth/token is rate limited", async () => {
  const e = env();
  await call(new Request("https://x.dev/api/sessions"), e);
  await call(new Request("https://x.dev/fhir-r4/v1/metadata"), e);
  assert.deepEqual(e.LOGIN_LIMIT.keys, []);
});

test("forwarding keeps method, path, query, auth, content type and body bytes", async () => {
  const e = env();
  const bytes = new Uint8Array(randomBytes(100_000));
  await call(new Request("https://x.dev/fhir-r4/v1/Observation?x=1", {
    method: "POST",
    headers: { Authorization: "Bearer abc.def.ghi", "Content-Type": "application/fhir+json" },
    body: bytes,
  }), e);
  const got = e.LAPTOP.requests[0];
  assert.equal(got.method, "POST");
  assert.equal(got.url, "http://127.0.0.1/fhir-r4/v1/Observation?x=1");
  assert.equal(got.headers.get("Authorization"), "Bearer abc.def.ghi");
  assert.equal(got.headers.get("Content-Type"), "application/fhir+json");
  assert.deepEqual(new Uint8Array(await got.arrayBuffer()), bytes);
});

test("GET with $ in the path has no body and an unchanged URL", async () => {
  const e = env();
  await call(new Request("https://x.dev/fhir-r4/v1/Device/abc/$provision?a=1"), e);
  const got = e.LAPTOP.requests[0];
  assert.equal(got.url, "http://127.0.0.1/fhir-r4/v1/Device/abc/$provision?a=1");
  assert.equal(got.body, null);
});

test("cookies are dropped", async () => {
  const e = env();
  await call(new Request("https://x.dev/api/sessions", { headers: { Cookie: "a=b", Authorization: "Bearer t" } }), e);
  assert.equal(e.LAPTOP.requests[0].headers.get("cookie"), null);
  assert.equal(e.LAPTOP.requests[0].headers.get("Authorization"), "Bearer t");
});

test("laptop answers pass through unchanged", async () => {
  for (const status of [401, 500]) {
    const body = JSON.stringify({ resourceType: "OperationOutcome", issue: [{ severity: "error", code: "security", details: { text: `from laptop ${status}` } }] });
    const e = env({ lap: laptop(() => new Response(body, { status, headers: { "Content-Type": "application/fhir+json" } })) });
    const res = await call(new Request("https://x.dev/api/sessions"), e);
    assert.equal(res.status, status);
    assert.equal(res.headers.get("Content-Type"), "application/fhir+json");
    assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
    assert.equal(await res.text(), body);
  }
});

test("unreachable laptop gives 503", async () => {
  const e = env({ lap: laptop(() => { throw new Error("connection refused"); }) });
  const res = await call(new Request("https://x.dev/fhir-r4/v1/metadata"), e);
  assert.equal(res.headers.get("Retry-After"), "30");
  await assertOutcome(res, 503, "transient");
});

// Final review: uvicorn routes on the percent-decoded path, so every check runs on it.
test("encoded login paths are rate limited too", async () => {
  for (const path of ["/auth%2Ftoken", "/auth/%74oken"]) {
    const e = env({ lim: limiter(false) });
    const res = await call(new Request(`https://x.dev${path}`, { method: "POST", body: "{}" }), e);
    assert.equal(res.status, 429, path);
    assert.equal(e.LAPTOP.requests.length, 0, path);
  }
});

test("paths outside the API get 404 and never reach the laptop", async () => {
  for (const path of ["/openapi.json", "/docs", "/capture/tests/auth.test.js", "/capture/package.json", "/authx", "/fhir-r4x/v1/metadata"]) {
    const e = env();
    const res = await call(new Request(`https://x.dev${path}`), e);
    assert.equal(res.status, 404, path);
    assert.equal((await res.json()).issue[0].details.text, COPY[404], path);
    assert.equal(e.LAPTOP.requests.length, 0, path);
  }
});

test("a malformed encoded path gets 400", async () => {
  const e = env();
  const res = await call(new Request("https://x.dev/fhir-r4/v1/%E0%A4%A"), e);
  assert.equal(res.status, 400);
  assert.equal((await res.json()).issue[0].details.text, COPY[400]);
  assert.equal(e.LAPTOP.requests.length, 0);
});

test("forwarded requests are marked as coming from the public site", async () => {
  const e = env();
  await call(new Request("https://x.dev/api/sessions", { headers: { "X-PRATA-Public": "0" } }), e);
  assert.equal(e.LAPTOP.requests[0].headers.get("X-PRATA-Public"), "1");
});
