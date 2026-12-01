"""Final review findings on feat/roles-app-shell (2026-12-01)."""
from fhir_server.repositories import accounts
from fhir_server.routes import auth as auth_route
from test_cli_seed import run_cli
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, new_patient, open_session, register  # noqa: F401

PW = "kata-sandi-kuat-1"


def test_unknown_username_pays_the_password_check(api, monkeypatch):  # noqa: F811
    """Anti-goal: a login must not reveal whether a username exists, also not by
    timing. An unknown user must run the same PBKDF2 check as a known one."""
    calls = []
    real = auth_route.verify_password
    monkeypatch.setattr(auth_route, "verify_password",
                        lambda pw, h: calls.append(1) or real(pw, h))
    for user in ("doctor", "tidak-ada-orangnya"):
        r = api.post("/auth/token", json={"username": user,
                                          "password": "salah-salah-1"})
        assert r.status_code == 401
    assert len(calls) == 2


def test_migration_lists_each_pair_it_assigns(api, admin, seeded):  # noqa: F811
    """A doctor may still open a visit for any patient (2026-09-29 D9/D10 care
    link), so the migration names every assignment it makes for the owner to
    review before trusting whole-history access."""
    register(api, admin)
    patient = new_patient(api, admin)
    assert open_session(api, admin, patient).status_code == 201
    api.post("/fhir-r4/v1/admin/assignments", headers=admin,
             json={"patient": patient, "practitioner": "Practitioner/N10000000",
                   "assigned": False})
    p = run_cli(["migrate-assignments"], seeded["env"])
    assert p.returncode == 0, p.stderr
    assert p.stdout.splitlines() == [
        f"assigned {patient} Practitioner/N10000000", "added 1"]


def test_session_refused_when_linked_account_disabled(api, admin):  # noqa: F811
    """D15 via the disable the system offers: account disable."""
    register(api, admin)
    patient = new_patient(api, admin)
    r = api.post("/fhir-r4/v1/admin/accounts", headers=admin,
                 json={"username": "pas_x", "password": PW, "role": "patient",
                       "ref": patient})
    assert r.status_code == 201
    api.post("/fhir-r4/v1/admin/accounts/pas_x/disable", headers=admin)
    assert open_session(api, admin, patient).status_code == 409
    r = api.post("/fhir-r4/v1/admin/accounts", headers=admin,
                 json={"username": "dr_x", "password": PW, "role": "doctor",
                       "name": "Dr X"})
    prac = r.json()["ref"]
    api.post("/fhir-r4/v1/admin/accounts/dr_x/disable", headers=admin)
    p2 = new_patient(api, admin, "S2")
    r = open_session(api, admin, p2, label="S2", practitioner=prac)
    assert r.status_code == 409
    assert accounts.get_by_username(api.conn, "doctor")  # untouched
