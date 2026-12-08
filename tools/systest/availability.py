"""T7 availability: what a user sees while the laptop server or the tunnel is
off, and how long until requests succeed again."""
import os
import time
from collections import Counter


def watch(probe, *, until_recovered=True, interval=0.5, timeout=600):
    """probe() -> HTTP status or None (no connection). Records up/down
    transitions; stops at the first recovery after a down period."""
    transitions, answers, state = [], Counter(), None
    start = time.monotonic()
    down_at = recovery = None
    while time.monotonic() - start < timeout:
        status = probe()
        now = round(time.monotonic() - start, 2)
        new = "up" if status == 200 else "down"
        if new == "down":
            answers["no connection" if status is None else str(status)] += 1
        if new != state:
            transitions.append({"t": now, "state": new, "status": status})
            if new == "down":
                down_at = now
            elif down_at is not None:
                recovery = round(now - down_at, 2)
                if until_recovered:
                    break
            state = new
        time.sleep(interval)
    return {"transitions": transitions, "down_answers": dict(answers), "recovery_s": recovery}


def _status(client, path):
    try:
        return client.get(path).status_code
    except ConnectionError:
        return None


def local(ctx):
    client, server = ctx["client"], ctx["server"]
    server.stop()
    while_down = {"api": _status(client, "/fhir-r4/v1/metadata"),
                  "page": _status(client, "/capture/login.html")}
    t0 = time.monotonic()
    ready_s = server.start()
    admin = client.login("admin", server.admin_password)
    ok = client.get("/api/sessions", token=admin).status_code == 200
    ctx["admin"] = admin
    return {"while_down": {k: v or "no connection" for k, v in while_down.items()},
            "restart_to_ready_s": round(ready_s, 2),
            "restart_to_first_authenticated_s": round(time.monotonic() - t0, 2),
            "first_authenticated_ok": ok,
            "data_kept": "lihat T3 OUTAGE (outbox menyimpan potongan selama server mati)",
            "pass": ok}


def hosted(ctx):
    """Run with the owner: they stop and start `make server`, then `make tunnel`."""
    client = ctx["client"]
    out = {}
    for what in ("server", "tunnel"):
        input(f"T7: hentikan `make {what}` sekarang, lalu tekan Enter... ")
        body = client.get("/fhir-r4/v1/metadata")
        page = _status(client, "/capture/login.html")
        print(f"T7: jalankan lagi `make {what}`; menunggu pulih...", flush=True)
        w = watch(lambda: _status(client, "/fhir-r4/v1/metadata"))
        out[what] = {"api_status_while_down": body.status_code,
                     "message_while_down": body.text[:200], "page_status_while_down": page,
                     **w}
    out["pass"] = all(v["api_status_while_down"] == 503 and v["page_status_while_down"] == 200
                      and v["recovery_s"] is not None for v in out.values())
    return out


def run_ctx(ctx):
    if ctx["target"] == "local":
        res = local(ctx)
        return {"local": res, "pass": res["pass"]}
    if os.environ.get("PRATA_OWNER_PRESENT") == "1":
        return {"hosted": hosted(ctx)}
    return {"not_run": "uji alamat publik dengan server/tunnel dimatikan perlu pemilik "
                       "(PRATA_OWNER_PRESENT=1)", "pass": None}
