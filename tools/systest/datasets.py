"""Campaign datasets (spec C6): synthetic patients, doctors with logins, boards,
made through the admin dashboard API. Sessions are opened later by the groups
that need them (a board writes only into its open session)."""
import secrets
from dataclasses import dataclass, field

# size: (patients, sessions); doctors = patients / 5; boards below
SIZES = {"small": (10, 50), "medium": (50, 250), "large": (100, 500)}
BOARDS = {"small": 2, "medium": 3, "large": 5}
A = "/fhir-r4/v1/admin"


@dataclass
class Dataset:
    size: str
    password: str
    sessions: int
    doctors: list = field(default_factory=list)    # {ref, username}
    patients: list = field(default_factory=list)   # {ref, username, doctor}
    accounts: list = field(default_factory=list)   # {username, role, ref}
    boards: list = field(default_factory=list)     # {id, key, device}


def _ok(r, what):
    if r.status_code not in (200, 201):
        raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:200]}")
    return r.json()


def build(client, admin_token, size, *, tag=None):
    n_patients, n_sessions = SIZES[size]
    tag = tag or secrets.token_hex(3)
    ds = Dataset(size=size, password="st-" + secrets.token_hex(8), sessions=n_sessions)
    for i in range(max(1, n_patients // 5)):
        doc = _ok(client.post(f"{A}/doctors", admin_token, {
            "name": f"dr. Uji {i + 1}", "nik": f"99001{i:011d}", "gender": "male"}),
            "create doctor")
        ref = f"Practitioner/{doc['id']}"
        user = f"st_{tag}_dr{i}"
        _ok(client.post(f"{A}/accounts", admin_token, {
            "username": user, "password": ds.password, "role": "doctor", "ref": ref}),
            "doctor login")
        ds.doctors.append({"ref": ref, "username": user})
        ds.accounts.append({"username": user, "role": "doctor", "ref": ref})
    for i in range(n_patients):
        doctor = ds.doctors[i % len(ds.doctors)]["ref"]
        p = _ok(client.post(f"{A}/patients", admin_token, {
            "name": f"Pasien Uji {i + 1}", "nik": f"99002{i:011d}",
            "gender": "female" if i % 2 else "male", "birth_date": "1980-01-01",
            "doctors": [doctor]}), "create patient")
        ref = f"Patient/{p['id']}"
        user = f"st_{tag}_pt{i}"
        _ok(client.post(f"{A}/accounts", admin_token, {
            "username": user, "password": ds.password, "role": "patient", "ref": ref}),
            "patient login")
        ds.patients.append({"ref": ref, "username": user, "doctor": doctor})
        ds.accounts.append({"username": user, "role": "patient", "ref": ref})
    for _ in range(BOARDS[size]):
        serial = "SIM-" + secrets.token_hex(4).upper()
        key = secrets.token_hex(32)
        b = _ok(client.post("/api/boards", admin_token, {"id": serial, "key": key}),
                "register board")
        ds.boards.append({"id": serial, "key": key, "device": b["device"]})
    return ds


def disable_accounts(client, admin_token, ds):
    """Spec C5: the campaign's logins are disabled at the end."""
    done = 0
    for a in ds.accounts:
        r = client.post(f"{A}/accounts/{a['username']}/disable", admin_token)
        done += r.status_code == 200
    return done
