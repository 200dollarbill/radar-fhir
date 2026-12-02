"""Boards, test patients and capture sessions for the dashboard.

Spec: docs/design/specs/2026-11-18-board-sessions-and-navigation-design.md.
FHIR writes go through FhirService, so the normal validation rules apply.
"""
import re
import secrets
import sqlite3
from datetime import datetime, timezone

from .. import authz
from ..auth.jwt import Principal
from ..repositories import boards as boards_repo
from ..repositories import resources as res
from ..validation.issues import Issue
from . import visits
from .fhir_service import FhirError, FhirService

BOARD_ID = re.compile(r"[0-9A-F]{12}|SIM-[0-9A-F]{8}")
BOARD_KEY = re.compile(r"[0-9a-f]{64}")
LABEL = re.compile(r"[A-Za-z0-9-]{1,32}")
ADMIN = Principal(kind="admin")


def _err(status, text, code="value"):
    return FhirError([Issue(code=code, details_text=text)], status)


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _id(ref):
    return ref.split("/", 1)[1] if ref and "/" in ref else ref


def _name(doc):
    names = (doc or {}).get("name") or []
    return names[0].get("text") if names else None


def synthetic_address(city="Jakarta Pusat"):
    """The address SATUSEHAT validation needs on a Patient, for records made
    from a form that does not ask for one (test data only)."""
    return {
        "use": "home", "line": ["Sesi capture"], "city": city,
        "postalCode": "10110", "country": "ID",
        "extension": [{
            "url": "https://fhir.kemkes.go.id/r4/StructureDefinition/"
                   "administrativeCode",
            "extension": [
                {"url": "province", "valueCode": "31"},
                {"url": "city", "valueCode": "3171"},
                {"url": "district", "valueCode": "317101"},
                {"url": "village", "valueCode": "317101001"},
                {"url": "rt", "valueCode": "001"},
                {"url": "rw", "valueCode": "001"}]}]}


def board_name(device):
    names = (device or {}).get("deviceName") or []
    return names[0].get("name") if names else None


def board_retired(conn, board) -> bool:
    dev = res.get(conn, "Device", board["device_id"]) or {}
    return dev.get("status") == "inactive"


def recording_index(conn):
    """Admin dashboard A11: raw-capture Observations per Encounter reference,
    as {chunks, first, last} (effectiveDateTime)."""
    from ..validation.rules_observation import RAW_CODE, RAW_SYSTEM
    out = {}
    for obs in res.list(conn, "Observation"):
        codings = (obs.get("code") or {}).get("coding") or []
        if not any(c.get("system") == RAW_SYSTEM and c.get("code") == RAW_CODE
                   for c in codings):
            continue
        enc = (obs.get("encounter") or {}).get("reference")
        when = obs.get("effectiveDateTime")
        row = out.setdefault(enc, {"chunks": 0, "first": None, "last": None})
        row["chunks"] += 1
        if when:
            row["first"] = min(filter(None, [row["first"], when]))
            row["last"] = max(filter(None, [row["last"], when]))
    return out


def check_label(label):
    if not isinstance(label, str) or not LABEL.fullmatch(label):
        raise _err(400, "Label harus 1 sampai 32 huruf, angka atau tanda hubung")


def make_test_patient(svc: FhirService, label):
    """Synthetic patient 'Sesi <label>' with a generated 9900... NIK."""
    check_label(label)
    for _ in range(10):
        nik = "9900" + "".join(secrets.choice("0123456789") for _ in range(12))
        try:
            _, patient, _ = svc.create(ADMIN, "Patient", {
                "resourceType": "Patient",
                "identifier": [{"use": "official",
                                "system": "https://fhir.kemkes.go.id/id/nik",
                                "value": nik}],
                "name": [{"use": "official", "text": f"Sesi {label}"}],
                "gender": "male", "birthDate": "1990-01-01",
                "multipleBirthBoolean": False,
                "address": [synthetic_address()]})
            return patient
        except FhirError as exc:
            if exc.status != 409:
                raise
    raise _err(500, "Tidak bisa membuat NIK sintetis yang unik", "exception")


def make_test_practitioner(svc: FhirService, name):
    """Practitioner for a doctor account, with a generated 9900... NIK."""
    for _ in range(10):
        nik = "9900" + "".join(secrets.choice("0123456789") for _ in range(12))
        try:
            _, prac, _ = svc.create(ADMIN, "Practitioner", {
                "resourceType": "Practitioner",
                "identifier": [{"use": "official",
                                "system": "https://fhir.kemkes.go.id/id/nik",
                                "value": nik}],
                "name": [{"use": "official", "text": name}]})
            return prac
        except FhirError as exc:
            if exc.status != 409:
                raise
    raise _err(500, "Tidak bisa membuat NIK sintetis yang unik", "exception")


def open_visit(svc: FhirService, principal, patient_id, practitioner_ref, label):
    """An Encounter created as arrived and moved to in-progress. Returns its id."""
    org = (res.list(svc.conn, "Organization") or [None])[0]
    loc = (res.list(svc.conn, "Location") or [None])[0]
    if not org or not loc:
        raise _err(409, 'Database belum diisi: jalankan "seed" dulu', "not-found")
    now = _now()
    enc_id, enc, _ = svc.create(principal, "Encounter", {
        "resourceType": "Encounter",
        "identifier": [{"use": "official",
                        "system": f"http://sys-ids.kemkes.go.id/encounter/{org['id']}",
                        "value": f"capture-{label}-{secrets.token_hex(4)}"}],
        "status": "arrived",
        "statusHistory": [{"status": "arrived", "period": {"start": now}}],
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                  "code": "AMB", "display": "ambulatory"},
        "subject": {"reference": f"Patient/{patient_id}"},
        "participant": [{"individual": {"reference": practitioner_ref}}],
        "period": {"start": now},
        "location": [{"location": {"reference": f"Location/{loc['id']}"}}],
        "serviceProvider": {"reference": f"Organization/{org['id']}"},
    })
    enc = dict(enc)
    enc["status"] = "in-progress"
    enc["statusHistory"] = list(enc["statusHistory"]) + [
        {"status": "in-progress", "period": {"start": now}}]
    svc.update(principal, "Encounter", enc_id, enc)
    return enc_id


def finish_visit(svc: FhirService, principal, encounter_id):
    enc = res.get(svc.conn, "Encounter", encounter_id)
    if not enc or enc.get("status") != "in-progress":
        return
    now = _now()
    enc = dict(enc)
    enc["status"] = "finished"
    enc["statusHistory"] = list(enc["statusHistory"]) + [
        {"status": "finished", "period": {"start": now, "end": now}}]
    enc["period"] = {**enc["period"], "end": now}
    svc.update(principal, "Encounter", encounter_id, enc)


class SessionService:
    def __init__(self, conn, settings):
        self.conn = conn
        self.fhir = FhirService(conn, settings)

    # --- who may do what (spec B7) ---
    @staticmethod
    def _staff(principal):
        if principal.kind not in ("admin", "doctor"):
            raise authz.AuthzError("Hanya admin dan dokter yang boleh mengatur sesi")

    @staticmethod
    def _admin(principal, what):
        if principal.kind != "admin":
            raise authz.AuthzError(f"Hanya admin yang boleh {what}")

    # --- boards ---
    def register_board(self, principal, serial, key):
        self._admin(principal, "mendaftarkan papan")
        if not isinstance(serial, str) or not BOARD_ID.fullmatch(serial):
            raise _err(400, "id harus 12 digit hex huruf besar, atau SIM- lalu 8 digit")
        if not isinstance(key, str) or not BOARD_KEY.fullmatch(key):
            raise _err(400, "key harus 64 digit hex huruf kecil")
        known = boards_repo.get(self.conn, serial)
        if known:
            boards_repo.register(self.conn, serial, known["device_id"], key)
            return False, known["device_id"]
        simulated = serial.startswith("SIM-")
        dev_id, _, _ = self.fhir.create(ADMIN, "Device", {
            "resourceType": "Device", "status": "active",
            "identifier": [{"system": "urn:prata:board", "value": serial}],
            "serialNumber": serial, "manufacturer": "PRATA",
            "deviceName": [{"name": ("Simulated board " if simulated else
                                     "Radar board ") + serial,
                            "type": "user-friendly-name"}]})
        boards_repo.register(self.conn, serial, dev_id, key)
        return True, dev_id

    def list_boards(self, principal):
        self._staff(principal)
        out = []
        for b in boards_repo.list(self.conn):
            sess = boards_repo.open_session(self.conn, b["serial"])
            dev = res.get(self.conn, "Device", b["device_id"]) or {}
            out.append({"id": b["serial"], "device": f"Device/{b['device_id']}",
                        "name": board_name(dev),
                        "retired": dev.get("status") == "inactive",
                        "registered": b["registered"],
                        "session": self._view(sess) if sess else None})
        return out

    def board_session(self, key, serial):
        """The card the capture page needs, for the board holding `key`."""
        board = boards_repo.by_key(self.conn, key or "")
        if not board or board["serial"] != serial:
            raise FhirError([Issue(code="security", rule_number=20007,
                                   details_text="Papan tidak dikenal atau kuncinya salah")], 401)
        if board_retired(self.conn, board):
            raise _err(409, f"Papan {serial} sudah dipensiunkan; pakai papan lain.",
                       "business-rule")
        sess = boards_repo.open_session(self.conn, serial)
        if not sess:
            raise _err(404, f"Papan {serial} belum punya sesi yang terbuka. Buka sesi"
                            " di halaman Sesi.", "not-found")
        org = (res.list(self.conn, "Organization") or [{}])[0].get("id", "")
        patient = res.get(self.conn, "Patient", _id(sess["patient_ref"]))
        return {"board": serial, "device": f"Device/{board['device_id']}",
                "patient": sess["patient_ref"], "patientName": _name(patient),
                "encounter": sess["encounter_ref"], "org": org,
                "label": sess["label"], "session": sess["id"]}

    def _board(self, principal, serial):
        self._admin(principal, "mengatur papan")
        board = boards_repo.get(self.conn, serial or "")
        if not board:
            raise _err(404, f"Papan {serial} belum terdaftar", "not-found")
        return board, dict(res.get(self.conn, "Device", board["device_id"]))

    def rename_board(self, principal, serial, name):
        board, dev = self._board(principal, serial)
        if not isinstance(name, str) or not name.strip() or len(name) > 64:
            raise _err(400, "Nama papan wajib, paling panjang 64 karakter.")
        dev["deviceName"] = [{"name": name.strip(), "type": "user-friendly-name"}]
        self.fhir.update(principal, "Device", board["device_id"], dev)
        return {"id": serial, "name": name.strip()}

    def retire_board(self, principal, serial):
        """Admin dashboard A3/A4: Device.status inactive, never while in use."""
        board, dev = self._board(principal, serial)
        sess = boards_repo.open_session(self.conn, serial)
        if sess:
            raise _err(409, f"Papan {serial} masih dipakai sesi {sess['label']};"
                            " akhiri sesi itu dulu.", "business-rule")
        dev["status"] = "inactive"
        self.fhir.update(principal, "Device", board["device_id"], dev)
        return {"id": serial, "retired": True}

    # --- patients ---
    def create_test_patient(self, principal, label):
        self._admin(principal, "membuat pasien uji")
        p = make_test_patient(self.fhir, label)
        return {"patient": f"Patient/{p['id']}", "name": _name(p)}

    # --- sessions ---
    def _view(self, s):
        patient = res.get(self.conn, "Patient", _id(s["patient_ref"]))
        prac = res.get(self.conn, "Practitioner", _id(s["practitioner_ref"]))
        return {"id": s["id"], "label": s["label"], "board": s["serial"],
                "device": f"Device/{s['device_id']}", "patient": s["patient_ref"],
                "patientName": _name(patient), "encounter": s["encounter_ref"],
                "practitioner": s["practitioner_ref"],
                "practitionerName": _name(prac), "started": s["started"],
                "ended": s["ended"]}

    PAGE_SIZE = 50

    def list_sessions(self, principal, open_only=False, *, patient=None,
                      doctor=None, board=None, page=1):
        """Open sessions first, then ended, newest first; 50 per page.
        Returns (rows of this page, total). Each row has its recording (A11)."""
        self._staff(principal)
        rows = boards_repo.sessions(self.conn, open_only=open_only)
        if principal.kind == "doctor":
            rows = [r for r in rows if r["practitioner_ref"] == principal.ref]
        for key, value in (("patient_ref", patient), ("practitioner_ref", doctor),
                           ("serial", board)):
            if value:
                rows = [r for r in rows if r[key] == value]
        rows.sort(key=lambda r: r["ended"] is not None)  # stable: keeps newest first
        total = len(rows)
        start = (page - 1) * self.PAGE_SIZE
        rows = rows[start:start + self.PAGE_SIZE]
        index = recording_index(self.conn)
        out = []
        for r in rows:
            view = self._view(r)
            view["recording"] = index.get(
                r["encounter_ref"], {"chunks": 0, "first": None, "last": None})
            out.append(view)
        return out, total

    def open_session(self, principal, serial, patient_ref, label, practitioner=None):
        self._staff(principal)
        check_label(label)
        board = boards_repo.get(self.conn, serial or "")
        if not board:
            raise _err(404, f"Papan {serial} belum terdaftar", "not-found")
        pid = _id(patient_ref or "")
        if not pid or not res.exists(self.conn, "Patient", pid):
            raise _err(404, f"Pasien {patient_ref} tidak ditemukan", "not-found")
        if principal.kind == "doctor":
            if not authz.assigned(self.conn, principal.ref, pid):  # Q4, D15
                raise authz.AuthzError(authz.NOT_ASSIGNED)
            prac_ref = principal.ref
        else:
            # Admin dashboard A12: the admin names one of the patient's
            # assigned doctors; no silent default.
            if not isinstance(practitioner, str) or not practitioner:
                raise _err(409, "Pilih dokter yang ditugaskan untuk pasien ini.",
                           "business-rule")
            prac_ref = practitioner
            if not res.exists(self.conn, "Practitioner", _id(prac_ref)):
                raise _err(404, f"{prac_ref} tidak ditemukan", "not-found")
            if not authz.assigned(self.conn, prac_ref, pid):
                raise _err(409, f"Dokter {prac_ref} tidak ditugaskan untuk pasien"
                                " ini; tugaskan dulu di halaman Pasien.",
                           "business-rule")
        self._in_use(pid, prac_ref, board["device_id"])
        if boards_repo.open_session(self.conn, serial):
            raise _err(409, f"Papan {serial} sudah punya sesi yang terbuka", "conflict")
        enc_id, made = self._visit_for(principal, pid, prac_ref, label)
        try:
            sid = boards_repo.start_session(
                self.conn, serial=serial, device_id=board["device_id"],
                patient_ref=f"Patient/{pid}", encounter_ref=f"Encounter/{enc_id}",
                practitioner_ref=prac_ref, label=label)
        except sqlite3.IntegrityError:
            if made:  # lost a race; close only the visit this call opened
                finish_visit(self.fhir, ADMIN, enc_id)
            raise _err(409, f"Papan {serial} sudah punya sesi yang terbuka",
                       "conflict") from None
        return self._view(boards_repo.get_session(self.conn, sid))

    def _visit_for(self, principal, patient_id, prac_ref, label):
        """D22: join the doctor's open visit; an arrived one moves on to
        in-progress; open a new one only when there is none.
        Returns (encounter id, whether this call opened it)."""
        enc = visits.open_visit_for(self.conn, f"Patient/{patient_id}", prac_ref)
        if enc is None:
            return open_visit(self.fhir, principal, patient_id, prac_ref, label), True
        if enc["status"] == "arrived":
            enc = dict(enc)
            enc["status"] = "in-progress"
            enc["statusHistory"] = list(enc.get("statusHistory") or []) + [
                {"status": "in-progress", "period": {"start": _now()}}]
            self.fhir.update(ADMIN, "Encounter", enc["id"], enc)
        return enc["id"], False

    def _in_use(self, patient_id, prac_ref, device_id):
        """Spec D15: disabled means out of use."""
        patient = res.get(self.conn, "Patient", patient_id) or {}
        prac = res.get(self.conn, "Practitioner", _id(prac_ref)) or {}
        device = res.get(self.conn, "Device", device_id) or {}
        disabled = {a["subject_ref"] for a in self.conn.execute(
            "SELECT subject_ref FROM accounts WHERE active=0"
            " AND subject_ref IS NOT NULL")}
        if patient.get("active") is False or f"Patient/{patient_id}" in disabled:
            raise _err(409, "Pasien ini tidak aktif; sesi tidak dapat dibuka",
                       "business-rule")
        if prac.get("active") is False or prac_ref in disabled:
            raise _err(409, "Dokter ini tidak aktif; sesi tidak dapat dibuka",
                       "business-rule")
        if device.get("status") == "inactive":
            raise _err(409, "Papan ini sudah tidak dipakai; sesi tidak dapat"
                            " dibuka", "business-rule")

    def end_session(self, principal, session_id):
        self._staff(principal)
        s = boards_repo.get_session(self.conn, session_id)
        if not s:
            raise _err(404, "Sesi tidak ditemukan", "not-found")
        if principal.kind == "doctor" and s["practitioner_ref"] != principal.ref:
            raise authz.AuthzError("Dokter hanya boleh mengakhiri sesinya sendiri")
        if s["ended"]:
            raise _err(409, "Sesi ini sudah selesai", "conflict")
        # D22: the visit stays open; the doctor finishes it on the patient page
        boards_repo.end_session(self.conn, session_id)
        return self._view(boards_repo.get_session(self.conn, session_id))


def set_assignment(svc: FhirService, principal, patient_ref, practitioner_ref,
                   assigned) -> bool:
    """Add or remove a doctor in Patient.generalPractitioner (spec D5),
    through the FHIR service so the change is validated and versioned.
    Returns whether anything changed."""
    def ref_of(value, rtype, field):
        if not isinstance(value, str) or not value.startswith(rtype + "/") \
                or not _id(value):
            raise _err(400, f"{field} harus berbentuk {rtype}/<id>")
        if not res.exists(svc.conn, rtype, _id(value)):
            raise _err(404, f"{value} tidak ditemukan", "not-found")
        return value

    patient_ref = ref_of(patient_ref, "Patient", "patient")
    practitioner_ref = ref_of(practitioner_ref, "Practitioner", "practitioner")
    if not isinstance(assigned, bool):
        raise _err(400, "assigned harus true atau false")
    if assigned and (res.get(svc.conn, "Practitioner", _id(practitioner_ref))
                     or {}).get("active") is False:
        raise _err(409, f"Dokter {practitioner_ref} tidak aktif; tidak dapat"
                        " ditugaskan.", "business-rule")
    if assigned == authz.assigned(svc.conn, practitioner_ref, _id(patient_ref)):
        return False
    doc = dict(res.get(svc.conn, "Patient", _id(patient_ref)))
    gps = [g for g in doc.get("generalPractitioner") or []
           if (g or {}).get("reference") != practitioner_ref]
    if assigned:
        gps.append({"reference": practitioner_ref})
    if gps:
        doc["generalPractitioner"] = gps
    else:
        doc.pop("generalPractitioner", None)
    svc.update(principal, "Patient", _id(patient_ref), doc)
    return True


def migrate_assignments(svc: FhirService):
    """Spec D14: every doctor who took part in a patient's Encounter becomes
    assigned to that patient. Idempotent. Returns (added pairs, problems)."""
    added, problems = [], []
    for enc in res.list(svc.conn, "Encounter"):
        patient_ref = (enc.get("subject") or {}).get("reference") or ""
        if not patient_ref.startswith("Patient/") or \
                not res.exists(svc.conn, "Patient", _id(patient_ref)):
            continue
        for p in enc.get("participant") or []:
            prac_ref = (p.get("individual") or {}).get("reference") or ""
            if not prac_ref.startswith("Practitioner/") or \
                    not res.exists(svc.conn, "Practitioner", _id(prac_ref)):
                continue
            try:
                if set_assignment(svc, ADMIN, patient_ref, prac_ref, True):
                    added.append((patient_ref, prac_ref))
            except FhirError as exc:
                problems.append(f"{patient_ref} {prac_ref}: {exc}")
    return added, problems
