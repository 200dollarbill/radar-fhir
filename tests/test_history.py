"""Version history (spec D13) and the If-Match stale-edit check (D14)."""
import sqlite3

from fhir_server import db as db_mod
from fhir_server.repositories import resources as res
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_sessions_api import api, admin, doctor, new_patient  # noqa: F401

FHIR = "/fhir-r4/v1"


def _bump(api, who, patient, n=1, headers=None):  # noqa: F811
    pid = patient.split("/")[1]
    r = None
    for i in range(n):
        doc = api.get(f"{FHIR}/{patient}", headers=who).json()
        doc["birthDate"] = f"199{i}-01-01"
        r = api.put(f"{FHIR}/{patient}", json=doc,
                    headers={**who, **(headers or {})})
    return pid, r


def test_every_put_is_kept(api, admin):  # noqa: F811
    patient = new_patient(api, admin)
    pid, r = _bump(api, admin, patient, n=2)
    assert r.status_code == 200, r.text
    hist = res.history(api.conn, "Patient", pid)
    assert [h["version"] for h in hist] == [3, 2, 1]
    assert hist[0]["resource"] == res.get(api.conn, "Patient", pid)
    assert hist[0]["resource"]["birthDate"] == "1991-01-01"
    assert hist[1]["resource"]["birthDate"] == "1990-01-01"


def test_backfill_is_idempotent(tmp_path):
    conn = sqlite3.connect(str(tmp_path / "h.db"))
    conn.row_factory = sqlite3.Row
    conn.executescript(
        "CREATE TABLE resources (type TEXT NOT NULL, id TEXT NOT NULL,"
        " version INTEGER NOT NULL, json TEXT NOT NULL, created TEXT NOT NULL,"
        " updated TEXT NOT NULL, PRIMARY KEY (type, id));")
    conn.execute("INSERT INTO resources VALUES ('Patient','p1',4,'{\"id\":\"p1\"}',"
                 "'2026-01-01','2026-01-02')")
    conn.commit()
    db_mod.init(conn)
    db_mod.init(conn)
    rows = conn.execute("SELECT type, id, version FROM resource_history").fetchall()
    assert [tuple(r) for r in rows] == [("Patient", "p1", 4)]


def test_history_route(api, admin):  # noqa: F811
    patient = new_patient(api, admin)
    _bump(api, admin, patient)
    r = api.get(f"{FHIR}/{patient}/_history", headers=admin)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["resourceType"] == "Bundle" and body["type"] == "history"
    assert body["total"] == 2
    assert body["entry"][0]["response"]["etag"] == 'W/"2"'
    assert body["entry"][1]["response"]["etag"] == 'W/"1"'


def test_history_uses_read_rules(api, admin, doctor):  # noqa: F811
    patient = new_patient(api, admin)
    r = api.get(f"{FHIR}/{patient}/_history", headers=doctor)
    assert r.status_code == 403, r.text


def test_if_match_mismatch(api, admin):  # noqa: F811
    patient = new_patient(api, admin)
    _bump(api, admin, patient)  # now version 2
    _, r = _bump(api, admin, patient, headers={"If-Match": 'W/"1"'})
    assert r.status_code == 409, r.text
    issue = r.json()["issue"][0]
    assert issue["code"] == "conflict"
    assert "muat ulang" in issue["details"]["text"]
    _, r = _bump(api, admin, patient, headers={"If-Match": 'W/"2"'})
    assert r.status_code == 200, r.text
    _, r = _bump(api, admin, patient)
    assert r.status_code == 200, r.text


def test_if_match_garbage_is_400(api, admin):  # noqa: F811
    patient = new_patient(api, admin)
    _, r = _bump(api, admin, patient, headers={"If-Match": "banana"})
    assert r.status_code == 400, r.text
