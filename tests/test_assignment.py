"""Patient assignment through Patient.generalPractitioner (spec D5, D6, D14, D15)."""
import pytest

from fhir_server.repositories import audit
from fhir_server.repositories import resources as res
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_cli_seed import run_cli
from test_sessions_api import (KEY_A, BOARD, api, admin, board_key,  # noqa: F401
                               chunk_for, doctor, login, new_patient,
                               open_session, register)

PW = "kata-sandi-kuat-1"
FHIR = "/fhir-r4/v1"


def make_doctor(api, admin, username):  # noqa: F811
    r = api.post(f"{FHIR}/admin/accounts", headers=admin,
                 json={"username": username, "password": PW, "role": "doctor",
                       "name": f"Dr {username}"})
    assert r.status_code == 201, r.text
    return r.json()["ref"], login(api, username, PW)


def assign(api, admin, patient, prac, assigned=True):  # noqa: F811
    return api.post(f"{FHIR}/admin/assignments", headers=admin,
                    json={"patient": patient, "practitioner": prac,
                          "assigned": assigned})


def recorded(api, admin, label="S001"):  # noqa: F811
    """A finished session by the seeded doctor A, with one board chunk."""
    register(api, admin)
    patient = new_patient(api, admin, label)
    sess = open_session(api, admin, patient, label=label)
    assert sess.status_code == 201, sess.text
    card = api.post("/api/board/session", json={"id": BOARD},
                    headers=board_key(KEY_A)).json()
    r = api.post(f"{FHIR}/Observation", json=chunk_for(card),
                 headers=board_key(KEY_A))
    assert r.status_code == 201, r.text
    api.post(f"/api/sessions/{sess.json()['id']}/end", headers=admin)
    return {"patient": patient, "encounter": card["encounter"],
            "observation": f"Observation/{r.json()['id']}"}


def get(api, who, ref):
    return api.get(f"{FHIR}/{ref}", headers=who)


def test_assigned_doctor_reads_whole_history(api, admin):  # noqa: F811
    rec = recorded(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    for ref in rec.values():
        assert get(api, b, ref).status_code == 403, ref
    assert assign(api, admin, rec["patient"], b_ref).status_code == 200
    for ref in rec.values():
        assert get(api, b, ref).status_code == 200, ref


def test_whole_history_search(api, admin):  # noqa: F811
    rec = recorded(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    _, c = make_doctor(api, admin, "dr_c")
    assign(api, admin, rec["patient"], b_ref)
    for rtype in ("Encounter", "Observation"):
        r = api.get(f"{FHIR}/{rtype}?subject={rec['patient']}", headers=b)
        assert r.status_code == 200 and r.json()["total"] == 1, rtype
        r = api.get(f"{FHIR}/{rtype}?subject={rec['patient']}", headers=c)
        assert r.status_code == 403, rtype
        r = api.get(f"{FHIR}/{rtype}", headers=c)
        assert r.json()["total"] == 0, rtype
    r = api.get(f"{FHIR}/Patient", headers=b)
    assert [e["resource"]["id"] for e in r.json()["entry"]] == [
        rec["patient"].split("/")[1]]
    assert api.get(f"{FHIR}/Patient", headers=c).json()["total"] == 0


def test_unassign_keeps_participated_access(api, admin, doctor):  # noqa: F811
    rec = recorded(api, admin)
    a_ref = "Practitioner/N10000000"
    assign(api, admin, rec["patient"], a_ref)
    assert assign(api, admin, rec["patient"], a_ref, False).status_code == 200
    for ref in rec.values():
        assert get(api, doctor, ref).status_code == 200, ref
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, rec["patient"], b_ref)
    own = open_session(api, b, rec["patient"], label="S002")
    assert own.status_code == 201, own.text
    assign(api, admin, rec["patient"], b_ref, False)
    assert get(api, b, own.json()["encounter"]).status_code == 200
    assert get(api, b, rec["patient"]).status_code == 200  # still a participant
    assert get(api, b, rec["encounter"]).status_code == 403  # A's visit
    assert get(api, b, rec["observation"]).status_code == 403


def test_assigned_doctor_opens_session(api, admin):  # noqa: F811
    register(api, admin)
    patient = new_patient(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    assert open_session(api, b, patient).status_code == 403
    assign(api, admin, patient, b_ref)
    r = open_session(api, b, patient)
    assert r.status_code == 201, r.text
    assert r.json()["practitioner"] == b_ref


def deactivate(api, rtype, ref, field, value):
    doc = res.get(api.conn, rtype, ref.split("/")[1])
    doc[field] = value
    res.put(api.conn, rtype, doc["id"], doc)


def test_session_refused_for_inactive_patient(api, admin):  # noqa: F811
    register(api, admin)
    patient = new_patient(api, admin)
    deactivate(api, "Patient", patient, "active", False)
    r = open_session(api, admin, patient)
    assert r.status_code == 409 and r.json()["resourceType"] == "OperationOutcome"


def test_session_refused_for_inactive_doctor(api, admin):  # noqa: F811
    register(api, admin)
    patient = new_patient(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, patient, b_ref)
    deactivate(api, "Practitioner", b_ref, "active", False)
    assert open_session(api, admin, patient, practitioner=b_ref).status_code == 409
    assert open_session(api, b, patient).status_code == 409


def test_session_refused_on_retired_board(api, admin):  # noqa: F811
    r = register(api, admin)
    patient = new_patient(api, admin)
    deactivate(api, "Device", r.json()["device"], "status", "inactive")
    assert open_session(api, admin, patient).status_code == 409


def test_assignment_endpoint_validates_and_audits(api, admin, doctor):  # noqa: F811
    patient = new_patient(api, admin)
    a_ref = "Practitioner/N10000000"
    pid = patient.split("/")[1]
    v1 = res.get_version(api.conn, "Patient", pid)
    for body, code in [
            ({"patient": "Patient/NOPE", "practitioner": a_ref}, 404),
            ({"patient": patient, "practitioner": "Practitioner/NOPE"}, 404),
            ({"patient": patient, "practitioner": "Patient/" + pid}, 400),
            ({"patient": "Practitioner/N10000000", "practitioner": a_ref}, 400),
            ({"patient": patient, "practitioner": a_ref, "assigned": "ya"}, 400)]:
        body.setdefault("assigned", True)
        r = api.post(f"{FHIR}/admin/assignments", headers=admin, json=body)
        assert r.status_code == code, (body, r.text)
        assert r.json()["resourceType"] == "OperationOutcome"
    assert assign(api, doctor, patient, a_ref).status_code == 403
    assert assign(api, admin, patient, a_ref).status_code == 200
    assert assign(api, admin, patient, a_ref).status_code == 200  # no duplicate
    doc = res.get(api.conn, "Patient", pid)
    assert doc["generalPractitioner"] == [{"reference": a_ref}]
    assert res.get_version(api.conn, "Patient", pid) == v1 + 1
    assert assign(api, admin, patient, a_ref, False).status_code == 200
    assert not res.get(api.conn, "Patient", pid).get("generalPractitioner")
    rows = audit.list(api.conn, action="assign") + audit.list(api.conn,
                                                              action="unassign")
    assert {(r["action"], r["target"], r["detail"]["practitioner"])
            for r in rows} == {("assign", patient, a_ref),
                               ("unassign", patient, a_ref)}


def test_general_practitioner_search(api, admin):  # noqa: F811
    p1, p2 = new_patient(api, admin, "S1"), new_patient(api, admin, "S2")
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, p1, b_ref)
    for who in (admin, b):
        r = api.get(f"{FHIR}/Patient?general-practitioner={b_ref}", headers=who)
        assert r.status_code == 200
        assert [e["resource"]["id"] for e in r.json().get("entry", [])] == [
            p1.split("/")[1]]
    assert p2  # unassigned patient never listed


def test_migrate_assignments_idempotent(api, admin, seeded):  # noqa: F811
    rec = recorded(api, admin)
    # a visit from before assignment existed: participant, not assigned
    assign(api, admin, rec["patient"], "Practitioner/N10000000", False)
    p = run_cli(["migrate-assignments"], seeded["env"])
    assert p.returncode == 0, p.stderr
    assert p.stdout.splitlines()[-1] == "added 1"
    doc = res.get(api.conn, "Patient", rec["patient"].split("/")[1])
    assert {"reference": "Practitioner/N10000000"} in doc["generalPractitioner"]
    p = run_cli(["migrate-assignments"], seeded["env"])
    assert p.returncode == 0 and p.stdout.strip() == "added 0"
