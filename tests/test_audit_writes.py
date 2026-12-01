"""Audit rows for clinical writes and sessions (spec D9)."""
from fhir_server.repositories import audit
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import (KEY_A, BOARD, api, admin, board_key,  # noqa: F401
                               chunk_for, new_patient, open_session, register)

FHIR = "/fhir-r4/v1"
ORG = {"resourceType": "Organization", "name": "Klinik Audit"}


def rows(api, action):
    return audit.list(api.conn, action=action)


def one(api, action):
    found = rows(api, action)
    assert len(found) == 1, (action, found)
    return found[0]


def test_create_update_delete_audited(api, admin):  # noqa: F811
    r = api.post(f"{FHIR}/Organization", json=ORG, headers=admin)
    assert r.status_code == 201
    oid = r.json()["id"]
    row = one(api, "create")
    assert row["target"] == f"Organization/{oid}"
    assert row["actor"] == "admin" and row["role"] == "admin"
    assert row["public"] is False
    r = api.put(f"{FHIR}/Organization/{oid}", headers=admin,
                json={**ORG, "id": oid, "name": "Klinik Audit 2"})
    assert r.status_code == 200, r.text
    assert one(api, "update")["target"] == f"Organization/{oid}"
    assert api.delete(f"{FHIR}/Organization/{oid}", headers=admin).status_code == 204
    assert one(api, "delete")["target"] == f"Organization/{oid}"


def test_public_flag_recorded(api, admin):  # noqa: F811
    api.post(f"{FHIR}/Organization", json=ORG,
             headers={**admin, "X-PRATA-Public": "1"})
    assert one(api, "create")["public"] is True


def test_conditional_create_audited_only_when_created(api, admin):  # noqa: F811
    register(api, admin)
    open_session(api, admin, new_patient(api, admin))
    card = api.post("/api/board/session", json={"id": BOARD},
                    headers=board_key(KEY_A)).json()
    h = {**board_key(KEY_A), "If-None-Exist": "identifier=b-1-0"}
    assert api.post(f"{FHIR}/Observation", json=chunk_for(card),
                    headers=h).status_code == 201
    assert api.post(f"{FHIR}/Observation", json=chunk_for(card),
                    headers=h).status_code == 200
    assert len(rows(api, "create")) == 1


def test_rejected_write_not_audited(api, admin):  # noqa: F811
    r = api.post(f"{FHIR}/Patient", json={"resourceType": "Patient"}, headers=admin)
    assert r.status_code == 400
    r = api.delete(f"{FHIR}/Organization/nope", headers=admin)
    assert r.status_code >= 400
    assert rows(api, "create") == [] and rows(api, "delete") == []


def test_board_patient_and_session_audited(api, admin):  # noqa: F811
    register(api, admin)
    row = one(api, "board_register")
    assert row["target"] == BOARD and row["actor"] == "admin"
    patient = new_patient(api, admin)
    assert one(api, "patient_create")["target"] == patient
    sess = open_session(api, admin, patient)
    assert sess.status_code == 201
    row = one(api, "session_open")
    assert row["target"] == sess.json()["id"]
    assert row["detail"]["patient"] == patient
    assert row["detail"]["board"] == BOARD
    api.post(f"/api/sessions/{sess.json()['id']}/end", headers=admin)
    assert one(api, "session_end")["target"] == sess.json()["id"]


def test_board_chunk_audited_as_device(api, admin):  # noqa: F811
    reg = register(api, admin)
    open_session(api, admin, new_patient(api, admin))
    card = api.post("/api/board/session", json={"id": BOARD},
                    headers=board_key(KEY_A)).json()
    r = api.post(f"{FHIR}/Observation", json=chunk_for(card),
                 headers=board_key(KEY_A))
    assert r.status_code == 201
    row = one(api, "create")
    dev_id = reg.json()["device"].split("/")[1]
    assert row["actor"] == f"device:{dev_id}" and row["role"] == "device"
    assert row["target"] == f"Observation/{r.json()['id']}"
    assert KEY_A not in repr(audit.list(api.conn, limit=200))
