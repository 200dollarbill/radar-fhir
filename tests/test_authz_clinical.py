"""Authorization for the doctor's entries; care link closed (D15 to D19)."""
import pytest

from clinical_helpers import (FHIR, KINDS, SEEDED_DOCTOR, SEEDED_PATIENT,
                              TYPE_OF, assign, create_visit, entry, make_doctor,
                              mark_error, post_entry, start_visit)
from fhir_server.repositories import resources as res
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, doctor, login, new_patient  # noqa: F401


@pytest.fixture
def patient_login(api):  # noqa: F811
    return login(api, "patient", "patient-pw")


@pytest.fixture
def visit(api, admin, doctor):  # noqa: F811
    """The seeded patient, assigned to the seeded doctor, with an open visit."""
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    return start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)


def test_unassigned_doctor_cannot_open_visit(api, doctor):  # noqa: F811
    r = create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    assert r.status_code == 403, r.text
    assert "tidak ditugaskan" in r.json()["issue"][0]["details"]["text"]


def test_assigned_doctor_opens_visit(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    r = create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    assert r.status_code == 201, r.text


def test_inactive_doctor_cannot_open_visit(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    prac = res.get(api.conn, "Practitioner", SEEDED_DOCTOR.split("/")[1])
    prac["active"] = False
    res.put(api.conn, "Practitioner", prac["id"], prac)
    r = create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    assert r.status_code == 403, r.text


@pytest.mark.parametrize("kind", KINDS)
def test_entry_needs_participant_and_author(api, admin, doctor, visit, kind):  # noqa: F811
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, SEEDED_PATIENT, b_ref)
    # assigned doctor B writing on A's visit
    r = post_entry(api, b, kind, SEEDED_PATIENT, visit, b_ref)
    assert r.status_code == 403, r.text
    # A naming B as author
    r = post_entry(api, doctor, kind, SEEDED_PATIENT, visit, b_ref)
    assert r.status_code == 403, r.text
    r = post_entry(api, doctor, kind, SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    assert r.status_code == 201, r.text


def test_unassigned_mid_visit_reads_not_writes(api, admin, doctor, visit):  # noqa: F811
    r = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    assert r.status_code == 201, r.text
    advice = r.json()
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR, assigned=False)
    r = post_entry(api, doctor, "note", SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    assert r.status_code == 403, r.text
    advice["description"] = "Ubah"
    r = api.put(f"{FHIR}/CarePlan/{advice['id']}", headers=doctor, json=advice)
    assert r.status_code == 403, r.text
    assert api.get(f"{FHIR}/CarePlan/{advice['id']}", headers=doctor).status_code == 200
    assert api.get(f"{FHIR}/Encounter/{visit}", headers=doctor).status_code == 200


def test_past_participant_reads_only_their_visits(api, admin, doctor, visit):  # noqa: F811
    mine = post_entry(api, doctor, "condition", SEEDED_PATIENT, visit,
                      SEEDED_DOCTOR).json()
    b_ref, b = make_doctor(api, admin, "dr_b")
    assign(api, admin, SEEDED_PATIENT, b_ref)
    b_visit = start_visit(api, b, SEEDED_PATIENT, b_ref)
    theirs = post_entry(api, b, "condition", SEEDED_PATIENT, b_visit, b_ref).json()
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR, assigned=False)
    assert api.get(f"{FHIR}/Condition/{mine['id']}", headers=doctor).status_code == 200
    assert api.get(f"{FHIR}/Condition/{theirs['id']}", headers=doctor).status_code == 403
    r = api.get(f"{FHIR}/Condition", params={"subject": SEEDED_PATIENT}, headers=doctor)
    assert r.status_code == 200, r.text
    assert [e["resource"]["id"] for e in r.json().get("entry", [])] == [mine["id"]]


def test_patient_reads_plan_not_diagnosis(api, admin, doctor, visit,  # noqa: F811
                                          patient_login):
    ids = {}
    for kind in KINDS:
        r = post_entry(api, doctor, kind, SEEDED_PATIENT, visit, SEEDED_DOCTOR)
        assert r.status_code == 201, r.text
        ids[kind] = r.json()["id"]
    for kind, want in (("prescription", 200), ("advice", 200),
                       ("condition", 403), ("note", 403)):
        r = api.get(f"{FHIR}/{TYPE_OF[kind]}/{ids[kind]}", headers=patient_login)
        assert r.status_code == want, (kind, r.text)
    other = new_patient(api, admin, "S009")
    assign(api, admin, other, SEEDED_DOCTOR)
    v2 = start_visit(api, doctor, other, SEEDED_DOCTOR)
    cp = post_entry(api, doctor, "advice", other, v2, SEEDED_DOCTOR).json()
    assert api.get(f"{FHIR}/CarePlan/{cp['id']}",
                   headers=patient_login).status_code == 403


def test_patient_search_hides_diagnosis_and_errors(api, admin, doctor, visit,  # noqa: F811
                                                   patient_login):
    kept = post_entry(api, doctor, "prescription", SEEDED_PATIENT, visit,
                      SEEDED_DOCTOR).json()
    wrong = post_entry(api, doctor, "prescription", SEEDED_PATIENT, visit,
                       SEEDED_DOCTOR).json()
    res.put(api.conn, "MedicationRequest", wrong["id"], mark_error(wrong))
    for rt in ("Condition", "ClinicalImpression"):
        r = api.get(f"{FHIR}/{rt}", params={"subject": SEEDED_PATIENT},
                    headers=patient_login)
        assert r.status_code == 403, (rt, r.text)
    r = api.get(f"{FHIR}/MedicationRequest", headers=patient_login)
    assert r.status_code == 200, r.text
    assert [e["resource"]["id"] for e in r.json()["entry"]] == [kept["id"]]
    assert api.get(f"{FHIR}/MedicationRequest/{wrong['id']}",
                   headers=patient_login).status_code == 403


def test_doctor_cannot_delete_entries(api, doctor, visit):  # noqa: F811
    r = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    assert api.delete(f"{FHIR}/CarePlan/{r.json()['id']}",
                      headers=doctor).status_code == 403


def test_doctor_search_entry_types_by_encounter(api, doctor, visit):  # noqa: F811
    for kind in KINDS:
        post_entry(api, doctor, kind, SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    for kind in KINDS:
        rt = TYPE_OF[kind]
        r = api.get(f"{FHIR}/{rt}", params={"encounter": f"Encounter/{visit}"},
                    headers=doctor)
        assert r.status_code == 200, (rt, r.text)
        assert r.json()["total"] == 1, rt


def test_entry_body_helper_matches_type():
    for kind in KINDS:
        assert entry(kind, "Patient/x", "e", "Practitioner/y")[0] == TYPE_OF[kind]


def test_observation_search_by_category(api, doctor, visit):  # noqa: F811
    """The patient page fetches vital signs in one call, without raw chunks."""
    post_entry(api, doctor, "vital", SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    for value in ("vital-signs",
                  "http://terminology.hl7.org/CodeSystem/observation-category|vital-signs"):
        r = api.get(f"{FHIR}/Observation", headers=doctor,
                    params={"subject": SEEDED_PATIENT, "category": value})
        assert r.status_code == 200, r.text
        assert r.json()["total"] == 1
    r = api.get(f"{FHIR}/Observation", headers=doctor,
                params={"subject": SEEDED_PATIENT, "category": "laboratory"})
    assert r.json()["total"] == 0


def test_doctor_reads_master_data(api, doctor):  # noqa: F811
    """Regression (Task 4): the visit check applies to clinical types only."""
    for ref in (SEEDED_DOCTOR,
                f"Organization/{res.list(api.conn, 'Organization')[0]['id']}",
                f"Location/{res.list(api.conn, 'Location')[0]['id']}"):
        r = api.get(f"{FHIR}/{ref}", headers=doctor)
        assert r.status_code == 200, (ref, r.text)
