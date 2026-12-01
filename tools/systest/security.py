"""T4 security: authorization matrix, tokens, login hardening, injection and
stored script, path and transport tricks, board key misuse. Each section is a
list of {case, expected, got, pass}; pass None means "not judged" (throttled
by the Worker, or not run here, with the reason in `got`)."""
import base64
import http.client
import json
import secrets
import time
from pathlib import Path
from urllib.parse import urlsplit

import jwt as pyjwt

from . import integrity, matrix

F = "/fhir-r4/v1"
A = "/fhir-r4/v1/admin"
ROOT = Path(__file__).resolve().parents[2]


def classify(resp):
    return matrix.classify(resp.status_code)


def _row(case, expected, got, ok, **extra):
    return {"case": case, "expected": expected, "got": got, "pass": ok, **extra}


def _b64(obj):
    return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()


def _payload(token):
    part = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


def _refused(client, token, path=f"{A}/accounts"):
    r = client.get(path, token=token)
    return r.status_code, r.status_code in (401, 403)


def token_cases(client, admin, doctor_token, *, secret=None, board_key=None):
    rows = []
    head, _, sig = doctor_token.split(".")
    claims = _payload(doctor_token)
    forged = dict(claims, role="admin", ref=None)
    for case, token in [
            ("altered payload", f"{head}.{_b64(forged)}.{sig}"),
            ("alg none", f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64(forged)}."),
            ("other secret", pyjwt.encode(forged, secrets.token_hex(32), algorithm="HS256"))]:
        status, ok = _refused(client, token)
        rows.append(_row(case, 401, status, ok and status == 401))
    if secret:
        expired = pyjwt.encode(dict(claims, exp=int(time.time()) - 60), secret, algorithm="HS256")
        status, ok = _refused(client, expired, f"{F}/Patient?_count=1")
        rows.append(_row("expired", 401, status, status == 401))
    else:
        rows.append(_row("expired", 401, "tidak dijalankan", None,
                         reason="rahasia JWT server tidak diketahui klien ini"))
    user = "st_tok_" + secrets.token_hex(3)
    doc = client.post(f"{A}/doctors", admin, {"name": "dr. Token", "gender": "male",
                                              "nik": "9900" + str(secrets.randbelow(10**12)).zfill(12)})
    client.post(f"{A}/accounts", admin, {"username": user, "password": "token-sandi-12",
                                         "role": "doctor", "ref": f"Practitioner/{doc.json()['id']}"})
    tok = client.login(user, "token-sandi-12")
    client.post(f"{A}/accounts/{user}/disable", admin)
    status, _ = _refused(client, tok, f"{F}/Patient?_count=1")
    rows.append(_row("disabled account token", 401, status, status == 401))
    if board_key:
        status, ok = _refused(client, board_key)
        rows.append(_row("board key used as a user token on admin API", "401/403", status, ok))
    return rows


def login_row(case, expected, resp, ok=None):
    got = "throttled" if resp.status_code == 429 else classify(resp)
    return _row(case, expected, got, None if got == "throttled" else (
        ok if ok is not None else got == expected), status=resp.status_code)


def login_cases(client, admin, ds, *, laptop_client=None, pause=0.0):
    """Lockout through the public header (D7), the same answer for wrong,
    unknown and locked, laptop logins never locked, the password rule."""
    rows = []
    user = "st_lock_" + secrets.token_hex(3)
    client.post(f"{A}/accounts", admin, {"username": user, "password": ds.password,
                                         "role": "patient", "ref": ds.patients[1]["ref"]})
    body = lambda pw, u=user: {"username": u, "password": pw}  # noqa: E731
    wrong = None
    for i in range(5):
        r = client.post("/auth/token", json=body("salah-sandi-" + str(i)))
        wrong = wrong or r
        rows.append(login_row(f"wrong password {i + 1}", "refused", r))
        time.sleep(pause)
    locked = client.post("/auth/token", json=body(ds.password))
    rows.append(login_row("right password after 5 wrong (locked)", "refused", locked))
    time.sleep(pause)
    unknown = client.post("/auth/token", json=body("apa-saja-123", "st_tidak_ada_" + secrets.token_hex(2)))
    same = wrong.content == unknown.content == locked.content \
        and wrong.status_code == unknown.status_code == locked.status_code == 401
    rows.append(_row("same answer: wrong / unknown / locked", "identical", "identical" if same
                     else f"{wrong.status_code}/{unknown.status_code}/{locked.status_code}",
                     same if 429 not in (wrong.status_code, unknown.status_code,
                                         locked.status_code) else None))
    if laptop_client:
        r = laptop_client.post("/auth/token", json=body(ds.password))
        rows.append(_row("laptop login not locked", 200, r.status_code, r.status_code == 200))
    else:
        rows.append(_row("laptop login not locked", 200, "tidak dijalankan", None,
                         reason="hanya dapat diuji dari laptop"))
    r = client.post(f"{A}/accounts", admin, {"username": "st_pw_" + secrets.token_hex(2),
                                             "password": "pendek", "role": "patient",
                                             "ref": ds.patients[1]["ref"]})
    rows.append(_row("password shorter than 10 refused", 400, r.status_code, r.status_code == 400))
    return rows


def stored_script(client, admin):
    rows = []
    for name in ("<script>alert(1)</script>", "<img src=x onerror=alert(1)>"):
        r = client.post(f"{A}/patients", admin, {
            "name": name, "nik": "9900" + str(secrets.randbelow(10**12)).zfill(12),
            "gender": "female", "birth_date": "1990-01-01"})
        back = client.get(f"{F}/Patient/{r.json()['id']}", admin)
        ok = (back.json()["name"][0]["text"] == name
              and "json" in back.headers.get("content-type", "")
              and "html" not in back.headers.get("content-type", ""))
        rows.append(_row(f"stored name {name}", "returned as JSON data", back.headers.get(
            "content-type"), ok))
    return rows


def innerhtml_grep():
    hits = []
    for p in sorted((ROOT / "website").rglob("*.js")):
        if "tests" in p.parts or "node_modules" in p.parts or "eval" in p.parts:
            continue
        for n, line in enumerate(p.read_text().splitlines(), 1):
            if "innerHTML" in line or "insertAdjacentHTML" in line or "outerHTML" in line:
                hits.append(f"{p.relative_to(ROOT)}:{n}")
    return _row("website modules never use innerHTML", 0, len(hits), not hits, hits=hits)


def injection_cases(client, admin):
    rows = []
    for case, q in [("quote in name search", "name=O'Brien%22--"),
                    ("NUL byte in identifier", "identifier=9900%00abc"),
                    ("5000-character name", "name=" + "a" * 5000),
                    ("SQL-looking identifier", "identifier=1%27%20OR%20%271%27=%271")]:
        r = client.get(f"{F}/Patient?{q}", admin)
        rows.append(_row(case, "4xx or 200, never 5xx", r.status_code, r.status_code < 500))
    rows += stored_script(client, admin)
    rows.append(innerhtml_grep())
    return rows


def raw_get(base_url, path, headers=None, method="GET"):
    """A request whose path is sent exactly as written (no dot-segment cleanup)."""
    u = urlsplit(base_url)
    conn_cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(u.hostname, u.port, timeout=30)
    try:
        conn.request(method, path, headers=headers or {})
        resp = conn.getresponse()
        body = resp.read()
        return resp.status, dict(resp.getheaders()), body
    finally:
        conn.close()


HEADERS = {"content-security-policy": "default-src 'self'", "strict-transport-security": "max-age",
           "x-frame-options": "DENY", "x-content-type-options": "nosniff",
           "referrer-policy": "no-referrer", "permissions-policy": "serial"}


def transport_cases(client, admin, base_url, board_key, *, hosted):
    rows = []
    for path in ["/capture/../pyproject.toml", "/capture/%2e%2e/pyproject.toml",
                 "/capture/..%2Fpyproject.toml", "/capture/%2e%2e%2fdata/fhir_server.db",
                 "/fhir-r4/v1/..%2Fadmin/accounts"]:
        status, _, body = raw_get(base_url, path)
        leaked = b"[project]" in body or body.startswith(b"SQLite format")
        rows.append(_row(f"path trick {path}", "no file content", status, not leaked))
    big = b"{" + b" " * (10 * 1024 * 1024) + b"}"
    r = client.request("POST", f"{F}/Observation", token=board_key, content=big,
                       headers={"Content-Type": "application/fhir+json"})
    alive = client.get(f"{F}/metadata").status_code == 200
    rows.append(_row("10 MB body", "4xx, server still up", r.status_code,
                     r.status_code < 500 and alive))
    r = client.request("POST", f"{F}/Organization", token=admin, content=b"name=x",
                       headers={"Content-Type": "text/plain"})
    rows.append(_row("wrong content type", 415, r.status_code, r.status_code == 415))
    status, hdrs, _ = raw_get(base_url, f"{F}/metadata", method="OPTIONS", headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    allow = {k.lower(): v for k, v in hdrs.items()}.get("access-control-allow-origin")
    rows.append(_row("CORS preflight from another origin", "no Allow-Origin", allow or "absent",
                     allow in (None, "")))
    status, hdrs, _ = raw_get(base_url, "/capture/login.html")
    low = {k.lower(): v for k, v in hdrs.items()}
    for name, must in HEADERS.items():
        have = low.get(name)
        if hosted:
            rows.append(_row(f"header {name}", must, have or "absent", bool(have) and must in have))
        else:
            rows.append(_row(f"header {name}", must, have or "absent", None,
                             reason="dipasang oleh Cloudflare (hosting/build.mjs _headers); "
                                    "dinilai pada alamat publik"))
    rows.append(_row("cookies not forwarded to the laptop", "dropped by the Worker",
                     "hosting/tests/worker.test.js", None,
                     reason="tidak teramati dari luar; dicakup uji unit Worker"))
    return rows


def board_cases(client, admin, ds):
    """Writing into another board's session, after the session ended, and with
    a retired board."""
    rows = []
    own, other = ds.boards[0], ds.boards[1]
    P, Q = ds.patients[0], ds.patients[1]
    s_own = client.post("/api/sessions", admin, {"board": own["id"], "patient": P["ref"],
                                                 "label": "BK-OWN", "practitioner": P["doctor"]}).json()
    s_oth = client.post("/api/sessions", admin, {"board": other["id"], "patient": Q["ref"],
                                                 "label": "BK-OTHER", "practitioner": Q["doctor"]}).json()
    card = client.post("/api/board/session", own["key"], {"id": own["id"]}).json()
    obs = lambda: integrity.observation(integrity.make_chunk(  # noqa: E731
        capture="bk" + secrets.token_hex(2), index=0, slots=range(5), first_slot=0, length=5), card)
    r = client.post(f"{F}/Observation", other["key"], obs())
    rows.append(_row("other board writes into this session", "refused", classify(r),
                     classify(r) == "refused", status=r.status_code))
    client.post(f"/api/sessions/{s_own['id']}/end", admin)
    r = client.post(f"{F}/Observation", own["key"], obs())
    rows.append(_row("write after the session ended", "refused", classify(r),
                     classify(r) == "refused", status=r.status_code))
    client.post(f"/api/sessions/{s_oth['id']}/end", admin)
    spare = {"id": "SIM-" + secrets.token_hex(4).upper(), "key": secrets.token_hex(32)}
    client.post("/api/boards", admin, spare)
    client.post(f"/api/boards/{spare['id']}/retire", admin)
    r = client.post(f"{F}/Observation", spare["key"], obs())
    rows.append(_row("retired board writes", "refused", classify(r), classify(r) == "refused",
                     status=r.status_code))
    rows.append(_row("board hands its key to BOARD?", "challenge and response",
                     "kunci dikirim apa adanya", None, known_weakness=True,
                     reason="kelemahan yang sudah diketahui (docs/RUN-GUIDE.md); perbaikan: "
                            "challenge and response"))
    return rows


def summarize(sections):
    out = {}
    for name, rows in sections.items():
        judged = [r for r in rows if r["pass"] is not None]
        out[name] = {"cases": len(rows), "passed": sum(1 for r in judged if r["pass"]),
                     "failed": sum(1 for r in judged if not r["pass"]),
                     "not_judged": len(rows) - len(judged)}
    return out


def run(client, admin, ds, *, base_url, hosted, secret=None, laptop_client=None, pause=0.0):
    matrix_rows, e = matrix.run(client, admin, ds)
    doctor = client.login(ds.doctors[0]["username"], ds.password)
    sections = {
        "matrix": matrix_rows,
        "tokens": token_cases(client, admin, doctor, secret=secret, board_key=ds.boards[0]["key"]),
        "login": login_cases(client, admin, ds, laptop_client=laptop_client, pause=pause),
        "injection": injection_cases(client, admin),
        "transport": transport_cases(client, admin, base_url, ds.boards[0]["key"], hosted=hosted),
        "board": board_cases(client, admin, ds),
    }
    summary = summarize(sections)
    failures = [dict(r, section=s) for s, rows in sections.items() for r in rows
                if r["pass"] is False]
    return {"summary": summary, "sections": sections, "failures": failures,
            "pass": not failures}


def run_ctx(ctx):
    from . import client as client_mod
    local = ctx["target"] == "local"
    laptop = client_mod.Client(ctx["base_url"], public=False) if local else None
    secret = ctx["server"].env["FHIR_JWT_SECRET"] if local else None
    return run(ctx["client"], ctx["admin"], ctx["dataset"], base_url=ctx["base_url"],
               hosted=not local, secret=secret, laptop_client=laptop,
               pause=0.0 if local else 2.0)
