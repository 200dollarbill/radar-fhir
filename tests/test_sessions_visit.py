"""Board sessions join the doctor's open visit; ending one keeps the visit
open (doctor workspace D22)."""
from clinical_helpers import (FHIR, SEEDED_DOCTOR, assign, create_visit,
                              finish_visit, make_doctor, start_visit)
from fhir_server.repositories import resources as res
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import (KEY_B, api, admin, doctor,  # noqa: F401
                               new_patient, open_session, register)


def _enc(api, ref):  # noqa: F811
    return res.get(api.conn, "Encounter", ref.split("/")[1])


def _assigned_patient(api, admin, label="S001"):  # noqa: F811
    register(api, admin)
    patient = new_patient(api, admin, label)
    assign(api, admin, patient, SEEDED_DOCTOR)
    return patient


def test_session_joins_open_visit(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    visit = start_visit(api, doctor, patient, SEEDED_DOCTOR)
    r = open_session(api, doctor, patient)
    assert r.status_code == 201, r.text
    assert r.json()["encounter"] == f"Encounter/{visit}"


def test_session_opens_visit_when_none(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    r = open_session(api, doctor, patient)
    assert r.status_code == 201, r.text
    assert _enc(api, r.json()["encounter"])["status"] == "in-progress"


def test_session_advances_arrived_visit(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    arrived = create_visit(api, doctor, patient, SEEDED_DOCTOR).json()["id"]
    r = open_session(api, doctor, patient)
    assert r.status_code == 201, r.text
    assert r.json()["encounter"] == f"Encounter/{arrived}"
    assert _enc(api, r.json()["encounter"])["status"] == "in-progress"


def test_end_session_keeps_visit_open(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    sess = open_session(api, doctor, patient).json()
    r = api.post(f"/api/sessions/{sess['id']}/end", headers=doctor)
    assert r.status_code == 200, r.text
    assert _enc(api, sess["encounter"])["status"] == "in-progress"
    r = finish_visit(api, doctor, sess["encounter"].split("/")[1])
    assert r.status_code == 200, r.text


def test_two_sessions_same_visit(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    register(api, admin, serial="SIM-00000001", key=KEY_B)
    first = open_session(api, doctor, patient).json()
    api.post(f"/api/sessions/{first['id']}/end", headers=doctor)
    second = open_session(api, doctor, patient, serial="SIM-00000001", label="S002")
    assert second.status_code == 201, second.text
    assert second.json()["encounter"] == first["encounter"]


def test_admin_session_joins_named_doctors_visit(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    visit = start_visit(api, doctor, patient, SEEDED_DOCTOR)
    r = open_session(api, admin, patient, practitioner=SEEDED_DOCTOR)
    assert r.status_code == 201, r.text
    assert r.json()["encounter"] == f"Encounter/{visit}"


def test_unassigned_past_participant_cannot_open_session(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    visit = start_visit(api, doctor, patient, SEEDED_DOCTOR)
    assert finish_visit(api, doctor, visit).status_code == 200
    assign(api, admin, patient, SEEDED_DOCTOR, assigned=False)
    assert open_session(api, doctor, patient).status_code == 403


def test_other_doctors_visit_not_joined(api, admin, doctor):  # noqa: F811
    patient = _assigned_patient(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, patient, b_ref)
    b_visit = start_visit(api, b, patient, b_ref)
    r = open_session(api, doctor, patient)
    assert r.status_code == 201, r.text
    assert r.json()["encounter"] != f"Encounter/{b_visit}"
    assert api.get(f"{FHIR}/{r.json()['encounter']}", headers=doctor).status_code == 200
