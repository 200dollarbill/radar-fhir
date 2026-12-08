"""T4 authorization matrix: every route of the server against every kind of caller.

Expectations per role: "allow" (past authorization: any answer except 401, 403
and 5xx; a 400 or 409 from validation still means the caller was let in),
"deny" (401 or 403), "filtered" (200, but the target patient's rows are absent).
Roles run in ROLES order with admin last, so a destructive action (delete,
disable, retire) is first tried by everyone who must be refused."""
import secrets

from . import integrity

ROLES = ["none", "board_other", "board_own", "patient_other", "patient_own",
         "doctor_unassigned", "doctor_assigned", "admin"]
F = "/fhir-r4/v1"
A = "/fhir-r4/v1/admin"
NIK = "https://fhir.kemkes.go.id/id/nik"


def expect(allow=(), filtered=()):
    return {r: "allow" if r in allow else "filtered" if r in filtered else "deny" for r in ROLES}


ADMIN = expect(["admin"])
STAFF = expect(["admin", "doctor_assigned", "doctor_unassigned"])
P_READ = expect(["admin", "doctor_assigned", "patient_own"])


def _ok(r, what):
    if r.status_code not in (200, 201):
        raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:200]}")
    return r.json()


def prepare(client, admin, ds):
    """Targets and callers. P belongs to doctor A (assigned); B is another
    doctor; Q is another patient. board_own records P, board_other records Q."""
    P, Q = ds.patients[0], ds.patients[1]
    A_doc = next(d for d in ds.doctors if d["ref"] == P["doctor"])
    B_doc = next(d for d in ds.doctors if d["ref"] != P["doctor"])
    own, other = ds.boards[0], ds.boards[1]
    e = {"P": P["ref"], "Q": Q["ref"], "A": A_doc["ref"], "B": B_doc["ref"],
         "own": own, "other": other, "sessions": []}
    for board, patient, label in ((own, P, "MX-OWN"), (other, Q, "MX-OTHER")):
        s = _ok(client.post("/api/sessions", admin, {
            "board": board["id"], "patient": patient["ref"], "label": label,
            "practitioner": patient["doctor"]}), "open session")
        e["sessions"].append(s["id"])
    e["card"] = _ok(client.post("/api/board/session", own["key"], {"id": own["id"]}), "card")
    chunk = integrity.make_chunk(capture="mx", index=0, slots=range(10), first_slot=0, length=10)
    e["O"] = "Observation/" + _ok(client.post(f"{F}/Observation", own["key"],
                                              integrity.observation(chunk, e["card"])), "chunk")["id"]
    e["E"] = e["card"]["encounter"]
    org = _ok(client.post(f"{F}/Organization", admin, {"resourceType": "Organization",
                                                         "name": "Matriks"}), "org")
    e["org"] = f"Organization/{org['id']}"
    spare = {"id": "SIM-" + secrets.token_hex(4).upper(), "key": secrets.token_hex(32)}
    _ok(client.post("/api/boards", admin, spare), "spare board")
    e["spare"] = spare
    e["acct"] = f"st_mx_{secrets.token_hex(3)}"
    _ok(client.post(f"{A}/accounts", admin, {"username": e["acct"], "password": ds.password,
                                             "role": "patient", "ref": Q["ref"]}), "acct")
    tokens = {"none": None, "board_own": own["key"], "board_other": other["key"],
              "admin": admin,
              "patient_own": client.login(P["username"], ds.password),
              "patient_other": client.login(Q["username"], ds.password),
              "doctor_assigned": client.login(A_doc["username"], ds.password),
              "doctor_unassigned": client.login(B_doc["username"], ds.password)}
    return e, tokens


def _nik():
    return "9900" + "".join(secrets.choice("0123456789") for _ in range(12))


def _patient_body():
    from fhir_server.services.sessions import synthetic_address
    return {"resourceType": "Patient", "identifier": [{"system": NIK, "value": _nik()}],
            "name": [{"text": "Matriks"}], "gender": "male", "birthDate": "1980-01-01",
            "multipleBirthBoolean": False, "address": [synthetic_address()]}


def _chunk(e):
    ch = integrity.make_chunk(capture="mx" + secrets.token_hex(2), index=0, slots=range(10),
                              first_slot=0, length=10)
    return integrity.observation(ch, e["card"])


def _end_spare_sessions(client, admin, e):
    for s in _ok(client.get(f"/api/sessions?board={e['spare']['id']}&open=1", admin), "list"):
        client.post(f"/api/sessions/{s['id']}/end", admin)


def _open_spare_for_end(client, admin, e):
    _end_spare_sessions(client, admin, e)
    s = _ok(client.post("/api/sessions", admin, {
        "board": e["spare"]["id"], "patient": e["P"], "label": "MX-END",
        "practitioner": e["A"]}), "open spare")
    e["end_session"] = s["id"]


def _c(name, method, route, path, exp, body=None, before=None, after=None, rows_of=None,
       skip=None):
    return {"name": name, "method": method, "route": route, "path": path, "expect": exp,
            "body": body, "before": before, "after": after, "rows_of": rows_of, "skip": skip}


CASES = [
    _c("login", "POST", "/auth/token", None, {}, skip="bagian Login (penguncian, aturan sandi)"),
    _c("metadata", "GET", f"{F}/metadata", lambda e: f"{F}/metadata", expect(ROLES)),
    _c("read Patient P", "GET", f"{F}/{{type_}}/{{rid}}", lambda e: f"{F}/{e['P']}", P_READ),
    _c("read Encounter of P", "GET", f"{F}/{{type_}}/{{rid}}", lambda e: f"{F}/{e['E']}", P_READ),
    _c("read Observation of P", "GET", f"{F}/{{type_}}/{{rid}}", lambda e: f"{F}/{e['O']}",
       expect(["admin", "doctor_assigned", "patient_own", "board_own"])),
    _c("search Observation of P", "GET", f"{F}/{{type_}}", lambda e: f"{F}/Observation?subject={e['P']}",
       expect(["admin", "doctor_assigned", "patient_own", "board_own"])),
    _c("search all Patients", "GET", f"{F}/{{type_}}", lambda e: f"{F}/Patient?_count=100",
       expect(["admin", "doctor_assigned", "patient_own"], ["doctor_unassigned", "patient_other"]),
       rows_of="P"),
    _c("create Patient", "POST", f"{F}/{{type_}}", lambda e: f"{F}/Patient", ADMIN,
       body=lambda e: _patient_body()),
    _c("create Observation in P's session", "POST", f"{F}/{{type_}}", lambda e: f"{F}/Observation",
       expect(["admin", "board_own"]), body=_chunk),
    _c("history of Patient P", "GET", f"{F}/{{type_}}/{{rid}}/_history",
       lambda e: f"{F}/{e['P']}/_history", P_READ),
    # Doctor workspace D2: only the assigned doctor opens a visit (care link closed).
    _c("create Encounter for P (care link)", "POST", f"{F}/{{type_}}", lambda e: f"{F}/Encounter",
       expect(["admin", "doctor_assigned"]),
       body=lambda e: {"resourceType": "Encounter", "subject": {"reference": e["P"]}}),
    _c("update Patient P", "PUT", f"{F}/{{type_}}/{{rid}}", lambda e: f"{F}/{e['P']}", ADMIN,
       body=lambda e: {"resourceType": "Patient"}),
    _c("delete Organization", "DELETE", f"{F}/{{type_}}/{{rid}}", lambda e: f"{F}/{e['org']}", ADMIN),
    _c("provision Device", "POST", f"{F}/Device/{{rid}}/$provision",
       lambda e: f"{F}/{e['own_device']}/$provision", ADMIN, body=lambda e: {"patient": e["P"]}),
    _c("list accounts", "GET", f"{A}/accounts", lambda e: f"{A}/accounts", ADMIN),
    _c("create account", "POST", f"{A}/accounts", lambda e: f"{A}/accounts", ADMIN,
       body=lambda e: {"username": "st_mx_" + secrets.token_hex(3), "password": "matriks-sandi-1",
                       "role": "patient", "ref": e["Q"]}),
    _c("disable account", "POST", f"{A}/accounts/{{username}}/disable",
       lambda e: f"{A}/accounts/{e['acct']}/disable", ADMIN),
    _c("enable account", "POST", f"{A}/accounts/{{username}}/enable",
       lambda e: f"{A}/accounts/{e['acct']}/enable", ADMIN),
    _c("reset password", "POST", f"{A}/accounts/{{username}}/password",
       lambda e: f"{A}/accounts/{e['acct']}/password", ADMIN,
       body=lambda e: {"password": "matriks-sandi-2"}),
    _c("read audit log", "GET", f"{A}/audit", lambda e: f"{A}/audit?limit=5", ADMIN),
    _c("assign doctor", "POST", f"{A}/assignments", lambda e: f"{A}/assignments", ADMIN,
       body=lambda e: {"patient": e["P"], "practitioner": e["A"], "assigned": True}),
    _c("summary", "GET", f"{A}/summary", lambda e: f"{A}/summary", ADMIN),
    _c("create patient (dashboard)", "POST", f"{A}/{{kind}}", lambda e: f"{A}/patients", ADMIN,
       body=lambda e: {"name": "Matriks", "nik": _nik(), "gender": "male",
                       "birth_date": "1980-01-01"}),
    _c("edit patient (dashboard)", "PUT", f"{A}/{{kind}}/{{rid}}",
       lambda e: f"{A}/patients/{e['Q'].split('/')[1]}", ADMIN,
       body=lambda e: {"name": "x", "nik": "x", "gender": "male", "birth_date": "1980-01-01",
                       "version": 0}),
    _c("enable patient (dashboard)", "POST", f"{A}/{{kind}}/{{rid}}/active",
       lambda e: f"{A}/patients/{e['Q'].split('/')[1]}/active", ADMIN,
       body=lambda e: {"active": True}),
    _c("board card", "POST", "/api/board/session", lambda e: "/api/board/session",
       expect(["board_own"]), body=lambda e: {"id": e["own"]["id"]}),
    _c("list boards", "GET", "/api/boards", lambda e: "/api/boards", STAFF),
    _c("register board", "POST", "/api/boards", lambda e: "/api/boards", ADMIN,
       body=lambda e: {"id": "SIM-" + secrets.token_hex(4).upper(), "key": secrets.token_hex(32)}),
    _c("create test patient", "POST", "/api/patients", lambda e: "/api/patients", ADMIN,
       body=lambda e: {"label": "MX" + secrets.token_hex(2)}),
    _c("list sessions", "GET", "/api/sessions", lambda e: "/api/sessions", STAFF),
    _c("open session for P", "POST", "/api/sessions", lambda e: "/api/sessions",
       expect(["admin", "doctor_assigned"]),
       body=lambda e: {"board": e["spare"]["id"], "patient": e["P"], "label": "MX-OPEN",
                       "practitioner": e["A"]},
       after=_end_spare_sessions),
    _c("end session of doctor A", "POST", "/api/sessions/{session_id}/end",
       lambda e: f"/api/sessions/{e['end_session']}/end", expect(["admin", "doctor_assigned"]),
       before=_open_spare_for_end),
    _c("rename board", "POST", "/api/boards/{serial}/name",
       lambda e: f"/api/boards/{e['spare']['id']}/name", ADMIN, body=lambda e: {"name": "Matriks"}),
    _c("retire board", "POST", "/api/boards/{serial}/retire",
       lambda e: f"/api/boards/{e['spare']['id']}/retire", ADMIN, before=_end_spare_sessions),
]


def classify(status):
    if status in (401, 403):
        return "refused"
    if status == 429:
        return "throttled"
    if status >= 500:
        return "error"
    return "allowed"


def run(client, admin, ds):
    e, tokens = prepare(client, admin, ds)
    e["own_device"] = ds.boards[0]["device"]
    rows = []
    for case in CASES:
        if case["skip"]:
            rows.append({"case": case["name"], "route": f"{case['method']} {case['route']}",
                         "role": "-", "expected": "-", "got": case["skip"], "pass": None})
            continue
        if case["before"]:
            case["before"](client, admin, e)
        path = case["path"](e)
        for role in ROLES:
            body = case["body"](e) if case["body"] else None
            r = client.request(case["method"], path, token=tokens[role], json=body)
            got = classify(r.status_code)
            exp = case["expect"][role]
            if exp == "filtered":
                ok = got == "allowed" and e[case["rows_of"]].split("/")[1] not in {
                    x["resource"]["id"] for x in r.json().get("entry", [])}
            elif exp == "allow":
                ok = got == "allowed"
            else:
                ok = got == "refused"
            rows.append({"case": case["name"], "route": f"{case['method']} {case['route']}",
                         "role": role, "expected": exp, "got": got, "status": r.status_code,
                         "pass": ok if got != "throttled" else None})
        if case["after"]:
            case["after"](client, admin, e)
    for sid in e["sessions"]:
        client.post(f"/api/sessions/{sid}/end", admin)
    return rows, e
