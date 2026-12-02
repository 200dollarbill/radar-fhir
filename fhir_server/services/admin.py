"""Patients and doctors managed from the admin dashboard (spec A1 to A5).

Forms are turned into FHIR resources here and written through FhirService, so
the server's normal validation applies to everything the dashboard makes."""
import re
from datetime import date

from ..authz import AuthzError
from ..repositories import accounts, audit
from ..repositories import boards as boards_repo
from ..repositories import resources as res
from ..validation import nik as nik_rule
from ..validation.issues import Issue
from .fhir_service import FhirError, FhirService
from .sessions import board_retired, recording_index, synthetic_address

DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _bad(text, field, status=400, code="value"):
    return FhirError([Issue(code=code, details_text=text, expression=field)],
                     status)


def with_version(conn, rtype, doc):
    """The resource as the dashboard gets it: with meta.versionId, which it
    sends back as `version` on edit (stale-form check)."""
    out = dict(doc)
    out["meta"] = {"versionId": str(res.get_version(conn, rtype, doc["id"]))}
    return out


class AdminService:
    def __init__(self, conn, settings):
        self.conn = conn
        self.fhir = FhirService(conn, settings)

    @staticmethod
    def _admin(principal):
        if principal.kind != "admin":
            raise AuthzError("Hanya admin yang boleh mengatur pasien dan dokter")

    # --- form checks (messages in Indonesian, field name as expression) ---
    def _common(self, form, *, need_birth):
        if not isinstance(form, dict):
            raise _bad("Isian formulir tidak lengkap.", "form")
        name = form.get("name")
        if not isinstance(name, str) or not name.strip():
            raise _bad("Nama wajib diisi.", "name")
        if form.get("gender") not in ("male", "female"):
            raise _bad("Jenis kelamin harus laki-laki atau perempuan.", "gender")
        nik = form.get("nik")
        if not isinstance(nik, str):
            nik = ""
        birth = form.get("birth_date")
        if need_birth or birth:
            if not isinstance(birth, str) or not DATE.fullmatch(birth):
                raise _bad("Tanggal lahir wajib, dengan format TTTT-BB-HH.",
                           "birth_date")
            try:
                if date.fromisoformat(birth) > date.today():
                    raise _bad("Tanggal lahir tidak boleh di masa depan.",
                               "birth_date")
            except ValueError:
                raise _bad("Tanggal lahir tidak valid.", "birth_date") from None
        return name.strip(), nik  # never stripped: spaces must be refused

    def _doctors(self, refs, already=()):
        """Practitioner refs from the form. An inactive doctor may stay assigned
        (the edit form sends them back) but may not be newly added."""
        if refs is None:
            return None
        if not isinstance(refs, list):
            raise _bad("Daftar dokter tidak valid.", "doctors")
        out = []
        for ref in refs:
            if not isinstance(ref, str) or not ref.startswith("Practitioner/"):
                raise _bad("Daftar dokter tidak valid.", "doctors")
            doc = res.get(self.conn, "Practitioner", ref.split("/", 1)[1])
            if not doc:
                raise _bad(f"Dokter {ref} tidak ditemukan.", "doctors", 404,
                           "not-found")
            if doc.get("active") is False and ref not in already:
                raise _bad(f"Dokter {ref} tidak aktif.", "doctors", 409,
                           "business-rule")
            if ref not in out:
                out.append(ref)
        return out

    @staticmethod
    def _nik_or_raise(resource, previous=None):
        problem = nik_rule.check(resource, previous)
        if problem:
            raise _bad(problem, "nik")

    def _existing(self, rtype, rid, version):
        doc = res.get(self.conn, rtype, rid)
        if not doc:
            raise _bad(f"{rtype}/{rid} tidak ditemukan.", "id", 404, "not-found")
        if not isinstance(version, int) or isinstance(version, bool):
            raise _bad("Versi data (version) wajib dikirim.", "version")
        if version != res.get_version(self.conn, rtype, rid):
            raise _bad("Data ini sudah diubah orang lain sejak formulir dibuka;"
                       " muat ulang lalu ulangi.", "version", 409, "conflict")
        return doc

    @staticmethod
    def _set_nik(doc, nik):
        idents = [i for i in doc.get("identifier") or []
                  if i.get("system") != nik_rule.NIK_SYSTEM]
        doc["identifier"] = [{"use": "official", "system": nik_rule.NIK_SYSTEM,
                              "value": nik}] + idents

    # --- patients ---
    def create_patient(self, principal, form):
        self._admin(principal)
        name, nik = self._common(form, need_birth=True)
        doctors = self._doctors(form.get("doctors"))
        city = form.get("city") or "Jakarta Pusat"
        doc = {"resourceType": "Patient", "active": True,
               "name": [{"use": "official", "text": name}],
               "gender": form["gender"], "birthDate": form["birth_date"],
               "multipleBirthBoolean": False,
               "address": [synthetic_address(str(city))]}
        self._set_nik(doc, nik)
        self._nik_or_raise(doc)
        if doctors:
            doc["generalPractitioner"] = [{"reference": r} for r in doctors]
        _, created, _ = self.fhir.create(principal, "Patient", doc)
        return with_version(self.conn, "Patient", created)

    def update_patient(self, principal, pid, form, version):
        self._admin(principal)
        existing = self._existing("Patient", pid, version)
        name, nik = self._common(form, need_birth=True)
        doctors = self._doctors(form.get("doctors"), already={
            (g or {}).get("reference") for g in existing.get("generalPractitioner") or []})
        doc = dict(existing)
        doc["name"] = [{"use": "official", "text": name}]
        doc["gender"], doc["birthDate"] = form["gender"], form["birth_date"]
        self._set_nik(doc, nik)
        if form.get("city"):
            addresses = [dict(a) for a in doc.get("address") or []] \
                or [synthetic_address()]
            addresses[0]["city"] = str(form["city"])
            doc["address"] = addresses
        if doctors is not None:
            if doctors:
                doc["generalPractitioner"] = [{"reference": r} for r in doctors]
            else:
                doc.pop("generalPractitioner", None)
        self._nik_or_raise(doc, existing)
        _, updated, _ = self.fhir.update(principal, "Patient", pid, doc)
        return with_version(self.conn, "Patient", updated)

    def set_patient_active(self, principal, pid, active):
        """A3/A5: disabling also disables the patient's login; enabling does
        not re-enable it."""
        self._admin(principal)
        return self._set_active(principal, "Patient", pid, active)

    # --- doctors ---
    def _doctor_doc(self, doc, form, name, nik):
        entry = {"use": "official", "text": name}
        specialty = form.get("specialty")
        if isinstance(specialty, str) and specialty.strip():
            entry["suffix"] = [specialty.strip()]
        doc["name"] = [entry]
        doc["gender"] = form["gender"]
        self._set_nik(doc, nik)
        return doc

    def _nik_taken(self, nik, own_id=None):
        for p in res.list(self.conn, "Practitioner"):
            if p.get("id") != own_id and nik_rule.value(p) == nik:
                raise _bad("NIK sudah dipakai dokter lain.", "nik", 409,
                           "duplicate")

    def create_doctor(self, principal, form):
        self._admin(principal)
        name, nik = self._common(form, need_birth=False)
        doc = self._doctor_doc({"resourceType": "Practitioner", "active": True},
                               form, name, nik)
        self._nik_or_raise(doc)
        self._nik_taken(nik)
        _, created, _ = self.fhir.create(principal, "Practitioner", doc)
        return with_version(self.conn, "Practitioner", created)

    def update_doctor(self, principal, did, form, version):
        self._admin(principal)
        existing = self._existing("Practitioner", did, version)
        name, nik = self._common(form, need_birth=False)
        doc = self._doctor_doc(dict(existing), form, name, nik)
        self._nik_or_raise(doc, existing)
        self._nik_taken(nik, did)
        _, updated, _ = self.fhir.update(principal, "Practitioner", did, doc)
        return with_version(self.conn, "Practitioner", updated)

    def set_doctor_active(self, principal, did, active):
        """A4: refused while the doctor has an open session. A5 as patients."""
        self._admin(principal)
        if not active:
            ref = f"Practitioner/{did}"
            for s in boards_repo.sessions(self.conn, open_only=True):
                if s["practitioner_ref"] == ref:
                    raise _bad(f"Dokter ini masih punya sesi terbuka ({s['label']},"
                               f" papan {s['serial']}); akhiri sesi itu dulu.",
                               "active", 409, "business-rule")
        return self._set_active(principal, "Practitioner", did, active)

    def _set_active(self, principal, rtype, rid, active):
        if not isinstance(active, bool):
            raise _bad("active harus true atau false.", "active")
        doc = res.get(self.conn, rtype, rid)
        if not doc:
            raise _bad(f"{rtype}/{rid} tidak ditemukan.", "id", 404, "not-found")
        doc = dict(doc)
        doc["active"] = active
        _, updated, _ = self.fhir.update(principal, rtype, rid, doc)
        if not active:
            accounts.disable_for_ref(self.conn, f"{rtype}/{rid}")
        return with_version(self.conn, rtype, updated)

    # --- Ringkasan (spec goal 1) ---
    def summary(self, principal):
        self._admin(principal)
        conn = self.conn

        def active(rtype):
            return sum(1 for d in res.list(conn, rtype) if d.get("active") is not False)

        sessions = boards_repo.sessions(conn)
        index = recording_index(conn)
        recs = [index[s["encounter_ref"]] for s in sessions
                if s["encounter_ref"] in index]
        return {
            "patients": active("Patient"),
            "doctors": active("Practitioner"),
            "accounts": sum(1 for a in accounts.list_all(conn) if a["active"]),
            "boards": sum(1 for b in boards_repo.list(conn)
                          if not board_retired(conn, b)),
            "open_sessions": sum(1 for s in sessions if s["ended"] is None),
            "sessions_with_recordings": len(recs),
            "chunks": sum(r["chunks"] for r in recs),
            "recent_audit": audit.list(conn, limit=10),
        }
