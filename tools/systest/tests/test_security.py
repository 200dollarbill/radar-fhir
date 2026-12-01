"""T4 security: route coverage of the matrix, token tampering, 429 handling,
stored script."""
from types import SimpleNamespace

from fhir_server.app import create_app
from fhir_server.config import Settings
from systest import client as client_mod
from systest import matrix, security


def test_matrix_has_every_route():
    app = create_app(Settings(db_path=":memory:", jwt_secret="x" * 40))
    routes = {(m.upper(), p) for p, ops in app.openapi()["paths"].items() for m in ops}
    covered = {(c["method"], c["route"]) for c in matrix.CASES}
    assert routes - covered == set(), sorted(routes - covered)
    for c in matrix.CASES:
        assert c.get("skip") or set(c["expect"]) == set(matrix.ROLES), c["name"]


def test_alg_none_refused(app_client):
    c = client_mod.Client("", http=app_client)
    admin = c.login("admin", "admin-systest-1")
    doctor = c.login("doctor", "doctor-systest-1")
    cases = {x["case"]: x for x in security.token_cases(c, admin, doctor, secret=None)}
    assert cases["alg none"]["pass"] and cases["alg none"]["got"] == 401
    assert cases["altered payload"]["pass"] and cases["other secret"]["pass"]
    assert cases["expired"]["got"] == "tidak dijalankan"  # secret unknown
    assert cases["disabled account token"]["pass"]


def test_429_classified_separately():
    assert security.classify(SimpleNamespace(status_code=429)) == "throttled"
    assert security.classify(SimpleNamespace(status_code=401)) == "refused"
    assert security.classify(SimpleNamespace(status_code=403)) == "refused"
    assert security.classify(SimpleNamespace(status_code=500)) == "error"
    assert security.classify(SimpleNamespace(status_code=400)) == "allowed"
    # a throttled login step is reported as its own outcome, not as pass or fail
    row = security.login_row("wrong password 1", "refused", SimpleNamespace(status_code=429))
    assert row["got"] == "throttled" and row["pass"] is None


def test_stored_script_returned_as_data(app_client):
    c = client_mod.Client("", http=app_client)
    admin = c.login("admin", "admin-systest-1")
    rows = security.stored_script(c, admin)
    assert len(rows) == 2 and all(r["pass"] for r in rows), rows
