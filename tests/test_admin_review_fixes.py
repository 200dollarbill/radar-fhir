"""Final review findings on feat/admin-dashboard (2026-12-01)."""
import pytest

from fhir_server.repositories import resources as res
from test_admin_people import form, make_patient, text
from test_assignment import make_doctor
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin  # noqa: F401

A = "/fhir-r4/v1/admin"
NIK = "https://fhir.kemkes.go.id/id/nik"


def test_patient_with_disabled_doctor_stays_editable(api, admin):  # noqa: F811
    b_ref, _ = make_doctor(api, admin, "dr_b")
    doc = make_patient(api, admin, doctors=[b_ref])
    api.post(f"{A}/doctors/{b_ref.split('/')[1]}/active", headers=admin,
             json={"active": False})
    v = res.get_version(api.conn, "Patient", doc["id"])
    r = api.put(f"{A}/patients/{doc['id']}", headers=admin,
                json=form(name="Ani Baru", doctors=[b_ref], version=v))
    assert r.status_code == 200, r.text
    assert r.json()["generalPractitioner"] == [{"reference": b_ref}]
    # a newly ticked inactive doctor is still refused
    c_ref, _ = make_doctor(api, admin, "dr_c")
    api.post(f"{A}/doctors/{c_ref.split('/')[1]}/active", headers=admin,
             json={"active": False})
    r = api.put(f"{A}/patients/{doc['id']}", headers=admin,
                json=form(doctors=[b_ref, c_ref], version=v + 1))
    assert r.status_code == 409


@pytest.mark.parametrize("identifier", [
    [{"system": NIK, "value": 9900111122223333}],
    ["x"],
    {"system": NIK, "value": "9900111122223333"},
    [{"system": NIK, "value": None}],
])
def test_malformed_identifier_is_400_not_500(api, admin, identifier):  # noqa: F811
    body = {k: v for k, v in res.get(api.conn, "Patient", "P10000000001").items()
            if k != "id"}
    body["identifier"] = identifier
    r = api.post("/fhir-r4/v1/Patient", headers=admin, json=body)
    assert r.status_code == 400, r.text
    assert r.json()["resourceType"] == "OperationOutcome"


def test_non_ascii_digits_refused(api, admin):  # noqa: F811
    wide = "9900１２３４５６７８９０１２"
    r = api.post(f"{A}/patients", headers=admin, json=form(nik=wide))
    assert r.status_code == 400 and "angka" in text(r)
    body = {k: v for k, v in res.get(api.conn, "Patient", "P10000000001").items()
            if k != "id"}
    body["identifier"] = [{"system": NIK, "value": wide}]
    assert api.post("/fhir-r4/v1/Patient", headers=admin, json=body).status_code == 400
