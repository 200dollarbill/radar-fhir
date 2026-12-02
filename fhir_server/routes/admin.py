"""Account management and the audit log, for admins (spec D9, D10, D11).

Allowed from the internet since 2026-12-01 (roadmap R2): the server decides
who may. Admin accounts are made and changed only on the laptop CLI; over HTTP
an admin manages doctor and patient accounts."""
import sqlite3

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..auth import policy
from ..auth.passwords import hash_password
from ..authz import AuthzError
from ..repositories import accounts, audit
from ..repositories import resources as res
from ..services.fhir_service import FhirError
from ..services.admin import AdminService
from ..services.sessions import make_test_practitioner, set_assignment
from ..validation.issues import Issue
from ..validation.outcome import to_outcome
from .deps import audit_actor, get_principal, get_service

router = APIRouter(prefix="/fhir-r4/v1/admin", tags=["admin"])

ROLE_TYPE = {"doctor": "Practitioner", "patient": "Patient"}


def _err(exc):
    return JSONResponse(status_code=exc.status, content=to_outcome(exc.issues),
                        media_type="application/fhir+json")


def _ok(content, status=200):
    return JSONResponse(status_code=status, content=content,
                        media_type="application/fhir+json")


def _bad(text, status=400, code="value"):
    return FhirError([Issue(code=code, details_text=text)], status)


def _admin(request: Request):
    principal = get_principal(request)
    if principal.kind != "admin":
        raise AuthzError("Hanya admin yang boleh mengatur akun")
    return principal


async def _json_object(request: Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        raise _bad("Isi permintaan bukan JSON yang benar", code="format") from None
    if not isinstance(body, dict):
        raise _bad("Isi permintaan harus berupa objek JSON", code="format")
    return body


def _log(request, principal, action, target, detail=None):
    audit.record(request.app.state.conn, action=action, target=target,
                 detail=detail, **audit_actor(request, principal))


def _managed(conn, username):
    """The doctor or patient account an admin may change over HTTP."""
    acct = next((a for a in accounts.list_all(conn)
                 if a["username"] == username), None)
    if acct is None:
        raise _bad(f"Akun {username} tidak ditemukan", 404, "not-found")
    if acct["role"] == "admin":
        raise AuthzError("Akun admin hanya diubah di laptop")
    return acct


@router.post("/accounts")
async def create_account(request: Request):
    try:
        principal = _admin(request)
        body = await _json_object(request)
        conn = request.app.state.conn
        username, password = body.get("username"), body.get("password")
        role, ref, name = body.get("role"), body.get("ref"), body.get("name")
        if role == "admin":
            raise AuthzError("Akun admin hanya dibuat di laptop")
        if not isinstance(username, str) or not isinstance(password, str) \
                or role not in ROLE_TYPE:
            raise _bad("Nama pengguna, kata sandi dan peran (doctor|patient) wajib diisi")
        if not policy.USERNAME.fullmatch(username):
            raise _bad("Nama pengguna 3 sampai 32 huruf, angka, titik,"
                       " garis bawah atau tanda hubung")
        problem = policy.check_password(username, password)
        if problem:
            raise _bad(problem)
        if any(a["username"] == username for a in accounts.list_all(conn)):
            raise _bad(f"Nama pengguna {username} sudah dipakai", 409,
                       "duplicate")
        rtype = ROLE_TYPE[role]
        if ref is not None:
            if not isinstance(ref, str) or not ref.startswith(rtype + "/"):
                raise _bad(f"ref harus berbentuk {rtype}/<id>")
            if not res.exists(conn, rtype, ref.split("/", 1)[1]):
                raise FhirError([Issue(
                    code="value", details_text=f"Referensi tidak ditemukan: {ref}",
                    expression="Account.ref", rule_number=20002)], 400)
        elif role == "doctor" and isinstance(name, str) and name.strip():
            prac = make_test_practitioner(get_service(request), name.strip())
            ref = f"Practitioner/{prac['id']}"
        else:
            raise _bad("Akun dokter perlu ref atau nama; akun pasien perlu ref")
        try:
            accounts.create(conn, username, hash_password(password), role, ref)
        except sqlite3.IntegrityError:
            raise _bad(f"Nama pengguna {username} sudah dipakai", 409,
                       "duplicate") from None
        _log(request, principal, "account_create", username,
             {"role": role, "ref": ref})
        return _ok({"username": username, "role": role, "ref": ref}, 201)
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.get("/accounts")
async def list_accounts(request: Request):
    try:
        _admin(request)
        return _ok([{"username": r["username"], "role": r["role"],
                     "ref": r["subject_ref"], "active": bool(r["active"])}
                    for r in accounts.list_all(request.app.state.conn)])
    except (FhirError, AuthzError) as exc:
        return _err(exc)


async def _set_active(request, username, active):
    try:
        principal = _admin(request)
        conn = request.app.state.conn
        own = accounts.get(conn, principal.account_id)
        if not active and own and own["username"] == username:
            raise AuthzError("Admin tidak dapat menonaktifkan akunnya sendiri")
        _managed(conn, username)
        accounts.set_active(conn, username, active)
        _log(request, principal,
             "account_enable" if active else "account_disable", username)
        return _ok({"username": username, "active": active})
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.post("/accounts/{username}/disable")
async def disable_account(username: str, request: Request):
    return await _set_active(request, username, False)


@router.post("/accounts/{username}/enable")
async def enable_account(username: str, request: Request):
    return await _set_active(request, username, True)


@router.post("/accounts/{username}/password")
async def reset_password(username: str, request: Request):
    try:
        principal = _admin(request)
        conn = request.app.state.conn
        _managed(conn, username)
        password = (await _json_object(request)).get("password")
        if not isinstance(password, str):
            raise _bad("Kata sandi wajib diisi")
        problem = policy.check_password(username, password)
        if problem:
            raise _bad(problem)
        if not accounts.set_password(conn, username, hash_password(password)):
            raise _bad(f"Akun {username} tidak aktif", 409, "business-rule")
        _log(request, principal, "account_password", username)
        return _ok({"username": username})
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.get("/audit")
async def audit_log(request: Request):
    try:
        _admin(request)
        q = request.query_params
        try:
            limit = min(max(int(q.get("limit", 50)), 1), 200)
            before = int(q["before"]) if q.get("before") else None
        except ValueError:
            raise _bad("limit dan before harus bilangan bulat") from None
        return _ok(audit.list(request.app.state.conn, limit=limit,
                              before_id=before, actor=q.get("actor") or None,
                              action=q.get("action") or None))
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.post("/assignments")
async def assignment(request: Request):
    """Assign a patient to a doctor, or remove that (spec D5)."""
    try:
        principal = _admin(request)
        body = await _json_object(request)
        assigned = body.get("assigned", True)
        set_assignment(get_service(request), principal, body.get("patient"),
                       body.get("practitioner"), assigned)
        _log(request, principal, "assign" if assigned else "unassign",
             body["patient"], {"practitioner": body["practitioner"]})
        return _ok({"patient": body["patient"],
                    "practitioner": body["practitioner"], "assigned": assigned})
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.get("/summary")
async def summary(request: Request):
    try:
        principal = _admin(request)
        return _ok(_admin_svc(request).summary(principal))
    except (FhirError, AuthzError) as exc:
        return _err(exc)


# --- patients and doctors (admin dashboard spec A1 to A5) ---

def _admin_svc(request):
    return AdminService(request.app.state.conn, request.app.state.settings)


def _resource(doc, status=200):
    return JSONResponse(status_code=status, content=doc,
                        media_type="application/fhir+json",
                        headers={"ETag": f'W/"{doc["meta"]["versionId"]}"'})


RTYPE = {"patients": ("Patient", "patient"), "doctors": ("Practitioner", "doctor")}


@router.post("/{kind}")
async def create_person(kind: str, request: Request):
    if kind not in RTYPE:
        return _err(_bad("Tidak ditemukan", 404, "not-found"))
    rtype, word = RTYPE[kind]
    try:
        principal = _admin(request)
        form = await _json_object(request)
        svc = _admin_svc(request)
        doc = (svc.create_patient if kind == "patients" else
               svc.create_doctor)(principal, form)
        _log(request, principal, f"{word}_create", f"{rtype}/{doc['id']}")
        return _resource(doc, 201)
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.put("/{kind}/{rid}")
async def update_person(kind: str, rid: str, request: Request):
    if kind not in RTYPE:
        return _err(_bad("Tidak ditemukan", 404, "not-found"))
    rtype, word = RTYPE[kind]
    try:
        principal = _admin(request)
        form = await _json_object(request)
        svc = _admin_svc(request)
        doc = (svc.update_patient if kind == "patients" else
               svc.update_doctor)(principal, rid, form, form.get("version"))
        _log(request, principal, f"{word}_update", f"{rtype}/{rid}")
        return _resource(doc)
    except (FhirError, AuthzError) as exc:
        return _err(exc)


@router.post("/{kind}/{rid}/active")
async def set_person_active(kind: str, rid: str, request: Request):
    if kind not in RTYPE:
        return _err(_bad("Tidak ditemukan", 404, "not-found"))
    rtype, word = RTYPE[kind]
    try:
        principal = _admin(request)
        active = (await _json_object(request)).get("active")
        svc = _admin_svc(request)
        doc = (svc.set_patient_active if kind == "patients" else
               svc.set_doctor_active)(principal, rid, active)
        _log(request, principal,
             f"{word}_enable" if active else f"{word}_disable", f"{rtype}/{rid}")
        return _resource(doc)
    except (FhirError, AuthzError) as exc:
        return _err(exc)
