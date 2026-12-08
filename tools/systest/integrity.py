"""T2 data integrity: every sample the board sends arrives once, unchanged and
valid (proposal Tabel 3.2, Persamaan 3.1 and 3.2).

Chunks carry the board simulator's known signal (website/src/simulator.js,
without its random noise), built like website/src/observation.js, and are
posted like website/src/uploader.js (conditional create on the identifier).
Some chunks are posted twice on purpose to show no duplicate is stored."""
import json
import math
import os
import secrets
import time
from datetime import datetime, timezone

CHANNELS = ["I", "Q", "ax", "ay", "az", "gx", "gy", "gz"]
COMPONENTS = [("I", "i-voltage", "V"), ("Q", "q-voltage", "V"), ("ax", "accel-x", "[g]"),
              ("ay", "accel-y", "[g]"), ("az", "accel-z", "[g]"), ("gx", "gyro-x", "deg/s"),
              ("gy", "gyro-y", "deg/s"), ("gz", "gyro-z", "deg/s")]
SYSTEM = "urn:prata:radar-signal"
FS = 100
FHIR = "/fhir-r4/v1"


def js_number(x):
    """JavaScript's String(Number("1.650000")) for the simulator's 6-decimal values."""
    v = float(f"{x:.6f}")
    return str(int(v)) if v == int(v) else repr(v)


def sample(slot):
    t = slot / FS
    phase = 0.8 * math.sin(2 * math.pi * 0.25 * t) + 0.15 * math.sin(2 * math.pi * 1.2 * t)
    return {"I": 1.65 + 0.4 * math.cos(phase + 0.6), "Q": 1.65 + 0.4 * math.sin(phase + 0.6),
            "ax": 0, "ay": 0, "az": 1, "gx": 0, "gy": 0, "gz": 0}


def make_chunk(*, capture, index, slots, first_slot, length):
    """One chunk of `length` slot positions starting at first_slot; slots not
    in `slots` were not received from the board and are filled with "E", as
    website/src/chunker.js does, so gaps come from slot numbers, not clocks."""
    have = set(slots)
    cols = {c: [] for c in CHANNELS}
    for pos in range(length):
        slot = first_slot + pos
        values = sample(slot) if slot in have else None
        for c in CHANNELS:
            cols[c].append(js_number(values[c]) if values else "E")
    return {"identifier": f"{capture}-0-{index}", "first_slot": first_slot,
            "data": {c: " ".join(v) for c, v in cols.items()}}


def count_samples(data):
    """(real samples, filled gaps) in one channel's SampledData string."""
    parts = data.split(" ") if data else []
    gaps = sum(1 for p in parts if p == "E")
    return len(parts) - gaps, gaps


def observation(chunk, card, start=None):
    start = start or datetime.now(timezone.utc)
    return {
        "resourceType": "Observation", "status": "final",
        "identifier": [{"system": f"http://sys-ids.kemkes.go.id/organization/{card['org']}",
                        "value": chunk["identifier"]}],
        "code": {"coding": [{"system": SYSTEM, "code": "raw-capture",
                             "display": "Raw radar I/Q capture"}]},
        "subject": {"reference": card["patient"]},
        "encounter": {"reference": card["encounter"]},
        "device": {"reference": card["device"]},
        "effectiveDateTime": start.replace(microsecond=0).isoformat(),
        "note": [{"text": json.dumps({"source": "systest", "gap_samples": 0,
                                      "rejected_lines": 0, "device_missed": 0})}],
        "component": [{"code": {"coding": [{"system": SYSTEM, "code": code}]},
                       "valueSampledData": {
                           "origin": {"value": 0, "unit": unit,
                                      "system": "http://unitsofmeasure.org", "code": unit},
                           "period": 1000 / FS, "dimensions": 1,
                           "data": chunk["data"][ch]}}
                      for ch, code, unit in COMPONENTS],
    }


def _data_of(doc):
    out = {}
    for comp, (ch, _, _) in zip(doc.get("component") or [], COMPONENTS):
        out[ch] = ((comp.get("valueSampledData") or {}).get("data")) or ""
    return out


def _ident(doc):
    return ((doc.get("identifier") or [{}])[0]).get("value")


def compare(sent, stored):
    """Persamaan 3.1/3.2 inputs and the round trip, by chunk identifier.
    N_unik counts each (chunk, slot) once however often it was stored."""
    by_id = {}
    for doc in stored:
        by_id.setdefault(_ident(doc), []).append(doc)
    out = {"chunks_sent": len(sent), "chunks_stored": len(stored), "samples_sent": 0,
           "samples_stored": 0, "samples_unique": 0, "gaps": 0, "round_trip_equal": 0,
           "changed": [], "missing": []}
    for ch in sent:
        real, _ = count_samples(ch["data"]["I"])
        out["samples_sent"] += real
        docs = by_id.get(ch["identifier"], [])
        if not docs:
            out["missing"].append(ch["identifier"])
            continue
        for doc in docs:
            n, g = count_samples(_data_of(doc)["I"])
            out["samples_stored"] += n
            out["gaps"] += g
        out["samples_unique"] += count_samples(_data_of(docs[0])["I"])[0]
        if all(_data_of(d) == ch["data"] for d in docs):
            out["round_trip_equal"] += 1
        else:
            out["changed"].append(ch["identifier"])
    out["duplicates"] = out["samples_stored"] - out["samples_unique"]
    return out


def validate(doc, org_id):
    """The server's own checks (structural model + Observation rules)."""
    from fhir_server.validation import parse, rules_observation
    issues, _ = parse.structural_issues("Observation", doc)
    if not issues:
        issues = rules_observation.validate_observation(
            doc, org_id=org_id, device_ref=None, assigned_patient=None)
    return [i.details_text for i in issues]


def _ok(r, what):
    if r.status_code not in (200, 201):
        raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:200]}")
    return r.json()


def finish_visit(client, admin, encounter_ref):
    """Doctor workspace (2026-12-01): a new session joins the patient's open
    visit, and ending a session leaves the visit open. The campaign counts
    chunks per visit, so it finishes the visit after each session, as a doctor
    would, and the next session gets a visit of its own."""
    enc = _ok(client.get(f"{FHIR}/{encounter_ref}", admin), "read visit")
    if enc.get("status") == "finished":
        return
    now = datetime.now(timezone.utc).isoformat()
    # Same change as the doctor page (website/src/dokter/visit.js toFinished).
    enc["status"] = "finished"
    enc["statusHistory"] = (enc.get("statusHistory") or []) + [
        {"status": "finished", "period": {"start": now, "end": now}}]
    enc.setdefault("period", {})["end"] = now
    _ok(client.put(f"{FHIR}/{encounter_ref}", admin, enc), "finish visit")


def run(client, admin, ds, *, chunks_per_session=6, samples_per_chunk=1000,
        duplicate_every=10):
    sessions, posts, statuses, invalid = [], 0, {}, []
    sent_all, stored_all = [], []
    counter = 0
    for s in range(ds.sessions):
        board = ds.boards[s % len(ds.boards)]
        patient = ds.patients[s % len(ds.patients)]
        sess = _ok(client.post("/api/sessions", admin, {
            "board": board["id"], "patient": patient["ref"], "label": f"T2-{s}",
            "practitioner": patient["doctor"]}), "open session")
        card = _ok(client.post("/api/board/session", board["key"], {"id": board["id"]}),
                   "board card")
        capture = f"st{s}-{secrets.token_hex(3)}"
        sent = []
        start = datetime.now(timezone.utc)
        for k in range(chunks_per_session):
            first = k * samples_per_chunk
            chunk = make_chunk(capture=capture, index=k, slots=range(first, first + samples_per_chunk),
                               first_slot=first, length=samples_per_chunk)
            obs = observation(chunk, card, start)
            sent.append(chunk)
            counter += 1
            times = 2 if duplicate_every and counter % duplicate_every == 0 else 1
            for _ in range(times):
                r = client.post(f"{FHIR}/Observation", board["key"], obs,
                                headers={"If-None-Exist": f"identifier={chunk['identifier']}"})
                posts += 1
                statuses[str(r.status_code)] = statuses.get(str(r.status_code), 0) + 1
        _ok(client.post(f"/api/sessions/{sess['id']}/end", admin), "end session")
        finish_visit(client, admin, card["encounter"])
        bundle = _ok(client.get(f"{FHIR}/Observation?encounter={card['encounter']}&_count=100",
                                admin), "read back")
        stored = [e["resource"] for e in bundle.get("entry", [])]
        for doc in stored:
            problems = validate(doc, card["org"])
            if problems:
                invalid.append({"id": doc.get("id"), "issues": problems[:3]})
        cmp = compare(sent, stored)
        sessions.append({"label": f"T2-{s}", "encounter": card["encounter"], **{
            k: v for k, v in cmp.items() if k not in ("changed", "missing")},
            "changed": cmp["changed"], "missing": cmp["missing"]})
        sent_all += sent
        stored_all += stored
    totals = compare(sent_all, stored_all)
    totals = {k: v for k, v in totals.items() if k not in ("changed", "missing")} | {
        "changed": totals["changed"][:20], "missing": totals["missing"][:20]}
    totals["sessions"] = len(sessions)
    totals["posts"] = posts
    totals["post_statuses"] = statuses
    totals["valid"] = totals["chunks_stored"] - len(invalid)
    totals["completeness_pct"] = round(100 * totals["samples_stored"] / totals["samples_sent"], 4) \
        if totals["samples_sent"] else None
    passed = (totals["completeness_pct"] == 100.0 and totals["duplicates"] == 0
              and totals["round_trip_equal"] == totals["chunks_sent"] and not invalid)
    return {"totals": totals, "sessions": sessions, "invalid": invalid[:20],
            "validator_jar": "dijalankan" if os.environ.get("FHIR_VALIDATOR_JAR")
            else "tidak dijalankan",
            "params": {"chunks_per_session": chunks_per_session,
                       "samples_per_chunk": samples_per_chunk, "duplicate_every": duplicate_every},
            "formula": {"K_sampel": "N_tersimpan / N_terkirim x 100% (3.1)",
                        "D": "N_tersimpan - N_unik (3.2)"},
            "pass": passed}


def run_ctx(ctx):
    return run(ctx["client"], ctx["admin"], ctx["dataset"])
