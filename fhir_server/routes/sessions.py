"""Dashboard and board API (not FHIR): boards, test patients, sessions.

Errors use the same OperationOutcome body as the FHIR routes."""
import functools

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..authz import AuthzError
from ..repositories import audit
from ..services.fhir_service import FhirError
from ..services.sessions import SessionService
from ..validation.issues import Issue
from ..validation.outcome import to_outcome
from .deps import audit_actor, get_principal

router = APIRouter(prefix="/api", tags=["sessions"])


def _out(payload, status=200):
    return JSONResponse(status_code=status, content=payload)


def _err(exc):
    return JSONResponse(status_code=exc.status, content=to_outcome(exc.issues),
                        media_type="application/fhir+json")


async def _body(request):
    try:
        body = await request.json()
    except Exception:
        body = None
    if not isinstance(body, dict):
        raise FhirError([Issue(code="format",
                               details_text="Isi permintaan harus berupa objek JSON")], 400)
    return body


def _audit(request, principal, action, target, detail=None):
    audit.record(request.app.state.conn, action=action, target=target,
                 detail=detail, **audit_actor(request, principal))


def _svc(request):
    return SessionService(request.app.state.conn, request.app.state.settings)


def _handle(fn):
    @functools.wraps(fn)  # keeps the signature FastAPI reads for parameters
    async def wrapper(*args, **kw):
        try:
            return await fn(*args, **kw)
        except (FhirError, AuthzError) as exc:
            return _err(exc)
    return wrapper


@router.post("/board/session")
@_handle
async def board_session(request: Request):
    header = request.headers.get("Authorization", "")
    key = header.removeprefix("Bearer ").strip() if header.startswith("Bearer ") else ""
    body = await _body(request)
    return _out(_svc(request).board_session(key, str(body.get("id") or "")))


@router.get("/boards")
@_handle
async def list_boards(request: Request):
    return _out(_svc(request).list_boards(get_principal(request)))


@router.post("/boards")
@_handle
async def register_board(request: Request):
    principal = get_principal(request)
    body = await _body(request)
    created, dev_id = _svc(request).register_board(principal, body.get("id"),
                                                   body.get("key"))
    _audit(request, principal, "board_register", body.get("id"),
           {"device": f"Device/{dev_id}", "new": created})
    return _out({"id": body.get("id"), "device": f"Device/{dev_id}",
                 "created": created}, 201 if created else 200)


@router.post("/patients")
@_handle
async def create_patient(request: Request):
    principal = get_principal(request)
    body = await _body(request)
    made = _svc(request).create_test_patient(principal, body.get("label"))
    _audit(request, principal, "patient_create", made["patient"])
    return _out(made, 201)


@router.get("/sessions")
@_handle
async def list_sessions(request: Request):
    q = request.query_params
    open_only = q.get("open") in ("1", "true")
    try:
        page = int(q.get("page", 1))
    except ValueError:
        page = 0
    if page < 1:
        raise FhirError([Issue(code="value",
                               details_text="page harus 1 atau lebih")], 400)
    rows, total = _svc(request).list_sessions(
        get_principal(request), open_only, patient=q.get("patient"),
        doctor=q.get("doctor"), board=q.get("board"), page=page)
    return JSONResponse(content=rows, headers={"X-Total-Count": str(total)})


@router.post("/boards/{serial}/name")
@_handle
async def rename_board(request: Request, serial: str):
    principal = get_principal(request)
    body = await _body(request)
    out = _svc(request).rename_board(principal, serial, body.get("name"))
    _audit(request, principal, "board_rename", serial, {"name": out["name"]})
    return _out(out)


@router.post("/boards/{serial}/retire")
@_handle
async def retire_board(request: Request, serial: str):
    principal = get_principal(request)
    out = _svc(request).retire_board(principal, serial)
    _audit(request, principal, "board_retire", serial)
    return _out(out)


@router.post("/sessions")
@_handle
async def open_session(request: Request):
    principal = get_principal(request)
    body = await _body(request)
    sess = _svc(request).open_session(
        principal, body.get("board"), body.get("patient"), body.get("label"),
        body.get("practitioner"))
    _audit(request, principal, "session_open", sess["id"],
           {"board": sess["board"], "patient": sess["patient"],
            "practitioner": sess["practitioner"], "label": sess["label"]})
    return _out(sess, 201)


@router.post("/sessions/{session_id}/end")
@_handle
async def end_session(request: Request, session_id: str):
    principal = get_principal(request)
    sess = _svc(request).end_session(principal, session_id)
    _audit(request, principal, "session_end", session_id)
    return _out(sess)
