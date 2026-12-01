"""The resources the doctor pages build (website/tests/fixtures/dokter/*.json,
checked byte for byte by the Node tests) pass the server (spec D25)."""
import json
from pathlib import Path

import pytest

from clinical_helpers import (FHIR, SEEDED_DOCTOR, SEEDED_PATIENT, assign,
                              post_entry, start_visit)
from fhir_server.repositories import resources as res
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, doctor  # noqa: F401

DIR = Path(__file__).resolve().parent.parent / "website" / "tests" / "fixtures" / "dokter"
FILES = sorted(p.name for p in DIR.glob("*.json"))


def test_all_fixtures_present():
    assert FILES == sorted(f"{n}.json" for n in (
        "encounter-arrived", "condition", "vitals-hr", "vitals-bp",
        "medication-request", "careplan", "clinical-impression", "correction"))


def _fill(text, values):
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return json.loads(text)


@pytest.mark.parametrize("name", FILES)
def test_fixture_is_accepted(api, admin, doctor, name):  # noqa: F811
    assign(api, admin, SEEDED_PATIENT, SEEDED_DOCTOR)
    values = {"patient": SEEDED_PATIENT.split("/")[1],
              "practitioner": SEEDED_DOCTOR.split("/")[1],
              "org": res.list(api.conn, "Organization")[0]["id"],
              "location": res.list(api.conn, "Location")[0]["id"]}
    if name != "encounter-arrived.json":
        values["encounter"] = start_visit(api, doctor, SEEDED_PATIENT, SEEDED_DOCTOR)
    if name == "correction.json":
        values["original"] = post_entry(api, doctor, "advice", SEEDED_PATIENT,
                                        values["encounter"], SEEDED_DOCTOR).json()["id"]
    body = _fill((DIR / name).read_text(encoding="utf-8"), values)
    r = api.post(f"{FHIR}/{body['resourceType']}", headers=doctor, json=body)
    assert r.status_code == 201, r.text
