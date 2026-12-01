"""Admin dashboard: summary, boards and sessions (spec goals 1, 5, 6; A4, A11, A12)."""
from fhir_server.repositories import audit, boards
from fhir_server.repositories import resources as res
from test_admin_people import make_patient
from test_assignment import assign, make_doctor, recorded
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import (KEY_A, KEY_B, BOARD, api, admin, board_key,  # noqa: F401
                               chunk_for, doctor, new_patient, open_session,
                               register)

A = "/fhir-r4/v1/admin"
BOARD2 = "AB12CD34EF57"


def text(r):
    return r.json()["issue"][0]["details"]["text"]


def summary(api, admin):  # noqa: F811
    r = api.get(f"{A}/summary", headers=admin)
    assert r.status_code == 200, r.text
    return r.json()


def test_summary_counts_on_seeded_db(api, admin):  # noqa: F811
    s = summary(api, admin)
    assert {k: s[k] for k in s if k != "recent_audit"} == {
        "patients": 1, "doctors": 1, "accounts": 3, "boards": 0,
        "open_sessions": 0, "sessions_with_recordings": 0, "chunks": 0}
    recorded(api, admin)
    s = summary(api, admin)
    assert (s["patients"], s["boards"], s["open_sessions"],
            s["sessions_with_recordings"], s["chunks"]) == (2, 1, 0, 1, 1)
    api.post(f"{A}/patients/P10000000001/active", headers=admin,
             json={"active": False})
    s = summary(api, admin)
    assert s["patients"] == 1 and s["accounts"] == 2  # its login went too
    assert 1 <= len(s["recent_audit"]) <= 10
    ids = [r["id"] for r in s["recent_audit"]]
    assert ids == sorted(ids, reverse=True)
    assert s["recent_audit"][0]["action"] == "patient_disable"


def test_summary_admin_only(api, doctor):  # noqa: F811
    assert api.get(f"{A}/summary", headers=doctor).status_code == 403


def test_board_rename_and_retire(api, admin, doctor):  # noqa: F811
    register(api, admin)
    r = api.post(f"/api/boards/{BOARD}/name", headers=admin, json={"name": "Papan Poli 1"})
    assert r.status_code == 200, r.text
    assert api.post(f"/api/boards/{BOARD}/name", headers=doctor,
                    json={"name": "x"}).status_code == 403
    assert api.post(f"/api/boards/{BOARD}/name", headers=admin,
                    json={"name": "  "}).status_code == 400
    listed = {b["id"]: b for b in api.get("/api/boards", headers=admin).json()}
    assert listed[BOARD]["name"] == "Papan Poli 1"
    assert listed[BOARD]["retired"] is False
    r = api.post(f"/api/boards/{BOARD}/retire", headers=admin)
    assert r.status_code == 200, r.text
    listed = {b["id"]: b for b in api.get("/api/boards", headers=admin).json()}
    assert listed[BOARD]["retired"] is True
    dev = res.get(api.conn, "Device", listed[BOARD]["device"].split("/")[1])
    assert dev["status"] == "inactive"
    assert api.post("/api/boards/NOPE00000000/retire", headers=admin).status_code == 404
    rows = audit.list(api.conn, limit=100)
    assert [r["target"] for r in rows if r["action"] == "board_rename"] == [BOARD]
    assert [r["target"] for r in rows if r["action"] == "board_retire"] == [BOARD]


def test_retire_refused_with_open_session(api, admin):  # noqa: F811
    register(api, admin)
    sess = open_session(api, admin, new_patient(api, admin), label="BUSY1")
    r = api.post(f"/api/boards/{BOARD}/retire", headers=admin)
    assert r.status_code == 409 and "BUSY1" in text(r)
    api.post(f"/api/sessions/{sess.json()['id']}/end", headers=admin)
    assert api.post(f"/api/boards/{BOARD}/retire", headers=admin).status_code == 200


def test_retired_board_upload_refused(api, admin):  # noqa: F811
    register(api, admin)
    sess = open_session(api, admin, new_patient(api, admin))
    card = api.post("/api/board/session", json={"id": BOARD},
                    headers=board_key(KEY_A)).json()
    api.post(f"/api/sessions/{sess.json()['id']}/end", headers=admin)
    api.post(f"/api/boards/{BOARD}/retire", headers=admin)
    r = api.post("/api/board/session", json={"id": BOARD}, headers=board_key(KEY_A))
    assert r.status_code == 409 and "dipensiunkan" in text(r)
    r = api.post("/fhir-r4/v1/Observation", json=chunk_for(card),
                 headers=board_key(KEY_A))
    assert r.status_code == 403 and "dipensiunkan" in text(r)
    assert open_session(api, admin, new_patient(api, admin, "S2"),
                        label="S2").status_code == 409


def test_admin_session_needs_assigned_active_doctor(api, admin):  # noqa: F811
    register(api, admin)
    patient = new_patient(api, admin)
    b_ref, _ = make_doctor(api, admin, "dr_b")
    r = api.post("/api/sessions", headers=admin,
                 json={"board": BOARD, "patient": patient, "label": "S1"})
    assert r.status_code == 409 and "dokter" in text(r).lower()
    r = open_session(api, admin, patient, label="S1", practitioner=b_ref)
    assert r.status_code == 409 and "ditugaskan" in text(r)
    assign(api, admin, patient, b_ref)
    api.post(f"{A}/doctors/{b_ref.split('/')[1]}/active", headers=admin,
             json={"active": False})
    r = open_session(api, admin, patient, label="S1", practitioner=b_ref)
    assert r.status_code == 409
    api.post(f"{A}/doctors/{b_ref.split('/')[1]}/active", headers=admin,
             json={"active": True})
    # A5: enabling the doctor leaves their login disabled, and a disabled
    # login still blocks sessions for them (project 1 D15); enable both
    r = open_session(api, admin, patient, label="S1", practitioner=b_ref)
    assert r.status_code == 409
    api.post(f"{A}/accounts/dr_b/enable", headers=admin)
    r = open_session(api, admin, patient, label="S1", practitioner=b_ref)
    assert r.status_code == 201, r.text
    assert r.json()["practitioner"] == b_ref


def test_recording_summary(api, admin):  # noqa: F811
    register(api, admin)
    sess = open_session(api, admin, new_patient(api, admin)).json()
    card = api.post("/api/board/session", json={"id": BOARD},
                    headers=board_key(KEY_A)).json()
    for i, when in enumerate(["2026-11-30T10:01:00+00:00",
                              "2026-11-30T10:02:30+00:00"]):
        body = chunk_for(card, f"b-1-{i}")
        body["effectiveDateTime"] = when
        assert api.post("/fhir-r4/v1/Observation", json=body,
                        headers=board_key(KEY_A)).status_code == 201
    rows = api.get("/api/sessions", headers=admin).json()
    row = next(r for r in rows if r["id"] == sess["id"])
    assert row["recording"] == {"chunks": 2, "first": "2026-11-30T10:01:00+00:00",
                                "last": "2026-11-30T10:02:30+00:00"}
    sess2 = open_session(api, admin, new_patient(api, admin, "S2"), serial=BOARD,
                         label="S2")
    assert sess2.status_code == 409  # board busy; use a second board
    register(api, admin, BOARD2, KEY_B)
    sess2 = open_session(api, admin, new_patient(api, admin, "S3"), serial=BOARD2,
                         label="S3").json()
    row2 = next(r for r in api.get("/api/sessions", headers=admin).json()
                if r["id"] == sess2["id"])
    assert row2["recording"] == {"chunks": 0, "first": None, "last": None}


def test_sessions_filter_and_page(api, admin):  # noqa: F811
    p1, p2 = "Patient/PA", "Patient/PB"
    for i in range(55):
        sid = boards.start_session(
            api.conn, serial=f"SER{i % 2}", device_id=f"dev{i % 2}",
            patient_ref=p1 if i % 3 else p2, encounter_ref=f"Encounter/e{i}",
            practitioner_ref="Practitioner/N10000000" if i % 5 else "Practitioner/X",
            label=f"L{i:02d}")
        if i != 54 and i != 53:
            boards.end_session(api.conn, sid)
    r = api.get("/api/sessions", headers=admin)
    rows = r.json()
    assert len(rows) == 50 and r.headers["X-Total-Count"] == "55"
    assert [x["label"] for x in rows[:2]] == ["L54", "L53"]  # open first
    assert all(x["ended"] for x in rows[2:])
    page2 = api.get("/api/sessions?page=2", headers=admin).json()
    assert len(page2) == 5
    assert not {x["id"] for x in rows} & {x["id"] for x in page2}
    by_patient = api.get(f"/api/sessions?patient={p2}", headers=admin)
    assert by_patient.headers["X-Total-Count"] == str(len(range(0, 55, 3)))
    assert all(x["patient"] == p2 for x in by_patient.json())
    by_doc = api.get("/api/sessions?doctor=Practitioner/X", headers=admin).json()
    assert len(by_doc) == 11 and all(x["practitioner"] == "Practitioner/X"
                                     for x in by_doc)
    by_board = api.get("/api/sessions?board=SER1", headers=admin).json()
    assert len(by_board) == 27 and all(x["board"] == "SER1" for x in by_board)
    assert api.get("/api/sessions?page=0", headers=admin).status_code == 400
    assert api.get("/api/sessions?page=x", headers=admin).status_code == 400
