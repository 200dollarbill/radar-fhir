"""Final-review findings on the doctor workspace update paths (C-1, C-2, I-1,
I-2, I-3, M-3)."""
import copy

import pytest

from clinical_helpers import (FHIR, SEEDED_DOCTOR, SEEDED_PATIENT, assign,
                              create_visit, entry, finish_visit, make_doctor,
                              post_entry, start_visit)
from fhir_server.services.visits import CORRECTION_URL
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_rules_observation import comp, RAW_CODE, RAW_SYSTEM
from test_sessions_api import api, admin, doctor, new_patient  # noqa: F401


@pytest.fixture
def visit(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    return start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)


def put(api, who, doc):  # noqa: F811
    return api.put(f"{FHIR}/{doc['resourceType']}/{doc['id']}", headers=who, json=doc)


def enc_of(api, who, enc_id):  # noqa: F811
    return api.get(f"{FHIR}/Encounter/{enc_id}", headers=who).json()


# C-1 ------------------------------------------------------------------------
def test_vital_cannot_become_raw_chunk_after_finish(api, admin, doctor, visit):  # noqa: F811
    obs = post_entry(api, doctor, "vital", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    other = new_patient(api, admin, "S077")
    raw = copy.deepcopy(obs)
    for k in ("valueQuantity", "category", "performer"):
        raw.pop(k, None)
    raw["code"] = {"coding": [{"system": RAW_SYSTEM, "code": RAW_CODE}]}
    raw["component"] = [comp("i-voltage", "V"), comp("q-voltage", "V")]
    raw["subject"] = {"reference": other}
    r = put(api, doctor, raw)
    assert r.status_code in (400, 403, 409), r.text
    assert api.get(f"{FHIR}/Observation/{obs['id']}", headers=admin).json()["subject"] \
        == {"reference": SEEDED_PATIENT}


def test_vital_cannot_become_raw_chunk_while_open(api, admin, doctor, visit):  # noqa: F811
    obs = post_entry(api, doctor, "vital", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    raw = copy.deepcopy(obs)
    for k in ("valueQuantity", "category", "performer"):
        raw.pop(k, None)
    raw["code"] = {"coding": [{"system": RAW_SYSTEM, "code": RAW_CODE}]}
    raw["component"] = [comp("i-voltage", "V"), comp("q-voltage", "V")]
    assert put(api, doctor, raw).status_code == 400


# C-2 ------------------------------------------------------------------------
def test_visit_subject_cannot_change(api, admin, doctor, visit):  # noqa: F811
    other = new_patient(api, admin, "S078")
    enc = enc_of(api, doctor, visit)
    enc["subject"] = {"reference": other}
    assert put(api, doctor, enc).status_code == 400
    assert api.get(f"{FHIR}/{other}", headers=doctor).status_code == 403


def test_doctor_cannot_add_participants(api, admin, doctor, visit):  # noqa: F811
    b_ref, b = make_doctor(api, admin, "dr_b")
    enc = enc_of(api, doctor, visit)
    enc["participant"].append({"individual": {"reference": b_ref}})
    assert put(api, doctor, enc).status_code == 403
    assert api.get(f"{FHIR}/{SEEDED_PATIENT}", headers=b).status_code == 403


def test_doctor_cannot_create_visit_naming_another_doctor(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    b_ref, b = make_doctor(api, admin, "dr_b")
    r = create_visit(api, doctor, SEEDED_PATIENT, b_ref)
    assert r.status_code == 403, r.text
    assert api.get(f"{FHIR}/{SEEDED_PATIENT}", headers=b).status_code == 403


# I-1 ------------------------------------------------------------------------
def test_finished_visit_cannot_be_rewritten(api, doctor, visit):  # noqa: F811
    post_entry(api, doctor, "condition", SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    assert finish_visit(api, doctor, visit).status_code == 200
    enc = enc_of(api, doctor, visit)
    enc["reasonCode"] = [{"text": "DIUBAH DIAM-DIAM"}]
    enc["diagnosis"] = []
    assert put(api, doctor, enc).status_code == 409
    assert enc_of(api, doctor, visit)["diagnosis"]


def test_finish_changes_only_status_and_end(api, doctor, visit):  # noqa: F811
    enc = enc_of(api, doctor, visit)
    from clinical_helpers import now
    t = now()
    enc["status"] = "finished"
    enc["statusHistory"].append({"status": "finished", "period": {"start": t, "end": t}})
    enc["period"]["end"] = t
    enc["reasonCode"] = [{"text": "diubah saat selesai"}]
    assert put(api, doctor, enc).status_code == 409


def test_unassigned_participant_may_only_finish(api, admin, doctor, visit):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR, assigned=False)
    enc = enc_of(api, doctor, visit)
    enc["reasonCode"] = [{"text": "ubah"}]
    assert put(api, doctor, enc).status_code == 403
    assert finish_visit(api, doctor, visit).status_code == 200


# I-2 ------------------------------------------------------------------------
def test_entry_on_arrived_visit_says_not_started(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    enc = create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR).json()
    r = post_entry(api, doctor, "advice", SEEDED_PATIENT, enc["id"], SEEDED_DOCTOR)
    assert r.status_code == 409
    assert "belum dimulai" in r.json()["issue"][0]["details"]["text"]


# I-3 ------------------------------------------------------------------------
def test_correction_link_frozen_on_update(api, doctor, visit):  # noqa: F811
    cp = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    cp["extension"] = [{"url": CORRECTION_URL,
                        "valueReference": {"reference": f"Encounter/{visit}"}}]
    assert put(api, doctor, cp).status_code == 400


# M-3 (re-graded Important) --------------------------------------------------
def test_correction_target_must_be_doctor_entry(api, doctor, visit):  # noqa: F811
    from fhir_server.repositories import resources as res
    res.put(api.conn, "Observation", "raw-1", {
        "resourceType": "Observation", "id": "raw-1", "status": "final",
        "code": {"coding": [{"system": RAW_SYSTEM, "code": RAW_CODE}]},
        "subject": {"reference": SEEDED_PATIENT},
        "encounter": {"reference": f"Encounter/{visit}"}})
    assert finish_visit(api, doctor, visit).status_code == 200
    rt, body = entry("vital", SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    body["extension"] = [{"url": CORRECTION_URL,
                          "valueReference": {"reference": "Observation/raw-1"}}]
    assert api.post(f"{FHIR}/{rt}", headers=doctor, json=body).status_code == 400
