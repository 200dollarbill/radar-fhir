"""Visit rules (doctor workspace D2, D8, D10 to D12, D20, D21): one open visit
per doctor and patient, the lock once a visit is finished, salah input,
corrections, and what finishing a visit writes."""
import copy

from .. import authz
from ..repositories import resources as res
from ..validation.issues import Issue, R_WAJIB_MISSING

CORRECTION_URL = "https://prata.haifa.workers.dev/fhir/StructureDefinition/correction-of"
OPEN = ("arrived", "in-progress")
LOCKED = "Kunjungan sudah selesai; gunakan Salah input atau Koreksi"
NOT_STARTED = "Kunjungan belum dimulai; muat ulang halaman pasien"
_FROZEN = ("subject", "serviceProvider", "identifier", "class")
_FINISH_FIELDS = ("status", "statusHistory", "period", "diagnosis", "meta")


def _fhir_error(issues, status):
    from .fhir_service import FhirError  # circular at import time
    return FhirError(issues, status)


def _rule(text):
    return _fhir_error([Issue(code="business-rule", details_text=text)], 409)


def _bad(text, expr):
    return _fhir_error([Issue(code="value", details_text=text, expression=expr,
                              rule_number=R_WAJIB_MISSING)], 400)


def _ref(doc, field):
    return ((doc or {}).get(field) or {}).get("reference")


def _participants(enc):
    return [(p.get("individual") or {}).get("reference")
            for p in (enc or {}).get("participant") or []]


def open_visit_for(conn, patient_ref, practitioner_ref):
    for enc in res.list(conn, "Encounter"):
        if (enc.get("status") in OPEN and _ref(enc, "subject") == patient_ref
                and practitioner_ref in _participants(enc)):
            return enc
    return None


def check_encounter_create(conn, payload):
    """D2: at most one open visit per doctor per patient."""
    patient = _ref(payload, "subject")
    for prac in _participants(payload):
        if prac and prac.startswith("Practitioner/") and \
                open_visit_for(conn, patient, prac):
            raise _rule("Sudah ada kunjungan terbuka untuk pasien ini;"
                        " lanjutkan kunjungan itu atau selesaikan dulu")


def _corrections(payload):
    return [e for e in payload.get("extension") or []
            if e.get("url") == CORRECTION_URL]


def _check_correction(conn, resource_type, payload, ext):
    expr = f"{resource_type}.extension[correction-of]"
    if len(ext) != 1:
        raise _bad("Satu entri hanya boleh mengoreksi satu entri", expr)
    target = (ext[0].get("valueReference") or {}).get("reference") or ""
    t, _, tid = target.partition("/")
    original = res.get(conn, t, tid) if t == resource_type and tid else None
    if original is None or not authz.is_doctor_entry(t, original) \
            or _ref(original, "subject") != _ref(payload, "subject") \
            or _ref(original, "encounter") != _ref(payload, "encounter"):
        raise _bad("correction-of harus menunjuk entri jenis yang sama pada"
                   " kunjungan dan pasien yang sama", expr)


def _status_path(resource_type):
    return ("verificationStatus", "clinicalStatus") \
        if resource_type == "Condition" else ("status",)


def _only_marked_error(resource_type, existing, payload):
    """D11: the update changes nothing but the status, to entered-in-error."""
    if authz.is_entered_in_error(resource_type, existing) or \
            not authz.is_entered_in_error(resource_type, payload):
        return False
    a, b = copy.deepcopy(existing), copy.deepcopy(payload)
    for doc in (a, b):
        doc.pop("meta", None)
        for key in _status_path(resource_type):
            doc.pop(key, None)
    return a == b


def check_entry_write(conn, resource_type, payload, existing):
    enc = authz.encounter_of(conn, payload)
    if enc is None or _ref(enc, "subject") != _ref(payload, "subject"):
        raise _bad("Entri harus untuk pasien kunjungan ini",
                   f"{resource_type}.encounter")
    if existing is None:
        ext = _corrections(payload)
        if ext:
            _check_correction(conn, resource_type, payload, ext)
            if enc.get("status") not in ("in-progress", "finished"):
                raise _rule(LOCKED)
        elif enc.get("status") == "arrived":
            raise _rule(NOT_STARTED)
        elif enc.get("status") != "in-progress":
            raise _rule(LOCKED)
        return
    # I-3: the correction link is set once, on create
    if _corrections(existing) != _corrections(payload):
        raise _bad("correction-of tidak boleh diubah",
                   f"{resource_type}.extension[correction-of]")
    for field in ("subject", "encounter"):
        if _ref(existing, field) != _ref(payload, field):
            raise _bad(f"{resource_type}.{field} tidak boleh diubah",
                       f"{resource_type}.{field}")
    if authz.author_ref(resource_type, existing) != \
            authz.author_ref(resource_type, payload):
        field = authz.AUTHOR_FIELD[resource_type]
        raise _bad(f"{resource_type}.{field} tidak boleh diubah",
                   f"{resource_type}.{field}")
    if enc.get("status") == "in-progress" and \
            not authz.is_entered_in_error(resource_type, existing):
        return
    if not _only_marked_error(resource_type, existing, payload):
        raise _rule(LOCKED)


def _forbidden(text):
    return _fhir_error([Issue(code="forbidden", details_text=text)], 403)


def check_encounter_update(conn, principal, existing, payload):
    """Review C-2 and I-1: a visit keeps its patient, clinic and identity;
    a doctor cannot add participants; a finished visit is closed to everyone
    but admins; finishing changes only status, history and the end time;
    other changes need the doctor to be assigned and active."""
    for field in _FROZEN:
        if existing.get(field) != payload.get(field):
            raise _bad(f"Encounter.{field} tidak boleh diubah", f"Encounter.{field}")
    if principal.kind == "admin":
        return
    if existing.get("status") == "finished":
        raise _rule("Kunjungan sudah selesai dan tidak bisa diubah")
    if principal.kind == "doctor" and \
            set(_participants(existing)) != set(_participants(payload)):
        raise _forbidden("Peserta kunjungan tidak boleh diubah")
    if payload.get("status") == "finished":
        a = {k: v for k, v in existing.items() if k not in _FINISH_FIELDS}
        b = {k: v for k, v in payload.items() if k not in _FINISH_FIELDS}
        start_kept = (existing.get("period") or {}).get("start") == \
            (payload.get("period") or {}).get("start")
        if a != b or not start_kept:
            raise _rule("Menyelesaikan kunjungan hanya mengubah status dan"
                        " waktu selesai")
        return
    if principal.kind == "doctor":
        pid = (_ref(existing, "subject") or "").partition("/")[2]
        if not authz.assigned(conn, principal.ref, pid) or \
                not authz.practitioner_active(conn, principal.ref):
            raise _forbidden(authz.NOT_ASSIGNED)


def _visit_diagnosis(conn, encounter_id):
    rows = conn.execute(
        "SELECT id FROM resources WHERE type='Condition' ORDER BY created, rowid")
    out = []
    for row in rows.fetchall():
        doc = res.get(conn, "Condition", row["id"])
        if _ref(doc, "encounter") == f"Encounter/{encounter_id}" and \
                not authz.is_entered_in_error("Condition", doc):
            out.append({"condition": {"reference": f"Condition/{doc['id']}"},
                        "rank": len(out) + 1})
    return out


def before_encounter_update(conn, existing, payload):
    """D21 and D8: finishing needs no open session and writes diagnosis."""
    if payload.get("status") != "finished" or existing.get("status") == "finished":
        return payload
    enc_ref = f"Encounter/{existing['id']}"
    row = conn.execute("SELECT label FROM board_sessions WHERE encounter_ref=?"
                       " AND ended IS NULL", (enc_ref,)).fetchone()
    if row is not None:
        raise _rule(f"Masih ada sesi terbuka ({row['label']}); akhiri sesi dulu")
    payload = dict(payload)
    diagnosis = _visit_diagnosis(conn, existing["id"])
    if diagnosis:
        payload["diagnosis"] = diagnosis
    else:
        payload.pop("diagnosis", None)
    return payload


def refresh_diagnosis(conn, encounter_id):
    """D8 after finish: the Encounter never lists a salah input diagnosis."""
    enc = res.get(conn, "Encounter", encounter_id)
    if not enc or enc.get("status") != "finished":
        return
    diagnosis = _visit_diagnosis(conn, encounter_id)
    if diagnosis == enc.get("diagnosis", []):
        return
    enc = dict(enc)
    if diagnosis:
        enc["diagnosis"] = diagnosis
    else:
        enc.pop("diagnosis", None)
    res.put(conn, "Encounter", encounter_id, enc)
