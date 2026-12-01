"""Visit rules: one open visit, lock, salah input, corrections, finish
(doctor workspace D2, D8, D10 to D12, D20, D21)."""
import copy

import pytest

from clinical_helpers import (FHIR, KINDS, SEEDED_DOCTOR, SEEDED_PATIENT,
                              TYPE_OF, assign, create_visit, entry,
                              finish_visit, mark_error, now, post_entry,
                              start_visit)
from fhir_server.repositories import audit
from fhir_server.repositories import boards as boards_repo
from fhir_server.services.visits import CORRECTION_URL
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import (BOARD, KEY_A, api, admin, board_key,  # noqa: F401
                               chunk_for, doctor, open_session, register)


@pytest.fixture
def visit(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    return start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)


def text(r):
    return r.json()["issue"][0]["details"]["text"]


def correction(kind, enc_id, original_ref):
    rt, body = entry(kind, SEEDED_PATIENT, enc_id, SEEDED_DOCTOR)
    body["extension"] = [{"url": CORRECTION_URL,
                          "valueReference": {"reference": original_ref}}]
    return rt, body


def put(api, who, doc):  # noqa: F811
    return api.put(f"{FHIR}/{doc['resourceType']}/{doc['id']}", headers=who,
                   json=doc)


def test_second_open_visit_refused(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    r = create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)  # stays arrived
    assert r.status_code == 201, r.text
    r = create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    assert r.status_code == 409, r.text
    assert r.json()["issue"][0]["code"] == "business-rule"
    assert "kunjungan terbuka" in text(r)


def test_new_visit_after_finish_allowed(api, doctor, visit):  # noqa: F811
    assert finish_visit(api, doctor, visit).status_code == 200
    assert create_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR).status_code == 201


def test_edit_while_open(api, doctor, visit):  # noqa: F811
    cp = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    cp["description"] = "Kurangi garam dan gula."
    assert put(api, doctor, cp).status_code == 200
    h = api.get(f"{FHIR}/CarePlan/{cp['id']}/_history", headers=doctor).json()
    assert h["total"] == 2


def test_update_cannot_move_entry(api, admin, doctor, visit):  # noqa: F811
    cp = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    other = start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    moved = copy.deepcopy(cp)
    moved["encounter"] = {"reference": f"Encounter/{other}"}
    r = put(api, doctor, moved)
    assert r.status_code == 400, r.text


@pytest.mark.parametrize("kind", KINDS)
def test_entry_on_finished_visit_refused(api, doctor, visit, kind):  # noqa: F811
    assert finish_visit(api, doctor, visit).status_code == 200
    r = post_entry(api, doctor, kind, SEEDED_PATIENT, visit, SEEDED_DOCTOR)
    assert r.status_code == 409, r.text
    assert "Salah input atau Koreksi" in text(r)


@pytest.mark.parametrize("kind", KINDS)
def test_edit_after_finish_refused(api, doctor, visit, kind):  # noqa: F811
    doc = post_entry(api, doctor, kind, SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    changed = copy.deepcopy(doc)
    changed["subject"]["display"] = "x"
    r = put(api, doctor, changed)
    assert r.status_code == 409, r.text


@pytest.mark.parametrize("kind", KINDS)
def test_salah_input_after_finish(api, doctor, visit, kind):  # noqa: F811
    doc = post_entry(api, doctor, kind, SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    r = put(api, doctor, mark_error(doc))
    assert r.status_code == 200, r.text


def test_salah_input_is_final(api, doctor, visit):  # noqa: F811
    doc = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    wrong = put(api, doctor, mark_error(doc)).json()
    back = copy.deepcopy(wrong)
    back["status"] = "active"
    assert put(api, doctor, back).status_code == 409
    assert put(api, doctor, wrong).status_code == 409


def test_correction_on_finished_visit(api, doctor, visit):  # noqa: F811
    doc = post_entry(api, doctor, "prescription", SEEDED_PATIENT, visit,
                     SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    rt, body = correction("prescription", visit, f"MedicationRequest/{doc['id']}")
    r = api.post(f"{FHIR}/{rt}", headers=doctor, json=body)
    assert r.status_code == 201, r.text


def test_correction_target_other_visit_refused(api, doctor, visit):  # noqa: F811
    doc = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    assert finish_visit(api, doctor, visit).status_code == 200
    second = start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    rt, body = correction("advice", second, f"CarePlan/{doc['id']}")
    r = api.post(f"{FHIR}/{rt}", headers=doctor, json=body)
    assert r.status_code == 400, r.text
    assert "correction-of" in r.json()["issue"][0]["expression"][0]


def test_correction_target_other_type_refused(api, doctor, visit):  # noqa: F811
    doc = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    rt, body = correction("note", visit, f"CarePlan/{doc['id']}")
    assert api.post(f"{FHIR}/{rt}", headers=doctor, json=body).status_code == 400


def test_correction_target_missing_refused(api, doctor, visit):  # noqa: F811
    rt, body = correction("note", visit, "ClinicalImpression/nope")
    assert api.post(f"{FHIR}/{rt}", headers=doctor, json=body).status_code == 400


def test_two_correction_extensions_refused(api, doctor, visit):  # noqa: F811
    doc = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    rt, body = correction("advice", visit, f"CarePlan/{doc['id']}")
    body["extension"] = body["extension"] * 2
    assert api.post(f"{FHIR}/{rt}", headers=doctor, json=body).status_code == 400


def test_entry_subject_must_match_visit(api, admin, doctor, visit):  # noqa: F811
    from test_sessions_api import new_patient
    other = new_patient(api, admin, "S007")
    assign(api, admin, other, SEEDED_DOCTOR)
    r = post_entry(api, doctor, "advice", other, visit, SEEDED_DOCTOR)
    assert r.status_code == 400, r.text


def _diagnosis(api, who, enc_id):  # noqa: F811
    enc = api.get(f"{FHIR}/Encounter/{enc_id}", headers=who).json()
    return [(d["condition"]["reference"], d["rank"]) for d in enc.get("diagnosis", [])]


def test_finish_writes_diagnosis(api, doctor, visit):  # noqa: F811
    a = post_entry(api, doctor, "condition", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    b = post_entry(api, doctor, "condition", SEEDED_PATIENT, visit, SEEDED_DOCTOR,
                   code="I48").json()
    assert finish_visit(api, doctor, visit).status_code == 200
    assert _diagnosis(api, doctor, visit) == [(f"Condition/{a['id']}", 1),
                                             (f"Condition/{b['id']}", 2)]


def test_error_on_finished_condition_refreshes_diagnosis(api, doctor, visit):  # noqa: F811
    a = post_entry(api, doctor, "condition", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    b = post_entry(api, doctor, "condition", SEEDED_PATIENT, visit, SEEDED_DOCTOR,
                   code="I48").json()
    assert finish_visit(api, doctor, visit).status_code == 200
    assert put(api, doctor, mark_error(a)).status_code == 200
    assert _diagnosis(api, doctor, visit) == [(f"Condition/{b['id']}", 1)]
    rt, body = correction("condition", visit, f"Condition/{a['id']}")
    c = api.post(f"{FHIR}/{rt}", headers=doctor, json=body)
    assert c.status_code == 201, c.text
    assert _diagnosis(api, doctor, visit) == [(f"Condition/{b['id']}", 1),
                                             (f"Condition/{c.json()['id']}", 2)]


def test_finish_refused_with_open_session(api, doctor, visit):  # noqa: F811
    boards_repo.start_session(api.conn, serial=BOARD, device_id="dev-x",
                              patient_ref=SEEDED_PATIENT,
                              encounter_ref=f"Encounter/{visit}",
                              practitioner_ref=SEEDED_DOCTOR, label="S042")
    r = finish_visit(api, doctor, visit)
    assert r.status_code == 409, r.text
    assert "S042" in text(r)


def test_device_chunks_unaffected(api, admin):  # noqa: F811
    register(api, admin)
    from test_sessions_api import new_patient
    patient = new_patient(api, admin)
    assert open_session(api, admin, patient).status_code == 201
    card = api.post("/api/board/session", json={"id": BOARD},
                    headers=board_key(KEY_A)).json()
    r = api.post(f"{FHIR}/Observation", json=chunk_for(card), headers=board_key(KEY_A))
    assert r.status_code == 201, r.text


def test_every_clinical_write_audited(api, doctor, visit):  # noqa: F811
    before = len(audit.list(api.conn, limit=500))
    cp = post_entry(api, doctor, "advice", SEEDED_PATIENT, visit, SEEDED_DOCTOR).json()
    cp["description"] = "Ubah"
    put(api, doctor, cp)
    rows = audit.list(api.conn, limit=500)
    assert len(rows) == before + 2
    assert {r["target"] for r in rows[:2]} == {f"CarePlan/{cp['id']}"}
    assert {r["action"] for r in rows[:2]} == {"create", "update"}


def test_now_helper_is_utc():
    assert now().endswith("+00:00")
    assert TYPE_OF["advice"] == "CarePlan"
