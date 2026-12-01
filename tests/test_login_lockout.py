"""Lockout for logins through the Worker (spec D7) and login audit rows (D9)."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from fhir_server.app import create_app
from fhir_server.auth import policy
from fhir_server.auth.passwords import hash_password
from fhir_server.config import Settings
from fhir_server.repositories import accounts, audit

PUBLIC = {"X-PRATA-Public": "1"}
GOOD = "benar-sekali-1"


@pytest.fixture
def client(db_path):
    app = create_app(Settings(db_path=db_path,
                              jwt_secret="lock-secret-0123456789-0123456789abcdef"))
    with TestClient(app) as c:
        accounts.create(c.app.state.conn, "ana", hash_password(GOOD), "doctor",
                        None)
        yield c


def login(c, password, user="ana", headers=PUBLIC):
    return c.post("/auth/token", json={"username": user, "password": password},
                  headers=headers)


def fail(c, n, headers=PUBLIC):
    for _ in range(n):
        assert login(c, "salah-salah-1", headers=headers).status_code == 401


def test_lockout_after_five_public_failures(client):
    fail(client, 5)
    assert login(client, GOOD).status_code == 401


def test_four_failures_do_not_lock(client):
    fail(client, 4)
    assert login(client, GOOD).status_code == 200


def test_lockout_same_answer_as_wrong_password(client):
    wrong = login(client, "salah-salah-1")
    unknown = login(client, GOOD, user="tidak-ada")
    fail(client, 4)
    locked = login(client, GOOD)
    assert wrong.status_code == unknown.status_code == locked.status_code == 401
    assert wrong.content == unknown.content == locked.content
    assert wrong.headers["content-type"] == locked.headers["content-type"]


def test_laptop_login_never_locked(client):
    fail(client, 5)
    assert login(client, GOOD, headers={}).status_code == 200


def test_laptop_failures_do_not_count(client):
    fail(client, 10, headers={})
    assert login(client, GOOD).status_code == 200


def test_lockout_expires(client, monkeypatch):
    fail(client, 5)
    real_now = policy.now
    monkeypatch.setattr(policy, "now",
                        lambda: real_now() + timedelta(minutes=16))
    assert login(client, GOOD).status_code == 200


def test_success_clears_failures(client):
    fail(client, 4)
    assert login(client, GOOD).status_code == 200
    fail(client, 4)
    assert login(client, GOOD).status_code == 200


def test_login_events_audited(client):
    fail(client, 5)
    login(client, GOOD)                 # locked
    login(client, GOOD, headers={})     # laptop: succeeds
    rows = audit.list(client.app.state.conn)
    actions = [r["action"] for r in rows]
    assert actions[0] == "login" and rows[0]["public"] is False
    assert actions[1] == "login_locked" and rows[1]["public"] is True
    assert actions[2:7] == ["login_failed"] * 5
    assert all(r["actor"] == "ana" for r in rows)
    assert rows[0]["role"] == "doctor" and rows[0]["actor_id"]
    text = repr(rows)
    assert GOOD not in text and "salah-salah-1" not in text
