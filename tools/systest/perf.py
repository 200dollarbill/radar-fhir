"""T5 performance and capacity: latency per endpoint at 1, 10 and 25 concurrent
users, chunk upload throughput. Latency is timed on the client only.
Percentiles are nearest-rank."""
import math
import os
import secrets
import threading
import time

import httpx

from . import integrity

F = "/fhir-r4/v1"


def percentile(xs, p):
    if not xs:
        return None
    s = sorted(xs)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def stats(latencies, *, errors, seconds, throttled=0):
    r = lambda x: None if x is None else round(x, 1)  # noqa: E731
    return {"requests": len(latencies), "errors": errors, "throttled": throttled,
            "p50_ms": r(percentile(latencies, 50)), "p95_ms": r(percentile(latencies, 95)),
            "max_ms": r(max(latencies)) if latencies else None,
            "rps": round(len(latencies) / seconds, 2) if seconds else None}


def load(make_call, *, users, seconds):
    """make_call(user) -> call() returning an HTTP status (None = no connection).
    Each user calls in a loop until the time is up."""
    lat, errors, throttled, lock = [], [0], [0], threading.Lock()
    deadline = time.monotonic() + seconds

    def worker(u):
        call = make_call(u)
        while time.monotonic() < deadline:
            t0 = time.perf_counter()
            try:
                status = call()
            except Exception:  # a broken call is an error, not a crash
                status = None
            ms = (time.perf_counter() - t0) * 1000
            with lock:
                if status == 429:
                    throttled[0] += 1
                elif status is None or status >= 400:
                    errors[0] += 1
                else:
                    lat.append(ms)

    threads = [threading.Thread(target=worker, args=(u,)) for u in range(users)]
    start = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    out = stats(lat, errors=errors[0], seconds=time.monotonic() - start, throttled=throttled[0])
    out["requests"] += errors[0] + throttled[0]
    out["users"] = users
    return out


def _http(base_url, public):
    headers = {"X-PRATA-Public": "1"} if public else {}
    return httpx.Client(base_url=base_url, headers=headers, timeout=30)


def scenarios(base_url, public, admin, ds, cards, samples_per_chunk):
    P = ds.patients[0]
    doctor_user = next(d for d in ds.doctors if d["ref"] == P["doctor"])["username"]
    doctor = httpx.post(base_url + "/auth/token", json={"username": doctor_user,
                        "password": ds.password}, headers={"X-PRATA-Public": "1"} if public
                        else {}).json()["access_token"]
    auth = lambda t: {"Authorization": f"Bearer {t}"}  # noqa: E731

    def mk(fn):
        def make(u):
            h = _http(base_url, public)
            return lambda: fn(h, u)
        return make

    def chunk(h, u):
        card = cards[u % len(cards)]
        ch = integrity.make_chunk(capture="pf" + secrets.token_hex(4), index=0,
                                  slots=range(samples_per_chunk), first_slot=0,
                                  length=samples_per_chunk)
        return h.post(f"{F}/Observation", json=integrity.observation(ch, card),
                      headers=auth(card["token"])).status_code

    def patient_page(h, u):
        a = h.get(f"{F}/{P['ref']}", headers=auth(doctor)).status_code
        b = h.get(f"{F}/Observation?subject={P['ref']}&_count=100", headers=auth(doctor)).status_code
        return max(a, b)

    return {
        "login": mk(lambda h, u: h.post("/auth/token", json={
            "username": doctor_user, "password": ds.password}).status_code),
        "patient_search": mk(lambda h, u: h.get(
            f"{F}/Patient?general-practitioner={P['doctor']}&active=true", headers=auth(doctor)).status_code),
        "patient_page": mk(patient_page),
        "session_list": mk(lambda h, u: h.get("/api/sessions", headers=auth(admin)).status_code),
        "admin_summary": mk(lambda h, u: h.get("/fhir-r4/v1/admin/summary",
                                               headers=auth(admin)).status_code),
        "chunk_upload": mk(chunk),
    }


def run(client, admin, ds, *, base_url, public, users=(1, 10, 25), seconds=20,
        samples_per_chunk=1000):
    sessions, cards = [], []
    for i, board in enumerate(ds.boards):
        patient = ds.patients[i % len(ds.patients)]
        s = client.post("/api/sessions", admin, {"board": board["id"], "patient": patient["ref"],
                                                 "label": f"T5-{i}", "practitioner": patient["doctor"]})
        sessions.append(s.json()["id"])
        card = client.post("/api/board/session", board["key"], {"id": board["id"]}).json()
        card["token"] = board["key"]
        cards.append(card)
    results = {}
    try:
        for name, make in scenarios(base_url, public, admin, ds, cards, samples_per_chunk).items():
            results[name] = [load(make, users=n, seconds=seconds) for n in users]
    finally:
        for sid in sessions:
            client.post(f"/api/sessions/{sid}/end", admin)
    for row in results["chunk_upload"]:
        row["chunks_per_s"] = row["rps"]
        row["samples_per_s"] = round(row["rps"] * samples_per_chunk, 1) if row["rps"] else None
    cpu = os.environ.get("PRATA_WORKER_CPU_MS")
    return {"size": ds.size, "seconds_per_level": seconds, "users": list(users),
            "samples_per_chunk": samples_per_chunk, "endpoints": results,
            "worker_cpu_ms": cpu if cpu else "tidak diukur",
            "pass": None, "note": "latensi tanpa ambang lulus (spesifikasi C8)"}


def run_ctx(ctx):
    local = ctx["target"] == "local"
    return run(ctx["client"], ctx["admin"], ctx["dataset"], base_url=ctx["base_url"],
               public=local,
               seconds=int(os.environ.get("PRATA_PERF_SECONDS", 20 if local else 15)))
