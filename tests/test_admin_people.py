"""Admin dashboard: patients and doctors (spec A1 to A5, A10)."""
import pytest

from fhir_server.repositories import accounts, audit
from fhir_server.repositories import resources as res
from test_assignment import PW, assign, make_doctor, recorded
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, login  # noqa: F401

A = "/fhir-r4/v1/admin"
NIK = "https://fhir.kemkes.go.id/id/nik"


def form(**kw):
    return {"name": "Ani Lestari", "nik": "9900123456789012", "gender": "female",
            "birth_date": "1991-03-04", **kw}


def nik_of(doc):
    return next(i["value"] for i in doc["identifier"] if i["system"] == NIK)


def text(r):
    return r.json()["issue"][0]["details"]["text"]


def make_patient(api, admin, **kw):  # noqa: F811
    r = api.post(f"{A}/patients", headers=admin, json=form(**kw))
    assert r.status_code == 201, r.text
    return r.json()


def test_create_patient_minimal_form_passes_validation(api, admin):  # noqa: F811
    doc = make_patient(api, admin)
    stored = res.get(api.conn, "Patient", doc["id"])
    assert stored["name"][0]["text"] == "Ani Lestari"
    assert nik_of(stored) == "9900123456789012"
    assert stored["gender"] == "female" and stored["birthDate"] == "1991-03-04"
    assert stored["multipleBirthBoolean"] is False
    assert stored["address"][0]["city"] == "Jakarta Pusat"
    assert stored["active"] is True
    assert doc["meta"]["versionId"] == "1"
    doc2 = make_patient(api, admin, nik="9900123456789013", city="Bandung",
                        doctors=["Practitioner/N10000000"])
    stored2 = res.get(api.conn, "Patient", doc2["id"])
    assert stored2["address"][0]["city"] == "Bandung"
    assert stored2["generalPractitioner"] == [{"reference": "Practitioner/N10000000"}]


def test_create_doctor_with_specialty(api, admin):  # noqa: F811
    r = api.post(f"{A}/doctors", headers=admin,
                 json={"name": "dr. Budi", "nik": "9900765432109876",
                       "gender": "male", "specialty": "Sp.JP"})
    assert r.status_code == 201, r.text
    stored = res.get(api.conn, "Practitioner", r.json()["id"])
    assert stored["name"][0] == {"use": "official", "text": "dr. Budi",
                                 "suffix": ["Sp.JP"]}
    assert stored["active"] is True and stored["gender"] == "male"
    r = api.post(f"{A}/doctors", headers=admin,
                 json={"name": "dr. Lain", "nik": "9900765432109876",
                       "gender": "male"})
    assert r.status_code == 409 and "NIK" in text(r)


@pytest.mark.parametrize("nik, words", [
    ("9900 1234 5678 9012", "angka"),
    ("990012345678901", "16"),
    ("3175061001900077", "9900"),
    ("", "NIK"),
])
def test_nik_rule_messages(api, admin, nik, words):  # noqa: F811
    for path, body in ((f"{A}/patients", form(nik=nik)),
                       (f"{A}/doctors", {"name": "dr. X", "nik": nik,
                                         "gender": "male"})):
        r = api.post(path, headers=admin, json=body)
        assert r.status_code == 400, (path, r.text)
        assert r.json()["resourceType"] == "OperationOutcome"
        assert words in text(r), (path, text(r))


def test_nik_rule_on_the_fhir_api(api, admin):  # noqa: F811
    seeded_doc = res.get(api.conn, "Patient", "P10000000001")
    body = {k: v for k, v in seeded_doc.items() if k != "id"}
    body["identifier"] = [{"use": "official", "system": NIK,
                           "value": "3175061001900077"}]
    r = api.post("/fhir-r4/v1/Patient", headers=admin, json=body)
    assert r.status_code == 400 and "9900" in text(r)
    body["identifier"][0]["value"] = "9900111122223333"
    assert api.post("/fhir-r4/v1/Patient", headers=admin, json=body).status_code == 201
    # a seeded record keeps its real-looking NIK and stays editable
    r = api.put("/fhir-r4/v1/Patient/P10000000001", headers=admin,
                json={**seeded_doc, "birthDate": "1990-02-15"})
    assert r.status_code == 200, r.text
    changed = {**seeded_doc, "identifier": [{"use": "official", "system": NIK,
                                             "value": "3175061001900002"}]}
    r = api.put("/fhir-r4/v1/Patient/P10000000001", headers=admin, json=changed)
    assert r.status_code == 400 and "9900" in text(r)
    prac = {"resourceType": "Practitioner", "name": [{"text": "dr. Y"}],
            "identifier": [{"system": NIK, "value": "3175061001900088"}]}
    r = api.post("/fhir-r4/v1/Practitioner", headers=admin, json=prac)
    assert r.status_code == 400 and "9900" in text(r)


def test_seeded_patient_edit_through_dashboard_keeps_nik(api, admin):  # noqa: F811
    v = res.get_version(api.conn, "Patient", "P10000000001")
    r = api.put(f"{A}/patients/P10000000001", headers=admin,
                json=form(name="Budi S.", nik="3175061001900001",
                          gender="male", birth_date="1990-02-14", version=v))
    assert r.status_code == 200, r.text
    stored = res.get(api.conn, "Patient", "P10000000001")
    assert stored["name"][0]["text"] == "Budi S."
    assert stored["address"][0]["line"] == ["Jl. Melati No. 1"]  # kept


def test_update_with_stale_version_conflicts(api, admin):  # noqa: F811
    doc = make_patient(api, admin)
    r = api.put(f"{A}/patients/{doc['id']}", headers=admin,
                json=form(name="Ani L.", version=1))
    assert r.status_code == 200 and r.json()["meta"]["versionId"] == "2"
    r = api.put(f"{A}/patients/{doc['id']}", headers=admin,
                json=form(name="Ani Lama", version=1))
    assert r.status_code == 409
    assert "diubah" in text(r)
    assert res.get(api.conn, "Patient", doc["id"])["name"][0]["text"] == "Ani L."
    r = api.put(f"{A}/patients/{doc['id']}", headers=admin,
                json=form(name="Ani X"))
    assert r.status_code == 400  # version is required


def add_login(api, admin, username, role, ref):  # noqa: F811
    r = api.post(f"{A}/accounts", headers=admin,
                 json={"username": username, "password": PW, "role": role,
                       "ref": ref})
    assert r.status_code == 201, r.text


def test_disable_patient_disables_account_and_keeps_recordings(api, admin):  # noqa: F811
    rec = recorded(api, admin)
    pid = rec["patient"].split("/")[1]
    add_login(api, admin, "pas_r", "patient", rec["patient"])
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, rec["patient"], b_ref)
    r = api.post(f"{A}/patients/{pid}/active", headers=admin, json={"active": False})
    assert r.status_code == 200, r.text
    assert res.get(api.conn, "Patient", pid)["active"] is False
    assert not accounts.get_by_username(api.conn, "pas_r")
    for who in (admin, b):
        assert api.get(f"/fhir-r4/v1/{rec['observation']}", headers=who).status_code == 200
        assert api.get(f"/fhir-r4/v1/{rec['patient']}", headers=who).status_code == 200


def test_enable_does_not_enable_account(api, admin):  # noqa: F811
    doc = make_patient(api, admin)
    add_login(api, admin, "pas_e", "patient", f"Patient/{doc['id']}")
    api.post(f"{A}/patients/{doc['id']}/active", headers=admin, json={"active": False})
    r = api.post(f"{A}/patients/{doc['id']}/active", headers=admin, json={"active": True})
    assert r.status_code == 200
    assert res.get(api.conn, "Patient", doc["id"])["active"] is True
    assert not accounts.get_by_username(api.conn, "pas_e")


def test_disable_doctor_refused_with_open_session(api, admin):  # noqa: F811
    from test_sessions_api import new_patient, open_session, register
    register(api, admin)
    b_ref, b = make_doctor(api, admin, "dr_b")
    patient = new_patient(api, admin)
    assign(api, admin, patient, b_ref)
    sess = open_session(api, b, patient, label="OPEN1")
    assert sess.status_code == 201
    bid = b_ref.split("/")[1]
    r = api.post(f"{A}/doctors/{bid}/active", headers=admin, json={"active": False})
    assert r.status_code == 409 and "OPEN1" in text(r)
    api.post(f"/api/sessions/{sess.json()['id']}/end", headers=admin)
    r = api.post(f"{A}/doctors/{bid}/active", headers=admin, json={"active": False})
    assert r.status_code == 200


def test_disable_doctor_disables_account(api, admin):  # noqa: F811
    b_ref, b = make_doctor(api, admin, "dr_b")
    bid = b_ref.split("/")[1]
    api.post(f"{A}/doctors/{bid}/active", headers=admin, json={"active": False})
    assert res.get(api.conn, "Practitioner", bid)["active"] is False
    assert not accounts.get_by_username(api.conn, "dr_b")
    assert api.get("/api/sessions", headers=b).status_code == 401


def test_doctor_cannot_use_people_api(api, admin):  # noqa: F811
    _, b = make_doctor(api, admin, "dr_b")
    assert api.post(f"{A}/patients", headers=b, json=form()).status_code == 403
    assert api.post(f"{A}/doctors", headers=b,
                    json={"name": "x", "nik": "9900123412341234",
                          "gender": "male"}).status_code == 403


def test_each_action_one_audit_row(api, admin):  # noqa: F811
    doc = make_patient(api, admin)
    pid = doc["id"]
    api.put(f"{A}/patients/{pid}", headers=admin, json=form(name="Ani 2", version=1))
    api.post(f"{A}/patients/{pid}/active", headers=admin, json={"active": False})
    api.post(f"{A}/patients/{pid}/active", headers=admin, json={"active": True})
    r = api.post(f"{A}/doctors", headers=admin,
                 json={"name": "dr. C", "nik": "9900222233334444", "gender": "male"})
    did = r.json()["id"]
    api.put(f"{A}/doctors/{did}", headers=admin,
            json={"name": "dr. C2", "nik": "9900222233334444", "gender": "male",
                  "version": 1})
    api.post(f"{A}/doctors/{did}/active", headers=admin, json={"active": False})
    api.post(f"{A}/doctors/{did}/active", headers=admin, json={"active": True})
    rows = audit.list(api.conn, limit=200)
    for action, target in [("patient_create", f"Patient/{pid}"),
                           ("patient_update", f"Patient/{pid}"),
                           ("patient_disable", f"Patient/{pid}"),
                           ("patient_enable", f"Patient/{pid}"),
                           ("doctor_create", f"Practitioner/{did}"),
                           ("doctor_update", f"Practitioner/{did}"),
                           ("doctor_disable", f"Practitioner/{did}"),
                           ("doctor_enable", f"Practitioner/{did}")]:
        found = [r for r in rows if r["action"] == action]
        assert len(found) == 1, (action, found)
        assert found[0]["target"] == target and found[0]["actor"] == "admin"
    # the FHIR writes underneath are not logged a second time
    assert not [r for r in rows if r["action"] in ("create", "update")]
