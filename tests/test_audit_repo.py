"""audit_log: who changed what, newest first; never a secret (spec D9)."""
import pytest

from fhir_server import db
from fhir_server.repositories import audit


@pytest.fixture
def conn(db_path):
    c = db.connect(db_path)
    db.init(c)
    return c


def rec(conn, action, actor="admin", **kw):
    audit.record(conn, actor_id="a1", actor=actor, role="admin",
                 action=action, **kw)


def test_record_and_list_newest_first(conn):
    rec(conn, "login")
    rec(conn, "create", target="Patient/P1", public=True)
    rows = audit.list(conn)
    assert [r["action"] for r in rows] == ["create", "login"]
    first = rows[0]
    assert first["target"] == "Patient/P1"
    assert first["public"] is True
    assert first["actor"] == "admin" and first["role"] == "admin"
    assert first["actor_id"] == "a1"
    assert first["at"] and first["id"] > rows[1]["id"]
    assert rows[1]["public"] is False


def test_list_filters_actor_and_action(conn):
    rec(conn, "login", actor="ana")
    rec(conn, "login", actor="budi")
    rec(conn, "create", actor="ana")
    assert [r["actor"] for r in audit.list(conn, actor="ana")] == ["ana", "ana"]
    assert len(audit.list(conn, action="login")) == 2
    assert len(audit.list(conn, actor="ana", action="login")) == 1


def test_list_pages_with_before_id(conn):
    for i in range(5):
        rec(conn, "create", target=f"Patient/{i}")
    page1 = audit.list(conn, limit=2)
    assert [r["target"] for r in page1] == ["Patient/4", "Patient/3"]
    page2 = audit.list(conn, limit=2, before_id=page1[-1]["id"])
    assert [r["target"] for r in page2] == ["Patient/2", "Patient/1"]


def test_detail_round_trips_as_dict(conn):
    rec(conn, "account_create", detail={"role": "doctor", "n": 2})
    assert audit.list(conn)[0]["detail"] == {"role": "doctor", "n": 2}
    rec(conn, "login")
    assert audit.list(conn)[0]["detail"] == {}


@pytest.mark.parametrize("key", ["password", "password_hash", "token"])
def test_record_rejects_secret_keys(conn, key):
    with pytest.raises(ValueError):
        rec(conn, "account_create", detail={key: "x"})
    assert audit.list(conn) == []
