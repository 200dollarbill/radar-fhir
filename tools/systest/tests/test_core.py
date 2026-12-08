"""Harness core: client timing, atomic results, fresh run databases, datasets."""
import json
import os

from systest import client as client_mod
from systest import datasets, results, run


def test_atomic_write(tmp_path, monkeypatch):
    path = results.write(tmp_path, "T2", {"a": 1})
    assert path == tmp_path / "T2.json"
    assert json.loads(path.read_text()) == {"a": 1}
    # a crash mid-write leaves the old file whole and no stray temp file
    def boom(*a, **k):
        raise RuntimeError("disk full")
    monkeypatch.setattr(results.json, "dump", boom)
    try:
        results.write(tmp_path, "T2", {"a": 2})
    except RuntimeError:
        pass
    assert json.loads(path.read_text()) == {"a": 1}
    assert sorted(p.name for p in tmp_path.iterdir()) == ["T2.json"]
    monkeypatch.undo()
    results.write(tmp_path, "T6", {"b": [1, 2]})
    assert results.read(tmp_path) == {"T2": {"a": 1}, "T6": {"b": [1, 2]}}


def test_run_db_is_fresh(tmp_path):
    a = run.new_run(tmp_path, now="2026-12-01T10:00:00Z")
    b = run.new_run(tmp_path, now="2026-12-01T10:00:01Z")
    assert a.run_id != b.run_id
    assert a.db_path != b.db_path
    assert a.db_path.name == f"campaign-{a.run_id}.db"
    assert not a.db_path.exists()  # the seed creates it
    assert a.dir.is_dir()
    a.db_path.write_text("x")
    try:
        run.new_run(tmp_path, now="2026-12-01T10:00:00Z")
        raise AssertionError("a run id is never reused")
    except FileExistsError:
        pass


def test_client_records_latency(app_client):
    c = client_mod.Client("", public=True, http=app_client)
    token = c.login("admin", "admin-systest-1")
    assert token and c.last_ms > 0
    r = c.get("/fhir-r4/v1/Patient?_count=1", token=token)
    assert r.status_code == 200 and c.last_ms > 0
    assert c.calls[-1]["path"].startswith("/fhir-r4/v1/Patient")
    assert c.calls[-1]["status"] == 200
    assert r.request.headers["X-PRATA-Public"] == "1"


def test_dataset_sizes(app_client):
    assert datasets.SIZES == {"small": (10, 50), "medium": (50, 250), "large": (100, 500)}
    c = client_mod.Client("", public=False, http=app_client)
    admin = c.login("admin", "admin-systest-1")
    ds = datasets.build(c, admin, "small", tag="t1")
    assert len(ds.patients) == 10 and ds.sessions == 50
    assert len(ds.doctors) == 2 and len(ds.boards) == 2
    assert {a["role"] for a in ds.accounts} == {"doctor", "patient"}
    assert len(ds.accounts) == 12
    for p in ds.patients:  # every patient has an assigned doctor of the dataset
        assert p["doctor"] in {d["ref"] for d in ds.doctors}
    for acct in ds.accounts[:2]:  # the logins work
        assert c.login(acct["username"], ds.password)
    for b in ds.boards:
        assert b["id"].startswith("SIM-") and len(b["key"]) == 64
    assert os.environ.get("FHIR_JWT_SECRET")  # the fixture's secret is in use
