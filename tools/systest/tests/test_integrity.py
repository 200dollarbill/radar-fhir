"""T2 integrity and T6 consistency, against the in-process app."""
import sqlite3

from systest import client as client_mod
from systest import consistency, datasets, integrity


def setup(app_client, sessions=3):
    c = client_mod.Client("", public=True, http=app_client)
    admin = c.login("admin", "admin-systest-1")
    ds = datasets.build(c, admin, "small", tag="t2")
    ds.sessions = sessions
    return c, admin, ds


def test_completeness_and_duplicates(app_client):
    c, admin, ds = setup(app_client)
    out = integrity.run(c, admin, ds, chunks_per_session=3, samples_per_chunk=50,
                        duplicate_every=2)
    t = out["totals"]
    assert t["sessions"] == 3 and t["chunks_sent"] == 9
    assert t["posts"] > 9  # some chunks were posted twice on purpose
    assert t["samples_sent"] == 9 * 50 and t["samples_stored"] == 9 * 50
    assert t["completeness_pct"] == 100.0 and t["duplicates"] == 0
    assert t["round_trip_equal"] == 9 and t["valid"] == 9
    assert out["pass"] is True
    assert out["validator_jar"] == "tidak dijalankan"


def test_gaps_from_slot_numbers():
    # slots 0..9 with 3 and 4 missing: the chunk carries 2 filled gaps, 8 samples
    chunk = integrity.make_chunk(capture="cap", index=0, slots=[0, 1, 2, 5, 6, 7, 8, 9],
                                 first_slot=0, length=10)
    assert chunk["data"]["I"].split(" ")[3:5] == ["E", "E"]
    assert integrity.count_samples(chunk["data"]["I"]) == (8, 2)


def test_round_trip_detects_changed_value(app_client):
    c, admin, ds = setup(app_client, sessions=1)
    sent = [integrity.make_chunk(capture="cap", index=i, slots=list(range(i * 5, i * 5 + 5)),
                                 first_slot=i * 5, length=5) for i in range(2)]
    stored = [integrity.observation(ch, {"org": "100000001", "patient": "Patient/P",
                                         "encounter": "Encounter/E", "device": "Device/D"})
              for ch in sent]
    assert integrity.compare(sent, stored)["round_trip_equal"] == 2
    comp = stored[1]["component"][0]["valueSampledData"]
    comp["data"] = comp["data"].replace(comp["data"].split(" ")[0], "9.999999", 1)
    out = integrity.compare(sent, stored)
    assert out["round_trip_equal"] == 1 and out["changed"] == ["cap-0-1"]


def test_consistency_finds_planted_orphan(app_client):
    c, admin, ds = setup(app_client, sessions=1)
    integrity.run(c, admin, ds, chunks_per_session=1, samples_per_chunk=10)
    clean = consistency.run(app_client.db)
    assert clean["broken_references"] == 0 and clean["orphan_observations"] == 0
    assert clean["pass"] is True
    db = sqlite3.connect(app_client.db)
    obs = db.execute("SELECT id, json FROM resources WHERE type='Observation'").fetchone()
    db.execute("INSERT INTO resources VALUES ('Observation','planted',1,?, 'x','x')",
               (obs[1].replace('"Encounter/', '"Encounter/nope-'),))
    db.commit()
    dirty = consistency.run(app_client.db)
    assert dirty["broken_references"] >= 1 and dirty["orphan_observations"] == 1
    assert "Observation/planted" in str(dirty["examples"])
    assert dirty["pass"] is False


def test_sessions_sharing_a_patient_count_only_their_own_chunks(app_client):
    """Doctor workspace: a session joins the patient's open visit. Each session
    must still be counted on its own (campaign rerun 2026-12-08 counted 3x)."""
    c, admin, ds = setup(app_client)
    ds.sessions = len(ds.patients) + 2  # at least two patients get a second session
    out = integrity.run(c, admin, ds, chunks_per_session=2, samples_per_chunk=20,
                        duplicate_every=0)
    t = out["totals"]
    assert t["chunks_sent"] == 2 * ds.sessions
    assert t["chunks_stored"] == t["chunks_sent"] and t["duplicates"] == 0
    assert all(s["chunks_stored"] == 2 for s in out["sessions"])
    assert out["pass"] is True
