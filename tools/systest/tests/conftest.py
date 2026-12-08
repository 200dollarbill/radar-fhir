"""A seeded server app in-process, for the harness's own tests."""
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))

SECRET = "systest-secret-0123456789-0123456789abcdef"
PASSWORDS = {"FHIR_ADMIN_PASSWORD": "admin-systest-1", "FHIR_DOCTOR_PASSWORD": "doctor-systest-1",
             "FHIR_PATIENT_PASSWORD": "patient-systest-1"}


@pytest.fixture
def app_client(tmp_path, monkeypatch, capsys):
    from fhir_server import cli
    from fhir_server.app import create_app
    from fhir_server.config import Settings
    db = str(tmp_path / "t.db")
    monkeypatch.setenv("FHIR_JWT_SECRET", SECRET)
    for k, v in PASSWORDS.items():
        monkeypatch.setenv(k, v)
    cli.main(["--db", db, "seed", "--reset"])
    seed = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    with TestClient(create_app(Settings(db_path=db, jwt_secret=SECRET))) as c:
        c.seed, c.db = seed, db
        yield c
