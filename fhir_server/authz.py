from .auth.jwt import Principal
from .repositories import resources as res
from .validation.issues import Issue, L_AUTH


class AuthzError(Exception):
    def __init__(self, message="Akses ditolak"):
        super().__init__(message)
        self.issues = [Issue(code="forbidden", details_text=message,
                             rule_number=L_AUTH)]
        self.status = 403


# Doctor workspace D16: the doctor's entries and their author element.
ENTRY_TYPES = {"Condition", "CarePlan", "ClinicalImpression"}
AUTHOR_FIELD = {"Condition": "recorder",
                "CarePlan": "author", "ClinicalImpression": "assessor",
                "Observation": "performer"}
CLINICAL_TYPES = {"Encounter", "Observation"} | ENTRY_TYPES
_RAW = ("urn:prata:radar-signal", "raw-capture")
_VER = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
NOT_ASSIGNED = "Anda tidak ditugaskan untuk pasien ini"

_DOCTOR_READABLE = {"Organization", "Location", "Practitioner", "Patient",
                    "Device"} | CLINICAL_TYPES
# D18: patients read their advice, never a diagnosis or the clinical note
# (Resep removed 2026-12-02)
_PATIENT_READABLE = {"Patient", "Encounter", "Observation", "CarePlan"}
_PATIENT_SEARCHABLE = ("Encounter", "Observation", "CarePlan")


def is_doctor_entry(resource_type, doc) -> bool:
    """A resource a doctor writes on a visit (not a board's raw chunk)."""
    if resource_type in ENTRY_TYPES:
        return True
    if resource_type == "Observation":
        c0 = (((doc or {}).get("code") or {}).get("coding") or [{}])[0]
        return (c0.get("system"), c0.get("code")) != _RAW
    return False


def is_entered_in_error(resource_type, doc) -> bool:
    doc = doc or {}
    if resource_type == "Condition":
        return any(c.get("system") == _VER and c.get("code") == "entered-in-error"
                   for c in (doc.get("verificationStatus") or {}).get("coding") or [])
    return doc.get("status") == "entered-in-error"


def author_ref(resource_type, doc):
    value = (doc or {}).get(AUTHOR_FIELD[resource_type])
    if isinstance(value, list):
        value = value[0] if value else None
    return (value or {}).get("reference") if isinstance(value, dict) else None


def practitioner_active(conn, ref) -> bool:
    if not ref or not ref.startswith("Practitioner/"):
        return False
    doc = res.get(conn, "Practitioner", ref.split("/", 1)[1])
    if not doc or doc.get("active") is False:
        return False
    return conn.execute("SELECT 1 FROM accounts WHERE subject_ref=? AND active=0",
                        (ref,)).fetchone() is None


def encounter_of(conn, resource):
    ref = ((resource or {}).get("encounter") or {}).get("reference", "")
    if not ref.startswith("Encounter/"):
        return None
    return res.get(conn, "Encounter", ref.split("/", 1)[1])


def _own_id(principal: Principal) -> str | None:
    if principal.ref and "/" in principal.ref:
        return principal.ref.split("/", 1)[1]
    return None


def participates_in_patient(conn, practitioner_ref, patient_id) -> bool:
    for enc in res.list(conn, "Encounter"):
        if (enc.get("subject") or {}).get("reference") != f"Patient/{patient_id}":
            continue
        for p in enc.get("participant") or []:
            if (p.get("individual") or {}).get("reference") == practitioner_ref:
                return True
    return False


def assigned(conn, practitioner_ref, patient_id) -> bool:
    """Spec D5: the patient lists this doctor in Patient.generalPractitioner."""
    if not practitioner_ref or not patient_id:
        return False
    doc = res.get(conn, "Patient", patient_id)
    return any((gp or {}).get("reference") == practitioner_ref
               for gp in (doc or {}).get("generalPractitioner") or [])


def doctor_sees_patient(conn, practitioner_ref, patient_id) -> bool:
    """Assigned, or took part in one of the patient's Encounters."""
    return assigned(conn, practitioner_ref, patient_id) or \
        participates_in_patient(conn, practitioner_ref, patient_id)


def _subject_id(resource):
    ref = ((resource or {}).get("subject") or {}).get("reference") or ""
    return ref.split("/", 1)[1] if ref.startswith("Patient/") else None


def _doctor_reads_patient(conn, principal, resource) -> bool:
    pid = resource.get("id")
    return bool(pid) and doctor_sees_patient(conn, principal.ref, pid)


def doctor_reads_clinical(conn, principal, resource_type, resource) -> bool:
    """Spec D6 / workspace D17: an assigned doctor reads the patient's whole
    history; any other doctor only Encounters they took part in and every
    resource recorded on one of them."""
    if assigned(conn, principal.ref, _subject_id(resource)):
        return True
    if resource_type == "Encounter":
        return doctor_reads_encounter(resource or {}, principal)
    return doctor_reads_observation(conn, principal, resource)


def _check_doctor_entry(conn, principal, resource_type, resource):
    """D16: only the visit's doctor, still assigned and active, as author."""
    if not assigned(conn, principal.ref, _subject_id(resource)) or \
            not practitioner_active(conn, principal.ref):
        raise AuthzError(NOT_ASSIGNED)
    enc = encounter_of(conn, resource)
    if enc is None or not doctor_reads_encounter(enc, principal):
        raise AuthzError("Hanya dokter kunjungan ini yang boleh menulis di"
                         " kunjungan ini")
    if author_ref(resource_type, resource) != principal.ref:
        raise AuthzError(f"{resource_type}.{AUTHOR_FIELD[resource_type]} harus"
                         " dokter yang masuk")


def doctor_reads_encounter(resource, principal) -> bool:
    for p in resource.get("participant") or []:
        if (p.get("individual") or {}).get("reference") == principal.ref:
            return True
    return False


def doctor_reads_observation(conn, principal, resource) -> bool:
    enc_ref = (resource.get("encounter") or {}).get("reference", "")
    if not enc_ref or "/" not in enc_ref:
        return False
    enc = res.get(conn, "Encounter", enc_ref.split("/", 1)[1])
    if not enc:
        return False
    return doctor_reads_encounter(enc, principal)


def check(principal, action, resource_type, resource=None, *, conn=None):
    if principal.kind == "admin":
        return None
    if resource_type == "ValueSet":
        # D9: the shared code list; every login reads it, only admins write
        if action == "read" and principal.kind in ("doctor", "patient"):
            return None
        raise AuthzError("Hanya admin yang boleh mengubah ValueSet")
    if principal.kind == "doctor":
        if action == "delete":
            raise AuthzError("Dokter tidak boleh menghapus data")
        if action in ("create", "update"):
            if resource_type == "Encounter":
                if action == "create":
                    # D15: the care link is closed
                    if not assigned(conn, principal.ref, _subject_id(resource)) \
                            or not practitioner_active(conn, principal.ref):
                        raise AuthzError(NOT_ASSIGNED)
                    # review C-2: a doctor opens a visit for themself only
                    others = [(p.get("individual") or {}).get("reference")
                              for p in (resource or {}).get("participant") or []]
                    if any(r != principal.ref for r in others):
                        raise AuthzError("Dokter hanya membuka kunjungan atas"
                                         " namanya sendiri")
                elif not doctor_reads_encounter(resource or {}, principal):
                    raise AuthzError("Anda bukan dokter di kunjungan ini")
                return None
            if is_doctor_entry(resource_type, resource):
                _check_doctor_entry(conn, principal, resource_type, resource)
                return None
            raise AuthzError(f"Dokter tidak boleh melakukan {action} pada {resource_type}")
        if resource_type not in _DOCTOR_READABLE:
            raise AuthzError(f"Dokter tidak boleh membaca {resource_type}")
        if resource_type == "Patient":
            if not _doctor_reads_patient(conn, principal, resource):
                raise AuthzError("Anda bukan dokter untuk pasien ini")
        elif resource_type in CLINICAL_TYPES and \
                not doctor_reads_clinical(conn, principal, resource_type, resource):
            raise AuthzError(
                f"Anda belum pernah menangani kunjungan untuk {resource_type} ini")
        return None
    if principal.kind == "patient":
        if action != "read":
            raise AuthzError("Pasien hanya boleh membaca")
        if resource_type not in _PATIENT_READABLE:
            raise AuthzError(f"Pasien tidak boleh membaca {resource_type}")
        own = _own_id(principal)
        if resource_type == "Patient":
            if resource.get("id") != own:
                raise AuthzError("Pasien hanya boleh membaca datanya sendiri")
        else:
            subj = (resource.get("subject") or {}).get("reference") or ""
            if not subj.endswith(f"/{own}"):
                raise AuthzError("Pasien hanya boleh membaca datanya sendiri")
            if is_entered_in_error(resource_type, resource):
                raise AuthzError("Entri ini sudah ditandai salah input")
        return None
    if principal.kind == "device":
        if action == "create" and resource_type == "Observation":
            subj = (resource.get("subject") or {}).get("reference")
            dev = (resource.get("device") or {}).get("reference")
            if subj != principal.patient_id or dev != f"Device/{principal.device_id}":
                raise AuthzError("Token perangkat tidak diizinkan untuk Observation ini")
            return None
        if action == "read" and resource_type == "Observation":
            dev = (resource.get("device") or {}).get("reference")
            if dev != f"Device/{principal.device_id}":
                raise AuthzError("Perangkat hanya boleh membaca Observation miliknya")
            return None
        if (action == "read" and resource_type == "Device"
                and resource.get("id") == principal.device_id):
            return None
        raise AuthzError("Token perangkat tidak diizinkan untuk tindakan ini")
    raise AuthzError("Jenis pengguna tidak dikenal")


def filter_search(principal, resource_type, params, conn) -> dict:
    params = dict(params)
    if principal.kind == "admin":
        return params
    if resource_type == "ValueSet" and principal.kind in ("doctor", "patient"):
        return params
    if principal.kind == "patient":
        own_id = _own_id(principal)
        if own_id is None:
            raise AuthzError("Akun pasien ini belum terhubung ke data pasien")
        if resource_type == "Patient":
            if "identifier" in params:
                if not str(params["identifier"]).endswith(own_id):
                    raise AuthzError("Pasien hanya boleh mencari datanya sendiri")
                params.pop("identifier")
            if "id" in params and params["id"] != own_id:
                raise AuthzError("Pasien hanya boleh mencari datanya sendiri")
            params["id"] = own_id
            return params
        if resource_type not in _PATIENT_SEARCHABLE:
            raise AuthzError(f"Pasien tidak boleh mencari {resource_type}")
        subject = params.get("subject") or params.get("patient")
        if subject is None:
            params["subject"] = principal.ref
        elif subject != principal.ref:
            raise AuthzError("Pasien hanya boleh mencari datanya sendiri")
        return params
    if principal.kind == "doctor":
        if resource_type == "Patient":
            # post-filter by participation in the service (marker keyed
            # to the search post-filter, see FhirService.search)
            params["_scope_participant"] = principal.ref
            # a disabled patient leaves the doctor's list (Pasien saya) but
            # not their reach: ask with active=false, or read directly
            params.setdefault("active", "true")
            return params
        if resource_type in CLINICAL_TYPES:
            subject = params.get("subject") or params.get("patient")
            if subject:
                pid = subject.split("/", 1)[1] if "/" in subject else subject
                if not doctor_sees_patient(conn, principal.ref, pid):
                    raise AuthzError(
                        "Anda belum pernah menangani kunjungan pasien ini")
            # rows are still post-filtered (doctor_reads_clinical): an
            # unassigned doctor sees only encounters they are on (final review
            # issue 4); an assigned doctor sees the patient's whole history
            params["_scope_participant"] = principal.ref
            return params
        if resource_type in ("Organization", "Location", "Practitioner", "Device"):
            return params
        raise AuthzError(f"Dokter tidak boleh mencari {resource_type}")
    if principal.kind == "device":
        if resource_type == "Observation":
            subject = params.get("subject") or params.get("patient")
            if subject and subject != principal.patient_id:
                raise AuthzError("Perangkat hanya boleh mencari pasien yang ditugaskan")
            params["subject"] = principal.patient_id
            return params
        raise AuthzError(f"Perangkat tidak boleh mencari {resource_type}")
    raise AuthzError("Jenis pengguna tidak dikenal")
