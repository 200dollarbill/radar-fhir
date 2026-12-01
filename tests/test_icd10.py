"""The local ICD-10 list as ValueSet/prata-icd10 (doctor workspace D9)."""
import json
import sqlite3

from fhir_server import db as db_mod
from fhir_server import terminology
from fhir_server.repositories import resources as res
from fhir_server.validation import parse
from test_cli_capture_session import seeded  # noqa: F401  (fixture)
from test_cli_seed import run_cli
from test_sessions_api import api, admin, doctor, login  # noqa: F401

FHIR = "/fhir-r4/v1"


def _file():
    with open(terminology.ICD10_FILE, encoding="utf-8") as fh:
        return json.load(fh)


def _conn(tmp_path):
    conn = sqlite3.connect(str(tmp_path / "t.db"))
    conn.row_factory = sqlite3.Row
    db_mod.init(conn)
    return conn


def test_file_is_a_valid_valueset():
    vs = _file()
    issues, _ = parse.structural_issues("ValueSet", vs)
    assert issues == []
    assert vs["id"] == terminology.VALUESET_ID == "prata-icd10"
    assert vs["url"] == "https://prata.haifa.workers.dev/fhir/ValueSet/prata-icd10"
    include = vs["compose"]["include"][0]
    assert include["system"] == terminology.ICD10_SYSTEM == "http://hl7.org/fhir/sid/icd-10"
    codes = [c["code"] for c in include["concept"]]
    assert len(codes) == len(set(codes))
    assert "I10" in codes and "I48" in codes
    assert 50 <= len(codes) <= 60
    for c in include["concept"]:
        assert c["display"].strip()
        assert [d["language"] for d in c["designation"]] == ["id"]
        assert c["designation"][0]["value"].strip()


def test_load_once(tmp_path):
    conn = _conn(tmp_path)
    assert terminology.load_icd10(conn) is True
    assert terminology.load_icd10(conn) is False
    doc = res.get(conn, "ValueSet", "prata-icd10")
    doc["title"] = "edited"
    res.put(conn, "ValueSet", "prata-icd10", doc)
    assert terminology.load_icd10(conn) is False
    assert res.get(conn, "ValueSet", "prata-icd10")["title"] == "edited"
    assert terminology.load_icd10(conn, overwrite=True) is True
    assert res.get(conn, "ValueSet", "prata-icd10")["title"] == _file()["title"]


def test_concepts_empty_without_valueset(tmp_path):
    assert terminology.icd10_concepts(_conn(tmp_path)) == {}


def test_app_start_loads_it(api):  # noqa: F811
    concepts = terminology.icd10_concepts(api.conn)
    assert concepts["I10"] == "Essential (primary) hypertension"


def test_read_roles(api, admin, doctor):  # noqa: F811
    patient = login(api, "patient", "patient-pw")
    for who in (admin, doctor, patient):
        r = api.get(f"{FHIR}/ValueSet/prata-icd10", headers=who)
        assert r.status_code == 200, r.text
    body = api.get(f"{FHIR}/ValueSet/prata-icd10", headers=doctor).json()
    r = api.put(f"{FHIR}/ValueSet/prata-icd10", json=body, headers=doctor)
    assert r.status_code == 403, r.text
    r = api.put(f"{FHIR}/ValueSet/prata-icd10", json=body, headers=patient)
    assert r.status_code == 403, r.text


def test_cli_reload(tmp_path):
    db = str(tmp_path / "cli.db")
    env = {"FHIR_DB_PATH": db,
           "FHIR_JWT_SECRET": "cli-secret-0123456789-0123456789abcdef"}
    p = run_cli(["reload-icd10"], env)
    assert p.returncode == 0, p.stderr
    n = len(_file()["compose"]["include"][0]["concept"])
    assert f"{n} kode" in p.stdout
