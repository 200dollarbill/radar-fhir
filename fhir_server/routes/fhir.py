import re

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

from .. import authz
from ..authz import AuthzError
from ..repositories import audit
from ..repositories import resources as res
from ..services.fhir_service import FhirError
from ..validation import nik as nik_rule
from ..validation import parse
from ..validation.issues import Issue, L_PATIENT_IDENTITY
from ..validation.outcome import to_outcome
from .deps import audit_actor, get_principal, get_service

router = APIRouter(prefix="/fhir-r4/v1", tags=["fhir"])
_TYPES = tuple(parse.SUPPORTED_TYPES)
_INPUT_CT = ("application/json", "application/fhir+json")
_ACCEPT_OK = ("application/json", "application/fhir+json", "*/*")


def _json(payload, status=200, headers=None):
    return JSONResponse(status_code=status, content=payload,
                        headers=headers or {},
                        media_type="application/fhir+json")


def _error(exc):
    return JSONResponse(status_code=exc.status, content=to_outcome(exc.issues),
                        media_type="application/fhir+json")


def _check_media(request: Request):
    accept = request.headers.get("accept")
    if accept and not any(t in accept for t in _ACCEPT_OK):
        raise FhirError([Issue(code="not-supported",
                               details_text="Header Accept harus mengizinkan"
                                            " application/fhir+json")], 406)
    if request.method in ("POST", "PUT"):
        ct = request.headers.get("content-type", "")
        if not any(ct.startswith(t) for t in _INPUT_CT):
            raise FhirError([Issue(code="not-supported",
                                   details_text="Content-Type harus"
                                                " application/json atau"
                                                " application/fhir+json")], 415)


async def _payload(request: Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        raise FhirError([Issue(code="format",
                               details_text="Isi permintaan bukan JSON yang benar",
                               rule_number=10132)], 400)
    if not isinstance(body, dict):
        raise FhirError([Issue(code="format",
                               details_text="Isi permintaan harus berupa objek JSON")], 400)
    return body


def _audit(request, principal, action, target, detail=None):
    """Spec D9: one row per successful change; called after the write."""
    audit.record(request.app.state.conn, action=action, target=target,
                 detail=detail, **audit_actor(request, principal))


def _check_nik(svc, principal, action, type_, payload, previous=None):
    """Admin dashboard spec A1: records made over HTTP carry a synthetic NIK.
    Authorization answers first, so a caller who may not write never learns
    the NIK rule (system test campaign T4, 2026-12-01)."""
    if type_ not in ("Patient", "Practitioner"):
        return
    authz.check(principal, action, type_, previous if action == "update" else payload,
                conn=svc.conn)
    problem = nik_rule.check(payload, previous)
    if problem:
        raise FhirError([Issue(code="value", details_text=problem,
                               expression=f"{type_}.identifier",
                               rule_number=L_PATIENT_IDENTITY)], 400)


def _check_type(type_):
    if type_ not in _TYPES:
        raise FhirError([Issue(code="not-found",
                               details_text=f"Jenis resource tidak didukung:"
                                            f" {type_}")], 404)


@router.post("/Device/{rid}/$provision")
async def provision(rid: str, request: Request):
    try:
        _check_media(request)
        svc, principal = get_service(request), get_principal(request)
        body = await _payload(request)
        patient = body.get("patient")
        if not isinstance(patient, str) or not patient.startswith("Patient/"):
            raise FhirError([Issue(code="value",
                                   details_text='Isi permintaan harus berbentuk'
                                               ' {"patient": "Patient/{id}"}')],
                            400)
        token = svc.provision_device(principal, rid, patient)
        _audit(request, principal, "device_provision", f"Device/{rid}",
               {"patient": patient})
        return _json({"token": token, "device": f"Device/{rid}",
                      "patient": patient})
    except (FhirError, AuthzError) as exc:
        return _error(exc)


@router.get("/{type_}")
async def search(type_: str, request: Request):
    try:
        _check_media(request)
        _check_type(type_)
        svc, principal = get_service(request), get_principal(request)
        return _json(svc.search(principal, type_, dict(request.query_params)))
    except (FhirError, AuthzError) as exc:
        return _error(exc)


@router.post("/{type_}")
async def create(type_: str, request: Request):
    try:
        _check_media(request)
        _check_type(type_)
        svc, principal = get_service(request), get_principal(request)
        payload = await _payload(request)
        _check_nik(svc, principal, "create", type_, payload)
        cond = request.headers.get("If-None-Exist")
        if cond is not None:
            rid, doc, created = svc.conditional_create(principal, type_,
                                                       payload, cond)
            version = res.get_version(svc.conn, type_, rid) or 1
            if created:
                _audit(request, principal, "create", f"{type_}/{rid}")
            return _json(doc, status=201 if created else 200, headers={
                "Location": f"/fhir-r4/v1/{type_}/{rid}",
                "ETag": f'W/"{version}"'})
        rid, doc, version = svc.create(principal, type_, payload)
        _audit(request, principal, "create", f"{type_}/{rid}")
        return _json(doc, status=201, headers={
            "Location": f"/fhir-r4/v1/{type_}/{rid}",
            "ETag": f'W/"{version}"'})
    except (FhirError, AuthzError) as exc:
        return _error(exc)


@router.get("/{type_}/{rid}")
async def read(type_: str, rid: str, request: Request):
    try:
        _check_media(request)
        _check_type(type_)
        svc, principal = get_service(request), get_principal(request)
        doc = svc.read(principal, type_, rid)
        headers = {}
        version = res.get_version(svc.conn, type_, rid)
        if version is not None:
            headers["ETag"] = f'W/"{version}"'
        return _json(doc, headers=headers)
    except (FhirError, AuthzError) as exc:
        return _error(exc)


@router.get("/{type_}/{rid}/_history")
async def history(type_: str, rid: str, request: Request):
    try:
        _check_media(request)
        _check_type(type_)
        svc, principal = get_service(request), get_principal(request)
        return _json(svc.history(principal, type_, rid))
    except (FhirError, AuthzError) as exc:
        return _error(exc)


_IF_MATCH = re.compile(r'^(?:W/)?"?(\d+)"?$')


def _if_match(request: Request):
    """D14: W/"n", "n" or n; absent means no check."""
    raw = request.headers.get("If-Match")
    if raw is None:
        return None
    m = _IF_MATCH.match(raw.strip())
    if not m:
        raise FhirError([Issue(code="value",
                               details_text='If-Match harus berbentuk W/"<version>"',
                               expression="If-Match")], 400)
    return int(m.group(1))


@router.put("/{type_}/{rid}")
async def update(type_: str, rid: str, request: Request):
    try:
        _check_media(request)
        _check_type(type_)
        svc, principal = get_service(request), get_principal(request)
        payload = await _payload(request)
        if_match = _if_match(request)
        _check_nik(svc, principal, "update", type_, payload, res.get(svc.conn, type_, rid))
        _, doc, version = svc.update(principal, type_, rid, payload,
                                     if_match=if_match)
        _audit(request, principal, "update", f"{type_}/{rid}")
        return _json(doc, headers={"ETag": f'W/"{version}"'})
    except (FhirError, AuthzError) as exc:
        return _error(exc)


@router.delete("/{type_}/{rid}")
async def delete(type_: str, rid: str, request: Request):
    try:
        _check_media(request)
        _check_type(type_)
        svc, principal = get_service(request), get_principal(request)
        svc.delete(principal, type_, rid)
        _audit(request, principal, "delete", f"{type_}/{rid}")
        return Response(status_code=204)
    except (FhirError, AuthzError) as exc:
        return _error(exc)
