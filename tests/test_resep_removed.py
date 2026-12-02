"""Resep (MedicationRequest) removed, 2026-12-02 spec R1."""
import pytest

from clinical_helpers import FHIR, SEEDED_DOCTOR, SEEDED_PATIENT, assign, now, start_visit
from fhir_server import ids
from fhir_server.repositories import resources as res
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, doctor  # noqa: F401


def _not_found(r):
    assert r.status_code == 404, r.text
    assert r.json()["issue"][0]["code"] == "not-found"


def test_create_medication_request_refused(api, admin, doctor):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    enc = start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    body = {"resourceType": "MedicationRequest", "status": "active", "intent": "order",
            "subject": {"reference": SEEDED_PATIENT},
            "encounter": {"reference": f"Encounter/{enc}"},
            "medicationCodeableConcept": {"text": "Amlodipin 5 mg"},
            "requester": {"reference": SEEDED_DOCTOR}, "authoredOn": now()}
    _not_found(api.post(f"{FHIR}/MedicationRequest", headers=doctor, json=body))


def test_read_medication_request_refused(api, doctor):  # noqa: F811
    """An old stored prescription (like the one in the real database) stays unreachable."""
    res.put(api.conn, "MedicationRequest", "old-1",
            {"resourceType": "MedicationRequest", "id": "old-1", "status": "active",
             "intent": "order", "subject": {"reference": SEEDED_PATIENT}})
    _not_found(api.get(f"{FHIR}/MedicationRequest/old-1", headers=doctor))


def test_search_medication_request_refused(api, doctor):  # noqa: F811
    _not_found(api.get(f"{FHIR}/MedicationRequest?patient={SEEDED_PATIENT}",
                       headers=doctor))


def test_ids_no_medication_request():
    with pytest.raises(ValueError):
        ids.mint("MedicationRequest")
