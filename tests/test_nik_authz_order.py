"""Found by the system test campaign (T4 matrix, 2026-12-01): the synthetic-NIK
check answered 400 before authorization answered 403."""
import pytest

from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, doctor, login  # noqa: F401


@pytest.mark.parametrize("method", ["put", "post"])
def test_authorization_answers_before_the_nik_rule(api, doctor, method):  # noqa: F811
    path = "/fhir-r4/v1/Patient" + ("/P10000000001" if method == "put" else "")
    r = getattr(api, method)(path, headers=doctor, json={"resourceType": "Patient"})
    assert r.status_code == 403, r.text
    patient = login(api, "patient", "patient-pw")
    r = getattr(api, method)(path, headers=patient, json={"resourceType": "Patient"})
    assert r.status_code == 403, r.text


def test_admin_still_gets_the_nik_message(api, admin):  # noqa: F811
    r = api.put("/fhir-r4/v1/Patient/P10000000001", headers=admin,
                json={"resourceType": "Patient"})
    assert r.status_code == 400 and "NIK" in r.text
