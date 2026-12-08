"""T3 packet loss and faults: the shipped uploader (upload_driver.mjs) records
through the fault proxy; the store is then counted directly on the server."""
import json
import socket
import subprocess
import threading
import time
from pathlib import Path

from .integrity import finish_visit
from .proxy import FaultProxy, ProxyThread

HERE = Path(__file__).resolve().parent
FHIR = "/fhir-r4/v1"
LOSS = [0, 0.01, 0.05, 0.10, 0.20]
DELAY = [0, 200, 1000]


def _port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _ok(r, what):
    if r.status_code not in (200, 201):
        raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:200]}")
    return r.json()


def _open(client, admin, ds, label):
    board, patient = ds.boards[0], ds.patients[0]
    sess = _ok(client.post("/api/sessions", admin, {
        "board": board["id"], "patient": patient["ref"], "label": label,
        "practitioner": patient["doctor"]}), "open session")
    card = _ok(client.post("/api/board/session", board["key"], {"id": board["id"]}), "card")
    card["token"] = board["key"]
    return sess, card


def _stored(client, admin, encounter):
    bundle = _ok(client.get(f"{FHIR}/Observation?encounter={encounter}&_count=100", admin),
                 "count stored")
    idents = [((e["resource"].get("identifier") or [{}])[0]).get("value")
              for e in bundle.get("entry", [])]
    return len(idents), len(idents) - len(set(idents))


def _driver(base, card, chunks, samples, interval_ms=0, timeout_s=600):
    cmd = ["node", str(HERE / "upload_driver.mjs"), "--base", base, "--chunks", str(chunks),
           "--samples", str(samples), "--interval-ms", str(interval_ms),
           "--timeout-s", str(timeout_s), "--card", json.dumps(card)]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def _result(proc):
    out, err = proc.communicate()
    lines = [l for l in out.splitlines() if l.startswith("{")]
    if not lines:
        raise RuntimeError(f"driver failed: {err[-400:]}")
    return json.loads(lines[-1])


def scenario(client, admin, ds, server, *, loss, delay_ms, chunks=20, samples_per_chunk=1000,
             label, seed=1):
    sess, card = _open(client, admin, ds, f"T3-{label}")
    proxy = FaultProxy(_port(), "127.0.0.1", server.port, drop=loss, delay_ms=delay_ms,
                       seed=seed)
    with ProxyThread(proxy):
        drv = _result(_driver(f"http://127.0.0.1:{proxy.listen_port}", card, chunks,
                              samples_per_chunk))
    _ok(client.post(f"/api/sessions/{sess['id']}/end", admin), "end session")
    finish_visit(client, admin, card["encounter"])
    stored, dups = _stored(client, admin, card["encounter"])
    return {"label": label, "loss": loss, "delay_ms": delay_ms, "chunks": chunks,
            "stored": stored, "duplicates": dups, "driver": drv, "proxy": proxy.counters(),
            "pass": stored == chunks and dups == 0 and drv["rejected"] == 0}


def outage(client, admin, ds, server, *, down_s=30, chunks=20, samples_per_chunk=1000,
           interval_ms=1000):
    """The server stops for down_s seconds in the middle of a recording."""
    sess, card = _open(client, admin, ds, "T3-OUTAGE")
    proc = _driver(server.url, card, chunks, samples_per_chunk, interval_ms)
    deadline = time.monotonic() + 120
    while _stored(client, admin, card["encounter"])[0] < 3 and time.monotonic() < deadline:
        time.sleep(0.2)
    stored_before = _stored(client, admin, card["encounter"])[0]
    server.stop()
    stopped = time.monotonic()
    time.sleep(down_s)
    server.start()
    restarted = time.monotonic()
    drv = _result(proc)
    finished = time.monotonic()
    admin = client.login("admin", server.admin_password)
    _ok(client.post(f"/api/sessions/{sess['id']}/end", admin), "end session")
    finish_visit(client, admin, card["encounter"])
    stored, dups = _stored(client, admin, card["encounter"])
    return {"label": "OUTAGE", "down_s": round(restarted - stopped, 1), "chunks": chunks,
            "stored_before_outage": stored_before, "stored": stored, "duplicates": dups,
            "driver": drv, "recovery_s": round(finished - restarted, 1),
            "pass": stored == chunks and dups == 0 and drv["rejected"] == 0}, admin


def run_ctx(ctx):
    client, admin, ds, server = ctx["client"], ctx["admin"], ctx["dataset"], ctx["server"]
    if ctx["target"] != "local":
        return {"not_run": "Kisi kehilangan paket dijalankan lokal: proxy TCP tidak dapat "
                           "disisipkan di depan HTTPS Cloudflare tanpa memalsukan sertifikat. "
                           "Uji tunnel mati 30 s di alamat publik dijalankan bersama pemilik.",
                "pass": None}
    grid = []
    for loss in LOSS:
        for delay in DELAY:
            grid.append(scenario(client, admin, ds, server, loss=loss, delay_ms=delay,
                                 label=f"L{int(loss * 100)}-D{delay}", seed=11))
    out, admin = outage(client, admin, ds, server)
    ctx["admin"] = admin
    return {"grid": grid, "outage": out, "pass": all(g["pass"] for g in grid) and out["pass"],
            "tunnel_outage": "tidak dijalankan lokal (perlu pemilik dan cloudflared)"}
