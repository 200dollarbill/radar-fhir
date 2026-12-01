"""Run the campaign: python -m systest.run --target local --groups T2,T6 --size small

Local: seeds a fresh database data/systest/campaign-<run id>.db and starts a
server on it. Hosted: talks to PRATA_BASE_URL; the laptop server must already be
serving a campaign database (spec C10), with PRATA_ADMIN_USER/PASSWORD set."""
import argparse
import json
import os
import platform
import secrets
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT / "data" / "systest"
HOSTED = "https://prata.haifa.workers.dev"


@dataclass
class Run:
    run_id: str
    dir: Path
    db_path: Path


def new_run(base_dir=BASE_DIR, now=None):
    """A run never reuses an id, a directory or a database file (fresh seeds)."""
    stamp = now or datetime.now(timezone.utc).isoformat()
    run_id = datetime.fromisoformat(stamp.replace("Z", "+00:00")).strftime("%Y%m%dT%H%M%SZ")
    base_dir = Path(base_dir)
    run_dir, db = base_dir / run_id, base_dir / f"campaign-{run_id}.db"
    if run_dir.exists() or db.exists():
        raise FileExistsError(run_id)
    run_dir.mkdir(parents=True)
    return Run(run_id, run_dir, db)


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LocalServer:
    """A server on a fresh campaign database; never data/fhir_server.db."""

    def __init__(self, db_path, port=None):
        self.db_path, self.port = Path(db_path), port or _free_port()
        self.admin_password = "admin-" + secrets.token_hex(8)
        self.env = {**os.environ, "FHIR_DB_PATH": str(self.db_path),
                    "FHIR_JWT_SECRET": secrets.token_hex(32),
                    "FHIR_ADMIN_PASSWORD": self.admin_password,
                    "FHIR_DOCTOR_PASSWORD": "doctor-" + secrets.token_hex(8),
                    "FHIR_PATIENT_PASSWORD": "patient-" + secrets.token_hex(8)}
        self.proc = None

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}"

    def seed(self):
        assert self.db_path.resolve() != (ROOT / "data" / "fhir_server.db").resolve()
        out = subprocess.run([sys.executable, "-m", "fhir_server", "--db", str(self.db_path),
                              "seed"], env=self.env, cwd=ROOT, capture_output=True, text=True,
                             check=True)
        return json.loads(out.stdout.strip().splitlines()[-1])

    def start(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "fhir_server", "--db", str(self.db_path), "serve",
             "--port", str(self.port)], env=self.env, cwd=ROOT,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return self.wait_ready()

    def wait_ready(self, timeout=30):
        import httpx
        start = time.monotonic()
        while time.monotonic() - start < timeout:
            try:
                if httpx.get(self.url + "/fhir-r4/v1/metadata", timeout=1).status_code == 200:
                    return time.monotonic() - start
            except httpx.HTTPError:
                pass
            time.sleep(0.1)
        raise TimeoutError("server did not start")

    def stop(self):
        if self.proc:
            self.proc.terminate()
            self.proc.wait(10)
            self.proc = None


def environment(target, base_url):
    def ver(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
        except OSError:
            return None
    return {"target": target, "base_url": base_url, "python": platform.python_version(),
            "node": ver(["node", "--version"]), "os": platform.platform(),
            "machine": platform.machine(), "cpus": os.cpu_count(),
            "git": ver(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"]),
            "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def _groups():
    """Group name -> callable(ctx) -> dict. Imported lazily per group."""
    def lazy(mod, fn="run"):
        def call(ctx):
            module = __import__(f"systest.{mod}", fromlist=[fn])
            return getattr(module, fn)(ctx)
        return call
    return {"T2": lazy("integrity", "run_ctx"), "T3": lazy("faults", "run_ctx"),
            "T4": lazy("security", "run_ctx"), "T5": lazy("perf", "run_ctx"),
            "T6": lazy("consistency", "run_ctx"), "T7": lazy("availability", "run_ctx")}


def main(argv=None):
    from . import client as client_mod
    from . import datasets, results
    p = argparse.ArgumentParser(prog="systest")
    p.add_argument("--target", choices=["local", "hosted"], default="local")
    p.add_argument("--groups", default="T2,T3,T4,T5,T6,T7")
    p.add_argument("--size", choices=list(datasets.SIZES), default="small")
    p.add_argument("--base-url", default=os.environ.get("PRATA_BASE_URL", HOSTED))
    args = p.parse_args(argv)
    run = new_run()
    print(f"run {run.run_id} -> {run.dir}")
    server = None
    if args.target == "local":
        server = LocalServer(run.db_path)
        server.seed()
        server.start()
        base, admin_user, admin_pw = server.url, "admin", server.admin_password
    else:
        base = args.base_url
        admin_user = os.environ.get("PRATA_ADMIN_USER", "admin")
        admin_pw = os.environ["PRATA_ADMIN_PASSWORD"]
    try:
        results.write(run.dir, "ENV", {**environment(args.target, base), "size": args.size,
                                       "groups": args.groups, "run_id": run.run_id})
        c = client_mod.Client(base, public=args.target == "local")
        admin = c.login(admin_user, admin_pw)
        ds = datasets.build(c, admin, args.size)
        ctx = {"client": c, "admin": admin, "dataset": ds, "target": args.target,
               "base_url": base, "server": server, "run": run}
        for g in args.groups.split(","):
            print(f"{g} ...", flush=True)
            started = time.monotonic()
            try:
                data = _groups()[g](ctx)
            except Exception as exc:  # a broken group is reported, not hidden
                data = {"error": f"{type(exc).__name__}: {exc}"}
            data["duration_s"] = round(time.monotonic() - started, 1)
            results.write(run.dir, g, data)
            print(f"{g} done in {data['duration_s']} s", flush=True)
        admin = c.login(admin_user, admin_pw)
        results.write(run.dir, "CLEANUP", {"accounts_disabled": datasets.disable_accounts(
            c, admin, ds), "accounts": len(ds.accounts)})
    finally:
        if server:
            server.stop()
    print(f"results in {run.dir}")


if __name__ == "__main__":
    main()
