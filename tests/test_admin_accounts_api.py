"""Account management for admins, now allowed from the internet (spec D10, D11)."""
import pytest
from fastapi.testclient import TestClient

from fhir_server.app import create_app
from fhir_server.auth.passwords import hash_password
from fhir_server.config import Settings
from fhir_server.repositories import accounts, audit, resources

PUBLIC = {"X-PRATA-Public": "1"}
PW = "kata-sandi-kuat-1"
BASE = "/fhir-r4/v1/admin"


@pytest.fixture
def client(db_path):
    app = create_app(Settings(db_path=db_path,
                              jwt_secret="acct-secret-0123456789-0123456789abcdef"))
    with TestClient(app) as c:
        conn = c.app.state.conn
        accounts.create(conn, "admin", hash_password(PW), "admin", None)
        resources.put(conn, "Patient", "P1", {"resourceType": "Patient", "id": "P1"})
        resources.put(conn, "Practitioner", "N1",
                      {"resourceType": "Practitioner", "id": "N1"})
        accounts.create(conn, "dok", hash_password(PW), "doctor", "Practitioner/N1")
        accounts.create(conn, "pas", hash_password(PW), "patient", "Patient/P1")
        yield c


def token(c, user="admin", pw=PW):
    r = c.post("/auth/token", json={"username": user, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}", **PUBLIC}


def text(r):
    return r.json()["issue"][0]["details"]["text"]


def test_admin_creates_doctor_account_from_public(client):
    h = token(client)
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "dr_ana", "password": PW, "role": "doctor",
                          "name": "Ana Putri"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["username"] == "dr_ana" and body["role"] == "doctor"
    assert body["ref"].startswith("Practitioner/")
    prac = resources.get(client.app.state.conn, "Practitioner",
                         body["ref"].split("/", 1)[1])
    assert prac["name"][0]["text"] == "Ana Putri"
    assert prac["identifier"][0]["value"].startswith("9900")
    assert client.post("/auth/token", headers=PUBLIC,
                       json={"username": "dr_ana", "password": PW}).status_code == 200


def test_doctor_account_for_existing_practitioner(client):
    h = token(client)
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "dok2", "password": PW, "role": "doctor",
                          "ref": "Practitioner/N1"})
    assert r.status_code == 201 and r.json()["ref"] == "Practitioner/N1"
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "dok3", "password": PW, "role": "doctor"})
    assert r.status_code == 400  # neither ref nor name


@pytest.mark.parametrize("headers", [PUBLIC, {}])
def test_web_cannot_create_admin(client, headers):
    h = {**token(client), **headers}
    if not headers:
        h.pop("X-PRATA-Public")
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "admin2", "password": PW, "role": "admin"})
    assert r.status_code == 403
    assert text(r).startswith("Akun admin hanya dibuat di laptop")
    assert not any(a["username"] == "admin2"
                   for a in accounts.list_all(client.app.state.conn))


@pytest.mark.parametrize("user", ["dok", "pas"])
def test_doctor_and_patient_get_403(client, user):
    h = token(client, user)
    for method, path, body in [
            ("post", "/accounts", {"username": "x1234", "password": PW,
                                   "role": "patient", "ref": "Patient/P1"}),
            ("get", "/accounts", None),
            ("post", "/accounts/dok/disable", None),
            ("post", "/accounts/dok/enable", None),
            ("post", "/accounts/dok/password", {"password": PW + "x"}),
            ("get", "/audit", None)]:
        r = client.request(method, BASE + path, headers=h, json=body)
        assert r.status_code == 403, (user, path)
        assert r.json()["resourceType"] == "OperationOutcome"


def test_patient_account_needs_existing_patient(client):
    h = token(client)
    for body in ({"ref": "Patient/NOPE"}, {}, {"ref": "Practitioner/N1"}):
        r = client.post(f"{BASE}/accounts", headers=h,
                        json={"username": "pas2", "password": PW,
                              "role": "patient", **body})
        assert r.status_code == 400, body
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "pas2", "password": PW, "role": "patient",
                          "ref": "Patient/P1"})
    assert r.status_code == 201
    assert r.json() == {"username": "pas2", "role": "patient", "ref": "Patient/P1"}


def test_list_shows_every_account(client):
    h = token(client)
    client.post(f"{BASE}/accounts/pas/disable", headers=h)
    rows = client.get(f"{BASE}/accounts", headers=h).json()
    assert {"username": "pas", "role": "patient", "ref": "Patient/P1",
            "active": False} in rows
    assert {"username": "admin", "role": "admin", "ref": None,
            "active": True} in rows
    assert all("password_hash" not in r for r in rows)


def test_disable_enable_and_reset(client):
    h = token(client)
    dok = token(client, "dok")
    assert client.post(f"{BASE}/accounts/dok/disable", headers=h).status_code == 200
    assert client.get("/api/sessions", headers=dok).status_code == 401
    assert client.post("/auth/token", json={"username": "dok",
                                            "password": PW}).status_code == 401
    assert client.post(f"{BASE}/accounts/dok/enable", headers=h).status_code == 200
    r = client.post(f"{BASE}/accounts/dok/password", headers=h,
                    json={"password": "baru-sekali-22"})
    assert r.status_code == 200
    assert client.post("/auth/token", json={"username": "dok",
                                            "password": PW}).status_code == 401
    assert client.post("/auth/token", json={"username": "dok",
                                            "password": "baru-sekali-22"}).status_code == 200
    assert client.post(f"{BASE}/accounts/nobody/disable", headers=h).status_code == 404


def test_admin_accounts_untouchable_from_web(client):
    h = token(client)
    accounts.create(client.app.state.conn, "admin2", hash_password(PW), "admin", None)
    for path in ("/accounts/admin2/disable", "/accounts/admin2/password"):
        r = client.post(BASE + path, headers=h, json={"password": PW + "x"})
        assert r.status_code == 403, path


def test_admin_cannot_disable_self(client):
    h = token(client)
    r = client.post(f"{BASE}/accounts/admin/disable", headers=h)
    assert r.status_code == 403
    assert "sendiri" in text(r)
    assert accounts.get_by_username(client.app.state.conn, "admin")


def test_weak_password_refused(client):
    h = token(client)
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "pas2", "password": "pendek", "role": "patient",
                          "ref": "Patient/P1"})
    assert r.status_code == 400 and "10" in text(r)
    r = client.post(f"{BASE}/accounts/dok/password", headers=h,
                    json={"password": "dok"})
    assert r.status_code == 400
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "pas 2", "password": PW, "role": "patient",
                          "ref": "Patient/P1"})
    assert r.status_code == 400  # username shape, as on the CLI


def test_duplicate_username_409(client):
    h = token(client)
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "dok", "password": PW, "role": "patient",
                          "ref": "Patient/P1"})
    assert r.status_code == 409
    client.post(f"{BASE}/accounts/pas/disable", headers=h)
    r = client.post(f"{BASE}/accounts", headers=h,
                    json={"username": "pas", "password": PW, "role": "patient",
                          "ref": "Patient/P1"})
    assert r.status_code == 409  # a disabled username is not reused


def test_disabled_token_refused_on_account_api(client):
    accounts.create(client.app.state.conn, "admin2", hash_password(PW), "admin", None)
    h = token(client, "admin2")
    accounts.set_active(client.app.state.conn, "admin2", False)
    for method, path in [("get", "/accounts"), ("post", "/accounts/dok/disable"),
                         ("post", "/accounts/dok/enable"), ("get", "/audit"),
                         ("post", "/accounts/dok/password"), ("post", "/accounts")]:
        r = client.request(method, BASE + path, headers=h,
                           json={"password": PW + "x"})
        assert r.status_code == 401, path


def test_actions_audited_with_public_flag(client):
    h = token(client)
    client.post(f"{BASE}/accounts", headers=h,
                json={"username": "pas2", "password": PW, "role": "patient",
                      "ref": "Patient/P1"})
    client.post(f"{BASE}/accounts/pas2/disable", headers=h)
    client.post(f"{BASE}/accounts/pas2/enable", headers=h)
    client.post(f"{BASE}/accounts/pas2/password", headers=h,
                json={"password": "baru-sekali-22"})
    rows = audit.list(client.app.state.conn)
    assert [r["action"] for r in rows[:4]] == [
        "account_password", "account_enable", "account_disable", "account_create"]
    for r in rows[:4]:
        assert r["target"] == "pas2" and r["actor"] == "admin"
        assert r["role"] == "admin" and r["public"] is True
    assert rows[3]["detail"]["role"] == "patient"
    assert PW not in repr(rows) and "baru-sekali-22" not in repr(rows)


def test_audit_endpoint_admin_only(client):
    h = token(client)
    client.post(f"{BASE}/accounts/pas/disable", headers=h)
    r = client.get(f"{BASE}/audit?limit=1", headers=h)
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 1 and rows[0]["action"] == "account_disable"
    older = client.get(f"{BASE}/audit?before={rows[0]['id']}&action=login",
                       headers=h).json()
    assert older and all(x["action"] == "login" for x in older)
    assert client.get(f"{BASE}/audit?actor=nobody", headers=h).json() == []
    assert client.get(f"{BASE}/audit?limit=abc", headers=h).status_code == 400
