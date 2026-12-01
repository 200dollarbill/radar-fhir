"""Admin dashboard: rules across patients, doctors and assignment."""
from fhir_server.repositories import resources as res
from test_admin_people import make_patient
from test_assignment import assign, make_doctor, recorded
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, new_patient, open_session, register  # noqa: F401

A = "/fhir-r4/v1/admin"


def active(api, admin, kind, rid, value):  # noqa: F811
    r = api.post(f"{A}/{kind}/{rid}/active", headers=admin, json={"active": value})
    assert r.status_code == 200, r.text


def test_enable_patient_with_disabled_doctor(api, admin):  # noqa: F811
    register(api, admin)
    b_ref, _ = make_doctor(api, admin, "dr_b")
    doc = make_patient(api, admin, doctors=[b_ref])
    pid, bid = doc["id"], b_ref.split("/")[1]
    active(api, admin, "patients", pid, False)
    active(api, admin, "doctors", bid, False)
    active(api, admin, "patients", pid, True)
    patient = api.get(f"/fhir-r4/v1/Patient/{pid}", headers=admin).json()
    assert patient["generalPractitioner"] == [{"reference": b_ref}]  # still listed
    prac = api.get(f"/fhir-r4/v1/{b_ref}", headers=admin).json()
    assert prac["active"] is False  # the page marks it inactive from this
    r = open_session(api, admin, f"Patient/{pid}", practitioner=b_ref)
    assert r.status_code == 409


def test_disabled_patient_hidden_from_doctor_home_search_but_history_kept(api, admin):  # noqa: F811
    rec = recorded(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, rec["patient"], b_ref)
    other = make_patient(api, admin, doctors=[b_ref])
    q = f"/fhir-r4/v1/Patient?general-practitioner={b_ref}"
    ids = lambda r: sorted(e["resource"]["id"] for e in r.json().get("entry", []))  # noqa: E731
    assert len(ids(api.get(q, headers=b))) == 2
    active(api, admin, "patients", rec["patient"].split("/")[1], False)
    assert ids(api.get(q, headers=b)) == [other["id"]]
    hidden = api.get(q + "&active=false", headers=b)
    assert ids(hidden) == [rec["patient"].split("/")[1]]
    for ref in rec.values():  # history still readable
        assert api.get(f"/fhir-r4/v1/{ref}", headers=b).status_code == 200
    r = api.get(f"/fhir-r4/v1/Observation?subject={rec['patient']}", headers=b)
    assert r.json()["total"] == 1
    # the admin's search is not filtered by default
    assert len(ids(api.get(q, headers=admin))) == 2
    assert ids(api.get(q + "&active=true", headers=admin)) == [other["id"]]


def test_reassign_after_disable(api, admin):  # noqa: F811
    b_ref, _ = make_doctor(api, admin, "dr_b")
    c_ref, c = make_doctor(api, admin, "dr_c")
    doc = make_patient(api, admin, doctors=[b_ref])
    patient = f"Patient/{doc['id']}"
    active(api, admin, "doctors", b_ref.split("/")[1], False)
    assert assign(api, admin, patient, c_ref).status_code == 200
    assert assign(api, admin, patient, b_ref, False).status_code == 200
    stored = res.get(api.conn, "Patient", doc["id"])
    assert stored["generalPractitioner"] == [{"reference": c_ref}]
    r = assign(api, admin, patient, b_ref)  # an inactive doctor is not assigned
    assert r.status_code == 409
    assert api.get(f"/fhir-r4/v1/{patient}", headers=c).status_code == 200
