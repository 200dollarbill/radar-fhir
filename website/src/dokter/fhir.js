// One FHIR call for the doctor pages: JSON in and out, If-Match for edits
// (spec D14), the server's own message on failure.
import { authHeaders } from "../auth.js";
import { apiError } from "../outcome.js";

export const FHIR = "/fhir-r4/v1";

export function versionOf(etag) {
  const m = /^(?:W\/)?"?(\d+)"?$/.exec(etag ?? "");
  return m ? Number(m[1]) : null;
}

export async function request(auth, method, path, body, { version, fetchFn = fetch } = {}) {
  const headers = { ...authHeaders(auth), Accept: "application/fhir+json" };
  if (body !== undefined) headers["Content-Type"] = "application/fhir+json";
  if (version != null) headers["If-Match"] = `W/"${version}"`;
  const res = await fetchFn(`${FHIR}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  if (!res.ok) {
    const text = await res.text();
    let code = null;
    try { code = JSON.parse(text).issue?.[0]?.code ?? null; } catch { /* not JSON */ }
    const err = new Error(await apiError({ status: res.status, text: async () => text }));
    err.status = res.status;
    err.code = code;
    throw err;
  }
  return { status: res.status, body: await res.json(), version: versionOf(res.headers.get("ETag")) };
}
